"""Validate the pinned claim ledger against live generated manuscript variables."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from casino_royale_1967.manuscript_variables import generate_variables

ROOT = Path(__file__).resolve().parents[1]

CLAIM_TOKENS = {
    "coordination-loss": "RESULT_COORDINATION_LOSS",
    "dispatch-chaos-index": "RESULT_CHAOS_INDEX",
    "spoof-index": "RESULT_SPOOF_INDEX",
    "identity-nmi": "RESULT_IDENTITY_NMI",
    "identity-resolution": "RESULT_IDENTITY_RESOLUTION",
    "baccarat-player-odds": "RESULT_BACCARAT_PLAYER",
    "table-collision": "RESULT_TABLE_COLLISION",
    "escalation-acceleration": "RESULT_ESCALATION_ACCELERATION",
}


def _matches_claim(value: object, token: str) -> bool:
    if isinstance(value, str):
        return value == token
    numeric_token = float(token)
    decimals = len(token.split(".")[1]) if "." in token else 0
    return abs(float(value) - numeric_token) <= 0.5 * (10 ** -decimals) + 1e-12


def _assert_ledger_matches(claims: list[dict[str, object]], variables: dict[str, str]) -> None:
    generated = [claim for claim in claims if claim.get("source_tier") == "generated_metric"]
    assert {claim["claim_id"] for claim in generated} == set(CLAIM_TOKENS)
    for claim in generated:
        token_name = CLAIM_TOKENS[str(claim["claim_id"])]
        assert _matches_claim(claim["value"], variables[token_name]), claim["claim_id"]


def test_generated_metric_claims_match_live_variables() -> None:
    document = yaml.safe_load((ROOT / "data" / "claim_ledger.yaml").read_text(encoding="utf-8"))
    _assert_ledger_matches(document["claims"], generate_variables(ROOT))


def test_claim_ledger_negative_control_rejects_wrong_value() -> None:
    document = yaml.safe_load((ROOT / "data" / "claim_ledger.yaml").read_text(encoding="utf-8"))
    claims = [dict(claim) for claim in document["claims"]]
    target = next(claim for claim in claims if claim["claim_id"] == "coordination-loss")
    target["value"] = 999
    with pytest.raises(AssertionError):
        _assert_ledger_matches(claims, generate_variables(ROOT))


def test_figures_package_exports_all_six_renderers() -> None:
    from casino_royale_1967 import figures

    for name in (
        "render_baccarat_figure",
        "render_coordination_figure",
        "render_dispatch_figure",
        "render_escalation_figure",
        "render_identity_figure",
        "render_spoof_figure",
    ):
        assert name in figures.__all__
        assert callable(getattr(figures, name))
