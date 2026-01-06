from collections import defaultdict

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class WorkOrderOperation(models.Model):
    _name = "work.order.operation.line"
    _description = "Work Order Operation Line"

    operation_id = fields.Many2one(
        "maintenance.operations", string="Operation",
    )
    qualification_ids = fields.Many2many(
        'qualification',
        'work_order_operation_line_qualification_rel',
        'operation_line_id',
        'qualification_id',
        string="Qualifications",
    )
    currency_id = fields.Many2one('res.currency', related='work_order_id.company_id.currency_id')
    department_ids = fields.Many2many('hr.department', string="Departments")
    work_order_id = fields.Many2one('work.order', string='Work Order')
    work_order_stage = fields.Selection(related="work_order_id.stage")
    need_contractor = fields.Boolean(default=False)
    allow_select_employee = fields.Boolean(default=False)
    employee_id = fields.Many2one('hr.employee', string='Employee')
    employee_ids = fields.Many2many(
        'hr.employee',
        'work_order_hr_employee_rel',
        string='Employees'
    )
    domain_contractor_ids = fields.Many2many('res.partner', store=True)
    contractor_id = fields.Many2one(
        'res.partner', string='Contractor under contract',
    )
    actual_cost_works = fields.Float(store=True)
    maintenance_request_id = fields.Many2one(
        'maintenance.request', string='Maintenance Request', store=True,
    )
    maintenance_operation_line_id = fields.Many2one(
        'maintenance.operation.line', string='Maintenance Operation Line',
    )
    standard_time = fields.Float(
        string='Standard Time (h)',
        related='maintenance_operation_line_id.duration',
        store=True,
    )
    actual_time = fields.Float(required=False)
    is_done = fields.Boolean()
    notes = fields.Text()

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for rec in records:
            if rec.standard_time:
                rec.actual_time = rec.standard_time
            # rec.add_tmc()
        return records

    @api.constrains('employee_id')
    def _onchange_employee_id(self):
        if (self.employee_id
                and self.employee_id.id not in self.employee_ids.ids):
            self.employee_ids = [(4, self.employee_id.id)]

    def unlink(self):
        if self.sudo().work_order_id.stage != 'new':
            raise UserError(_("You can not delete operation on this stage!"))

        return super(WorkOrderOperation, self.sudo()).unlink()

    def add_tmc(self):
        old_work_orders_actual_used = self.prepare_actual_used()
        operation_component_lines = (
            self.maintenance_request_id.plan_component_line_ids.filtered(
                lambda record: record.operation_id.id == self.operation_id.id
            )
        )

        operation_supplies_lines = (
            self.maintenance_request_id.
            plan_supplies_material_line_ids.filtered(
                lambda record: record.operation_id.id == self.operation_id.id
            )
        )

        for supplies in operation_supplies_lines:
            quantity = self.get_quantity(old_work_orders_actual_used, supplies)
            if quantity > 0:
                self.work_order_id.work_order_tmc_s_m_line_ids = [(0, 0, {
                    'product_categ_id':
                        supplies.product_id.categ_id.id,
                    'product_id':
                        supplies.product_id.id,
                    'quantity':
                        quantity
                        if quantity
                        else supplies.quantity,
                    'product_uom':
                        supplies.product_id.uom_id.id,
                    'operation_id':
                        self.operation_id.id,
                    'work_order_operation_line_id':
                        self.id,
                    'company_id':
                        self.company_id.id,
                })]

        for component in operation_component_lines:
            quantity = self.get_quantity(
                old_work_orders_actual_used,
                component
            )
            if quantity > 0:
                self.work_order_id.work_order_tmc_line_ids = [(0, 0, {
                    'product_categ_id':
                        component.product_id.categ_id.id,
                    'product_id':
                        component.product_id.id,
                    'quantity':
                        quantity
                        if quantity
                        else component.quantity,
                    'product_uom':
                        component.product_id.uom_id.id,
                    'operation_id':
                        self.operation_id.id,
                    'work_order_operation_line_id':
                        self.id,
                    'company_id':
                        self.company_id.id,
                })]

    def get_quantity(self, old_work_orders_actual_used, data):
        return old_work_orders_actual_used.get(
            self.maintenance_operation_line_id.id, {}
        ).get(data.product_id.id, 0.0)

    def prepare_actual_used(self):
        work_order = self.work_order_id
        actual_count = defaultdict(lambda: defaultdict(float))

        plan_component_lines = (
            self.maintenance_request_id.plan_component_line_ids.filtered(
                lambda record: record.operation_id.id
            )
        )

        plan_supplies_material_lines = (
            self.maintenance_request_id.
            plan_supplies_material_line_ids.filtered(
                lambda record: record.operation_id.id
            )
        )

        for line in plan_component_lines:
            quantity = line.quantity
            operation_line_id = line.maintenance_operation_line_id.id
            actual_count[operation_line_id][line.product_id.id] += quantity

        for line in plan_supplies_material_lines:
            quantity = line.quantity
            operation_line_id = line.maintenance_operation_line_id.id
            actual_count[operation_line_id][line.product_id.id] += quantity

        work_order_lines_ids = self.env['work.order.operation.line'].search([
            ('maintenance_request_id',
             '=',
             work_order.maintenance_request_id.id),
            ('is_done', '=', False),
            ('work_order_id.stage', '=', 'done'),
        ]).ids

        tmc_lines = self.env['work.order.tmc.line'].search([
            ('work_order_operation_line_id', 'in', work_order_lines_ids)
        ])

        tmc_supplies_lines = self.env[
            'work.order.tmc.supplies.material.line'
        ].search([
            ('work_order_operation_line_id', 'in', work_order_lines_ids)
        ])

        for line in tmc_lines:
            used = line.actual_used
            operation_line_id = (line.work_order_operation_line_id
                                 .maintenance_operation_line_id.id)
            actual_count[operation_line_id][line.product_id.id] -= used

        for line in tmc_supplies_lines:
            used = line.actual_used
            operation_line_id = (line.work_order_operation_line_id
                                 .maintenance_operation_line_id.id)
            actual_count[operation_line_id][line.product_id.id] -= used

        return actual_count
