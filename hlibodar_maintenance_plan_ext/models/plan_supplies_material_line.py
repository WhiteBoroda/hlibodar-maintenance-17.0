from odoo import models, fields


class PlanSuppliesMaterialLine(models.Model):
    _inherit = ["plan.hlibodar.line"]
    _name = "plan.supplies.material.line"
    _description = "Plan Supplies Material Line"

    original_line_id = fields.Many2one("plan.supplies.material.line", ondelete="cascade")
    child_line_ids = fields.One2many("plan.supplies.material.line", 'original_line_id')
