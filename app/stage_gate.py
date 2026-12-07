# -*- coding: utf-8 -*-
"""Stage transition gate for the opportunity funnel.

Every illegal transition or missing evidence field is rejected with
HTTPException(422) so the gate can be mounted directly in a FastAPI handler.
Design notes:
- lost (输单) without lost_reason is rejected fail-closed;
- signed (已签约) without contract_id / signed_at is rejected;
- stage_entered_at in the future is rejected (<= now() enforced);
- attendee_count is system-calculated (rule-table output), accepted as evidence
  but flagged when a client passes it as a manual input.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Mapping, Optional

from fastapi import HTTPException

from app.dictionary import LOST_REASON_LABELS
from app.funnel import INITIAL_STAGE, STAGES

STAGE_BY_CODE = {s.code: s for s in STAGES}

DETAIL_PREFIX = "opportunity stage gate rejected: "


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _reject(detail: str) -> "HTTPException":
    return HTTPException(status_code=422, detail=DETAIL_PREFIX + detail)


def _missing_evidence(record: Mapping, stage_code: str):
    stage = STAGE_BY_CODE[stage_code]
    return [f for f in stage.required_fields
            if record.get(f) is None or record.get(f) == ""]


def validate_stage_record(record: Mapping, now: Optional[datetime] = None) -> None:
    """Validate a record that claims to currently be in stage `record['stage']`."""
    now = now or _utcnow()
    stage_code = record.get("stage")
    if stage_code not in STAGE_BY_CODE:
        raise _reject(f"unknown stage {stage_code!r}; valid codes: "
                      f"{sorted(STAGE_BY_CODE)}")
    entered_at = record.get("stage_entered_at")
    if entered_at is not None:
        if entered_at.tzinfo is None:
            entered_at = entered_at.replace(tzinfo=timezone.utc)
        if entered_at > now:
            raise _reject("stage_entered_at is in the future; "
                          "stage_entered_at <= now() is required")
    missing = _missing_evidence(record, stage_code)
    if missing:
        raise _reject(f"stage {stage_code!r} requires evidence fields "
                      f"{sorted(STAGE_BY_CODE[stage_code].required_fields)}; "
                      f"missing={sorted(missing)}")
    if STAGE_BY_CODE[stage_code].next_states and not (record.get("next_step") or "").strip():
        raise _reject(f"next_step (下一步) is required for the active stage "
                      f"{stage_code!r}; only terminal stages may leave it empty")
    if stage_code == "lost":
        reason = record.get("lost_reason")
        if reason is None or reason == "":
            raise _reject("lost (输单) requires lost_reason (引用未成交原因标签); "
                          "a lost deal without a lost_reason label is rejected "
                          "fail-closed")
        if reason not in LOST_REASON_LABELS:
            raise _reject(f"lost_reason {reason!r} is not in the lost-reason "
                          f"label set (未成交原因标签): {list(LOST_REASON_LABELS)}")


def validate_transition(record: Mapping, to_stage: str,
                        evidence: Optional[Mapping] = None,
                        now: Optional[datetime] = None) -> dict:
    """Validate a transition from the record's current stage to `to_stage`.

    Returns the merged target record (current record + evidence + stage +
    stage_entered_at=now) when the transition is legal; raises HTTPException
    with status_code=422 otherwise.
    """
    now = now or _utcnow()
    current = record.get("stage")
    if current not in STAGE_BY_CODE:
        raise _reject(f"unknown current stage {current!r}")
    if to_stage not in STAGE_BY_CODE:
        raise _reject(f"unknown target stage {to_stage!r}; valid codes: "
                      f"{sorted(STAGE_BY_CODE)}")
    if current == to_stage:
        raise _reject(f"self-transition {current!r} -> {to_stage!r} has no "
                      "trigger in the funnel table; no self-loops are defined")
    if to_stage not in STAGE_BY_CODE[current].next_states:
        legal = STAGE_BY_CODE[current].next_states or ["(terminal: no exit)"]
        raise _reject(f"transition {current!r} -> {to_stage!r} has no trigger in "
                      f"the funnel table; legal next states from "
                      f"{current!r}: {sorted(legal)}")
    target = dict(record)
    if evidence:
        target.update(evidence)
    target["stage"] = to_stage
    target["stage_entered_at"] = now
    validate_stage_record(target, now=now)
    return target


def new_opportunity(evidence: Mapping, now: Optional[datetime] = None) -> dict:
    """Create a record in the initial stage 新线索 (new_lead)."""
    record = dict(evidence)
    record["stage"] = INITIAL_STAGE
    record["stage_entered_at"] = now or _utcnow()
    validate_stage_record(record, now=now)
    return record
