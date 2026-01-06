from odoo import fields, models


class MaintenanceRequestSchedule(models.Model):
    _name = 'maintenance.request.schedule'
    _description = "Maintenance Request Schedule"
    # _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = "id desc"

    maintenance_plan_schedule_id = fields.Many2one(
        'maintenance.plan.schedule',
    )
    maintenance_schedule_history_id = fields.Many2one(
        'maintenance.schedule.history',
    )

    maintenance_request = fields.Char('Request')
    stage = fields.Char()
    equipment = fields.Char('Equipments')
    equipment_category = fields.Char()
    maintenance_kind = fields.Char()
    major_maintenance_type = fields.Selection([
        ('current', 'Current'),
        ('major', 'Major')
    ], default="current", string="Maintenance type")

    components_planned_cost = fields.Float("Planned components Cost")
    contractor_planned_execution_cost = fields.Float("Planned contractor Cost")
    supply_material_planned_cost = fields.Float("Planned Supply material Cost")
    total_planned_cost = fields.Float("Planned Cost")

    request_date = fields.Date(
        help="Date requested for the maintenance to happen",
    )
    close_date = fields.Date(
        help="Date the maintenance was finished.",
    )
    schedule_date = fields.Datetime('Scheduled Date')

    start_schedule_date = fields.Date()
    end_schedule_date = fields.Date()
    last_request_date = fields.Date()
