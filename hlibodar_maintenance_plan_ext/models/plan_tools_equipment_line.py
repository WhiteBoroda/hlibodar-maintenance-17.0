from odoo import models, fields


class PlanToolsEquipmentLine(models.Model):
    _inherit = ["plan.hlibodar.line"]
    _name = "plan.tools.equipment.line"
    _description = "Plan Tools and Equipment Line"

    original_line_id = fields.Many2one("plan.tools.equipment.line", ondelete="cascade")
    child_line_ids = fields.One2many("plan.tools.equipment.line", 'original_line_id')
