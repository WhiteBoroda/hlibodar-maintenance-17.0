from datetime import timedelta

from odoo import api, fields, models, _, Command, SUPERUSER_ID
from odoo.exceptions import UserError, ValidationError


class MaintenanceRequest(models.Model):
    _inherit = 'maintenance.request'
    _description = 'Maintenance Request'
    _order = 'priority, sequence, id desc'

    @api.model
    def _get_default_operation_lines_from_ui(self):
        maintenance_operation_line_ids = []
        if self.env.context.get('active_model') == 'maintenance.plan':
            maintenance_plan_id = self.env['maintenance.plan'].browse(
                self.env.context.get('active_id')
            )
            if (maintenance_plan_id
                    and maintenance_plan_id.maintenance_operation_line_ids):
                maintenance_operation_line_ids = [
                    Command.create(operation.copy_data()[0])
                    for operation in (
                        maintenance_plan_id.maintenance_operation_line_ids
                    )
                ]
        return maintenance_operation_line_ids

    sequence = fields.Integer()

    maintenance_operation_line_ids = fields.One2many(
        'maintenance.operation.line', 'maintenance_request_id',
        default=_get_default_operation_lines_from_ui,
        string='Maintenance operations', copy=False,
    )
    plan_component_line_ids = fields.One2many(
        "plan.component.line", "maintenance_request_id", 'Components',
    )
    plan_component_lines_product_bl_domain = fields.One2many(
        'product.product', compute='_compute_plan_component_lines_product_bl_domain',
    )
    plan_supplies_material_line_ids = fields.One2many(
        'plan.supplies.material.line', 'maintenance_request_id', 'Supplies and Material',
    )
    plan_materials_lines_product_bl_domain = fields.One2many(
        'product.product', compute='_compute_plan_materials_lines_product_bl_domain',
    )
    plan_tools_eqp_line_ids = fields.One2many(
        'plan.tools.equipment.line', 'maintenance_request_id', 'Tools and Equipment',
    )
    department_ids = fields.Many2many(
        'hr.department', 'm_request_hr_department_rel',
        'maintenance_request_id', 'hr_department_id',
        string="Departments Involved",
        compute="_compute_lines_derivatives", store=True,
    )
    responsible_employee_ids = fields.Many2many(
        'hr.employee', 'm_request_hr_employee_rel',
        'maintenance_request_id', 'hr_employee_id', store=True,
        compute="_compute_responsible_employees_from_departments",
    )
    is_involvement_of_contractors = fields.Selection(
        selection=[
            ('no', 'No'),
            ('partly', 'Partly'),
            ('full', 'Full'),
        ], compute='_compute_lines_derivatives', store=True,
    )
    contractor_ids = fields.Many2many(
        'res.partner', 'partner_maintenance_request_rel',
        'partner_id', 'maintenance_request_id',
        compute='_compute_lines_derivatives', store=True,
        string="Contractors",
    )
    defect_description = fields.Text()
    work_order_ids = fields.One2many(
        'work.order', 'maintenance_request_id', string='Measurements',
    )
    work_order_count = fields.Integer(
        string="Work Order", compute='_compute_work_order_count',
    )
    major_maintenance_type = fields.Selection(
        related="maintenance_kind_id.major_maintenance_type", store=True,
    )
    equipment_category_id = fields.Many2one(
        'maintenance.equipment.category', related="equipment_id.category_id",
        store=True,
    )

    components_planned_cost = fields.Float(
        "Plan Components Cost", compute='_compute_planned_costs', store=True,
        required=True, default=0,
    )
    contractor_planned_execution_cost = fields.Float(
        "Plan Contractor Cost", compute='_compute_planned_costs', store=True,
        required=True, default=0,
    )
    supply_material_planned_cost = fields.Float(
        "Plan Supply Material Cost", compute='_compute_planned_costs', store=True,
        required=True, default=0,
    )
    total_planned_cost = fields.Float(
        "Planned Cost", compute='_compute_planned_costs', store=True,
        required=True, default=0,
    )

    # Calculated in calculate_actual_cost() method
    operation_actual_cost_works = fields.Float("Operation Actual Cost")
    tmc_actual_cost = fields.Float("TMC Actual Cost")
    total_actual_cost = fields.Float()

    parent_id = fields.Many2one(
        'maintenance.request', string="Parent Maintenance Request", index=True,
    )
    child_ids = fields.One2many(
        'maintenance.request',
        'parent_id',
        string="Child Maintenance Requests"
    )
    sub_requests_count = fields.Integer(
        string="Sub Request", compute='_compute_sub_requests_count',
    )
    equipment_id_stage_id = fields.Many2one(
        'maintenance.equipment.stage', related="equipment_id.stage_id",
    )
    need_handling = fields.Boolean('Need handling')

    maint_schedule_ids = fields.Many2many(
        comodel_name='maintenance.plan.schedule',
        relation='maintenance_schedule_request_rel',
        column1='maintenance_request_id',
        column2='maintenance_plan_schedule_id',
    )
    is_schedule_active = fields.Boolean(
        compute='_compute_is_schedule_active', search='_search_is_schedule_active')

    @api.depends('work_order_ids')
    def _compute_work_order_count(self):
        for rec in self:
            rec.work_order_count = (
                len(rec.work_order_ids)
                if rec.work_order_ids
                else 0
            )

    @api.depends('child_ids')
    def _compute_sub_requests_count(self):
        for rec in self:
            rec.sub_requests_count = (
                len(rec.child_ids)
                if rec.child_ids
                else 0
            )

    @api.depends('maint_schedule_ids')
    def _compute_is_schedule_active(self):
        for rec in self:
            rec.is_schedule_active = any(rec.maint_schedule_ids.mapped('is_current_schedule'))

    def _search_is_schedule_active(self, operator, value):
        if operator not in ('=', '!='):
            raise NotImplementedError(_('Unsupported search operation'))

        active_schedules = self.env['maintenance.plan.schedule'].search([
            ('is_current_schedule', '=', True)])

        if (value and operator == '!=') or (not value and operator == '='):
            return [('maint_schedule_ids', 'not in', active_schedules.ids)]

        return [('maint_schedule_ids', 'in', active_schedules.ids)]

    @api.onchange('equipment_id')
    def _onchange_equipment_id(self):
        for rec in self:
            if rec.equipment_id:
                rec.company_id = rec.equipment_id.company_id
                rec.maintenance_team_id = rec._get_default_team_id()

    @api.onchange('company_id')
    def _onchange_company_id(self):
        for rec in self:
            if rec.equipment_id.company_id != rec.company_id:
                rec.equipment_id = False
            for mol in rec.maintenance_operation_line_ids:
                if mol.department_id.company_id != rec.company_id:
                    mol.department_id = False

    @api.onchange('maintenance_operation_line_ids')
    def _onchange_maintenance_operation_line_ids(self):
        for rec in self:
            rec.duration = sum(rec.maintenance_operation_line_ids.mapped('duration'))

    @api.onchange('equipment_id', 'schedule_date')
    def _onchange_schedule_date_equipment(self):
        for rec in self:
            if rec.maintenance_type == 'preventive':
                continue
            if rec.schedule_date and rec.equipment_id:
                rec.name = "{} | {} | {}".format(_('Repair'), rec.equipment_id.name, rec.schedule_date.date())
            else:
                rec.name = ''

    def activity_update(self):
        """
        Disable activities for maintenance requests
        """
        return

    def create_sub_request(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Create Maintenance Request',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'maintenance.request',
            'view_id': False,
            'target': 'current',
            'context': dict(
                self.env.context,
                default_parent_id=self.id,
                default_equipment_id=self.equipment_id.id,
                default_company_id=self.equipment_id.company_id.id
            ),
        }

    def view_work_orders(self):
        self.ensure_one()
        if self.work_order_ids:
            if len(self.work_order_ids) == 1:
                return {
                    "type": "ir.actions.act_window",
                    "res_model": "work.order",
                    "res_id": self.work_order_ids.id,
                    "name": _("Work Order"),
                    'view_mode': 'form',
                    "context": self.env.context
                }
            return {
                "type": "ir.actions.act_window",
                "res_model": "work.order",
                "domain": [('id', 'in', self.work_order_ids.ids)],
                "name": _("Work Orders"),
                'view_mode': 'tree,form',
                "context": self.env.context
            }
        return None

    def show_confirmation(self):
        view_id = self.env.ref(
            'hlibodar_custom_confirmation_popup.view_crmium_custom_confirm_wizard',  # noqa: E501
            raise_if_not_found=False
        )

        model_record = self.env['ir.model'].sudo().search(
            [('model', '=', 'maintenance.request')], limit=1,
        )

        return {
            'name': _('Confirmation'),
            'type': 'ir.actions.act_window',
            'res_model': 'crmium.custom.confirm.wizard',
            'view_mode': 'form',
            'view_id': view_id.id,
            'target': 'new',
            'context': {
                'default_record_id':
                    self.id,
                'default_model_id':
                    model_record.id,
                'default_confirmation_message':
                    _("Do you confirm the cancellation"
                      " of the Application?"),
                'default_model_name':
                    'maintenance.request',
                'default_method_action':
                    'confirm_custom_wizard',
                'default_confirm_button_label':
                    _('Confirm Action'),
                'default_cancel_button_label':
                    _('Cancel Action'),
            },
        }

    def hl_change_equipment_state(self):
        cancel_stage = self.env.ref('hlibodar_data.cancel')
        done_stage = self.env.ref('hlibodar_data.done')
        # in_work_stage = self.env.ref('hlibodar_data.in_work')
        equipment = self.equipment_id
        if self.stage_id in [cancel_stage, done_stage]:
            if equipment and not equipment.maintenance_ids.check_requests_in_progres():
                equipment.action_to_in_operation()

        # if self.stage_id == in_work_stage:
        #     equipment.action_to_idle()

    def confirm_custom_wizard(self):
        self.ensure_one()
        # self.archive = True
        cancel_stage = self.env.ref('hlibodar_data.cancel')
        if cancel_stage:
            self.stage_id = cancel_stage
            self.sudo().hl_change_equipment_state()

    def view_parent_maintenance_request(self):
        self.ensure_one()
        if self.parent_id:
            return {
                "type": "ir.actions.act_window",
                "res_model": "maintenance.request",
                "res_id": self.parent_id.id,
                "name": _("Maintenance Request"),
                'view_mode': 'form',
                "context": self.env.context
            }

        return None

    def view_sub_maintenance_requests(self):
        self.ensure_one()
        if self.child_ids:
            if len(self.child_ids) == 1:
                return {
                    "type": "ir.actions.act_window",
                    "res_model": "maintenance.request",
                    "res_id": self.child_ids.id,
                    "name": _("Maintenance Request"),
                    'view_mode': 'form',
                    "context": self.env.context
                }
            return {
                "type": "ir.actions.act_window",
                "res_model": "maintenance.request",
                "domain": [('id', 'in', self.child_ids.ids)],
                "name": _("Maintenance Request"),
                'view_mode': 'tree,form',
                "context": self.env.context
            }
        return None

    def reset_equipment_request(self):
        """
        Reinsert the maintenance request into the maintenance pipe
        in the default stage
        """
        default_stage = (
                self.env.ref('hlibodar_data.planned') or
                self.env['maintenance.stage'].search(
                    [], order="sequence asc", limit=1,
                )
        )
        self.write({'archive': False, 'stage_id': default_stage})

    @api.depends('department_ids')
    def _compute_responsible_employees_from_departments(self):
        main_chief_energy_departments = self.env['hr.department'].search([
            ('hd_alias', '=', 'main_chief_energy_department'),
        ])
        main_mechanic_departments = self.env['hr.department'].search([
            ('hd_alias', '=', 'main_mechanic_department'),
        ])
        for record in self:
            employees = self.env['hr.employee']
            if record.department_ids:
                for department in record.department_ids:
                    if (department in
                            (main_chief_energy_departments +
                             main_mechanic_departments)):
                        if department.manager_id:
                            employees += department.manager_id
            else:
                general_engineer_department = self.env['hr.department'].search([
                    ('hd_alias', '=', 'general_engineer_department'),
                    ('company_id', '=', record.company_id.id),
                ])
                employees += general_engineer_department.manager_id
            record.responsible_employee_ids = employees

            if (all(operation.need_contractor
                    for operation in record.maintenance_operation_line_ids)
                    and not
                    any(operation.department_id
                        for operation in record.maintenance_operation_line_ids
                        )):
                job_position = self.env['hd.hr.position'].search([
                    ('alias', '=', 'general_engineer')
                ], limit=1)
                engineer_employee = self.env['hr.employee'].sudo().search([
                    ('hd_job_position_id', '=', job_position.id),
                    ('company_id', '=', record.company_id.id)
                ], limit=1)
                if (
                        engineer_employee
                        and engineer_employee
                        not in record.responsible_employee_ids
                ):
                    record.responsible_employee_ids = [
                        (4, engineer_employee.id)
                    ]

    @api.depends(
        'plan_component_line_ids.planned_cost', 'plan_supplies_material_line_ids.planned_cost',
        'maintenance_operation_line_ids.planned_execution_cost'
    )
    def _compute_planned_costs(self):
        for rec in self:
            data = dict()
            plan_component_line_ids = rec.plan_component_line_ids
            if plan_component_line_ids:
                components_planned_cost = sum(
                    plan_component_line_ids.mapped('planned_cost')
                )
                if components_planned_cost:
                    data['components_planned_cost'] = components_planned_cost
            plan_supplies_material_line_ids = (
                rec.plan_supplies_material_line_ids
            )
            if plan_supplies_material_line_ids:
                supply_material_planned_cost = sum(
                    plan_supplies_material_line_ids.mapped('planned_cost')
                )
                if supply_material_planned_cost:
                    data['supply_material_planned_cost'] = (
                        supply_material_planned_cost
                    )
            operation_line_ids = rec.maintenance_operation_line_ids
            if operation_line_ids:
                is_contractor = set(
                    operation_line_ids.mapped('need_contractor')
                )
                if True in is_contractor:
                    contractor_planned_execution_cost = sum(
                        operation_line_ids.mapped('planned_execution_cost')
                    )
                    if contractor_planned_execution_cost:
                        data['contractor_planned_execution_cost'] = (
                            contractor_planned_execution_cost
                        )
            if data:
                total_planned_cost = sum(data.values())
                data['total_planned_cost'] = total_planned_cost
                rec.update(data)

    @api.depends('plan_component_line_ids', 'plan_component_line_ids.product_id')
    def _compute_plan_component_lines_product_bl_domain(self):
        for rec in self:
            rec.plan_component_lines_product_bl_domain = [Command.set(
                rec.plan_component_line_ids.product_id.ids
            )]

    @api.depends('plan_supplies_material_line_ids', 'plan_supplies_material_line_ids.product_id')
    def _compute_plan_materials_lines_product_bl_domain(self):
        for rec in self:
            rec.plan_materials_lines_product_bl_domain = [Command.set(
                rec.plan_supplies_material_line_ids.product_id.ids
            )]

    @api.depends('maintenance_operation_line_ids')
    def _compute_lines_derivatives(self):
        for rec in self:
            rec.department_ids = [Command.set(
                rec.maintenance_operation_line_ids.department_id.mapped('id')
            )]
            rec.contractor_ids = [Command.set(
                rec.maintenance_operation_line_ids
                .filtered(lambda x: x.need_contractor)
                .contractor_id.mapped('id')
            )]
            rec.is_involvement_of_contractors = (
                rec._calc_is_involvement_of_contractors())

    @api.model_create_multi
    def create(self, vals_list):
        if self.env.context.get('manual_create_stage_id'):
            stage_id = self.env.ref(
                self.env.context.get('manual_create_stage_id')
            )
            for values in vals_list:
                values['stage_id'] = stage_id.id

        requests = super().create(vals_list)
        for req in requests:
            req.maintenance_team_id = req.maintenance_plan_id.maintenance_team_id
        return requests

    def write(self, vals):
        result = super(MaintenanceRequest, self).write(vals)
        if 'stage_id' in vals:
            self.sudo().hl_change_equipment_state()
        return result

    # def unlink(self):
    #     self.plan_tools_eqp_line_ids.unlink()
    #     self.plan_component_line_ids.unlink()
    #     # self.plan_supplies_material_line_ids.unlink()
    #     return super().unlink()

    def _calc_is_involvement_of_contractors(self):
        self.ensure_one()
        mol = self.maintenance_operation_line_ids
        if not mol:
            return None

        with_c_count = len(mol.filtered(lambda x: x.need_contractor))
        no_c_count = len(mol) - with_c_count

        if with_c_count > 0 and no_c_count > 0:
            return 'partly'
        if with_c_count > 0:
            return 'full'
        return 'no'

    def do_operation_line_done(self):
        if (self.maintenance_operation_line_ids
                and all(
                    self.maintenance_operation_line_ids.mapped('is_m_o_line_done')
                )):
            self._action_done()
        return True

    def action_open_maintenance_plan(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Maintenance Plan',
            'view_mode': 'form',
            'res_model': 'maintenance.plan',
            'target': 'current',
            'res_id': self.maintenance_plan_id.id,
        }

    def _action_in_work(self):
        stage_in_work_id = self.env.ref('hlibodar_data.in_work')
        for record in self:
            record.stage_id = stage_in_work_id
            # equipment = record.equipment_id
            # equipment.action_to_idle()

        return True

    def action_in_work(self):
        self.ensure_one()
        res = self._action_in_work()
        return res

    def _action_done(self):
        stage_done_id = self.env.ref('hlibodar_data.done')
        for record in self:
            record.stage_id = stage_done_id
        return True

    def action_done(self):
        self.ensure_one()
        done_stage = self.env.ref('hlibodar_data.done')

        child_requests = self.child_ids.filtered(
            lambda r: r.stage_id != done_stage
        )
        if child_requests:
            raise UserError(_(
                "You cannot perform this operation because one or more "
                "child maintenance requests are not in the 'Done' stage"
            ))

        res = self._action_done()

        return res

    def action_request_reminder(self, window):

        records = self.env['maintenance.request'].search(
            [
                ('schedule_date', '>=', fields.Datetime.now() - timedelta(days=window)),
                ('schedule_date', '<', fields.Datetime.now()),
                ('stage_id', '=', self.env.ref('hlibodar_data.planned').id)
            ]
        )
        for rec in records:
            self.env['mail.activity'].with_user(SUPERUSER_ID).search([('res_id', '=', rec.id)]).unlink()
            for employee in rec.responsible_employee_ids:
                self.env['mail.activity'].with_user(SUPERUSER_ID).create({
                    'summary': _('You have not completed this request'),
                    'date_deadline': rec.schedule_date,
                    'user_id': employee.user_id.id,
                    'res_id': rec.id,
                    'res_model_id':
                        self.env['ir.model'].with_user(SUPERUSER_ID).
                        search([('model', '=', self._name)]).id,
                    'activity_type_id': self.env.ref('maintenance.mail_act_maintenance_request').id
                })

    def _action_plan(self):
        stage_planned = self.env.ref('hlibodar_data.planned')
        for record in self:
            record.stage_id = stage_planned
        return True

    def _get_maintenance_operation_line_ids(self, request):
        result = self.sudo().env['maintenance.operation.line']
        if (request.maintenance_operation_line_ids
                and not all(
                    request.maintenance_operation_line_ids.mapped('is_m_o_line_done')
                )):
            for line in request.maintenance_operation_line_ids:
                if not line.is_m_o_line_done:
                    result += line
            operation_without_contractor_id = result.search([
                ('department_id', '=', False),
                ('contractor_id', '=', False),
                ('maintenance_request_id', '=', request.id),
            ])
            if operation_without_contractor_id:
                raise UserError(_(
                    'Please select Contractor for some operations'
                ))
        return result

    def _get_data_for_work_orders(self, request, maintenance_operation_lines):
        data_for_work_orders = []
        for operation_contractor in (
                maintenance_operation_lines.mapped('contractor_id')
        ):
            data_for_work_orders.append({
                'contractor_id': operation_contractor.id,
            })
        for dict_data in data_for_work_orders:
            if dict_data.get('contractor_id'):
                mo_line_contractor = maintenance_operation_lines.search([
                    ('contractor_id', '=', dict_data.get('contractor_id')),
                    ('is_m_o_line_done', '=', False),
                    ('maintenance_request_id', '=', request.id),
                ])
                dict_data.update({
                    'maintenance_operation_line_ids': mo_line_contractor
                })
        return data_for_work_orders

    def _get_existing_work_order(self, request, line):
        existing_work_order = self.sudo().env['work.order']
        closed_wo_stages = ['done', 'cancel']
        line_contractor_id = line.get('contractor_id')
        work_orders = self.sudo().env['work.order'].search([
            ('maintenance_request_id', '=', request.id),
            ('stage', 'not in', closed_wo_stages),
            # (
            #     'maintenance_operation_lines', 'in',
            #     line.get('maintenance_operation_lines').ids
            # ),
        ])
        for order in work_orders:
            for operation_line in order.work_order_operation_line_ids:
                if (operation_line.maintenance_operation_line_id not in
                        line.get('maintenance_operation_line_ids')):
                    continue
                if (line_contractor_id
                        and (
                                operation_line.contractor_id.id ==
                                line_contractor_id
                        )):
                    existing_work_order += order
        return existing_work_order

    def _create_work_order(self, request, line):
        work_order_id = self.sudo().env['work.order'].create({
            'maintenance_request_id': request.id,
            'equipment_id':
                request.equipment_id.id
                if request.equipment_id
                else False,
            'contractor_id': line.get('contractor_id'),
            # 'department_id': line.get('department_id'),
            'execution_date':
                request.schedule_date
                if request.schedule_date and request.schedule_date >= fields.Datetime.now()
                else fields.Date.today(),
        })
        work_order_operation_line_ids = (
            self.sudo().env['work.order.operation.line']
        )
        for operation in line.get('maintenance_operation_line_ids'):
            data = {
                'operation_id':
                    operation.operation_id.id
                    if operation.operation_id
                    else False,
                'qualification_ids': [(6, 0, operation.qualification_ids.ids)],
                'department_ids': [
                    (
                        6, 0,
                        operation.department_id.ids
                        if operation.department_id
                        else []
                    )
                ],
                'allow_select_employee': bool(operation.department_id),
                'need_contractor': operation.need_contractor or False,
                'domain_contractor_ids': [
                    (6, 0, operation.domain_contractor_ids.ids)
                    if operation.domain_contractor_ids
                    else []
                ],
                'contractor_id':
                    operation.contractor_id.id
                    if operation.contractor_id
                    else False,
                'work_order_id': work_order_id.id,
                'maintenance_request_id': request.id,
                'maintenance_operation_line_id': operation.id,
            }
            work_order_operation_line_ids += (
                self.sudo().env['work.order.operation.line'].create(data)
            )
        work_order_id.work_order_operation_line_ids = [
            (6, 0, work_order_operation_line_ids.ids),
        ]

        return work_order_id

    def _add_new_line_in_work_order(self, request, work_order, line):
        """
        add new line in work order depends with contactor or department
        """
        for exist in work_order:
            for m_o_line in line.get('maintenance_operation_line_ids'):
                if not exist.work_order_operation_line_ids:
                    # check if the line in WO is not the same
                    # as in MOLine and if so - add this line
                    continue
                e_line = exist.work_order_operation_line_ids.filtered(
                    lambda d: d.maintenance_operation_line_id.id == m_o_line.id
                )
                if not e_line:
                    update_data = {
                        'operation_id':
                            m_o_line.operation_id.id
                            if m_o_line.operation_id
                            else False,
                        'qualification_ids':
                            [(6, 0, m_o_line.qualification_ids.ids)],
                        'department_ids': [(
                            6, 0,
                            m_o_line.department_id.ids
                            if m_o_line.department_id
                            else []
                        )],
                        'allow_select_employee': bool(m_o_line.department_id),
                        'need_contractor': m_o_line.need_contractor or False,
                        'domain_contractor_ids': [(
                            6, 0,
                            m_o_line.domain_contractor_ids.ids
                            if m_o_line.domain_contractor_ids
                            else []
                        )],
                        'contractor_id':
                            m_o_line.contractor_id.id
                            if m_o_line.contractor_id
                            else False,
                        'work_order_id': exist.id,
                        'maintenance_request_id': request.id,
                        'maintenance_operation_line_id': m_o_line.id,
                    }
                    self.sudo().env['work.order.operation.line'].create(
                        update_data
                    )

    def action_create_work_orders(self):
        self.ensure_one()
        work_orders = self.env['work.order']
        maintenance_operation_lines = (
            self._get_maintenance_operation_line_ids(self)
        )
        if not maintenance_operation_lines:
            raise ValidationError(_('At least one operation is needed to create work order.'))
        contractor_orders = self.create_work_orders_for_contractors(
            self,
            maintenance_operation_lines
        )

        if contractor_orders:
            work_orders |= contractor_orders

        team_orders = self.create_work_orders_for_team(
            self, maintenance_operation_lines
        )
        if team_orders:
            work_orders |= team_orders

        self.set_no_operation_tmc(work_orders)

    def action_plan(self):
        self.ensure_one()
        res = self._action_plan()
        return res

    def action_recalculate_qualifications(self):
        self.ensure_one()
        for operation_line in self.maintenance_operation_line_ids.filtered(lambda r: r.department_id is not False):
            if operation_line.department_id.hd_alias == 'main_mechanic_department':
                qualification_id = self.env['ir.config_parameter'].sudo().get_param(
                    'hlibodar_maintenance_ext.mechanic_qualif')
            elif operation_line.department_id.hd_alias == 'main_chief_energy_department':
                qualification_id = self.env['ir.config_parameter'].sudo().get_param(
                    'hlibodar_maintenance_ext.energetic_qualif')
            else:
                continue
            qualification = self.env['qualification'].search([('id', '=', qualification_id)])
            operation_line.operation_id.sudo().qualification_ids = [Command.set([qualification.id])]

    def set_no_operation_tmc(self, work_orders):
        supplies_lines_grouped = self.env['plan.supplies.material.line'].read_group(
            domain=[('id', 'in', self.plan_supplies_material_line_ids.ids)],
            fields=['product_categ_id', 'product_id', 'product_uom', 'quantity:sum'],
            groupby=['product_id', 'product_uom'],
            lazy=False,
        )
        component_lines_grouped = self.env['plan.component.line'].read_group(
            domain=[('id', 'in', self.plan_component_line_ids.ids)],
            fields=['product_categ_id', 'product_id', 'product_uom', 'quantity:sum'],
            groupby=['product_id', 'product_uom'],
            lazy=False,
        )

        work_orders_to_process = (
                work_orders.filtered(
                    lambda record: not record.contractor_id.id and record.stage not in ('done', 'cancel'))
                or work_orders.filtered(lambda record: record.stage not in ('done', 'cancel'))
        )

        for work_order_id in work_orders_to_process:
            work_order_id.work_order_tmc_line_ids = [(0, 0, {
                'product_categ_id': self.env['product.product'].browse(line['product_id'][0]).categ_id.id,
                'product_id': line['product_id'][0],
                'quantity': line['quantity'],
                'product_uom': line['product_uom'][0],
            }) for line in component_lines_grouped]

            work_order_id.work_order_tmc_s_m_line_ids = [(0, 0, {
                'product_categ_id': self.env['product.product'].browse(line['product_id'][0]).categ_id.id,
                'product_id': line['product_id'][0],
                'quantity': line['quantity'],
                'product_uom': line['product_uom'][0],
            }) for line in supplies_lines_grouped]

            for work_order in self.work_order_ids.filtered(lambda x: x.stage == 'done'):
                for c_line in work_order.work_order_tmc_line_ids:
                    tmc_line = work_order_id.work_order_tmc_line_ids.filtered(
                        lambda x: x.product_id == c_line.product_id and x.product_uom == c_line.product_uom
                    )
                    tmc_line.quantity = max(tmc_line.quantity - c_line.actual_used, 0)

                for m_line in work_order.work_order_tmc_s_m_line_ids:
                    material_line = work_order_id.work_order_tmc_s_m_line_ids.filtered(
                        lambda x: x.product_id == m_line.product_id and x.product_uom == m_line.product_uom
                    )
                    material_line.quantity = max(material_line.quantity - m_line.actual_used, 0)

    def create_work_orders_for_contractors(
            self, record, maintenance_operation_lines):
        data_for_work_orders = self._get_data_for_work_orders(
            record, maintenance_operation_lines
        )
        if not data_for_work_orders:
            return None
        contractor_work_orders = self.env['work.order']

        for line in data_for_work_orders:
            existing_work_order = self._get_existing_work_order(
                record, line
            )
            if not existing_work_order:
                new_work_order = self._create_work_order(record, line)
                contractor_work_orders |= new_work_order
            else:
                self._add_new_line_in_work_order(
                    record, existing_work_order, line
                )

        return contractor_work_orders

    def create_work_orders_for_team(self, record, maintenance_operation_lines):
        mo_line_line_ids = maintenance_operation_lines.search([
            ('department_id', '!=', False),
            ('is_m_o_line_done', '=', False),
            ('maintenance_request_id', '=', record.id)])

        if not mo_line_line_ids:
            return None
        grouped_lines = mo_line_line_ids.grouped('department_id')
        result = self.env['work.order']
        for lines in grouped_lines.values():
            line = {'maintenance_operation_line_ids': lines}
            result += self._create_work_order(record, line)

        return result

    def calculate_actual_cost(self):
        for rec in self:
            if rec.work_order_ids:
                rec.operation_actual_cost_works = sum(
                    rec.work_order_ids.work_order_operation_line_ids
                    .filtered(lambda x: x.need_contractor and x.is_done and x.actual_cost_works)
                    .mapped('actual_cost_works')
                )
                rec.tmc_actual_cost = sum(
                    rec.work_order_ids.work_order_tmc_line_ids.mapped('real_cost')
                    + rec.work_order_ids.work_order_tmc_s_m_line_ids.mapped('real_cost')
                )
                rec.total_actual_cost = rec.operation_actual_cost_works + rec.tmc_actual_cost
