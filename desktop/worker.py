"""Owned spawn process, stop at existing service boundaries; no CLI subprocess."""

import os
import time
from multiprocessing import parent_process
from threading import Thread


def worker_main(stop, connection):
    from ai_judge.evaluation.runtime import runtime
    from ai_judge.evaluation.worker import EvaluationWorker

    def parent_watch():
        parent = parent_process()
        while not stop.wait(1):
            if parent is not None and not parent.is_alive():
                stop.set()
                # Allow a bounded safe-boundary stop, then rely on persisted leases.
                time.sleep(15)
                os._exit(130)

    Thread(target=parent_watch, daemon=True).start()
    try:
        with runtime() as service:
            worker = EvaluationWorker(service, stop_event=stop)
            connection.send({"state": "ready"})
            try:
                while not stop.is_set():
                    worker.run_once()
                    stop.wait(1)
            finally:
                service.repository.remove_worker(worker.owner)
    except KeyboardInterrupt:
        pass
    except Exception:
        # Never transmit exception strings, SQL or provider text into desktop logs.
        try:
            connection.send({"state": "failed", "code": "desktop_worker_failed"})
        except (OSError, EOFError):
            pass
    finally:
        connection.close()
