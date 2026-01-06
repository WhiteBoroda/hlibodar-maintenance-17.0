from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class MaintenanceSuppliesMaterial(models.Model):
    _name = 'maintenance.supplies.material'
    _description = 'Maintenance Supplies Material'
    _order = 'id DESC'

    def _default_category_id(self):
        return self.env['product.category'].search([
            ('hd_alias', '=', 'materials')
        ])

    operation_id = fields.Many2one('maintenance.operations', 'Operation')
    map_id = fields.Many2one('maintenance.map', 'Map')
    product_categ_id = fields.Many2one(
        'product.category', 'Product Category',
        change_default=False, default=_default_category_id, required=True,
    )
    product_id = fields.Many2one('product.product', 'Product', required=True)
    quantity = fields.Float(default=1, required=True)
    product_uom = fields.Many2one('uom.uom', 'Unit of Measure', required=True)
    product_uom_domain = fields.Binary(compute='_compute_product_uom_domain')

    @api.depends('product_id.uom_id')
    def _compute_product_uom_domain(self):
        for rec in self:
            rec.product_uom_domain = [('id', 'in', rec.product_id.hd_unit_ids.uom_id.ids)]

    @api.constrains('product_uom')
    def _check_product_uom(self):
        for rec in self:
            allowed_uoms = rec.product_id.hd_unit_ids.uom_id | rec.product_id.uom_id
            if rec.product_uom and rec.product_uom not in allowed_uoms:
                raise ValidationError(_(
                    "Uom doesn't match any product uom for \"%s\".",
                    rec.product_id.display_name
                ))

    @api.constrains('quantity')
    def _check_quantity(self):
        for rec in self:
            if rec.quantity < 0:
                raise ValidationError(_('Quantity cannot be negative.'))

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.product_id:
            self.product_uom = self.product_id.uom_id
        else:
            self.product_uom = None
