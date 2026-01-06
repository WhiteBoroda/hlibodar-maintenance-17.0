from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class HlibodarPlanLine(models.Model):
    _name = "plan.hlibodar.line"
    _description = "Hlibodar Plan Line"

    maintenance_operation_line_id = fields.Many2one(
        'maintenance.operation.line', 'Maintenance Operation Line', ondelete='cascade', index=True,
    )
    operation_id = fields.Many2one(
        "maintenance.operations", string="Operation",
        related='maintenance_operation_line_id.operation_id', store=True,
    )
    maintenance_map_id = fields.Many2one('maintenance.map', 'Maintenance map')
    maintenance_plan_id = fields.Many2one('maintenance.plan', ondelete="cascade", index=True)
    maintenance_request_id = fields.Many2one('maintenance.request', ondelete="cascade", index=True)

    maintenance_kind_id = fields.Many2one(
        'maintenance.kind', 'Maintenance Kind',
        related='maintenance_plan_id.maintenance_kind_id', store=True,
    )
    maintenance_request_kind_id = fields.Many2one(
        'maintenance.kind', 'Maintenance Kind',
        related='maintenance_request_id.maintenance_kind_id', store=True,
    )
    maintenance_equipment_id = fields.Many2one(
        "maintenance.equipment", string="Maintenance Equipment",
        related='maintenance_plan_id.equipment_id', store=True,
    )
    maintenance_request_equipment_id = fields.Many2one(
        "maintenance.equipment", string="Maintenance Equipment",
        related='maintenance_request_id.equipment_id', store=True,
    )
    product_categ_id = fields.Many2one(
        'product.category', 'Product Category', change_default=False,
    )
    product_id = fields.Many2one('product.product', 'Product', required=True)
    quantity = fields.Float(default=1, required=True)
    product_uom = fields.Many2one('uom.uom', 'Unit of Measure', required=True)
    product_uom_domain = fields.Binary(compute='_compute_product_uom_domain')
    planned_cost = fields.Float('Planned cost', digits='Product Price', readonly=True)
    original_maintenance_plan_id = fields.Many2one(
        'maintenance.plan',
        help="is used only for hierarchy in plans - don't use it in maintenance request",
        ondelete="cascade",
    )
    original_maintenance_kind_id = fields.Many2one(
        'maintenance.kind', related='original_maintenance_plan_id.maintenance_kind_id',
    )
    is_readonly_record = fields.Boolean(compute='_compute_readonly_record')
    schedule_request_date = fields.Datetime(
        string="Scheduled Date",
        related="maintenance_request_id.schedule_date",
        readonly=True, store=True
    )

    original_line_id = fields.Many2one(_name, ondelete="cascade", index=True)
    child_line_ids = fields.One2many(_name, 'original_line_id')

    @api.constrains('maintenance_plan_id')
    def _onchange_maintenance_operation_line_ids(self):
        if self.maintenance_plan_id and not self.original_maintenance_plan_id:
            self.original_maintenance_plan_id = self.maintenance_plan_id

    def _compute_readonly_record(self):
        for record in self:
            record.is_readonly_record = record.original_maintenance_plan_id.id != record.maintenance_plan_id.id

    # def write(self, vals):
    #     if 'maintenance_operation_line_id' not in vals and \
    #         'maintenance_map_id' not in vals:
    #         plan = self.maintenance_plan_id
    #         if plan:
    #             copy_vals = vals.copy()
    #             if 'child_line_ids' in vals:
    #                 copy_vals.pop('child_line_ids')
    #             if 'maintenance_plan_id' in vals:
    #                 copy_vals.pop('maintenance_plan_id')
    #             if vals:
    #                 vals['child_line_ids'] = [(1, line.id, copy_vals) for line in self.child_line_ids]
    #     return super().write(vals)

    @api.depends('product_id.hd_unit_ids', 'product_id.uom_id')
    def _compute_product_uom_domain(self):
        for rec in self:
            allowed_uoms = (rec.product_id.hd_unit_ids.uom_id | rec.product_id.uom_id).category_id.uom_ids
            rec.product_uom_domain = [('id', 'in', allowed_uoms.ids)]

    @api.constrains('quantity')
    def _check_quantity(self):
        for rec in self:
            if rec.quantity < 0:
                raise ValidationError(_('Quantity cannot be negative.'))

    @api.constrains('maintenance_plan_id', 'maintenance_request_id')
    def _check_related_record(self):
        for rec in self:
            if not bool(rec.maintenance_plan_id) ^ bool(rec.maintenance_request_id):
                raise ValidationError(_('Either plan or request must be specified.'))

    @api.constrains('product_uom')
    def _check_product_uom(self):
        for rec in self:
            allowed_uoms = (rec.product_id.hd_unit_ids.uom_id | rec.product_id.uom_id).category_id.uom_ids
            if rec.product_uom and rec.product_uom not in allowed_uoms:
                raise ValidationError(_(
                    "Uom doesn't match any product uom for \"%s\".",
                    rec.product_id.display_name
                ))

    @api.constrains('product_id', 'quantity', 'product_uom')
    def _calculate_planned_cost(self):
        for rec in self:
            if not (rec.product_id and rec.quantity and rec.product_uom):
                rec.planned_cost = 0
                continue

            company = rec.maintenance_plan_id.company_id or rec.maintenance_request_id.company_id
            product_cost = rec.product_id.with_company(company).hl_planned_price

            product_units = rec.product_id.hd_unit_ids.filtered(
                lambda x: x.uom_id.category_id == rec.product_uom.category_id
            )
            if product_units:
                uom = product_units[-1].uom_id
            else:
                uom = rec.product_id.uom_id

            uom_coefficient = product_units[-1].coefficient if product_units else 1
            cost_per_unit = product_cost * uom_coefficient

            if uom.uom_type in ['bigger', 'reference']:
                cost_per_unit = cost_per_unit / uom.ratio
            else:
                cost_per_unit = cost_per_unit * uom.ratio

            if rec.product_uom.uom_type in ['bigger', 'reference']:
                cost_per_unit = cost_per_unit * rec.product_uom.ratio
            else:
                cost_per_unit = cost_per_unit / rec.product_uom.ratio

            rec.planned_cost = cost_per_unit * rec.quantity

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.product_id:
            self.product_uom = self.product_id.uom_id
            self._calculate_planned_cost()
        else:
            self.product_uom = None

    @api.onchange('quantity', 'product_uom')
    def _onchange_product_attrs(self):
        self._calculate_planned_cost()

    @api.model_create_multi
    def create(self, vals_list):
        # Temporary fix to set maintenance_operation_line_id from operation_id,
        # when the former is not mapped on operation line creation
        for vals in vals_list:
            plan_id = vals.get('maintenance_plan_id')
            operation_id = vals.get('operation_id')
            if (plan_id and operation_id and not vals.get('maintenance_operation_line_id')):
                maintenance_plan = self.env['maintenance.plan'].browse(plan_id)
                vals['maintenance_operation_line_id'] = (
                    maintenance_plan.maintenance_operation_line_ids
                    .filtered(lambda x: x.operation_id.id == operation_id)
                ).id

            # map_id = vals.get('maintenance_map_id')
            # origin_plan_id = vals.get('original_maintenance_plan_id')
            # # Move tmc_line without operation_line in ierarchy
            # if plan_id and not (operation_id or map_id) and plan_id == origin_plan_id:
            #     plan = self.env['maintenance.plan'].browse(plan_id)
            #     copy_vals = vals.copy()
            #     child_ids = []
            #     for p in plan.higher_plan_ids:
            #         copy_vals['maintenance_plan_id'] = p.id
            #         child_ids.append((0, 0, copy_vals))
            #     vals['child_line_ids'] = child_ids

        return super().create(vals_list)

    def write(self, vals):
        for rec in self:
            if self.env.context.get('from_schedule'):
                rec.maintenance_plan_id.hl_update_lines_hierarchy_on_higher_plans()
        return super().write(vals)
