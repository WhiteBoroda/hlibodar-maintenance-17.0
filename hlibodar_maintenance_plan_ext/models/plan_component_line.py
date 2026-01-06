from odoo import models, fields


class PlanComponentLine(models.Model):
    _inherit = ["plan.hlibodar.line"]
    _name = "plan.component.line"
    _description = "Plan Component Line"

    original_line_id = fields.Many2one("plan.component.line", ondelete="cascade")
    child_line_ids = fields.One2many("plan.component.line", 'original_line_id')
