from collections import defaultdict
from datetime import time
from pytz import timezone

from odoo import api, fields, models
from odoo.tools import ormcache


WEEK_DICT = {
    0: 'monday',
    1: 'tuesday',
    2: 'wednesday',
    3: 'thursday',
    4: 'friday',
    5: 'saturday',
    6: 'sunday',
}


class MaintenanceTeam(models.Model):
    _name = 'maintenance.team'
    _inherit = 'maintenance.team'
    _order = 'name'

    employee_ids = fields.Many2many(
        'hr.employee', 'maintenance_team_employee_rel',
        'maintenance_team_id', 'employee_id', string='Employees',
        check_company=True,
    )
    resource_calendar_id = fields.Many2one(
        'resource.calendar', 'Working Hours',
        default=lambda self: self.env.company.resource_calendar_id,
        )
    hlibodar_permanent_working = fields.Boolean('Permanent Working', default=False)

    @api.onchange('employee_ids')
    def _onchange_employee_ids(self):
        for employee_id in self.employee_ids:
            uid = employee_id.user_id
            if uid and uid not in self.member_ids:
                self.member_ids = [(4, uid.id)]

    @api.onchange('hlibodar_permanent_working')
    def _onchange_hlibodar_permanent_working(self):
        if self.hlibodar_permanent_working:
            self.resource_calendar_id = False

    def _works_on_date(self, date):
        self.ensure_one()

        working_days = self._get_working_hours()
        dayofweek = str(date.weekday())
        if self.resource_calendar_id.two_weeks_calendar:
            weektype = str(self.env['resource.calendar.attendance'].get_week_type(date))
            return working_days[weektype][dayofweek]
        return working_days[False][dayofweek]

    @ormcache('self.resource_calendar_id.id')
    def _get_working_hours(self):
        self.ensure_one()
        working_days = defaultdict(lambda: defaultdict(lambda: False))
        for attendance in self.resource_calendar_id.attendance_ids:
            working_days[attendance.week_type][attendance.dayofweek] = True
        return working_days

    def get_working_hours_at_date(self, R_DATE):
        tz = timezone(self.resource_calendar_id.tz)
        working_hours = self.resource_calendar_id._work_intervals_batch(
            start_dt=tz.localize(fields.datetime.combine(R_DATE, time(0, 0, 0))),
            end_dt=tz.localize(fields.datetime.combine(R_DATE, time(23, 59, 59))),
        )
        return working_hours

    def show_working_hours(self):
        view_id = self.env.ref(
            'hlibodar_custom_confirmation_popup.view_crmium_custom_confirm_wizard',  # noqa: E501
            raise_if_not_found=False
        )
        days = self._get_working_hours()
        st = "\n".join([f"{WEEK_DICT[int(k)]} ,  \n" for k, v in days[0].items() if v])
        return {
            'name': 'Working at:',
            'type': 'ir.actions.act_window',
            'res_model': 'crmium.custom.confirm.wizard',
            'view_mode': 'form',
            'view_id': view_id.id,
            'target': 'new',
            'context': {
                'default_confirmation_message': st,
            },
        }
