from odoo import fields, models, _
from odoo import exceptions


class MaintenanceEquipmentStatus(models.Model):
    _name = "maintenance.equipment.stage"
    _description = "Maintenance Equipment Status"
    _order = "sequence"

    active = fields.Boolean(default=True)
    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10)

    def get_default_stage_by_reference(self, ref):
        default_stages = {
            'new': 'hlibodar_maintenance_ext.new',
            'in_operation': 'hlibodar_maintenance_ext.in_operation',
            'idle': 'hlibodar_maintenance_ext.idle',
            'conservation': 'hlibodar_maintenance_ext.conservation',
            'out_of_service': 'hlibodar_maintenance_ext.out_of_service',
        }

        if default_stages.get(ref):
            return self.env.ref(
                default_stages.get(ref), raise_if_not_found=False
            )
        raise exceptions.ValidationError(_('There is no such default status'))
