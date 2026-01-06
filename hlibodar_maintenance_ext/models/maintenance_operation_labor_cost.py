# from odoo import api, fields, models
#
#
# class MaintenanceOperations(models.Model):
#     _name = "maintenance.operation.labor.cost"
#     _description = "Maintenance Operations Labor Cost"
#     _order = "id"
#
#     name = fields.Char()
#     employee_skill_ids = fields.One2many('hr.skill',
#                                          'labor_cost_id',
#                                          string="Necessary qualification")
#     number_of_employees = fields.Integer(
#         placeholder="Number of employees", required=True, default=1
#     )
#     regulatory_duration_of_works = fields.Float(
#         string="Regulatory duration of works"
#     )
#     regulatory_duration_of_works_uom_id = fields.Many2one(
#         'uom.uom', 'Duration UOM',
#         readonly=True, required=True,  store=True,
#         default=lambda self: self.env.ref('uom.product_uom_hour')
#     )
#     maintenance_operation_id = fields.Many2one("maintenance.operations")
