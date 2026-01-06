from odoo import fields, models


class ResourceCalendarInherit(models.Model):
    _inherit = 'resource.calendar'
    _description = "Resource Working Time"

    maintenance_equipment_ids = fields.One2many(
        'maintenance.equipment', inverse_name='resource_calendar_id'
    )
