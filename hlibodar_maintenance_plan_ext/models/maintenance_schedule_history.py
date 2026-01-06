from odoo import fields, models


class MaintenanceScheduleHistory(models.Model):
    _name = 'maintenance.schedule.history'
    _description = "Maintenance Schedule History"
    _order = "id desc"

    name = fields.Char()
    maintenance_plan_schedule_id = fields.Many2one('maintenance.plan.schedule')
    start_plan_schedule_date = fields.Date()
    end_plan_schedule_date = fields.Date()

    maintenance_request_schedule_ids = fields.One2many(
        'maintenance.request.schedule', 'maintenance_schedule_history_id',
    )
