-- Verification checks run with psql against PostgreSQL 16.
-- Usage: psql -v ON_ERROR_STOP=0 -f sql/04_checks.sql opportunity_dictionary

\echo '== AC2: L4 field row from the dictionary =='
SELECT field_name, label_zh, data_type, sensitivity, mask_rule, validation
FROM opportunity_field_dictionary WHERE sensitivity = 'L4';

\echo '== AC1: distinct stage count and the 7 rows with entry conditions =='
SELECT COUNT(DISTINCT stage) AS distinct_stage_count
FROM funnel_stage_definition;

SELECT stage, name_zh, entry_condition, required_fields, next_states,
       recommended_time_limit
FROM funnel_stage_definition ORDER BY sort_order;

\echo '== AC2: mask view - raw cents never leave the storage layer =='
SELECT stage, est_value_masked_l4, est_first_year_contract_value_cents
FROM v_opportunity_masked ORDER BY stage_entered_at;

\echo '== Fail-closed check: INSERT of a lost row without lost_reason =='
\echo 'fail-closed behavior: this INSERT violates constraint opportunity_lost_reason_required'
INSERT INTO opportunity
    (org_id, site_id, company_id, stage, stage_entered_at, owner_id, created_by)
VALUES
    (gen_random_uuid(), gen_random_uuid(), gen_random_uuid(), 'lost', now(),
     gen_random_uuid(), gen_random_uuid());

\echo '== Rule-table ownership: manual UPDATE of the L4 amount is rejected by trigger =='
\echo 'fail-closed behavior: this UPDATE violates trg_opportunity_amount_no_manual_edit (由规则表计算，不可手改)'
UPDATE opportunity SET est_first_year_contract_value_cents = 12345
WHERE stage = 'proposal_sent';
