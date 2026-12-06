"""Per-user singleton, owned worker, and bounded shutdown."""

import json
import logging
import multiprocessing
import os
import secrets
import socket
import sys
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path
from threading import RLock

if os.name == "nt":
    import msvcrt
else:
    import fcntl

from desktop.settings import apply_environment, load_settings


def resource_root():
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))


class DesktopRuntime:
    def __init__(self, directory):
        self.directory = directory.expanduser().resolve()
        directory = self.directory
        directory.mkdir(parents=True, mode=0o700, exist_ok=True)
        owner_changed = hasattr(os, "getuid") and directory.stat().st_uid != os.getuid()
        if directory.is_symlink() or owner_changed:
            raise RuntimeError("desktop_data_directory_not_owned")
        if os.name != "nt":
            os.chmod(directory, 0o700)
        self.lock = open(directory / "instance.lock", "a+b")
        try:
            if os.name == "nt":
                self.lock.seek(0)
                self.lock.write(b"0")
                self.lock.flush()
                self.lock.seek(0)
                msvcrt.locking(self.lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.lock.close()
            raise RuntimeError("desktop_already_running") from None
        self.settings_error = None
        try:
            self.settings = load_settings(directory)
        except (ValueError, OSError):
            from desktop.settings import DesktopSettings

            self.settings = DesktopSettings()
            self.settings_error = "desktop_settings_invalid"
        self.token = secrets.token_urlsafe(48)
        self.bootstrap = secrets.token_urlsafe(48)
        self.instance = secrets.token_hex(16)
        self.cookie = "ai_judge_" + self.instance
        apply_environment(self.settings, self.token, directory)
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket.bind(("127.0.0.1", 0))  # Keep the reserved socket; no free-port race.
        self.socket.listen(128)
        self.port = self.socket.getsockname()[1]
        self.origin = f"http://127.0.0.1:{self.port}"
        self.context = multiprocessing.get_context("spawn")
        self.process = None
        self.stop = None
        self.receiver = None
        self.worker_state = "not_started"
        self.worker_lock = RLock()
        self.closing = False
        self.restart_required = False
        self.backend = None
        self.backend_error = "database_not_configured"
        logdir = directory / "logs"
        logdir.mkdir(mode=0o700, exist_ok=True)
        self.log = logging.getLogger("ai_judge.desktop." + self.instance)
        self.log.setLevel(logging.INFO)
        self.log.propagate = False
        handler = RotatingFileHandler(logdir / "desktop.log", maxBytes=500000, backupCount=2)
        handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
        self.log.addHandler(handler)
        self.log.info("desktop_start")

    def worker_status(self):
        with self.worker_lock:
            if self.receiver:
                try:
                    while self.receiver.poll():
                        self.worker_state = self.receiver.recv()["state"]
                except (EOFError, OSError):
                    pass
            if self.process and not self.process.is_alive():
                self.worker_state = "stopped" if self.closing else "failed"
            return self.worker_state

    def start_worker(self):
        from desktop.worker import worker_main

        with self.worker_lock:
            if self.closing or self.restart_required:
                return
            if self.process and self.process.is_alive():
                return
            if self.process:
                self.process.join(timeout=0)
                self.process.close()
            if self.receiver:
                self.receiver.close()
            self.stop = self.context.Event()
            self.receiver, sender = self.context.Pipe(duplex=False)
            self.process = self.context.Process(
                target=worker_main, args=(self.stop, sender), name="AI-Judge-worker"
            )
            self.process.start()
            sender.close()
            self.worker_state = "starting"
            self.log.info("desktop_worker_start")

    def stop_worker(self, grace=15):
        with self.worker_lock:
            self.closing = True
            if not self.process:
                return
            self.stop.set()
            self.process.join(timeout=grace)
            if self.process.is_alive():
                # Only our multiprocessing child, never a DB/Ollama/external worker.
                self.log.info("desktop_worker_grace_expired_lease_recovery_required")
                self.process.terminate()
                self.process.join(timeout=3)
            if self.process.is_alive():
                self.process.kill()
                self.process.join(timeout=3)
            self.worker_state = "stopped"

    def close(self):
        self.stop_worker()
        self.socket.close()
        if self.receiver:
            self.receiver.close()
        if self.process and not self.process.is_alive():
            self.process.close()
        self.log.info("desktop_stop")
        for handler in self.log.handlers[:]:
            handler.close()
            self.log.removeHandler(handler)
        if os.name == "nt":
            self.lock.seek(0)
            try:
                msvcrt.locking(self.lock.fileno(), msvcrt.LK_UNLCK, 1)
            except OSError:
                pass
        else:
            fcntl.flock(self.lock, fcntl.LOCK_UN)
        self.lock.close()

    def busy(self):
        if not self.backend:
            return False
        import sqlalchemy as sa

        from ai_judge.storage.tables import evaluation_runs

        try:
            with self.backend.state.database.transaction() as connection:
                return (
                    connection.execute(
                        sa.select(sa.func.count())
                        .select_from(evaluation_runs)
                        .where(evaluation_runs.c.status.in_(["queued", "running"]))
                    ).scalar_one()
                    > 0
                )
        except Exception:
            return True  # Unknown state requires the same close warning.

    def write_instance(self):
        # Diagnostic identity only; no token or bootstrap material.
        (self.directory / "instance.json").write_text(
            json.dumps({"instance": self.instance, "port": self.port, "pid": os.getpid()})
        )

    def wait_ready(self, thread, timeout=20):
        import httpx

        deadline = time.monotonic() + timeout
        with httpx.Client(trust_env=False, timeout=1) as client:
            while time.monotonic() < deadline and thread.is_alive():
                try:
                    response = client.get(
                        self.origin + "/desktop/ready",
                        headers={"X-AI-Judge-Probe": self.bootstrap},
                    )
                    if response.status_code == 200 and response.json()["instance"] == self.instance:
                        self.write_instance()
                        return
                except (httpx.HTTPError, ValueError, KeyError):
                    pass
                time.sleep(0.1)
        raise RuntimeError("desktop_startup_timeout")
