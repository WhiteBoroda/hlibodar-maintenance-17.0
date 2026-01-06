from odoo import Command, api, fields, models


class MaintenanceMap(models.Model):
    _name = 'maintenance.map'
    _description = 'Maintenance Technological Map'
    _inherit = ['mail.thread']

    name = fields.Char(required=True, translate=True, tracking=True)
    active = fields.Boolean(default=True)
    description = fields.Html(
        translate=True, sanitize_style=True, tracking=True,
    )
    operation_ids = fields.Many2many('maintenance.operations')
    # calc_duration_from_operations = fields.Boolean(
    #     'Calculate duration from operations', default=True,
    # )
    duration = fields.Float(
        string='Regulatory duration of works (h)', compute='_compute_duration',
        store=True, tracking=True,
    )
    # company_ids = fields.Many2many(
    #     'res.company', string='Companies',
    # )

    component_ids = fields.One2many(
        'maintenance.component', 'map_id', 'Components', copy=True,
    )
    components_product_bl_domain = fields.One2many(
        'product.product', compute='_compute_components_product_bl_domain',
    )
    component_from_operation_ids = fields.One2many(
        'maintenance.component', related='operation_ids.component_ids',
    )
    supplies_material_ids = fields.One2many(
        'maintenance.supplies.material', 'map_id',
        string='Supplies and Material', copy=True,
    )
    materials_product_bl_domain = fields.One2many(
        'product.product', compute='_compute_materials_product_bl_domain',
    )
    material_from_operation_ids = fields.One2many(
        'maintenance.supplies.material', related='operation_ids.supplies_material_ids',
    )

    @api.depends('operation_ids.duration')
    def _compute_duration(self):
        for rec in self:
            if rec.operation_ids:
                rec.duration = sum(rec.operation_ids.mapped('duration'))
            else:
                rec.duration = 0

    @api.depends('component_ids', 'component_ids.product_id')
    def _compute_components_product_bl_domain(self):
        for rec in self:
            rec.components_product_bl_domain = [Command.set(rec.component_ids.product_id.ids)]

    @api.depends('supplies_material_ids', 'supplies_material_ids.product_id')
    def _compute_materials_product_bl_domain(self):
        for rec in self:
            rec.materials_product_bl_domain = [Command.set(rec.supplies_material_ids.product_id.ids)]
