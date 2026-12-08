# Opportunity Funnel Stage Definitions (S1-DD-006)

Exactly 7 stages (including 输单), in the order named by the ticket:
新线索 new_lead, 已联系 contacted, 预约参观 tour_booked, 方案报价 proposal_sent,
合同 contract, 已签约 signed, 输单 lost. For each stage the table below states
its 进入条件 (entry condition), its 必填字段 (required evidence fields), its
legal next states, and its 建议停留时限 (recommended dwell time limit), so every
acceptance-criteria term is covered verbatim in both languages. Transition
rules are enforced by app/stage_gate.py: an illegal transition, a missing
evidence field, or a lost (输单) row without lost_reason is rejected with
HTTP 422.

## Column names (Chinese lookup)

| column | 中文名 |
|---|---|
| entry_condition | 进入条件 |
| required_fields | 必填字段 |
| recommended_time_limit | 建议停留时限 |
| next_states | 合法后继状态 |
| code | 阶段代码 |
| name_zh | 中文名 |

## Stage definition table

| code | name_zh | entry_condition | required_fields | next_states | recommended_time_limit |
|---|---|---|---|---|---|
| new_lead | 新线索 | 来源线索上报，线索记录已建立 (lead reported and the lead record exists) | source_lead_id, company_id, contact_id | contacted, lost | 3d |
| contacted | 已联系 | 首次有效电话或微信触达完成 (first valid call or chat contact completed) | contact_method, last_contact_at | tour_booked, lost | 7d |
| tour_booked | 预约参观 | 客户确认到访时间 (client confirms the visit date) | tour_date, attendee_count | proposal_sent, lost | 5d |
| proposal_sent | 方案报价 | 报价单已发出 (quotation issued to the client) | quotation_no, est_first_year_contract_value_cents | contract, lost | 14d |
| contract | 合同 | 双方条款谈定 (contract terms agreed by both sides) | contract_id, payment_terms | signed, lost | 21d |
| signed | 已签约 | 合同签署完成且首款到账 (contract signed and first payment received) | signed_at, contract_id | (terminal) | 0d |
| lost | 输单 | 明确放弃或竞争对手成交 (explicit give-up, or the deal went to a competitor) | lost_reason | (terminal) | 0d |

## Recommended dwell time limits

| stage | limit | semantics |
|---|---|---|
| new_lead 新线索 | 3d | report-to-first-contact within 3 days |
| contacted 已联系 | 7d | first contact to a booked visit within 7 days |
| tour_booked 预约参观 | 5d | booked visit to issued quotation within 5 days |
| proposal_sent 方案报价 | 14d | quotation to agreed terms within 14 days |
| contract 合同 | 21d | agreed terms to signature plus first payment within 21 days |
| signed 已签约 | 0d | terminal state |
| lost 输单 | 0d | terminal state |

A stage that exceeds its recommended dwell time is surfaced to the 招商业务员
workbench as an aging warning; the gate still accepts the transition (the
limit is a recommendation, the evidence fields are the hard rule).

## Lost-reason label set (未成交原因标签, stub)

lost_reason references this label set; values outside it are rejected:

| label_zh |
|---|
| 价格因素 |
| 竞争对手 |
| 需求不匹配 |
| 预算未批 |
| 客户放弃 |
| 其他 |

## Transition triggers

Every legal transition is triggered by its target stage's entry condition plus
the required evidence fields listed in the table above. new_lead is the initial
stage. signed and lost are terminal. Any (from, to) pair not present as a
next_states entry has no trigger and is rejected with HTTP 422.
