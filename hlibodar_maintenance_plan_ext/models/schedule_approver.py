from odoo import fields, models, api, SUPERUSER_ID


class ScheduleApprover(models.Model):

    _name = "schedule.approver"
    _description = "Schedule Approver"
    _order = "sequence, id"

    name = fields.Char(compute='_compute_name', store=True)
    sequence = fields.Integer(required=True, default=1, index=True)
    active = fields.Boolean(default=True)
    sch_approver_line_ids = fields.One2many('schedule.approve.line', 'approver_id')
    job_position_id = fields.Many2one('hd.hr.position', 'Job Position')
    employee_id = fields.Many2one('hr.employee', string='Approver')
    # company_id = fields.Many2one(
    #     'res.company', related="employee_id.company_id",
    # )
    domain_employee_ids = fields.Many2many(
        'hr.employee',
        'domain_employee_approver_rel',
        readonly=True
    )
    is_from_main_company = fields.Boolean(
        string='Is from main company',
        required=True,
        default=False,
    )
    local = fields.Boolean('Only local', default=False)

    @api.onchange('job_position_id')
    def onchange_job_position(self):
        if self.job_position_id:
            hr_employee_model = self.env['hr.employee'].with_user(SUPERUSER_ID)
            domain_employee_ids = hr_employee_model.search([
                ('hd_job_position_id', '=', self.job_position_id.id),
            ])
            if domain_employee_ids:
                data = {
                    'domain_employee_ids': [(6, 0, domain_employee_ids.ids)],
                }
                # if len(domain_employee_ids) == 1:
                #     data['employee_id'] = domain_employee_ids.ids[0]
                self.update(data)

    @api.depends('job_position_id.name', 'employee_id.name')
    def _compute_name(self):
        for rec in self:
            if rec.job_position_id.name and rec.employee_id.name:
                rec.name = " ".join(
                    [rec.job_position_id.name, rec.employee_id.name]
                )
