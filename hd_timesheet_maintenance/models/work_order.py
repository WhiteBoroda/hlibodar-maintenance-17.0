from odoo import Command, fields, models


class WorkOrder(models.Model):
    _inherit = 'work.order'

    hd_timesheet_ids = fields.One2many(
        'account.analytic.line', 'hd_work_order_id', 'Timesheets')

    def action_finish_done(self):
        res = super().action_finish_done()

        total_duration = sum(
            self.work_order_operation_line_ids.filtered(lambda x: x.is_done).mapped('actual_time'))
        self.sudo().hd_timesheet_ids = [
            Command.create({
                'date': self.execution_date,
                'employee_id': empl.id,
                'unit_amount': total_duration,
                'project_id': self.env.ref(
                    'hd_timesheet_maintenance.project_project_default_for_maintenance_timesheet').id,
                'hd_work_order_id': self.id,
            })
            for empl in self.employee_ids
        ]

        return res
