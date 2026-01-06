# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models


# class EmployeeSkill(models.Model):
#     _inherit = 'hr.skill'
#
#     # labor_cost_id = fields.Many2one(
#     #     'maintenance.operations', "Labor Costs"
#     # )
#     operation_id = fields.Many2one('maintenance.operations', "Operation")


class HrEmployeeSkill(models.Model):
    _inherit = 'hr.employee.skill'

    operation_id = fields.Many2one('maintenance.operations', "Operation")
