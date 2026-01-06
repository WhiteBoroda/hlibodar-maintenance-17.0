from odoo import models, fields


class MeasurableIndicatorsRule(models.Model):
    _inherit = "measurable.indicators.rule"
    _description = "Measurable Indicators Rule"

    maintenance_plan_id = fields.Many2one(
        "maintenance.plan", string="Maintenance Plan"
    )
