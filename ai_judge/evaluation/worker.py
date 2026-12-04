"""Durable E2E worker; a database advisory lock serializes GPU use across processes."""

import argparse
import json
import signal
import sys
from threading import Event, Thread
from uuid import uuid4

import sqlalchemy as sa

from ai_judge.evaluation.contracts import EvaluationError
from ai_judge.evaluation.runtime import runtime
from ai_judge.storage.path_a_repository import PathARepository
from ai_judge.storage.path_b_repository import PathBRepository
from ai_judge.storage.run_repository import RunRepository
from ai_judge.storage.tables import SCHEMA_REVISION

# Database-scoped application lock; covers both CLI and worker processes.
LOCK_KEY = 7142301001


class EvaluationWorker:
    def __init__(self, orchestrator, *, stop_event=None):
        self.service = orchestrator
        self.repository = orchestrator.repository
        self.owner = uuid4()
        self.stop_event = stop_event

    def run_once(self, identifier=None):
        if self.stop_event is not None and self.stop_event.is_set():
            return False
        database = self.service.database
        with database.engine.connect() as lock:
            if (
                lock.execute(sa.text("SELECT version_num FROM alembic_version")).scalar_one()
                != SCHEMA_REVISION
            ):
                raise EvaluationError("schema_not_ready", 503)
            acquired = lock.execute(
                sa.text("SELECT pg_try_advisory_lock(:key)"), {"key": LOCK_KEY}
            ).scalar_one()
            lock.commit()  # Session lock remains held; no long-lived transaction.
            if not acquired:
                if identifier is not None:
                    raise EvaluationError("evaluation_worker_busy", 409)
                return False
            stop, lost = Event(), Event()
            current = [None]
            configuration = {
                "path_b": self.service.path_b.settings.public_snapshot(),
                "model_loaded": False,
            }

            def beat():
                while not stop.wait(10):
                    try:
                        # A lost advisory-lock connection must stop future stage calls.
                        lock.execute(sa.text("SELECT 1"))
                        lock.commit()
                        configuration["model_loaded"] = self.service.path_b.scorers.is_loaded
                        self.repository.heartbeat(
                            self.owner, configuration, current[0], self.service.active_evaluation
                        )
                    except Exception:
                        lost.set()
                        return

            def guard():
                if self.stop_event is not None and self.stop_event.is_set():
                    raise KeyboardInterrupt
                if lost.is_set():
                    raise EvaluationError("evaluation_worker_connection_lost", 503)
                configuration["model_loaded"] = self.service.path_b.scorers.is_loaded
                self.repository.heartbeat(
                    self.owner, configuration, current[0], self.service.active_evaluation
                )

            thread = Thread(target=beat, daemon=True)
            try:
                guard()
                self.repository.recover_expired()
                with database.transaction() as c:
                    RunRepository(c).reap_expired()
                PathARepository(database).recover_expired()
                PathBRepository(database).recover_expired()
                row = self.repository.claim(self.owner, identifier)
                if row is None:
                    return False
                current[0] = row["id"]
                thread.start()
                self.service.execute(row, self.owner, guard)
                return True
            finally:
                stop.set()
                if thread.ident is not None:
                    thread.join(timeout=20)
                if thread.is_alive():
                    # Invalidate rather than return a session with an unknown held lock.
                    lock.invalidate()
                else:
                    lock.execute(sa.text("SELECT pg_advisory_unlock(:key)"), {"key": LOCK_KEY})
                    lock.commit()


def _interrupt(signum, frame):
    raise KeyboardInterrupt


def main(argv=None):
    parser = argparse.ArgumentParser(description="Full evaluation worker (E2E-1A)")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--poll-seconds", type=float, default=2)
    args = parser.parse_args(argv)
    if not 0.1 <= args.poll_seconds <= 60:
        parser.error("--poll-seconds must be 0.1..60")
    signal.signal(signal.SIGTERM, _interrupt)
    try:
        with runtime() as service:
            worker = EvaluationWorker(service)
            try:
                while True:
                    processed = worker.run_once()
                    if processed or args.once:
                        print(json.dumps({"processed": processed}), flush=True)
                    if args.once:
                        return 0
                    if not processed:
                        Event().wait(args.poll_seconds)
            finally:
                service.repository.remove_worker(worker.owner)
    except KeyboardInterrupt:
        return 130
    except Exception as error:
        print(getattr(error, "code", "evaluation_worker_failed"), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
