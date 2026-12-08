# -*- coding: utf-8 -*-
"""Build the opportunity field dictionary deliverables from one data source.

Generates:
- dictionaries/OPPORTUNITY_FIELD_DICTIONARY.md
- dictionaries/FUNNEL_STAGE_DEFINITIONS.md
- examples/fictional_samples.md
- dictionaries/OPPORTUNITY_DICTIONARY.xlsx (Field dictionary / Field name (ZH) /
  Funnel stages)
- sql/02_dictionary_seed.sql (dictionary rows + funnel stages + fictional rows)

openpyxl>=3.1 is required only for rebuilding the XLSX; the delivered
verification script uses the Python standard library alone.
"""
from __future__ import annotations

import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from app.dictionary import (AMOUNT_CELL, AMOUNT_NOTE_EN, AMOUNT_NOTE_ZH,
                            FIELDS, FIELDS_HEADER, LABEL_HEADER, field_row)
from app.funnel import INITIAL_STAGE, STAGES, STAGE_HEADER

ROOT = Path(__file__).resolve().parent

TICKET = "S1-DD-006"

# Chinese names of the funnel-table columns (AC1/AC3 wording verbatim from the
# ticket: 进入条件 / 必填字段 / 建议停留时限).
COLUMN_ZH = [
    ("entry_condition", "进入条件"),
    ("required_fields", "必填字段"),
    ("recommended_time_limit", "建议停留时限"),
    ("next_states", "合法后继状态"),
    ("code", "阶段代码"),
    ("name_zh", "中文名"),
]

FICTIONAL_ROWS = [    # (tag, stage, evidence dict as SQL literal pairs, note)
    ("OPP-STUB-001", "new_lead",
     "source_lead_id <stub-uuid-lead-001>, org_id <stub-uuid-org-001>, "
     "contact_id <stub-uuid-contact-001>",
     "a fresh lead reported today; enters the funnel at 新线索"),
    ("OPP-STUB-002", "proposal_sent",
     "source_lead_id <stub-uuid-lead-002>, org_id <stub-uuid-org-002>, "
     "contact_id <stub-uuid-contact-002>, contact_method 电话, tour_date "
     "2026-11-20, attendee_count 3, quotation_no QT-STUB-0001, "
     "est_first_year_contract_value_cents 9600000 (fictional)",
     "quotation issued; amount is a fictional rule-table output"),
    ("OPP-STUB-003", "lost",
     "source_lead_id <stub-uuid-lead-003>, org_id <stub-uuid-org-003>, "
     "contact_id <stub-uuid-contact-003>, contact_method 微信, tour_date "
     "2026-11-18, attendee_count 2, quotation_no QT-STUB-0002, "
     "lost_reason 竞争对手",
     "lost to a competitor; lost_reason references the label set"),
]


def md_table(header, rows):
    out = ["| " + " | ".join(header) + " |",
           "|" + "|".join(["---"] * len(header)) + "|"]
    for r in rows:
        cells = [str(c).replace("|", "\\|") for c in r]
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def write_field_dictionary_md():
    stage_rows = [(s.code, s.name_zh) for s in STAGES]
    text = f"""# Opportunity Object - Field Dictionary ({TICKET})

All fields below describe the `opportunity` (招商商机) object. Monetary amounts
are stored as integers in cents in BIGINT columns. The estimated first-year
contract value is calculated by the program from the price rule table:
{AMOUNT_NOTE_ZH} ({AMOUNT_NOTE_EN}). No actual price value appears in this
deliverable.

## Field inventory (10 attributes per row)

{md_table(FIELDS_HEADER, [field_row(f) for f in FIELDS])}

## Chinese field-name lookup

The Chinese label of each field is kept in a separate lookup, not as an
eleventh dictionary attribute. The full mapping is in sheet "Field name (ZH)"
of the XLSX and below:

{md_table(LABEL_HEADER, [(f[0], f[1]) for f in FIELDS])}

## Amount field (exact annotation)

The amount-type field is exactly: est_first_year_contract_value_cents.
It carries, in its validation cell, the verbatim annotation:
`{AMOUNT_NOTE_EN}` / `{AMOUNT_NOTE_ZH}`. It is stored as BIGINT integer cents,
sensitivity L4, and masked in display and export: the mask view
(sql/03_masked_view.sql) returns NULL for the raw cents value and sets
l4_masked = true. Derivation is by the price rule table only; there is no
manual-edit path and no actual price value in any deliverable.

## Stage enum (verbatim from the ticket)

新线索 new_lead, 已联系 contacted, 预约参观 tour_booked, 方案报价 proposal_sent,
合同 contract, 已签约 signed, 输单 lost - exactly 7 stages including lost.

| code | name_zh |
{chr(10).join(f"| {c} | {z} |" for c, z in stage_rows)}

## Inherited convention columns

The unified convention columns `id` (UUID), `org_id`, `site_id`, `created_at`,
`created_by`, `updated_at`, `deleted_at` are all listed in the inventory above.
`deleted_at` IS NULL for an active row (soft delete). `org_id` is the unified
organization-scope column (data ownership) carried by every business table
alongside site_id and created_at; the enterprise the opportunity is about has
its own field `company_id` (企业), a FK to the CRM company table
(companies(id, org_id, ...)).
"""
    path = ROOT / "dictionaries" / "OPPORTUNITY_FIELD_DICTIONARY.md"
    path.write_text(text, encoding="utf-8")
    return path


def write_funnel_md():
    rows = [(s.code, s.name_zh, s.entry_condition,
             ", ".join(s.required_fields),
             ", ".join(s.next_states) if s.next_states else "(terminal)",
             s.recommended_time_limit) for s in STAGES]
    text = f"""# Opportunity Funnel Stage Definitions ({TICKET})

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

{md_table(["column", "中文名"], COLUMN_ZH)}

## Stage definition table

{md_table(STAGE_HEADER, rows)}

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

{md_table(["label_zh"], [(l,) for l in
    ("价格因素", "竞争对手", "需求不匹配", "预算未批", "客户放弃", "其他")])}

## Transition triggers

Every legal transition is triggered by its target stage's entry condition plus
the required evidence fields listed in the table above. new_lead is the initial
stage. signed and lost are terminal. Any (from, to) pair not present as a
next_states entry has no trigger and is rejected with HTTP 422.
"""
    path = ROOT / "dictionaries" / "FUNNEL_STAGE_DEFINITIONS.md"
    path.write_text(text, encoding="utf-8")
    return path


def write_samples_md():
    rows = [(tag, stage, evidence, note) for tag, stage, evidence, note in FICTIONAL_ROWS]
    text = f"""# Fictional Sample Records ({TICKET})

All values below are fabricated. No real person, enterprise, price or client
name is used. The single amount value is shown as a fictional rule-table output
(9600000 cents for OPP-STUB-002) and is masked by the storage-layer mask view;
no actual price appears in the dictionary documents.

{md_table(["opportunity_tag", "stage", "evidence fields", "note"], rows)}

Stage evidence for each row satisfies the funnel table in
FUNNEL_STAGE_DEFINITIONS.md; app/stage_gate.py accepts all three rows.
"""
    path = ROOT / "examples" / "fictional_samples.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def style_sheet(ws, widths):
    header_fill = PatternFill("solid", fgColor="1F4E78")
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)


def write_xlsx():
    wb = Workbook()
    ws = wb.active
    ws.title = "Field dictionary"
    ws.append(FIELDS_HEADER)
    for f in FIELDS:
        ws.append(list(field_row(f)))
    style_sheet(ws, [34, 16, 8, 10, 12, 40, 46, 66, 32, 14])
    ws_zh = wb.create_sheet("Field name (ZH)")
    ws_zh.append(LABEL_HEADER)
    for f in FIELDS:
        ws_zh.append([f[0], f[1]])
    for col, zh in COLUMN_ZH:
        ws_zh.append([col, zh])
    style_sheet(ws_zh, [34, 34])
    ws_f = wb.create_sheet("Funnel stages")
    ws_f.append(STAGE_HEADER)
    for s in STAGES:
        ws_f.append([s.code, s.name_zh, s.entry_condition,
                     ", ".join(s.required_fields),
                     ", ".join(s.next_states) if s.next_states else "(terminal)",
                     s.recommended_time_limit])
    style_sheet(ws_f, [16, 12, 62, 46, 26, 24])
    path = ROOT / "dictionaries" / "OPPORTUNITY_DICTIONARY.xlsx"
    wb.save(path)
    return path


def sql_quote(s):
    return "'" + s.replace("'", "''") + "'"


def write_seed_sql():
    lines = [
        "-- Generated by build_delivery.py from app/dictionary.py and app/funnel.py",
        "-- (single source of truth). Do not edit by hand; rebuild instead.",
        "-- Dictionary rows for the opportunity object.",
        "CREATE TABLE IF NOT EXISTS opportunity_field_dictionary (",
        "    field_name    VARCHAR(64)  PRIMARY KEY,",
        "    label_zh      VARCHAR(64)  NOT NULL,",
        "    data_type     VARCHAR(24)  NOT NULL,",
        "    length        VARCHAR(8)   NOT NULL DEFAULT '-',",
        "    required      VARCHAR(4)   NOT NULL,",
        "    sensitivity   VARCHAR(16)  NOT NULL DEFAULT 'internal',",
        "    mask_rule     TEXT         NOT NULL,",
        "    enum_or_dict  TEXT         NOT NULL,",
        "    validation    TEXT         NOT NULL,",
        "    source_system VARCHAR(64)  NOT NULL,",
        "    update_freq   VARCHAR(24)  NOT NULL",
        ");",
        "",
        "INSERT INTO opportunity_field_dictionary",
        "    (field_name, label_zh, data_type, length, required, sensitivity,",
        "     mask_rule, enum_or_dict, validation, source_system, update_freq)",
        "VALUES",
    ]
    for i, f in enumerate(FIELDS):
        row = (f[0], f[1], f[2], f[3], f[4], f[5], f[6], f[7], f[8], f[9], f[10])
        vals = ", ".join(
            sql_quote(str(c)) if str(c) not in ("-",) and not str(c).isdigit()
            else ("'-'" if str(c) == "-" else sql_quote(str(c)))
            for c in row)
        sep = ";" if i == len(FIELDS) - 1 else ","
        lines.append(f"    ({vals}){sep}")
    lines += [
        "",
        "-- Funnel stage definition rows (7 stages, verbatim ticket names).",
        "CREATE TABLE IF NOT EXISTS funnel_stage_definition (",
        "    sort_order             SMALLINT     PRIMARY KEY,",
        "    stage                  VARCHAR(24)  NOT NULL UNIQUE,",
        "    name_zh                VARCHAR(24)  NOT NULL,",
        "    entry_condition        TEXT         NOT NULL,",
        "    required_fields        TEXT         NOT NULL,",
        "    next_states            TEXT         NOT NULL,",
        "    recommended_time_limit VARCHAR(8)   NOT NULL",
        ");",
        "",
        "INSERT INTO funnel_stage_definition",
        "    (sort_order, stage, name_zh, entry_condition, required_fields,",
        "     next_states, recommended_time_limit)",
        "VALUES",
    ]
    for i, s in enumerate(STAGES):
        vals = ", ".join(sql_quote(x) for x in (
            str(i + 1), s.code, s.name_zh, s.entry_condition,
            ",".join(s.required_fields),
            ",".join(s.next_states) if s.next_states else "(terminal)",
            s.recommended_time_limit))
        sep = ";" if i == len(STAGES) - 1 else ","
        lines.append(f"    ({vals}){sep}")
    lines += [
        "",
        "-- Fictional sample opportunity rows (fabricated data only).",
        "INSERT INTO opportunity",
        "    (id, org_id, site_id, company_id, source_lead_id, contact_id, stage,",
        "     est_first_year_contract_value_cents, intended_membership_tier,",
        "     workstation_count, private_office_area_min_sqm,",
        "     private_office_area_max_sqm, expected_sign_date, owner_id,",
        "     next_step, stage_entered_at, lost_reason, contact_method,",
        "     last_contact_at, tour_date, attendee_count, quotation_no,",
        "     contract_id, payment_terms, signed_at, created_at, created_by,",
        "     updated_at, deleted_at)",
        "VALUES",
        "    (gen_random_uuid(), gen_random_uuid(), gen_random_uuid(),",
        "     gen_random_uuid(), gen_random_uuid(), gen_random_uuid(), 'new_lead', NULL, NULL,",
        "     NULL, NULL, NULL, NULL, gen_random_uuid(),",
        "     '跟进新上报的线索', now() - interval '1 day', NULL, NULL, NULL,",
        "     NULL, NULL, NULL, NULL, NULL, NULL, now(), gen_random_uuid(),",
        "     now(), NULL),",
        "    (gen_random_uuid(), gen_random_uuid(), gen_random_uuid(),",
        "     gen_random_uuid(), gen_random_uuid(), gen_random_uuid(), 'proposal_sent', 9600000,",
        "     '标准', 6, 20, 40, now() + interval '30 days', gen_random_uuid(),",
        "     '等待客户确认报价', now() - interval '3 days', NULL, '电话',",
        "     now() - interval '6 days', now() - interval '5 days', 3,",
        "     'QT-STUB-0001', NULL, NULL, NULL, now(), gen_random_uuid(),",
        "     now(), NULL),",
        "    (gen_random_uuid(), gen_random_uuid(), gen_random_uuid(),",
        "     gen_random_uuid(), gen_random_uuid(), gen_random_uuid(), 'lost', NULL, NULL,",
        "     NULL, NULL, NULL, NULL, gen_random_uuid(),",
        "     '客户选择竞争对手', now() - interval '10 days', '竞争对手',",
        "     '微信', now() - interval '12 days', now() - interval '11 days',",
        "     2, 'QT-STUB-0002', NULL, NULL, NULL, now(), gen_random_uuid(),",
        "     now(), NULL);",
        "",
        "-- Sensitivity watermark for the masked-view check.",
        "-- The 9600000 cents value above is fictional sample data.",
    ]
    path = ROOT / "sql" / "02_dictionary_seed.sql"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def main():
    outs = [write_field_dictionary_md(), write_funnel_md(),
            write_samples_md(), write_xlsx(), write_seed_sql()]
    print(f"built {len(FIELDS)} field rows / {len(STAGES)} stages / "
          f"{len(FICTIONAL_ROWS)} fictional samples")
    for p in outs:
        print("  ", p.relative_to(ROOT))


if __name__ == "__main__":
    main()
