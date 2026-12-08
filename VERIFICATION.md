# Verification Record (S1-DD-006)

All commands below were actually run from the repository root; the initial
delivery run was on 2026-12-07 and every command was re-run on 2026-12-08 for
rework round 1 (enterprise field company_id added, org_id restored to the
organization-scope column); every output block is copied verbatim from the
captured raw output of the 2026-12-08 run. The unabridged captured outputs are
also shipped in
verification_raw/ (pytest_output.txt, verify_output.txt, psql_checks_output.txt).

## Environment and versions (measured at run time)

- OS: Windows (win32)
- Python: 3.13.14 (isolated virtual environment; `python` below refers to that interpreter)
- pytest 9.2.0, pluggy 1.7.0, anyio 4.16.0
- fastapi 0.165.2 (used by app/stage_gate.py and the test suite)
- openpyxl 3.1.5 (build-only dependency for build_delivery.py; not needed to verify)
- verify_delivery.py reads the XLSX with openpyxl 3.1.5 (pinned in requirements.txt); it is fully offline and deterministic, making no network request
- PostgreSQL: 16.9, compiled by Visual C++ build 1943, 64-bit (psql 16.9); server at 127.0.0.1:5433

## 1. Gate and funnel rule tests (pytest)

Command:

    python -m pytest tests/ -v

Exit code 0. Raw output (verbatim):

```
============================= test session starts =============================
platform win32 -- Python 3.13.14, pytest-9.2.0, pluggy-1.7.0 -- <venv-python>
cachedir: .pytest_cache
rootdir: <repo-root>
configfile: pytest.ini
plugins: anyio-4.16.0
collecting ... collected 14 items

tests/test_stage_gate.py::test_stage_enum_exactly_seven PASSED           [  7%]
tests/test_stage_gate.py::test_every_stage_has_entry_condition_and_required_fields PASSED [ 14%]
tests/test_stage_gate.py::test_every_legal_transition_has_a_trigger PASSED [ 21%]
tests/test_stage_gate.py::test_recommended_time_limits_all_present PASSED [ 28%]
tests/test_stage_gate.py::test_lost_without_lost_reason_rejected_422 PASSED [ 35%]
tests/test_stage_gate.py::test_lost_with_label_outside_set_rejected_422 PASSED [ 42%]
tests/test_stage_gate.py::test_signed_without_contract_id_rejected_422 PASSED [ 50%]
tests/test_stage_gate.py::test_illegal_transition_rejected_422 PASSED    [ 57%]
tests/test_stage_gate.py::test_self_transition_rejected_422 PASSED       [ 64%]
tests/test_stage_gate.py::test_next_step_required_for_active_stage_422 PASSED [ 71%]
tests/test_stage_gate.py::test_future_stage_entered_at_rejected_422 PASSED [ 78%]
tests/test_stage_gate.py::test_missing_initial_evidence_rejected_422 PASSED [ 85%]
tests/test_stage_gate.py::test_company_and_org_are_distinct_columns PASSED [ 92%]
tests/test_stage_gate.py::test_full_happy_path PASSED                    [100%]

============================= 14 passed in 0.81s ==============================
```

The 422 assertions are real: e.g. test_lost_without_lost_reason_rejected_422
calls the gate and asserts exc.value.status_code == 422 on the raised
HTTPException; removing the fail-closed check in app/stage_gate.py makes the
suite red. test_company_and_org_are_distinct_columns locks the rework-round
fix: company_id (企业, the enterprise the deal targets) and org_id (组织, the
organization scope of the row) are distinct required columns.

## 2. Document/xlsx acceptance checks (offline, openpyxl)

Command:

    python verify_delivery.py

Exit code 0. Raw output (verbatim):

```
== Environment ==
python=3.13.14 platform=win32

== AC1 funnel stages ==
[PASS] AC1-count distinct stages = 7 :: codes=['new_lead', 'contacted', 'tour_booked', 'proposal_sent', 'contract', 'signed', 'lost']
[PASS] AC1-exact 7 stage codes verbatim
[PASS] AC1-entry_condition non-empty on all 7 rows :: empty=[]
[PASS] AC1-required_fields non-empty on all 7 rows :: empty=[]
[PASS] AC1-lost row requires lost_reason :: required_fields=lost_reason
[PASS] AC1-zh stage names verbatim in funnel md
[PASS] AC1-zh stage names verbatim in dictionary md
[PASS] AC1/AC3-ticket terms verbatim in funnel md (进入条件/必填字段/建议停留时限) :: missing=[]
[PASS] AC1/AC3-ticket terms verbatim in xlsx ZH lookup
[PASS] AC1-stage codes in funnel md
[PASS] AC1-xlsx funnel rows == md stage count
[PASS] AC1-422 fail-closed gate documented

== AC2 amount field ==
[PASS] AC2-amount field present in xlsx :: found=['est_first_year_contract_value_cents']
[PASS] AC2-data_type BIGINT :: data_type=BIGINT
[PASS] AC2-sensitivity L4 :: sensitivity=L4
[PASS] AC2-zh label carries 分 unit :: label_zh=预计首年签约额（分）
[PASS] AC2-en rule-table annotation in validation (xlsx)
[PASS] AC2-zh rule-table annotation in validation (xlsx)
[PASS] AC2-annotation in dictionary md
[PASS] AC2-mask_rule non-empty and mask view documented
[PASS] AC2-annotation coverage = 100% :: missing=[]
[PASS] AC2-no actual price value in dictionary

== AC3 recommended time limits ==
[PASS] AC3-limit non-empty on all 7 rows :: empty=[]
[PASS] AC3-limit values match the documented funnel :: limits={'new_lead': '3d', 'contacted': '7d', 'tour_booked': '5d', 'proposal_sent': '14d', 'contract': '21d', 'signed': '0d', 'lost': '0d'}
[PASS] AC3-every limit parses as <n>d
[PASS] AC3-terminal stages are 0d (signed, lost) :: terminal=['signed', 'lost']
[PASS] AC3-limits in funnel md
[PASS] funnel md table == xlsx funnel sheet (per-row content diff) :: md_only=[] xlsx_only=[]

== Cross-format & safety ==
[PASS] 10 attributes/row committed :: columns=10
[PASS] ZH label lookup present :: zh_rows=35 (fields + 6 funnel-column names)
[PASS] field count md == xlsx :: md=29 xlsx=29
[PASS] field set md == xlsx :: md_only=set() xlsx_only=set()
[PASS] inherited 7 convention columns present :: missing=[]
[PASS] company_id present as its own field (企业) :: label_zh=企业
[PASS] org_id is the organization-scope column (not the enterprise) :: label_zh=组织
[PASS] stage enum row present in dictionary
[PASS] lost-reason label set present
[PASS] fictional samples use stub ids
[PASS] no client name in deliverables

ALL CHECKS PASSED (39/39)
```

## 3. PostgreSQL 16 database verification

Environment: PostgreSQL 16.9 server at 127.0.0.1:5433 (psql 16.9). The
database `opportunity_dictionary` was created fresh for this run:

    psql -h 127.0.0.1 -p 5433 -U postgres -c "CREATE DATABASE opportunity_dictionary"
    psql -h 127.0.0.1 -p 5433 -U postgres -v ON_ERROR_STOP=1 -d opportunity_dictionary -f sql/01_schema.sql
    psql -h 127.0.0.1 -p 5433 -U postgres -v ON_ERROR_STOP=1 -d opportunity_dictionary -f sql/02_dictionary_seed.sql
    psql -h 127.0.0.1 -p 5433 -U postgres -v ON_ERROR_STOP=1 -d opportunity_dictionary -f sql/03_masked_view.sql

Applied results: CREATE TABLE / CREATE FUNCTION / CREATE TRIGGER /
CREATE INDEX / COMMENT, INSERT 0 29 (dictionary rows), INSERT 0 7 (funnel
rows), INSERT 0 3 (fictional samples), CREATE VIEW. Then:

    psql -h 127.0.0.1 -p 5433 -U postgres -d opportunity_dictionary -f sql/04_checks.sql

Raw output (verbatim):

```
== AC2: L4 field row from the dictionary ==
             field_name              |       label_zh       | data_type | sensitivity |                                                                     mask_rule                                                                      |                                                                                             validation                                                                                             
-------------------------------------+----------------------+-----------+-------------+----------------------------------------------------------------------------------------------------------------------------------------------------+----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
 est_first_year_contract_value_cents | 预计首年签约额（分） | BIGINT    | L4          | masked in display and export: the mask view returns NULL for the raw cents value and sets l4_masked = true (no raw value leaves the storage layer) | >= 0 integer cents; 由规则表计算，不可手改 (Calculated by the rule table; do not modify manually.); manual UPDATE is rejected by trigger trg_opportunity_amount_no_manual_edit (sql/01_schema.sql)
(1 row)

== AC1: distinct stage count and the 7 rows with entry conditions ==
 distinct_stage_count 
----------------------
                    7
(1 row)

     stage     | name_zh  |                               entry_condition                               |                 required_fields                  |    next_states     | recommended_time_limit 
---------------+----------+-----------------------------------------------------------------------------+--------------------------------------------------+--------------------+------------------------
 new_lead      | 新线索   | 来源线索上报，线索记录已建立 (lead reported and the lead record exists)     | source_lead_id,company_id,contact_id             | contacted,lost     | 3d
 contacted     | 已联系   | 首次有效电话或微信触达完成 (first valid call or chat contact completed)     | contact_method,last_contact_at                   | tour_booked,lost   | 7d
 tour_booked   | 预约参观 | 客户确认到访时间 (client confirms the visit date)                           | tour_date,attendee_count                         | proposal_sent,lost | 5d
 proposal_sent | 方案报价 | 报价单已发出 (quotation issued to the client)                               | quotation_no,est_first_year_contract_value_cents | contract,lost      | 14d
 contract      | 合同     | 双方条款谈定 (contract terms agreed by both sides)                          | contract_id,payment_terms                        | signed,lost        | 21d
 signed        | 已签约   | 合同签署完成且首款到账 (contract signed and first payment received)         | signed_at,contract_id                            | (terminal)         | 0d
 lost          | 输单     | 明确放弃或竞争对手成交 (explicit give-up, or the deal went to a competitor) | lost_reason                                      | (terminal)         | 0d
(7 rows)

== AC2: mask view - raw cents never leave the storage layer ==
     stage     | est_value_masked_l4 | est_first_year_contract_value_cents 
---------------+---------------------+-------------------------------------
 lost          | t                   |                                    
 proposal_sent | t                   |                                    
 new_lead      | t                   |                                    
(3 rows)

== Fail-closed check: INSERT of a lost row without lost_reason ==
fail-closed behavior: this INSERT violates constraint opportunity_lost_reason_required
psql:sql/04_checks.sql:26: 错误:  关系 "opportunity" 的新列违反了检查约束 "opportunity_lost_reason_required"
DETAIL:  失败, 行包含(0a030f48-0f82-470b-8074-d2ad2afc19e0, 9fca9c9f-d9d7-432f-b6d9-6fc8a7f2d55e, 849fa855-065a-4e88-9f9b-5baed074e2cc, b39af6a6-2e11-45d1-9bc3-b6c989993758, null, null, lost, null, null, null, null, null, null, cff0b6b9-2249-49a2-90bf-20ffec18733c, null, 2026-12-08 18:41:20.380881+08, null, null, null, null, null, null, null, null, null, 2026-12-08 18:41:20.380881+08, 093d5f0d-c026-48bc-b269-dc3cd04997d6, 2026-12-08 18:41:20.380881+08, null).
== Rule-table ownership: manual UPDATE of the L4 amount is rejected by trigger ==
fail-closed behavior: this UPDATE violates trg_opportunity_amount_no_manual_edit (由规则表计算，不可手改)
psql:sql/04_checks.sql:31: 错误:  est_first_year_contract_value_cents is rule-table owned; manual edit rejected (由规则表计算，不可手改)
CONTEXT:  在RAISE的第6行的PL/pgSQL函数block_manual_amount_edit()
```

Reading the mask-view rows through v_opportunity_masked returns
est_value_masked_l4 = true and NULL for the raw cents value on every row,
including the proposal_sent sample seeded with a fictional rule-table output;
the raw value stays inside the storage layer. The two failing statements at the
end are fail-closed demonstrations run on purpose: a lost (输单) row without a
lost_reason label cannot exist (constraint opportunity_lost_reason_required),
and the rule-table-owned amount cannot be written by a manual UPDATE
(trigger trg_opportunity_amount_no_manual_edit). The captured errors are the
evidence; both rules are also enforced at the API layer by app/stage_gate.py
with HTTP 422.

## How the acceptance criteria map to the evidence above

1. "7 个阶段（含输单）各写明进入条件与必填字段" - the 7-row funnel table in
   dictionaries/FUNNEL_STAGE_DEFINITIONS.md (and XLSX sheet "Funnel stages")
   lists every stage with 进入条件 (entry_condition) and 必填字段
   (required_fields); new_lead requires source_lead_id, company_id (企业, its
   own required field, FK -> company) and contact_id; checks AC1-* in section 2
   (all 7 rows non-empty, lost requires lost_reason) and the psql table in
   section 3 (7 rows printed from funnel_stage_definition,
   COUNT(DISTINCT stage) = 7); the fail-closed 422 behavior is proven by pytest
   and by the database constraint.
2. "预计首年签约额以分为单位并标为 L4" - the dictionary row
   est_first_year_contract_value_cents carries label_zh 预计首年签约额（分）,
   data_type BIGINT, sensitivity L4, the rule-table annotation, and the mask
   view returns no raw cents value (checks AC2-* and the psql SELECT plus the
   SELECT through v_opportunity_masked); manual edit is rejected by the
   database trigger shown in section 3.
3. "每个阶段写明建议停留时限" - the 建议停留时限 (recommended_time_limit) is
   filled on all 7 rows (3d/7d/5d/14d/21d/0d/0d; terminal stages 0d), checks
   AC3-* in section 2 and the recommended_time_limit column in the psql table
   in section 3.
