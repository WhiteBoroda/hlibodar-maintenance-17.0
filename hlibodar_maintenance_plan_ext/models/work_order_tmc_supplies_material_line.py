from odoo import fields, models, _, api
from odoo.exceptions import UserError, ValidationError


class WorkOrderTmcSuppliesMaterialLine(models.Model):
    _name = "work.order.tmc.supplies.material.line"
    _description = "Work Order TMC Supplies Material Line"

    active = fields.Boolean(default=True)
    operation_id = fields.Many2one(
        "maintenance.operations", string="Operation",
    )
    work_order_id = fields.Many2one('work.order', string='Work Order')
    work_order_stage = fields.Selection(related="work_order_id.stage")
    work_order_operation_line_id = fields.Many2one(
        'work.order.operation.line', string='Work Order Operation Line',
        ondelete='cascade',
    )
    o_line_need_contractor = fields.Boolean(
        related="work_order_operation_line_id.need_contractor",
    )
    product_categ_id = fields.Many2one(
        'product.category', 'Product Category')
    product_id = fields.Many2one(
        "product.product", string="Product",
        domain="[('categ_id', '=', product_categ_id)]",
    )
    quantity = fields.Float(default=1, required=True)
    product_uom = fields.Many2one("uom.uom", readonly=True)
    real_cost = fields.Float('Real cost', digits='Product Price', readonly=True)
    company_id = fields.Many2one(
        'res.company', string='Company', default=lambda self: self.env.company,
    )
    currency_id = fields.Many2one('res.currency', related='company_id.currency_id')
    actual_used = fields.Float(related='quantity', store=True)

    @api.constrains('actual_used')
    def _check_actual_used(self):
        for rec in self:
            if rec.actual_used < 0:
                raise ValidationError(_('Actual used cannot be negative.'))

    def unlink(self):
        if self.work_order_id.stage != 'new':
            raise UserError(
                _("You can not delete Supplies Material TMC Line!")
            )
        return super().unlink()

    def calculate_real_cost(self):
        for rec in self:
            company = rec.work_order_id.company_id
            product_cost = rec.product_id.with_company(company).hl_planned_price

            product_units = rec.product_id.hd_unit_ids.filtered(lambda x: x.uom_id == rec.product_uom)
            uom_coefficient = product_units[-1].coefficient if product_units else 1

            rec.real_cost = product_cost * rec.actual_used * uom_coefficient
