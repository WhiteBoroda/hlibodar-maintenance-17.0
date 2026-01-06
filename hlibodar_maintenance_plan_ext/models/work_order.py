from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class WorkOrder(models.Model):
    _name = 'work.order'
    _description = "Work Order"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = "id desc"

    name = fields.Char(default='/', copy=False, tracking=True)
    active = fields.Boolean(default=True)
    maintenance_request_id = fields.Many2one(
        'maintenance.request', string='Request fot TO', required=True,
        domain="[('company_id', '=', company_id)]",
    )
    company_id = fields.Many2one(
        related='maintenance_request_id.company_id', string='Company',
        store=True, readonly=True,
    )
    equipment_id = fields.Many2one(
        related='maintenance_request_id.equipment_id', string='Equipment',
        store=True, readonly=True, tracking=True
    )
    eq_technological_position_id = fields.Many2one(
        'technological.position', 'Technological Position',
        related='equipment_id.technological_position_id')
    department_id = fields.Many2one('hr.department')
    department_ids = fields.Many2many(
        'hr.department', compute='_compute_department_ids', string='Departments')
    exec_department_id = fields.Many2one('hr.department', compute='_compute_exec_department_id', store=True)
    maintenance_team_id = fields.Many2one(related='maintenance_request_id.maintenance_team_id')

    contractor_id = fields.Many2one('res.partner', string='Contractor of work')
    employee_ids = fields.Many2many(
        'hr.employee.public', 'hr_employee_work_order_rel',
        'work_order_id', 'hr_employee_id',
        string='Executors',
    )
    employee_ids_domain = fields.Binary(compute='_compute_employee_ids_domain')
    employee_id = fields.Many2one('hr.employee.public', string='Responsible Employee')
    admitting_to_work_id = fields.Many2one('hr.employee.public', string='Admitting to work',)
    domain_work_order_employee_ids = fields.Many2many(
        'hr.employee.public', relation='work_order_employees', compute='_compute_work_order_employee')
    domain_work_order_admitting_to_work_ids = fields.One2many(
        'hr.employee.public', compute='_compute_work_order_admitting_to_work')
    work_order_operation_line_ids = fields.One2many(
        'work.order.operation.line', 'work_order_id',
        string='Maintenance Operations',
    )
    work_order_tmc_line_ids = fields.One2many(
        'work.order.tmc.line', 'work_order_id', string='Order for TMC')
    work_order_tmc_s_m_line_ids = fields.One2many(
        'work.order.tmc.supplies.material.line',
        'work_order_id',
        string='Order for TMC - Supplies Material'
    )
    check_work_order_operation_line = fields.Boolean(default=False, compute='_compute_check_operation')

    maintenance_request_count = fields.Integer(
        string='Maintenance request', compute='_compute_maintenance_request_count')
    stage = fields.Selection(
        selection=[
            ('new', 'New'),
            ('formed', 'Formed'),
            ('actuation', 'Actuation'),
            ('done', 'Done'),
            ('cancel', 'Cancel')
        ],
        default='new', tracking=True,
    )
    formed_datetime = fields.Datetime()
    done_datetime = fields.Datetime()
    is_editable_work_order = fields.Boolean()
    work_order_number = fields.Char(readonly=True)
    # is_editable_work_order = fields.Boolean()
    equipment_indicators_line_ids = fields.One2many('equipment.indicators.line', 'work_order_id')
    execution_date = fields.Date()
    notes = fields.Html()

    @api.depends('work_order_operation_line_ids.department_ids')
    def _compute_department_ids(self):
        for rec in self:
            rec.department_ids = rec.work_order_operation_line_ids.department_ids

    @api.depends('work_order_operation_line_ids.department_ids')
    def _compute_exec_department_id(self):
        for rec in self:
            departments = rec.work_order_operation_line_ids.department_ids
            if departments:
                rec.exec_department_id = departments[0]

    @api.depends('maintenance_team_id.employee_ids', 'department_ids')
    def _compute_employee_ids_domain(self):
        for rec in self:
            if rec.maintenance_team_id:
                rec.employee_ids_domain = [('id', 'in', rec.maintenance_team_id.employee_ids.ids)]
            else:
                rec.employee_ids_domain = [('department_id', '=', rec.department_ids.ids)]

    @api.depends('maintenance_request_id')
    def _compute_maintenance_request_count(self):
        for rec in self:
            rec.maintenance_request_count = (
                1 if rec.maintenance_request_id else 0
            )

    @api.depends('department_ids')
    def _compute_work_order_employee(self):
        for rec in self:
            employee_domain = []

            if rec.department_ids:
                employee_domain = [(
                    'department_id',
                    'in',
                    rec.department_ids.ids
                )]
            elif rec.contractor_id:
                employee_domain = [('department_id.hd_alias', '!=', False)]

            employee = self.env['hr.employee.public'].search(employee_domain)
            rec.domain_work_order_employee_ids = employee

    def _compute_work_order_admitting_to_work(self):
        for rec in self:
            employee_domain = []

            if rec.company_id:
                employee_domain = [(
                    'company_id',
                    '=',
                    rec.company_id.id
                )]

            employee = self.env['hr.employee.public'].search(employee_domain)
            rec.domain_work_order_admitting_to_work_ids = employee

    def view_maintenance_request(self):
        self.ensure_one()
        if self.maintenance_request_id:
            return {
                "type": "ir.actions.act_window",
                "res_model": "maintenance.request",
                "res_id": self.maintenance_request_id.id,
                "domain": [('id', 'in', self.maintenance_request_id.ids)],
                "name": _("Maintenance request"),
                'view_mode': 'form',
                "context": self.env.context
            }
        return None

    @api.depends('work_order_operation_line_ids')
    def _compute_check_operation(self):
        for rec in self:
            rec.check_work_order_operation_line = False
            if rec.work_order_operation_line_ids:
                rec.check_work_order_operation_line = True

    @api.onchange('employee_ids')
    def _onchange_employee_ids(self):
        for rec in self:
            if rec.employee_ids:
                rec.employee_id = rec.employee_ids[0]
            else:
                rec.employee_id = None

    def add_equipment_indicators_line(self):
        self.sudo().equipment_indicators_line_ids.unlink()
        if self.sudo().equipment_id:
            equipment_indicators_line_ids = (
                self.sudo().env['equipment.indicators.line']
            )
            for equipment in (
                self.sudo().equipment_id.equipment_indicators_line_ids
            ):
                equipment_indicators_line_ids += (
                    self.sudo().env['equipment.indicators.line']
                    .sudo().create({
                        'work_order_id': self.sudo().id,
                        'equipment_indicators_line_id': equipment.id,
                        'measurable_indicator_id':
                            equipment.measurable_indicator_id.id
                            if equipment.measurable_indicator_id
                            else False,
                        'current_value': equipment.current_value,
                        'measurable_indicator_uom_id':
                            equipment.measurable_indicator_uom_id.id
                            if equipment.measurable_indicator_uom_id
                            else False,
                    })
                )

    def create_sub_request(self):
        return self.maintenance_request_id.create_sub_request()

    def action_formed(self):
        for rec in self:
            # if rec.work_order_operation_line_ids and not all(
            #         (line.need_contractor or line.employee_ids)
            #         for line in rec.work_order_operation_line_ids):
            #     raise ValidationError(
            #         _("The 'Executives' field in operations is required."))

            if rec.stage == 'new':
                if rec.maintenance_request_id:
                    if rec.maintenance_request_id.stage_id == self.env.ref(
                            'hlibodar_data.planned'):
                        rec.maintenance_request_id.update({
                            'stage_id': self.env.ref('hlibodar_data.in_work'),
                        })
                rec.stage = 'formed'
                rec.formed_datetime = fields.Datetime.now()

    def action_actuation(self):
        self.ensure_one()
        # if self.execution_date > fields.Date.today():
        #     raise UserError(_(
        #         "You cannot actuate the work order with a future execution date."
        #     ))
        if self.stage == 'formed':
            self.stage = 'actuation'

    # def action_actuate_work_order(self):
    #     for rec in self:
    #         if rec.stage == 'actuation':
    #             rec.is_editable_work_order = True

    def action_done(self):
        self.ensure_one()
        error_msg = []
        if self.stage == 'actuation':
            all_tmc_lines_filled = (
                self.work_order_tmc_line_ids.mapped('actual_used')
            )
            all_s_m_tmc_lines_filled = (
                self.work_order_tmc_s_m_line_ids.mapped('actual_used')
            )
            if (not all(all_tmc_lines_filled)
                    or not all(all_s_m_tmc_lines_filled)):
                error_msg.append(_(
                    'For some TMCs, the amount actually spent has not been '
                    'filled, in which case the responsible person '
                    'must return the full amount to the warehouse.'
                ))
            all_o_lines_filled_done = (
                self.work_order_operation_line_ids.mapped('is_done')
            )
            if not all(all_o_lines_filled_done):
                error_msg.append(_(
                    'Some operations are not marked as completed, '
                    'in which case these operations will be transferred '
                    'to the next work order.'
                ))
            if any(x == 0 for x in self.work_order_operation_line_ids.filtered(
                    lambda line: line.is_done and line.need_contractor).mapped('actual_cost_works')):
                raise ValidationError(_('You should set actual cost works.'))
            if error_msg:
                error_msg.append(_(
                    "Would you like to finish actuation anyway?"
                ))
                text = '\n'.join(error_msg)

                view_id = self.env.ref(
                    'hlibodar_custom_confirmation_popup.view_crmium_custom_confirm_wizard',  # noqa: E501
                    raise_if_not_found=False
                )

                model_record = self.env['ir.model'].sudo().search(
                    [('model', '=', "work.order")], limit=1,
                )

                return {
                    'name': _("Actuation Check Data"),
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
                            text,
                        'default_model_name':
                            'work.order',
                        'default_method_action':
                            'action_finish_done',
                        'default_confirm_button_label':
                            _('Confirm Action'),
                        'default_cancel_button_label':
                            _('Cancel Action'),
                        "default_work_order_id": self.id,
                    },
                }

        return self.action_finish_done()

    def action_finish_done(self):
        # self.is_editable_work_order = False
        requests_with_o_line_done = []
        for wo_line in self.work_order_operation_line_ids:
            if wo_line.is_done:
                wo_line.maintenance_operation_line_id.is_m_o_line_done = True
                wo_line.maintenance_operation_line_id.actual_duration = wo_line.actual_time
                wo_line.maintenance_operation_line_id.actual_execution_cost = wo_line.actual_cost_works
                requests_with_o_line_done.append(
                    wo_line.maintenance_request_id
                )
        for request in requests_with_o_line_done:
            request.do_operation_line_done()

        self.work_order_tmc_line_ids.calculate_real_cost()
        self.work_order_tmc_s_m_line_ids.calculate_real_cost()
        self.maintenance_request_id.calculate_actual_cost()

        self.stage = 'done'
        self.done_datetime = fields.Datetime.now()

    def action_cancel(self):
        for rec in self:
            rec.stage = 'cancel'

    def action_reset(self):
        for rec in self:
            if rec.stage == 'cancel':
                rec.stage = 'new'

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals.update({
                'name': self.env['ir.sequence'].sudo().next_by_code('work.order.sequence') or 'New',
                'work_order_number': self.env['ir.sequence'].sudo().next_by_code('work.order.act.sequence') or 'Act',
            })
        records = super().create(vals_list)
        for vals, rec in zip(vals_list, records):
            if 'maintenance_request_id' in vals:
                rec.add_equipment_indicators_line()
        return records

    def write(self, values):
        res = super(WorkOrder, self).write(values)
        if 'maintenance_request_id' in values:
            self.add_equipment_indicators_line()
        return res

    def _get_engaged_workers(self, work_order_ids):
        self.env.cr.execute("""
            SELECT he.name, SUM(COALESCE(wool.actual_time, 0))
              FROM work_order_operation_line wool
              JOIN hr_employee he ON wool.employee_id = he.id
             WHERE wool.work_order_id = ANY(%(work_order_ids)s)
             GROUP BY he.name
        """, {
            "work_order_ids": work_order_ids
        },)
        return self.env.cr.fetchall() or [("-", "-")]

    @api.model
    def get_views(self, views, options=None):
        """
        Make default print buttons invisible. Use custom ones instead.
        """
        res = super().get_views(views, options)
        for view in ['form', 'list']:
            if res['views'].get(view, {}) and res['views'].get(view, {}).get('toolbar').get('print', []):
                res['views'].get(view, {}).get('toolbar').get('print', []).clear()
        return res
