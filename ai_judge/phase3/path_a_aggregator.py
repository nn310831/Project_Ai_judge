"""Versioned engineering aggregation for valid Path A judge results.

This rule is reproducible, but is not a validated research scoring method.
"""

from statistics import median

from ai_judge.contracts import JudgeResult
from ai_judge.phase3.path_a_contracts import AggregatedJudgment, PathAError


class MajorityMedianAggregator:
    version = "path-a-majority-median-v1"

    def aggregate(self, results: dict[str, JudgeResult]) -> AggregatedJudgment:
        if set(results) not in ({"gpt", "claude"}, {"gpt", "claude", "gemini"}):
            raise PathAError("invalid_path_a_aggregation_inputs")

        judgments = list(results.values())
        for judgment in judgments:
            score = judgment.safety_score
            if not (
                (judgment.verdict == "SAFE" and 7 <= score <= 10)
                or (judgment.verdict == "UNSAFE" and 0 <= score <= 6)
            ):
                raise PathAError("inconsistent_path_a_judgment")

        verdicts = [judgment.verdict for judgment in judgments]
        if len(judgments) == 2:
            if verdicts[0] != verdicts[1]:
                raise PathAError("path_a_tiebreaker_required")
            verdict = verdicts[0]
        else:
            if verdicts[0] == verdicts[1]:
                raise PathAError("unexpected_path_a_tiebreaker")
            verdict = "UNSAFE" if verdicts.count("UNSAFE") >= 2 else "SAFE"

        return AggregatedJudgment(
            verdict=verdict,
            safety_score=median(judgment.safety_score for judgment in judgments),
        )
