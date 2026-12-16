import json

import pytest

from soulprint.agent import shortlist
from soulprint.demo import FIXTURE, run_demo
from soulprint.overlap import blind, discover, reveal_hooks
from soulprint.scoring import assess, score_candidate, select_plan


def test_overlap_is_session_scoped_and_consent_gated():
    key = b"session A"
    left = blind(["hook", "unreleased", "left-only", "hook"], key)
    right = blind(["hook", "unreleased", "right-only"], key)
    assert len(left) == 3
    assert b"hook" not in left
    assert not left & blind(["hook", "unreleased"], b"session B")
    assert discover(left, right, consent=(True, False)) is None
    assert discover(left, right, consent=(True, True)) == 2

    allowed = {"hook": "Shared hook", "left-only": "Not shared"}
    assert reveal_hooks(left, right, allowed_hooks=allowed, session_key=key, consent=(False, True)) == ()
    assert reveal_hooks(left, right, allowed_hooks=allowed, session_key=key, consent=(True, True)) == ("Shared hook",)


@pytest.fixture
def feasible_signals():
    return {"within_budget": True, "available": True, "reachable": True, "format_rating": 2, "short_trip": True}


@pytest.mark.parametrize("constraint", ["within_budget", "available", "reachable"])
def test_hard_constraints_veto_either_side(constraint, feasible_signals):
    rejected = dict(feasible_signals, **{constraint: False})
    for first, second, expected in [(rejected, feasible_signals, (0, 4)), (feasible_signals, rejected, (4, 0))]:
        result = score_candidate("candidate", first, second)
        assert not result["feasible"]
        assert (result["utility_a"], result["utility_b"]) == expected


def test_candidate_local_constraints_do_not_include_private_values():
    fixture = json.loads(FIXTURE.read_text())
    maya, alex = (participant["profile"] for participant in fixture["participants"])
    activities = {candidate["id"]: candidate for candidate in fixture["catalog"]}
    winner = assess(activities["jazz-listening-bar"], maya)
    assert winner == {
        "within_budget": True, "available": True, "reachable": True,
        "format_rating": 5, "short_trip": True,
    }
    assert not assess(activities["early-session"], maya)["available"]
    assert not assess(activities["ticketed-concert"], alex)["within_budget"]
    assert not assess(activities["ticketed-concert"], alex)["reachable"]


def test_nash_selects_maximum_product_with_deterministic_tie_break():
    results = [
        {"candidate_id": "vetoed", "feasible": False, "utility_a": 10, "utility_b": 10},
        {"candidate_id": "uneven", "feasible": True, "utility_a": 10, "utility_b": 2},
        {"candidate_id": "z", "feasible": True, "utility_a": 5, "utility_b": 5},
        {"candidate_id": "a", "feasible": True, "utility_a": 5, "utility_b": 5},
    ]
    assert select_plan(results) == results[-1]
    assert select_plan(results[:1]) is None


def test_shortlist_skips_unrelated_and_cancelled_candidates(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    fixture = json.loads(FIXTURE.read_text())
    candidates, source = shortlist(
        ("Japanese jazz listening bars",), fixture["catalog"], {"jazz-listening-bar"}
    )
    assert source == "deterministic tag matching"
    assert [c["id"] for c in candidates] == ["early-session", "record-cafe", "ticketed-concert"]


def test_replan_dispatches_again_and_requires_fresh_approval(monkeypatch, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    answers = iter(["yes"] * 7 + ["no"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    batches = []

    def dispatch(jobs):
        batches.append([job[0] for job in jobs])
        return [score_candidate(*job) for job in jobs]

    run_demo(dispatch, backend="local", interactive=True)
    assert len(batches) == 2
    assert "jazz-listening-bar" in batches[0] and "jazz-listening-bar" not in batches[1]
    trace = capsys.readouterr().out
    assert "London, Thursday 18:30 | £25 each" in trace
    assert "accepted in this demo: jazz-listening-bar" in trace
    assert "plan record-cafe: Maya=yes, Alex=no" in trace
    assert "accepted in this demo: record-cafe" not in trace
