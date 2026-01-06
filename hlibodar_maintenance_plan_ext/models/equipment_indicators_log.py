from odoo import fields, models


class EquipmentIndicatorsLog(models.Model):
    _name = 'equipment.indicators.log'
    _description = 'Equipment indicators log'

    company_id = fields.Many2one('res.company')
    maintenance_equipment_id = fields.Many2one('maintenance.equipment')
    equipment_indicator_line_id = fields.Many2one('equipment.indicators.line')
    measurable_indicator_id = fields.Many2one(
        related='equipment_indicator_line_id.measurable_indicator_id',
        store=True,
    )
    measurable_indicator_uom_id = fields.Many2one(
        related='equipment_indicator_line_id.measurable_indicator_id.uom_id',
        store=True,
    )
    equipment_indicators_line_value = fields.Float(
        string="Indicator's value",
        default=1,
        required=True,
    )
    change_date = fields.Datetime(
        readonly=True, default=fields.Datetime.now
    )
