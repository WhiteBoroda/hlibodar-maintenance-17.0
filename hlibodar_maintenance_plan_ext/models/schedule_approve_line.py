from odoo import fields, models


class ScheduleApproveLine(models.Model):

    _name = "schedule.approve.line"
    _description = "Schedule Approve Line"
    _order = 'number, id'

    def _get_default_approvers(self):
        domain_approvers = self.env['schedule.approver'].search([])
        return domain_approvers.ids

    number = fields.Integer()
    approver_id = fields.Many2one(
        'schedule.approver', string='Approver',
        default=_get_default_approvers, required=True, ondelete='cascade',
    )
    job_position_id = fields.Many2one(
        'hd.hr.position', related="employee_id.hd_job_position_id",
    )
    employee_id = fields.Many2one('hr.employee', string='Approver')
    m_plan_schedule_id = fields.Many2one('maintenance.plan.schedule')
    date_approved = fields.Datetime(readonly=True)
    is_approved = fields.Boolean("Approved", readonly=True)
    is_approving = fields.Boolean("Approving now", readonly=True)
