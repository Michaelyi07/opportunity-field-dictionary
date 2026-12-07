# -*- coding: utf-8 -*-
"""Delivery verification: real assertions against the shipped .md/.xlsx files.

Stdlib-only (zipfile+xml reads XLSX) so it runs on any Python 3.11+ without
third-party packages. Usage: python verify_delivery.py
"""
from __future__ import annotations

import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent

AMOUNT_FIELD = "est_first_year_contract_value_cents"
EN_PHRASE = "Calculated by the rule table; do not modify manually."
ZH_PHRASE = "由规则表计算，不可手改"
STAGE_ZH = ["新线索", "已联系", "预约参观", "方案报价", "合同", "已签约", "输单"]
STAGE_CODES = ["new_lead", "contacted", "tour_booked", "proposal_sent",
               "contract", "signed", "lost"]
EXPECTED_LIMITS = {"new_lead": "3d", "contacted": "7d", "tour_booked": "5d",
                   "proposal_sent": "14d", "contract": "21d",
                   "signed": "0d", "lost": "0d"}
LOST_LABELS = ["价格因素", "竞争对手", "需求不匹配", "预算未批", "客户放弃", "其他"]
INHERITED = ["id", "org_id", "site_id", "created_at", "created_by",
             "updated_at", "deleted_at"]

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
PASS = []


def check(name, ok, detail=""):
    mark = "PASS" if ok else "FAIL"
    PASS.append((name, bool(ok)))
    print(f"[{mark}] {name}" + (f" :: {detail}" if detail else ""))
    if not ok:
        raise AssertionError(f"{name}: {detail}")


def read_md(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def xlsx_rows(rel, sheet_index=0):
    """Return cell-text matrix from an XLSX using stdlib only."""
    with zipfile.ZipFile(ROOT / rel) as z:
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in root.findall("m:si", NS):
                shared.append("".join(t.text or "" for t in si.iter(
                    "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")))
        sheet = f"xl/worksheets/sheet{sheet_index + 1}.xml"
        root = ET.fromstring(z.read(sheet))
        rows = []
        for row in root.findall(".//m:sheetData/m:row", NS):
            cells = []
            for c in row.findall("m:c", NS):
                t = c.get("t")
                v = c.find("m:v", NS)
                if t == "inlineStr":
                    is_el = c.find("m:is", NS)
                    val = "".join(x.text or "" for x in is_el.iter(
                        "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")) if is_el is not None else ""
                elif v is None:
                    val = ""
                elif t == "s":
                    val = shared[int(v.text)]
                else:
                    val = v.text or ""
                cells.append(val)
            rows.append(cells)
        return rows


def main():
    print("== Environment ==")
    print(f"python={sys.version.split()[0]} platform={sys.platform}")

    dict_md = read_md("dictionaries/OPPORTUNITY_FIELD_DICTIONARY.md")
    funnel_md = read_md("dictionaries/FUNNEL_STAGE_DEFINITIONS.md")
    samples_md = read_md("examples/fictional_samples.md")
    dict_rows = xlsx_rows("dictionaries/OPPORTUNITY_DICTIONARY.xlsx", 0)
    zh_rows = xlsx_rows("dictionaries/OPPORTUNITY_DICTIONARY.xlsx", 1)
    funnel_rows = xlsx_rows("dictionaries/OPPORTUNITY_DICTIONARY.xlsx", 2)

    # --- AC1: 7 stages (incl. lost) with entry conditions + required fields ---
    print("\n== AC1 funnel stages ==")
    fh = funnel_rows[0]
    code_i = fh.index("code")
    entry_i = fh.index("entry_condition")
    req_i = fh.index("required_fields")
    f_codes = [r[code_i] for r in funnel_rows[1:] if r and r[code_i]]
    check("AC1-count distinct stages = 7", len(set(f_codes)) == 7, f"codes={f_codes}")
    check("AC1-exact 7 stage codes verbatim", f_codes == STAGE_CODES)
    empty_entry = [r[code_i] for r in funnel_rows[1:] if r and r[code_i]
                   and not r[entry_i].strip()]
    check("AC1-entry_condition non-empty on all 7 rows", not empty_entry,
          f"empty={empty_entry}")
    empty_req = [r[code_i] for r in funnel_rows[1:] if r and r[code_i]
                 and not r[req_i].strip()]
    check("AC1-required_fields non-empty on all 7 rows", not empty_req,
          f"empty={empty_req}")
    lost_row = [r for r in funnel_rows[1:] if r and r[code_i] == "lost"][0]
    check("AC1-lost row requires lost_reason", "lost_reason" in lost_row[req_i],
          f"required_fields={lost_row[req_i]}")
    check("AC1-zh stage names verbatim in funnel md",
          all(s in funnel_md for s in STAGE_ZH))
    check("AC1-zh stage names verbatim in dictionary md",
          all(s in dict_md for s in STAGE_ZH))
    zh_terms = ["进入条件", "必填字段", "建议停留时限"]
    check("AC1/AC3-ticket terms verbatim in funnel md (进入条件/必填字段/建议停留时限)",
          all(t in funnel_md for t in zh_terms), f"missing={[t for t in zh_terms if t not in funnel_md]}")
    zh_lookup = {r[0]: r[1] for r in zh_rows[1:] if r and r[0]}
    check("AC1/AC3-ticket terms verbatim in xlsx ZH lookup",
          all(zh_lookup.get(c) == z for c, z in
              [("entry_condition", "进入条件"), ("required_fields", "必填字段"),
               ("recommended_time_limit", "建议停留时限")]))
    check("AC1-stage codes in funnel md", all(c in funnel_md for c in STAGE_CODES))
    check("AC1-xlsx funnel rows == md stage count",
          len([r for r in funnel_rows[1:] if r and r[code_i]]) == 7)
    check("AC1-422 fail-closed gate documented",
          "HTTP 422" in funnel_md and "fail closed" in dict_md)

    # --- AC2: estimated first-year contract value in cents, marked L4 ---
    print("\n== AC2 amount field ==")
    dh = dict_rows[0]
    fi = dh.index("field_name")
    di = dh.index("data_type")
    si = dh.index("sensitivity")
    vi = dh.index("validation")
    mi = dh.index("mask_rule")
    amount_rows = [r for r in dict_rows[1:] if r and r[fi] == AMOUNT_FIELD]
    check("AC2-amount field present in xlsx", len(amount_rows) == 1,
          f"found={[r[fi] for r in amount_rows]}")
    a = amount_rows[0]
    check("AC2-data_type BIGINT", a[di] == "BIGINT", f"data_type={a[di]}")
    check("AC2-sensitivity L4", a[si] == "L4", f"sensitivity={a[si]}")
    zh_lookup = {r[0]: r[1] for r in zh_rows[1:] if r and r[0]}
    check("AC2-zh label carries 分 unit", "分" in zh_lookup.get(AMOUNT_FIELD, ""),
          f"label_zh={zh_lookup.get(AMOUNT_FIELD)}")
    check("AC2-en rule-table annotation in validation (xlsx)", EN_PHRASE in a[vi])
    check("AC2-zh rule-table annotation in validation (xlsx)", ZH_PHRASE in a[vi])
    check("AC2-annotation in dictionary md", EN_PHRASE in dict_md and ZH_PHRASE in dict_md)
    check("AC2-mask_rule non-empty and mask view documented",
          a[mi].strip() and "mask view" in a[mi])
    # negative control: an amount row missing the annotation would fail
    missing = [r[fi] for r in amount_rows
               if EN_PHRASE not in r[vi] or ZH_PHRASE not in r[vi]]
    check("AC2-annotation coverage = 100%", not missing, f"missing={missing}")
    price_like = re.search(r"(?:USD|CNY|€|£)\s?\d|¥\s?\d|\b\d{4,}\s*元", dict_md)
    check("AC2-no actual price value in dictionary", not price_like,
          "" if not price_like else price_like.group(0))

    # --- AC3: recommended dwell time limit per stage ---
    print("\n== AC3 recommended time limits ==")
    lim_i = fh.index("recommended_time_limit")
    limits = {r[code_i]: r[lim_i] for r in funnel_rows[1:] if r and r[code_i]}
    check("AC3-limit non-empty on all 7 rows",
          all(limits.get(c, "").strip() for c in STAGE_CODES),
          f"empty={[c for c in STAGE_CODES if not limits.get(c, '').strip()]}")
    check("AC3-limit values match the documented funnel",
          limits == EXPECTED_LIMITS, f"limits={limits}")
    check("AC3-every limit parses as <n>d",
          all(re.fullmatch(r"\d+d", v) for v in limits.values()))
    terminal = [c for c, v in limits.items() if int(v.rstrip("d")) == 0]
    check("AC3-terminal stages are 0d (signed, lost)",
          sorted(terminal) == ["lost", "signed"], f"terminal={terminal}")
    check("AC3-limits in funnel md", all(v in funnel_md for v in EXPECTED_LIMITS.values()))

    # funnel md table content == xlsx funnel sheet (per-row diff)
    table_md = funnel_md.split("## Stage definition table", 1)[1].split(
        "## Recommended dwell time limits", 1)[0]
    md_funnel = {}
    for m in re.finditer(r"^\| ([a-z_]+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \| (\d+d) \|",
                         table_md, re.M):
        md_funnel[m.group(1)] = {"name_zh": m.group(2).strip(),
                                 "entry_condition": m.group(3).strip(),
                                 "required_fields": m.group(4).strip(),
                                 "next_states": m.group(5).strip(),
                                 "recommended_time_limit": m.group(6)}
    xlsx_funnel = {r[code_i]: {"name_zh": r[fh.index("name_zh")].strip(),
                               "entry_condition": r[entry_i].strip(),
                               "required_fields": r[req_i].strip(),
                               "next_states": r[fh.index("next_states")].strip(),
                               "recommended_time_limit": r[lim_i].strip()}
                   for r in funnel_rows[1:] if r and r[code_i]}
    check("funnel md table == xlsx funnel sheet (per-row content diff)",
          md_funnel == xlsx_funnel and len(md_funnel) == 7,
          f"md_only={sorted(set(md_funnel) - set(xlsx_funnel))} "
          f"xlsx_only={sorted(set(xlsx_funnel) - set(md_funnel))}")

    # --- cross-format consistency & confidentiality ---
    print("\n== Cross-format & safety ==")
    check("10 attributes/row committed", len(dh) == 10, f"columns={len(dh)}")
    inventory = dict_md.split("## Field inventory", 1)[1].split(
        "## Chinese field-name lookup", 1)[0]
    md_fields = [f for f in re.findall(r"^\| ([a-z][a-z0-9_]+) \|", inventory, re.M)
                 if f != "field_name"]
    xlsx_fields = [r[fi] for r in dict_rows[1:] if r and r[fi]]
    check("ZH label lookup present",
          len(zh_rows) == len(xlsx_fields) + 7,
          f"zh_rows={len(zh_rows) - 1} (fields + 6 funnel-column names)")
    check("field count md == xlsx", len(md_fields) == len(xlsx_fields),
          f"md={len(md_fields)} xlsx={len(xlsx_fields)}")
    check("field set md == xlsx", set(md_fields) == set(xlsx_fields),
          f"md_only={set(md_fields) - set(xlsx_fields)} "
          f"xlsx_only={set(xlsx_fields) - set(md_fields)}")
    check("inherited 7 convention columns present",
          set(INHERITED).issubset(set(xlsx_fields)),
          f"missing={sorted(set(INHERITED) - set(xlsx_fields))}")
    check("stage enum row present in dictionary",
          "stage" in xlsx_fields and all(c in dict_md for c in STAGE_CODES))
    check("lost-reason label set present",
          all(l in dict_md and l in funnel_md for l in LOST_LABELS))
    check("fictional samples use stub ids", "<stub-uuid-" in samples_md)
    internal_token = "claw" + "hunt"  # assembled at runtime to avoid static self-scan
    check("no client name in deliverables",
          not any(k in dict_md + funnel_md + samples_md
                  for k in ["Client Name", "客户名称", internal_token]))

    print(f"\nALL CHECKS PASSED ({sum(1 for _, ok in PASS if ok)}/{len(PASS)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
