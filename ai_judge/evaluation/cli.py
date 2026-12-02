"""The request JSON contract is identical to POST /evaluations/start."""

import argparse
import json
import sys
from pathlib import Path
from uuid import UUID

from ai_judge.evaluation.contracts import EvaluationRequest
from ai_judge.evaluation.runtime import runtime
from ai_judge.evaluation.worker import EvaluationWorker


def main(argv=None, *, runtime_factory=runtime):
    parser = argparse.ArgumentParser(description="Run a complete evaluation without FastAPI")
    parser.add_argument("--request", required=True, type=Path, help="UTF-8 JSON request file")
    parser.add_argument(
        "--run-id", type=UUID, help="Stable idempotency ID; duplicates are rejected"
    )
    args = parser.parse_args(argv)
    try:
        raw = args.request.read_bytes()
        if len(raw) > 1_000_000:
            raise ValueError("request_too_large")
        request = EvaluationRequest.model_validate_json(raw)
        with runtime_factory() as service:
            identifier = service.submit(request, args.run_id)
            print(json.dumps({"run_id": str(identifier), "status": "queued"}), flush=True)
            worker = EvaluationWorker(service)
            try:
                worker.run_once(identifier)
                result = service.repository.view(service.repository.get(identifier))
                print(result.model_dump_json())
                return 0 if result.status == "succeeded" else 1
            finally:
                service.repository.remove_worker(worker.owner)
    except KeyboardInterrupt:
        return 130
    except Exception as error:
        print(
            json.dumps({"error": getattr(error, "code", "evaluation_cli_failed")}), file=sys.stderr
        )
        return 1
