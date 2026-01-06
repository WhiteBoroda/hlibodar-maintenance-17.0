from odoo import api, fields, models


class MaintenanceRequest(models.Model):
    _inherit = 'maintenance.request'

    def _get_default_team_id(self):
        return False

    is_preventive_idle = fields.Boolean(
        compute='_compute_is_preventive_idle', store=True
    )
    maintenance_team_id = fields.Many2one(
        required=False, compute=False, default=lambda self: False,
    )

    @api.depends('maintenance_type', 'stage_id', 'equipment_id.stage_id')
    def _compute_is_preventive_idle(self):
        for rec in self:
            rec.is_preventive_idle = (
                rec.maintenance_type == 'preventive'
                and rec.stage_id == self.env.ref('hlibodar_data.planned')
                and rec.equipment_id.stage_id in (
                    self.env.ref('hlibodar_maintenance_ext.idle'),
                    self.env.ref('hlibodar_maintenance_ext.conservation'),
                )
            )

    @api.model
    def check_any_request_in_stage(self, stage_id):
        return any(record.stage_id.id == stage_id for record in self)

    def check_requests_in_progres(self):
        stage_id = self.env.ref('hlibodar_data.in_work').id
        return self.check_any_request_in_stage(stage_id)
