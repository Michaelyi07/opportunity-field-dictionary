-- Dictionary-driven L4 mask view. AC2 evidence: reading through this view,
-- the estimated first-year contract value never leaves the storage layer in
-- raw form whenever the field dictionary marks it L4: the raw cents value is
-- replaced with NULL and l4_masked is reported as true.
-- The mask behavior is driven by opportunity_field_dictionary (seeded from the
-- same single source as the delivered .md/.xlsx files).

CREATE OR REPLACE VIEW v_opportunity_masked AS
SELECT
    o.id,
    o.org_id,
    o.site_id,
    o.stage,
    o.stage_entered_at,
    d.sensitivity,
    (d.sensitivity = 'L4')                          AS est_value_masked_l4,
    CASE WHEN d.sensitivity = 'L4' THEN NULL::bigint
         ELSE o.est_first_year_contract_value_cents END
                                                    AS est_first_year_contract_value_cents,
    o.intended_membership_tier,
    o.workstation_count,
    o.private_office_area_min_sqm,
    o.private_office_area_max_sqm,
    o.expected_sign_date,
    o.owner_id,
    o.next_step,
    o.lost_reason,
    o.created_at,
    o.created_by,
    o.updated_at,
    o.deleted_at
FROM opportunity o
JOIN opportunity_field_dictionary d
  ON d.field_name = 'est_first_year_contract_value_cents'
WHERE o.deleted_at IS NULL;
