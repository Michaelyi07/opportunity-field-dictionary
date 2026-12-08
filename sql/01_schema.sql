-- Opportunity object DDL (PostgreSQL 16), aligned 1:1 with
-- dictionaries/OPPORTUNITY_FIELD_DICTIONARY.md. Unified convention columns
-- id, org_id, site_id, created_at, created_by, updated_at, deleted_at are all
-- present; amounts are stored as integer cents; deleted_at IS NULL = active row.

CREATE TABLE IF NOT EXISTS opportunity (
    id                                 UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id                             UUID         NOT NULL,            -- 组织 (unified convention column: organization scope / data ownership)
    site_id                            UUID         NOT NULL,
    company_id                         UUID         NOT NULL,            -- 企业 (FK -> company; the CRM company table is companies(id, org_id, ...))
    source_lead_id                     UUID,                             -- 来源线索
    contact_id                         UUID,                             -- 联系人
    stage                              VARCHAR(24)  NOT NULL,            -- 阶段
    est_first_year_contract_value_cents BIGINT      CHECK (est_first_year_contract_value_cents IS NULL OR est_first_year_contract_value_cents >= 0),
    intended_membership_tier           VARCHAR(32),                      -- 意向会籍档位
    workstation_count                  INTEGER      CHECK (workstation_count IS NULL OR workstation_count >= 0),
    private_office_area_min_sqm        INTEGER      CHECK (private_office_area_min_sqm IS NULL OR private_office_area_min_sqm >= 0),
    private_office_area_max_sqm        INTEGER      CHECK (private_office_area_max_sqm IS NULL OR private_office_area_max_sqm >= 0),
    expected_sign_date                 DATE,                             -- 预计签约日期
    owner_id                           UUID         NOT NULL,            -- 负责人 (招商业务员)
    next_step                          VARCHAR(200),                     -- 下一步
    stage_entered_at                   TIMESTAMPTZ,                      -- 阶段进入时间
    lost_reason                        VARCHAR(32),                      -- 输单原因 (references 未成交原因标签)
    contact_method                     VARCHAR(32),
    last_contact_at                    TIMESTAMPTZ,
    tour_date                          DATE,
    attendee_count                     INTEGER,
    quotation_no                       VARCHAR(16),
    contract_id                        UUID,
    payment_terms                      VARCHAR(64),
    signed_at                          TIMESTAMPTZ,
    created_at                         TIMESTAMPTZ  NOT NULL DEFAULT now(),
    created_by                         UUID         NOT NULL,
    updated_at                         TIMESTAMPTZ  NOT NULL DEFAULT now(),
    deleted_at                         TIMESTAMPTZ,                      -- soft delete: NULL = active
    -- stage enum: exactly the 7 verbatim ticket stages
    CONSTRAINT opportunity_stage_enum CHECK (
        stage IN ('new_lead', 'contacted', 'tour_booked', 'proposal_sent',
                  'contract', 'signed', 'lost')),
    -- fail closed: a lost (输单) row must carry a lost_reason label
    CONSTRAINT opportunity_lost_reason_required CHECK (
        stage <> 'lost' OR lost_reason IS NOT NULL),
    -- area range sanity when both bounds are set
    CONSTRAINT opportunity_area_range CHECK (
        private_office_area_min_sqm IS NULL OR private_office_area_max_sqm IS NULL
        OR private_office_area_min_sqm <= private_office_area_max_sqm),
    -- expected_sign_date (预计签约日期) cannot precede creation
    CONSTRAINT opportunity_sign_date_not_before_create CHECK (
        expected_sign_date IS NULL OR expected_sign_date >= (created_at)::date)
);

-- 由规则表计算，不可手改: manual UPDATE of the rule-table-owned amount is
-- rejected unless the rule-table writer enables the app.rule_table_write
-- session flag (integration point for the price rule ticket).
CREATE OR REPLACE FUNCTION block_manual_amount_edit() RETURNS trigger AS $$
BEGIN
    IF NEW.est_first_year_contract_value_cents
           IS DISTINCT FROM OLD.est_first_year_contract_value_cents
       AND COALESCE(current_setting('app.rule_table_write', true), 'off') <> 'on' THEN
        RAISE EXCEPTION
            'est_first_year_contract_value_cents is rule-table owned; manual edit rejected (由规则表计算，不可手改)';
    END IF;
    RETURN NEW;
END; $$ LANGUAGE plpgsql;

CREATE TRIGGER trg_opportunity_amount_no_manual_edit
BEFORE UPDATE ON opportunity
FOR EACH ROW EXECUTE FUNCTION block_manual_amount_edit();

COMMENT ON COLUMN opportunity.est_first_year_contract_value_cents IS
    '预计首年签约额（分）; BIGINT integer cents; sensitivity L4; 由规则表计算，不可手改 (Calculated by the rule table; do not modify manually.)';
COMMENT ON COLUMN opportunity.company_id IS
    '企业: FK -> company (the CRM company table is companies(id, org_id, ...)); mandatory';
COMMENT ON COLUMN opportunity.stage IS
    '阶段 enum: 新线索 new_lead | 已联系 contacted | 预约参观 tour_booked | 方案报价 proposal_sent | 合同 contract | 已签约 signed | 输单 lost';
COMMENT ON COLUMN opportunity.lost_reason IS
    '输单原因: references the lost-reason label set 未成交原因标签; mandatory when stage = lost (fail closed)';
COMMENT ON COLUMN opportunity.deleted_at IS
    'soft delete: NULL means the row is active';

CREATE INDEX IF NOT EXISTS idx_opportunity_org_stage
    ON opportunity (org_id, stage) WHERE deleted_at IS NULL;
