from odoo import fields, models, api, _


class EquipmentIndicatorsLine(models.Model):
    _inherit = 'equipment.indicators.line'

    work_order_id = fields.Many2one('work.order')
    work_order_stage = fields.Selection(related="work_order_id.stage")
    current_value_work_order = fields.Float(string='Current value', default=0)
    equipment_indicators_line_id = fields.Many2one('equipment.indicators.line')
    equipment_indicators_log_ids = fields.One2many(
        'equipment.indicators.log',
        'equipment_indicator_line_id',
        string='Equipment Indicator Logs'
    )

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for record, vals in zip(records, vals_list):
            record.hl_create_log(vals)

        return records

    def write(self, vals):
        if ('current_value_work_order' in vals
                and self.equipment_indicators_line_id):
            self.equipment_indicators_line_id.write({
                'current_value': vals['current_value_work_order'],
            })

        self.hl_create_log(vals)

        return super().write(vals)

    def hl_create_log(self, vals):
        log_vals = {
            'company_id': self.maintenance_equipment_id.company_id.id,
            'maintenance_equipment_id': self.maintenance_equipment_id.id,
            'equipment_indicator_line_id': self.id,
            'equipment_indicators_line_value': vals['current_value'],
            'change_date': fields.Datetime.now(),
        }

        self.env['equipment.indicators.log'].create(log_vals)

    def action_view_logs(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Equipment Indicator Logs'),
            'view_mode': 'tree',
            'res_model': 'equipment.indicators.log',
            'domain': [('equipment_indicator_line_id', '=', self.id)],
            'context': {'default_equipment_indicator_line_id': self.id},
        }
