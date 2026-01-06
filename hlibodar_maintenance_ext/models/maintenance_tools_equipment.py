from odoo import fields, models


class MaintenanceToolsEquipment(models.Model):
    _name = "maintenance.tools.equipment"
    _description = "Maintenance Tools and Equipment"
    _order = "id DESC"

    def _get_default_category_id(self):
        return self.env['product.category'].search([('hd_alias', '=', 'tools')])

    active = fields.Boolean(default=True)
    operation_id = fields.Many2one(
        "maintenance.operations", string="Operation"
    )
    product_categ_id = fields.Many2one(
        'product.category', 'Product Category',
        change_default=False, default=_get_default_category_id, required=True)
    product_id = fields.Many2one(
        "product.product", string="Product",
        domain="[('categ_id', '=', product_categ_id)]"
    )
    quantity = fields.Float(default=1, required=True)
    product_uom = fields.Many2one("uom.uom", related="product_id.uom_id")
