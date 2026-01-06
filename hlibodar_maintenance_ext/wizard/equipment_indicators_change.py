from odoo import api, fields, models


class EquipmentIndicatorChange(models.TransientModel):
    _name = 'equipment.indicator.change.wizard'
    _description = 'Equipment Indicator Change Wizard'

    equipment_indicators_line_id = fields.Many2one(
        'equipment.indicators.line', readonly=True
    )
    maintenance_equipment_id = fields.Many2one(
        'maintenance.equipment', readonly=True
    )
    measurable_indicator_id = fields.Many2one(
        'measurable.indicators', readonly=True
    )
    measurable_indicator_uom_id = fields.Many2one("uom.uom", readonly=True)
    current_value = fields.Float(default=1, required=True)
    current_date = fields.Datetime(readonly=True, default=fields.Datetime.now)

    def action_set_equipment_indicator_value(self):
        self.equipment_indicators_line_id.write({
            "current_value": self.current_value,
            "last_change_date": self.current_date,
        })

    @api.model
    def default_get(self, default_fields):
        res = super(EquipmentIndicatorChange, self).default_get(default_fields)
        ctx = self.env.context
        if 'equipment_indicators_line_id' in ctx:
            res['equipment_indicators_line_id'] = (
                ctx['equipment_indicators_line_id']
            )
        if 'maintenance_equipment_id' in ctx:
            res['maintenance_equipment_id'] = ctx['maintenance_equipment_id']
        if 'measurable_indicator_id' in ctx:
            res['measurable_indicator_id'] = ctx['measurable_indicator_id']
        if 'measurable_indicator_uom_id' in ctx:
            res['measurable_indicator_uom_id'] = (
                ctx['measurable_indicator_uom_id']
            )
        return res
