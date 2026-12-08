# -*- coding: utf-8 -*-
"""Single source of truth for the 7-stage opportunity funnel definition.

Stage layout: (code, name_zh, entry_condition, required_fields, next_states,
recommended_time_limit). The 7 stage names follow the ticket text verbatim:
新线索 -> 已联系 -> 预约参观 -> 方案报价 -> 合同 -> 已签约, plus 输单.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class Stage:
    code: str
    name_zh: str
    entry_condition: str
    required_fields: Tuple[str, ...]
    next_states: Tuple[str, ...]
    recommended_time_limit: str  # "<n>d"; terminal stages use "0d"


STAGES = [
    Stage("new_lead", "新线索",
          "来源线索上报，线索记录已建立 (lead reported and the lead record exists)",
          ("source_lead_id", "company_id", "contact_id"),
          ("contacted", "lost"), "3d"),
    Stage("contacted", "已联系",
          "首次有效电话或微信触达完成 (first valid call or chat contact completed)",
          ("contact_method", "last_contact_at"),
          ("tour_booked", "lost"), "7d"),
    Stage("tour_booked", "预约参观",
          "客户确认到访时间 (client confirms the visit date)",
          ("tour_date", "attendee_count"),
          ("proposal_sent", "lost"), "5d"),
    Stage("proposal_sent", "方案报价",
          "报价单已发出 (quotation issued to the client)",
          ("quotation_no", "est_first_year_contract_value_cents"),
          ("contract", "lost"), "14d"),
    Stage("contract", "合同",
          "双方条款谈定 (contract terms agreed by both sides)",
          ("contract_id", "payment_terms"),
          ("signed", "lost"), "21d"),
    Stage("signed", "已签约",
          "合同签署完成且首款到账 (contract signed and first payment received)",
          ("signed_at", "contract_id"),
          (), "0d"),
    Stage("lost", "输单",
          "明确放弃或竞争对手成交 (explicit give-up, or the deal went to a competitor)",
          ("lost_reason",),
          (), "0d"),
]

INITIAL_STAGE = "new_lead"

STAGE_HEADER = ["code", "name_zh", "entry_condition", "required_fields",
                "next_states", "recommended_time_limit"]

FUNNEL_STAGES_TABLE = "funnel_stage_definition"
