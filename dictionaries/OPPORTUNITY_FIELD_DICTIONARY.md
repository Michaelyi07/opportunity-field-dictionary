# Opportunity Object - Field Dictionary (S1-DD-006)

All fields below describe the `opportunity` (招商商机) object. Monetary amounts
are stored as integers in cents in BIGINT columns. The estimated first-year
contract value is calculated by the program from the price rule table:
由规则表计算，不可手改 (Calculated by the rule table; do not modify manually.). No actual price value appears in this
deliverable.

## Field inventory (10 attributes per row)

| field_name | data_type | length | required | sensitivity | mask_rule | enum_or_dict | validation | source_system | update_freq |
|---|---|---|---|---|---|---|---|---|---|
| source_lead_id | UUID | 36 | Y | internal | none | FK -> lead (stub) | must reference an existing lead record; fictional data only | lead service (stub) | on_create |
| org_id | UUID | 36 | Y | internal | none | unified convention column: organization scope of the row (data ownership); every business table carries it alongside site_id and created_at | mandatory | platform | immutable |
| company_id | UUID | 36 | Y | internal | none | FK -> company (stub); the CRM company table is companies(id, org_id, ...) | must reference an existing company record in org_id scope; fictional data only | CRM company table (stub) | on_create |
| contact_id | UUID | 36 | Y | internal | none | FK -> contact (stub) | must exist in org_id scope; fictional data only | CRM contact (stub) | on_create |
| stage | VARCHAR | 24 | Y | internal | none | 新线索 new_lead\|已联系 contacted\|预约参观 tour_booked\|方案报价 proposal_sent\|合同 contract\|已签约 signed\|输单 lost | must follow the 7-stage funnel transition table in FUNNEL_STAGE_DEFINITIONS; illegal transitions and missing evidence fields are rejected with HTTP 422 | funnel stage definitions (this ticket) | on_transition |
| est_first_year_contract_value_cents | BIGINT | - | Y | L4 | masked in display and export: the mask view returns NULL for the raw cents value and sets l4_masked = true (no raw value leaves the storage layer) | rule-table output | >= 0 integer cents; 由规则表计算，不可手改 (Calculated by the rule table; do not modify manually.); manual UPDATE is rejected by trigger trg_opportunity_amount_no_manual_edit (sql/01_schema.sql) | price rule table (stub) | rule_derived |
| intended_membership_tier | VARCHAR | 32 | N | internal | none | 基础\|标准\|尊享\|战略 (fictional) | value must exist in the tier dictionary | tier dictionary (stub) | on_create |
| workstation_count | INT | - | N | internal | none | non-negative integer | >= 0 | opportunity input | on_create |
| private_office_area_min_sqm | INT | - | N | internal | none | non-negative integer | >= 0 and <= private_office_area_max_sqm when both are set | opportunity input | on_create |
| private_office_area_max_sqm | INT | - | N | internal | none | non-negative integer | >= private_office_area_min_sqm when both are set | opportunity input | on_create |
| expected_sign_date | DATE | - | N | internal | none | calendar date | >= created_at date | opportunity input | on_update |
| owner_id | UUID | 36 | Y | internal | none | FK -> operator (招商业务员) | mandatory; fictional data only | identity service (stub) | on_create |
| next_step | VARCHAR | 200 | N | internal | none | free text describing the next action | non-empty for every active (non-terminal) stage | opportunity input | on_update |
| stage_entered_at | TIMESTAMPTZ | - | Y | internal | none | UTC timestamp | <= now(); rewritten on every stage transition | platform clock | on_transition |
| lost_reason | VARCHAR | 32 | C | internal | none | references the lost-reason label set (未成交原因标签, stub): 价格因素\|竞争对手\|需求不匹配\|预算未批\|客户放弃\|其他 | mandatory when stage = 输单 (fail closed: HTTP 422); value must exist in the label set | lost-reason label dictionary (stub) | on_transition |
| contact_method | VARCHAR | 32 | N | internal | none | 电话\|微信\|邮件\|拜访 (fictional) | mandatory evidence when entering 已联系 | opportunity input | on_transition |
| last_contact_at | TIMESTAMPTZ | - | N | internal | none | UTC timestamp | <= now(); mandatory evidence when entering 已联系 | platform clock | on_transition |
| tour_date | DATE | - | N | internal | none | calendar date | mandatory evidence when entering 预约参观 | opportunity input | on_transition |
| attendee_count | INT | - | N | internal | none | system-calculated from visit check-in records | not manually edited; mandatory evidence when entering 预约参观 | visitor system (stub) | rule_derived |
| quotation_no | VARCHAR | 16 | N | internal | none | quotation numbering rule (sibling ticket, stub) | mandatory evidence when entering 方案报价 | numbering service (stub) | on_create |
| contract_id | UUID | 36 | N | internal | none | FK -> contract (stub) | mandatory evidence when entering 合同 and 已签约 | contract service (stub) | on_create |
| payment_terms | VARCHAR | 64 | N | internal | none | text agreed in the contract | mandatory evidence when entering 合同 | opportunity input | on_create |
| signed_at | TIMESTAMPTZ | - | N | internal | none | UTC timestamp | <= now(); mandatory evidence when entering 已签约 | platform clock | on_transition |
| id | UUID | 36 | Y | internal | none | uuid4 | primary key | platform | immutable |
| site_id | UUID | 36 | Y | internal | none | site scope | mandatory | platform | immutable |
| created_at | TIMESTAMPTZ | - | Y | internal | none | UTC timestamp | server clock | platform | immutable |
| created_by | UUID | 36 | Y | internal | none | FK -> operator | mandatory | platform | immutable |
| updated_at | TIMESTAMPTZ | - | Y | internal | none | UTC timestamp | server clock | platform | on_update |
| deleted_at | TIMESTAMPTZ | - | N | internal | none | NULL = active | soft delete: NULL means not deleted | platform | on_delete |

## Chinese field-name lookup

The Chinese label of each field is kept in a separate lookup, not as an
eleventh dictionary attribute. The full mapping is in sheet "Field name (ZH)"
of the XLSX and below:

| field_name | label_zh |
|---|---|
| source_lead_id | 来源线索 |
| org_id | 组织 |
| company_id | 企业 |
| contact_id | 联系人 |
| stage | 阶段 |
| est_first_year_contract_value_cents | 预计首年签约额（分） |
| intended_membership_tier | 意向会籍档位 |
| workstation_count | 空间需求·工位数 |
| private_office_area_min_sqm | 空间需求·独立办公室面积下限（㎡） |
| private_office_area_max_sqm | 空间需求·独立办公室面积上限（㎡） |
| expected_sign_date | 预计签约日期 |
| owner_id | 负责人 |
| next_step | 下一步 |
| stage_entered_at | 阶段进入时间 |
| lost_reason | 输单原因 |
| contact_method | 联系方式 |
| last_contact_at | 最后联系时间 |
| tour_date | 参观日期 |
| attendee_count | 到访人数 |
| quotation_no | 报价单号 |
| contract_id | 合同号 |
| payment_terms | 付款条款 |
| signed_at | 签约时间 |
| id | 主键 |
| site_id | 站点ID |
| created_at | 创建时间 |
| created_by | 创建人 |
| updated_at | 更新时间 |
| deleted_at | 删除时间（软删除） |

## Amount field (exact annotation)

The amount-type field is exactly: est_first_year_contract_value_cents.
It carries, in its validation cell, the verbatim annotation:
`Calculated by the rule table; do not modify manually.` / `由规则表计算，不可手改`. It is stored as BIGINT integer cents,
sensitivity L4, and masked in display and export: the mask view
(sql/03_masked_view.sql) returns NULL for the raw cents value and sets
l4_masked = true. Derivation is by the price rule table only; there is no
manual-edit path and no actual price value in any deliverable.

## Stage enum (verbatim from the ticket)

新线索 new_lead, 已联系 contacted, 预约参观 tour_booked, 方案报价 proposal_sent,
合同 contract, 已签约 signed, 输单 lost - exactly 7 stages including lost.

| code | name_zh |
| new_lead | 新线索 |
| contacted | 已联系 |
| tour_booked | 预约参观 |
| proposal_sent | 方案报价 |
| contract | 合同 |
| signed | 已签约 |
| lost | 输单 |

## Inherited convention columns

The unified convention columns `id` (UUID), `org_id`, `site_id`, `created_at`,
`created_by`, `updated_at`, `deleted_at` are all listed in the inventory above.
`deleted_at` IS NULL for an active row (soft delete). `org_id` is the unified
organization-scope column (data ownership) carried by every business table
alongside site_id and created_at; the enterprise the opportunity is about has
its own field `company_id` (企业), a FK to the CRM company table
(companies(id, org_id, ...)).
