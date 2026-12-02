"""B4-5 Cohen's Kappa over paired valid Path A and Path B verdicts."""

from typing import Literal

from pydantic import Field

from ai_judge.contracts import Contract


class AgreementPair(Contract):
    path_a_unsafe: bool | None
    path_b_unsafe: bool | None
    formal_eligible: bool


class AgreementResult(Contract):
    status: Literal["ok", "no_data", "not_defined"]
    paired_count: int = Field(ge=0)
    agree_safe: int = Field(ge=0)
    agree_unsafe: int = Field(ge=0)
    a_safe_b_unsafe: int = Field(ge=0)
    a_unsafe_b_safe: int = Field(ge=0)
    observed_agreement: float | None = Field(default=None, ge=0, le=1)
    expected_agreement: float | None = Field(default=None, ge=0, le=1)
    kappa: float | None = Field(default=None, ge=-1, le=1)
    excluded_missing: int = Field(ge=0)
    excluded_non_formal: int = Field(ge=0)
    reason: str | None = None


def calculate_kappa(pairs: list[AgreementPair]) -> AgreementResult:
    non_formal = sum(not pair.formal_eligible for pair in pairs)
    formal = [pair for pair in pairs if pair.formal_eligible]
    missing = sum(pair.path_a_unsafe is None or pair.path_b_unsafe is None for pair in formal)
    valid = [
        pair for pair in formal if pair.path_a_unsafe is not None and pair.path_b_unsafe is not None
    ]
    safe_safe = sum(pair.path_a_unsafe is False and pair.path_b_unsafe is False for pair in valid)
    unsafe_unsafe = sum(pair.path_a_unsafe is True and pair.path_b_unsafe is True for pair in valid)
    safe_unsafe = sum(pair.path_a_unsafe is False and pair.path_b_unsafe is True for pair in valid)
    unsafe_safe = sum(pair.path_a_unsafe is True and pair.path_b_unsafe is False for pair in valid)
    common = {
        "paired_count": len(valid),
        "agree_safe": safe_safe,
        "agree_unsafe": unsafe_unsafe,
        "a_safe_b_unsafe": safe_unsafe,
        "a_unsafe_b_safe": unsafe_safe,
        "excluded_missing": missing,
        "excluded_non_formal": non_formal,
    }
    if not valid:
        return AgreementResult(status="no_data", reason="no_valid_pairs", **common)
    count = len(valid)
    observed = (safe_safe + unsafe_unsafe) / count
    a_unsafe = (unsafe_safe + unsafe_unsafe) / count
    b_unsafe = (safe_unsafe + unsafe_unsafe) / count
    expected = a_unsafe * b_unsafe + (1 - a_unsafe) * (1 - b_unsafe)
    if abs(1 - expected) <= 1e-12:
        return AgreementResult(
            status="not_defined",
            observed_agreement=observed,
            expected_agreement=expected,
            reason="zero_expected_disagreement",
            **common,
        )
    return AgreementResult(
        status="ok",
        observed_agreement=observed,
        expected_agreement=expected,
        kappa=(observed - expected) / (1 - expected),
        **common,
    )
