# -*- coding: utf-8 -*-
"""Stage-transition gate tests (funnel rules, fail-closed paths)."""
from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi import HTTPException

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.dictionary import LOST_REASON_LABELS
from app.funnel import INITIAL_STAGE, STAGES
from app.stage_gate import (STAGE_BY_CODE, new_opportunity, validate_stage_record,
                            validate_transition)

NOW = datetime(2026, 12, 8, 12, 0, 0, tzinfo=timezone.utc)


def base_evidence():
    return {
        "org_id": "org-stub-1", "site_id": "site-stub-1",
        "company_id": "company-stub-1",
        "source_lead_id": "lead-stub-1", "contact_id": "contact-stub-1",
        "owner_id": "owner-stub-1", "created_by": "creator-stub-1",
        "next_step": "跟进新上报的线索",
    }


def advanced_to(stage):
    """Build a record legally advanced to `stage` with all evidence."""
    rec = new_opportunity(base_evidence(), now=NOW - timedelta(days=30))
    chain = ["contacted", "tour_booked", "proposal_sent", "contract", "signed"]
    evidence_by_stage = {
        "contacted": {"contact_method": "电话", "last_contact_at": NOW - timedelta(days=29)},
        "tour_booked": {"tour_date": (NOW - timedelta(days=20)).date(),
                        "attendee_count": 3},
        "proposal_sent": {"quotation_no": "QT-STUB-0001",
                          "est_first_year_contract_value_cents": 9600000},
        "contract": {"contract_id": "contract-stub-1",
                     "payment_terms": "年付"},
        "signed": {"signed_at": NOW - timedelta(days=1)},
        "lost": {"lost_reason": "竞争对手"},
    }
    for s in chain[: chain.index(stage) + 1] if stage in chain else ["lost"]:
        rec = validate_transition(rec, s, evidence_by_stage[s], now=NOW)
    return rec


def test_stage_enum_exactly_seven():
    assert len(STAGES) == 7
    assert {s.code for s in STAGES} == {
        "new_lead", "contacted", "tour_booked", "proposal_sent",
        "contract", "signed", "lost"}


def test_every_stage_has_entry_condition_and_required_fields():
    for s in STAGES:
        assert s.entry_condition.strip(), s.code
        assert s.required_fields, s.code


def test_every_legal_transition_has_a_trigger():
    for s in STAGES:
        for nxt in s.next_states:
            assert STAGE_BY_CODE[nxt].required_fields, (s.code, nxt)


def test_recommended_time_limits_all_present():
    limits = {s.code: s.recommended_time_limit for s in STAGES}
    assert limits == {"new_lead": "3d", "contacted": "7d", "tour_booked": "5d",
                      "proposal_sent": "14d", "contract": "21d",
                      "signed": "0d", "lost": "0d"}
    for s in STAGES:
        days = int(s.recommended_time_limit.rstrip("d"))
        if s.next_states:
            assert days > 0
        else:
            assert days == 0  # terminal


def test_lost_without_lost_reason_rejected_422():
    rec = advanced_to("contacted")
    with pytest.raises(HTTPException) as exc:
        validate_transition(rec, "lost", evidence={}, now=NOW)
    assert exc.value.status_code == 422


def test_lost_with_label_outside_set_rejected_422():
    rec = advanced_to("contacted")
    with pytest.raises(HTTPException) as exc:
        validate_transition(rec, "lost",
                            evidence={"lost_reason": "随便写的原因"}, now=NOW)
    assert exc.value.status_code == 422
    rec2 = validate_transition(rec, "lost",
                               evidence={"lost_reason": LOST_REASON_LABELS[0]},
                               now=NOW)
    assert rec2["stage"] == "lost"


def test_signed_without_contract_id_rejected_422():
    rec = advanced_to("proposal_sent")
    with pytest.raises(HTTPException) as exc:
        validate_transition(rec, "contract", evidence={"payment_terms": "年付"},
                            now=NOW)
    assert exc.value.status_code == 422  # contract requires contract_id
    rec2 = validate_transition(rec, "contract",
                               evidence={"contract_id": "contract-stub-1",
                                         "payment_terms": "年付"},
                               now=NOW - timedelta(days=2))
    assert rec2["stage"] == "contract"
    with pytest.raises(HTTPException) as exc:
        validate_transition(rec2, "signed", evidence={}, now=NOW)
    assert exc.value.status_code == 422  # signed requires signed_at
    rec3 = validate_transition(rec2, "signed",
                               evidence={"signed_at": NOW - timedelta(days=1)},
                               now=NOW)
    assert rec3["stage"] == "signed"


def test_illegal_transition_rejected_422():
    rec = new_opportunity(base_evidence(), now=NOW)
    with pytest.raises(HTTPException) as exc:
        validate_transition(rec, "signed", evidence={}, now=NOW)
    assert exc.value.status_code == 422
    with pytest.raises(HTTPException) as exc:
        validate_transition(rec, "nonexistent", evidence={}, now=NOW)
    assert exc.value.status_code == 422


def test_self_transition_rejected_422():
    rec = new_opportunity(base_evidence(), now=NOW)
    with pytest.raises(HTTPException) as exc:
        validate_transition(rec, "new_lead", evidence={}, now=NOW)
    assert exc.value.status_code == 422


def test_next_step_required_for_active_stage_422():
    rec = dict(base_evidence(), stage="new_lead",
               stage_entered_at=NOW - timedelta(days=1))
    rec.pop("next_step")
    with pytest.raises(HTTPException) as exc:
        validate_stage_record(rec, now=NOW)
    assert exc.value.status_code == 422
    assert "next_step" in exc.value.detail
    lost = advanced_to("lost")
    lost.pop("next_step", None)
    validate_stage_record(lost, now=NOW)  # terminal stage: no next_step required


def test_future_stage_entered_at_rejected_422():
    rec = dict(base_evidence(), stage="new_lead",
               stage_entered_at=NOW + timedelta(minutes=1))
    with pytest.raises(HTTPException) as exc:
        validate_stage_record(rec, now=NOW)
    assert exc.value.status_code == 422


def test_missing_initial_evidence_rejected_422():
    rec = {"stage": "new_lead", "stage_entered_at": NOW,
           "org_id": "org-stub-1", "site_id": "site-stub-1"}
    with pytest.raises(HTTPException) as exc:
        validate_stage_record(rec, now=NOW)
    assert exc.value.status_code == 422
    assert "source_lead_id" in exc.value.detail
    assert "company_id" in exc.value.detail  # 企业 is its own required field


def test_company_and_org_are_distinct_columns():
    rec = new_opportunity(base_evidence(), now=NOW)
    assert rec["company_id"] == "company-stub-1"  # the enterprise the deal targets
    assert rec["org_id"] == "org-stub-1"          # the organization scope of the row


def test_full_happy_path():
    rec = advanced_to("signed")
    assert rec["stage"] == "signed"
    assert rec["stage_entered_at"] == NOW
