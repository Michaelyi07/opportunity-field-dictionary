# Fictional Sample Records (S1-DD-006)

All values below are fabricated. No real person, enterprise, price or client
name is used. The single amount value is shown as a fictional rule-table output
(9600000 cents for OPP-STUB-002) and is masked by the storage-layer mask view;
no actual price appears in the dictionary documents.

| opportunity_tag | stage | evidence fields | note |
|---|---|---|---|
| OPP-STUB-001 | new_lead | source_lead_id <stub-uuid-lead-001>, org_id <stub-uuid-org-001>, contact_id <stub-uuid-contact-001> | a fresh lead reported today; enters the funnel at 新线索 |
| OPP-STUB-002 | proposal_sent | source_lead_id <stub-uuid-lead-002>, org_id <stub-uuid-org-002>, contact_id <stub-uuid-contact-002>, contact_method 电话, tour_date 2026-11-20, attendee_count 3, quotation_no QT-STUB-0001, est_first_year_contract_value_cents 9600000 (fictional) | quotation issued; amount is a fictional rule-table output |
| OPP-STUB-003 | lost | source_lead_id <stub-uuid-lead-003>, org_id <stub-uuid-org-003>, contact_id <stub-uuid-contact-003>, contact_method 微信, tour_date 2026-11-18, attendee_count 2, quotation_no QT-STUB-0002, lost_reason 竞争对手 | lost to a competitor; lost_reason references the label set |

Stage evidence for each row satisfies the funnel table in
FUNNEL_STAGE_DEFINITIONS.md; app/stage_gate.py accepts all three rows.
