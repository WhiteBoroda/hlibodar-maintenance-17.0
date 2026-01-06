from odoo import fields, models


class AnalyticLine(models.Model):
    _name = 'account.analytic.line'
    _inherit = 'account.analytic.line'

    hd_work_order_id = fields.Many2one('work.order', 'Work Order')
    hd_maint_request_id = fields.Many2one(
        'maintenance.request', 'Maintenance Request',
        related='hd_work_order_id.maintenance_request_id', store=True,
    )
