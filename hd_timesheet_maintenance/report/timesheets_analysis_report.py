from odoo import api, fields, models


class TimesheetsAnalysisReport(models.Model):
    _inherit = 'timesheets.analysis.report'

    hd_work_order_id = fields.Many2one('work.order', 'Work Order')
    hd_maint_request_id = fields.Many2one('maintenance.request', 'Maintenance Request')

    @api.model
    def _select(self):
        return (
            super()._select() +
            """,
            A.hd_work_order_id AS hd_work_order_id,
            A.hd_maint_request_id as hd_maint_request_id
            """
        )
