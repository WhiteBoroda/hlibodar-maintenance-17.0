from odoo import models, fields


class MeasurableIndicators(models.Model):
    _name = "measurable.indicators"
    _description = "Measurable Indicators"
    _order = "id DESC"

    name = fields.Char()
    uom_id = fields.Many2one("uom.uom", string="Unit of Measure")
    equipment_line_ids = fields.One2many('equipment.indicators.line',
                                         'measurable_indicator_id')
