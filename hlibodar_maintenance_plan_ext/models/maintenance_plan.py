# Copyright 2017 Camptocamp SA
# Copyright 2019-20 ForgeFlow S.L. (https://www.forgeflow.com)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

import logging

from dateutil.relativedelta import relativedelta

from odoo import Command, SUPERUSER_ID, _, api, fields, models
from odoo.exceptions import ValidationError

INTERVAL_STEPS = {
    "day": 1,
    "week": 7,
    "month": 30,
    "year": 360,
}

_logger = logging.getLogger(__name__)


def hl_get_id_value(record):
    return record._origin.id if isinstance(record.id, models.NewId) else record.id


def hl_map_filter(records):
    return records.filtered(
        lambda x: x.maintenance_map_id and (
            hl_get_id_value(x.original_maintenance_plan_id) == hl_get_id_value(x.maintenance_plan_id)
        )
    )


class MaintenancePlan(models.Model):
    _inherit = "maintenance.plan"
    _order = 'maintenance_kind_sequence'

    # def _default_team_id(self):
    #     return self.equipment_id.maintenance_team_id.id or self.maintenance_team_id.id

    name = fields.Char("Description", compute='_compute_name', store=True)
    interval = fields.Integer(required=True)
    interval_step = fields.Selection(required=True, default="day")
    valid_delay_interval = fields.Integer(
        default=4,
        required=True,
        help="Specify the valid interval for the maintenance plan."
    )
    valid_delay_interval_step = fields.Selection(
        [
            ("day", "Day(s)"),
            ("week", "Week(s)"),
        ],
        required=True,
        default="day",
        help="Specify the step for the valid interval."
    )
    maintenance_map_id = fields.Many2one(
        'maintenance.map', string='Maintenance map',
    )
    maintenance_operation_line_ids = fields.One2many(
        'maintenance.operation.line', 'maintenance_plan_id',
        string='Maintenance operations',
    )

    plan_component_line_ids = fields.One2many(
        'plan.component.line', 'maintenance_plan_id', 'Components', readonly=False, copy=True)
    plan_component_lines_product_bl_domain = fields.One2many(
        'product.product', compute='_compute_plan_component_lines_product_bl_domain',
    )
    plan_supplies_material_line_ids = fields.One2many(
        'plan.supplies.material.line', 'maintenance_plan_id', 'Supplies and Material', readonly=False, copy=True)
    plan_materials_lines_product_bl_domain = fields.One2many(
        'product.product', compute='_compute_plan_materials_lines_product_bl_domain',
    )
    plan_tools_eqp_line_ids = fields.One2many(
        'plan.tools.equipment.line', 'maintenance_plan_id', 'Tools and Equipment', copy=True)

    department_ids = fields.Many2many(
        'hr.department', string="Departments Involved",
        compute='_compute_department_ids', store=True,
        domain="[('company_id', '=', company_id), "
               "('hd_used_in_maintenance', '=', True)]",
    )
    is_involvement_of_contractors = fields.Boolean(
        string="Involvement of contractors",
        compute='_compute_is_involvement_of_contractors', store=True,
    )
    start_maintenance_date = fields.Date(
        default=False,
        help="Date from which the maintenance will we active",
        compute="_compute_start_maintenance_date",
        store=True,
        readonly=False,
        required=True,
    )
    measurable_indicators_rule_ids = fields.One2many(
        "measurable.indicators.rule", "maintenance_plan_id",
        string="Measurable Indicator Rules",
    )
    start_schedule_date = fields.Date()
    end_schedule_date = fields.Date(
        readonly=True, compute="_compute_end_schedule_date", store=True,
    )
    last_request_date = fields.Date(
        readonly=True, compute='_compute_last_request_date', store=True,
    )
    duration = fields.Float()
    maintenance_kind_id = fields.Many2one(
        string="Maintenance Kind",
        comodel_name="maintenance.kind",
        ondelete="restrict",
        required=True,
    )
    maintenance_kind_sequence = fields.Integer(
        related='maintenance_kind_id.sequence', store=True,
    )
    equipment_id = fields.Many2one(
        string="Equipment",
        comodel_name="maintenance.equipment",
        ondelete="cascade",
        required=True,
    )
    maintenance_team_id = fields.Many2one(
        default=lambda self: False, check_company=True,
    )

    interval_ratio = fields.Float(
        compute="_compute_interval_ratio"
    )
    # domain for higher_plan_ids should be here for correct work - higher plan should be always 1
    lower_plan_id = fields.Many2one(
        'maintenance.plan',
        domain="[('id', '!=', id), ('equipment_id', '=', equipment_id), ('higher_plan_ids', '=', False)]",
    )
    higher_plan_ids = fields.One2many(
        'maintenance.plan',
        'lower_plan_id',
        domain="[('id', '!=', id), ('equipment_id', '=', equipment_id), ('lower_plan_id', '=', False)]",
    )

    @api.depends('equipment_id.name', 'maintenance_kind_id')
    def _compute_name(self):
        for rec in self:
            if rec.equipment_id and rec.maintenance_kind_id:
                rec.name = '{} {}'.format(rec.maintenance_kind_id.name, rec.equipment_id.name)
            else:
                rec.name = None

    @api.constrains('higher_plan_ids')
    def _change_higher_plan_ids(self):
        if self.higher_plan_ids and len(self.higher_plan_ids) > 1:
            raise ValidationError(_("Higher plan should be only 1"))

    @api.constrains('interval_step')
    def _check_interval_step(self):
        for record in self:
            if ((record.maintenance_kind_id.lower_kind_id or record.maintenance_kind_id.higher_kind_ids)
                    and record.interval_step not in ['day', 'week']):
                raise ValidationError(_("Invalid interval step, it should be day or week"))

    @api.constrains('valid_delay_interval', 'valid_delay_interval_step', 'interval', 'interval_step')
    def _check_valid_delay_interval(self):
        for record in self:

            if record.interval <= 0:
                raise ValidationError(_("Interval must be greater to zero."))

            if record.valid_delay_interval < 0:
                raise ValidationError(_("Valid delay interval must be greater than or equal to zero."))

            if (record.valid_delay_interval * INTERVAL_STEPS.get(record.valid_delay_interval_step)
                    > record.interval * INTERVAL_STEPS.get(record.interval_step)):
                raise ValidationError(_(
                    "Valid delay interval * valid delay interval step "
                    "must be less than interval * interval step."
                ))

    def update_original_plans(self):
        all_lines = self.env['maintenance.operation.line'].search([
            ('maintenance_plan_id', '=', self.id)
        ])
        all_lines.write({
            'original_maintenance_plan_id': self.id,
        })

    ######################################
    #             HIERARCHY              #
    ######################################

    def get_default_lower_plan_id(self):
        self.ensure_one()
        lower_kind_id = self.maintenance_kind_id.lower_kind_id
        if lower_kind_id:
            equipment_id = hl_get_id_value(self.equipment_id)
            maintenance_kind_id = lower_kind_id.id
            plan_id = hl_get_id_value(self)
            return self.env['maintenance.plan'].search([
                ('equipment_id', '=', equipment_id),
                ('maintenance_kind_id', '=', maintenance_kind_id),
                ('id', '!=', plan_id)
            ], limit=1)
        return False

    def get_default_higher_plan_ids(self):
        higher_kind_id = self.maintenance_kind_id.higher_kind_ids[0] \
            if self.maintenance_kind_id.higher_kind_ids else False
        if higher_kind_id:
            equipment_id = hl_get_id_value(self.equipment_id)
            return self.env['maintenance.plan'].search([
                ('equipment_id', '=', equipment_id),
                ('maintenance_kind_id', '=', higher_kind_id.id)
            ], limit=1)
        return []

    @api.onchange('maintenance_kind_id')
    def onchange_kind_id(self):
        plan_with_such_kind_exists = self.env['maintenance.plan'].search([
            ('equipment_id', '=', self.equipment_id.id),
            ('maintenance_kind_id', '=', self.maintenance_kind_id.id),
        ])
        if plan_with_such_kind_exists:
            raise ValidationError(_('Maintenance Kind with such equipment already exists'))

        self.lower_plan_id = self.get_default_lower_plan_id()
        self.prepare_maintenance_operation_lines_for_hierarchy()
        self.prepare_component_lines_for_hierarchy()
        self.prepare_supplies_material_lines_for_hierarchy()
        higher_plan = self.get_default_higher_plan_ids()
        if higher_plan:
            self.higher_plan_ids = [(6, 0, [higher_plan.id])]

    @api.onchange('lower_plan_id')
    def _onchange_lower_plan_id(self):
        self.prepare_maintenance_operation_lines_for_hierarchy()
        self.prepare_component_lines_for_hierarchy()
        self.prepare_supplies_material_lines_for_hierarchy()

    def prepare_maintenance_operation_lines_for_hierarchy(self):
        operation_lines = []
        no_original_operation_lines = (
            self.maintenance_operation_line_ids.filtered(
                lambda line: hl_get_id_value(line.original_maintenance_plan_id)
                != hl_get_id_value(self)
            )
        )

        if no_original_operation_lines:
            operation_lines += [
                (2, line.id) for line in no_original_operation_lines
            ]

        if self.lower_plan_id:
            operation_lines += self.prepare_m_o_line_operation()

        if operation_lines:
            self.maintenance_operation_line_ids = operation_lines

    def prepare_component_lines_for_hierarchy(self):
        component_lines = []

        if self.plan_component_line_ids:
            component_lines += [
                (2, line.id) for line in self.plan_component_line_ids.filtered(
                    lambda line: hl_get_id_value(line.original_maintenance_plan_id) != hl_get_id_value(self)
                )
            ]

        if self.lower_plan_id:
            component_lines += self.prepare_component_line_operation()

        if component_lines:
            self.plan_component_line_ids = component_lines

    def prepare_supplies_material_lines_for_hierarchy(self):
        material_lines = []
        if self.plan_supplies_material_line_ids:
            material_lines += [
                (2, line.id) for line in self.plan_supplies_material_line_ids.filtered(
                    lambda line: hl_get_id_value(line.original_maintenance_plan_id) != hl_get_id_value(self)
                )
            ]

        if self.lower_plan_id:
            material_lines += self.prepare_supplies_material_line_operation()

        if material_lines:
            self.plan_supplies_material_line_ids = material_lines

    def prepare_m_o_line_operation(self):
        lines = self.lower_plan_id.maintenance_operation_line_ids

        return [(0, 0, {
            'operation_id': line.operation_id.id,
            'maintenance_map_id': line.maintenance_map_id.id,
            'is_from_maintenance_map': line.is_from_maintenance_map,
            'department_id': line.department_id.id,
            'need_contractor': line.need_contractor,
            'product_id': line.product_id.id,
            'duration': line.duration,
            'contractor_id': line.contractor_id.id,
            'planned_execution_cost': line.planned_execution_cost,
            'original_maintenance_plan_id': line.original_maintenance_plan_id.id,
            'original_operation_line_id': hl_get_id_value(line),
        }) for line in lines]

    def prepare_component_line_operation(self):
        lines = self.lower_plan_id.plan_component_line_ids.filtered(
            lambda line: not line.operation_id)
        return [(0, 0, {
            'maintenance_map_id': line.maintenance_map_id.id,
            # 'maintenance_plan_id': line.maintenance_plan_id.id,
            'maintenance_kind_id': line.maintenance_kind_id.id,
            'maintenance_equipment_id': line.maintenance_equipment_id.id,
            'product_categ_id': line.product_categ_id.id,
            'product_id': line.product_id.id,
            'quantity': line.quantity,
            'product_uom': line.product_uom.id,
            'planned_cost': line.planned_cost,
            'original_maintenance_plan_id': line.original_maintenance_plan_id.id,
            'original_line_id': hl_get_id_value(line)

            }) for line in lines
        ]

    def prepare_supplies_material_line_operation(self):
        lines = self.lower_plan_id.plan_supplies_material_line_ids.filtered(
            lambda line: not line.operation_id)
        return [(0, 0, {
            'maintenance_map_id': line.maintenance_map_id.id,
            # 'maintenance_plan_id': line.maintenance_plan_id.id,
            'maintenance_kind_id': line.maintenance_kind_id.id,
            'maintenance_equipment_id': line.maintenance_equipment_id.id,
            'product_categ_id': line.product_categ_id.id,
            'product_id': line.product_id.id,
            'quantity': line.quantity,
            'product_uom': line.product_uom.id,
            'planned_cost': line.planned_cost,
            'original_maintenance_plan_id': line.original_maintenance_plan_id.id,
            'original_line_id': hl_get_id_value(line)
        }) for line in lines]

    ######################################
    #           HIERARCHY END            #
    ######################################

    ######################################
    #           INTERVAL RATIO           #
    ######################################

    @api.depends('interval', 'interval_step', 'lower_plan_id.interval', 'lower_plan_id.interval_step')
    def _compute_interval_ratio(self):
        for rec in self:
            lower = rec.lower_plan_id
            if lower.interval:
                rec.interval_ratio = (
                        (rec.interval*INTERVAL_STEPS.get(rec.interval_step))
                        /
                        (lower.interval*INTERVAL_STEPS.get(lower.interval_step))
                )
            else:
                rec.interval_ratio = None

    @api.constrains('lower_plan_id', 'interval', 'interval_step')
    def _check_lower_plan_interval(self):
        if self.env.context.get('disable_plan_interval_constraint'):
            return
        for rec in self:
            rec._check_intervals(
                interval=rec.interval,
                step=rec.interval_step,
                lower_plan=rec.lower_plan_id,
            )
            if rec.higher_plan_ids:
                higher_plan = rec.higher_plan_ids[-1]
                higher_plan._check_intervals(
                    interval=higher_plan.interval,
                    step=higher_plan.interval_step,
                    lower_plan=rec
                )

    def _check_intervals(self, interval, step, lower_plan):
        self.ensure_one()
        if lower_plan and self.lower_plan_id.interval != 0:
            current_interval = interval * INTERVAL_STEPS.get(step)
            lower_interval = lower_plan.interval * INTERVAL_STEPS.get(lower_plan.interval_step)
            if current_interval % lower_interval != 0:
                raise ValidationError(
                    _("The intervals in the related maintenance tasks are not multiples. \n\n"
                      "(id=%(plan1_id)s) %(plan1_name)s,\n(id=%(plan2_id)s) %(plan2_name)s") % {
                        'plan1_id': lower_plan.id,
                        'plan1_name': lower_plan.name,
                        'plan2_id': self.id,
                        'plan2_name': self.name,
                    }
                )

    ######################################
    #        INTERVAL RATIO END          #
    ######################################

    ######################################
    #          MAINTENANCE MAP           #
    ######################################
    @api.onchange('maintenance_map_id')
    def _onchange_maintenance_map_id(self):
        self.prepare_operation_lines_for_map()
        self.hl_update_tmc_lines_for_map()
        self.maintenance_operation_line_ids.hl_process_update_operation_lines()

    def hl_update_tmc_lines_for_map(self):
        self.plan_supplies_material_line_ids = self.prepare_tmc_lines_for_map(
            plan_field='plan_supplies_material_line_ids',
            map_field='supplies_material_ids',
        )
        self.plan_component_line_ids = self.prepare_tmc_lines_for_map(
            plan_field='plan_component_line_ids',
            map_field='component_ids',
        )

    def prepare_operation_lines_for_map(self):
        operation_lines = []

        if self.maintenance_operation_line_ids:
            operation_lines += [(2, line.id) for line in hl_map_filter(self.maintenance_operation_line_ids)]

        if self.maintenance_map_id:
            operation_lines += self.hl_operation_line_create_command(
                lines=self.maintenance_map_id.operation_ids,
                map_id=self.maintenance_map_id.id
            )

        if operation_lines:
            self.maintenance_operation_line_ids = operation_lines

    def prepare_tmc_lines_for_map(self, plan_field, map_field):
        material_lines = []

        if self[plan_field]:
            material_lines += [(2, line.id) for line in hl_map_filter(self[plan_field])]

        if self.maintenance_map_id:
            material_lines += self.hl_tmc_line_create_command(
                lines=self.maintenance_map_id[map_field].filtered(lambda line: not line.operation_id),
                map_id=self.maintenance_map_id.id
            )

        return material_lines

        # if material_lines:
        #     self[plan_field] = material_lines

    def hl_operation_line_create_command(self, lines, map_id):
        self.ensure_one()
        return [(0, 0, {
            'operation_id': line.id,
            'maintenance_map_id': map_id,
            'is_from_maintenance_map': True,
            'duration': line.duration,
            'original_maintenance_plan_id': hl_get_id_value(self),
        }) for line in lines]

    def hl_tmc_line_create_command(self, lines, map_id):
        self.ensure_one()
        return [(0, 0, {
            'maintenance_map_id': map_id,
            'original_maintenance_plan_id': hl_get_id_value(self),
            'maintenance_equipment_id': self.equipment_id.id,
            'maintenance_kind_id': self.maintenance_kind_id.id,
            'product_categ_id': line.product_categ_id.id,
            'product_id': line.product_id.id,
            'quantity': line.quantity,
            'product_uom': line.product_uom.id,
        }) for line in lines]

    ######################################
    #         MAINTENANCE MAP END        #
    ######################################

    ######################################
    #           UPDATE METHODS           #
    ######################################

    @api.constrains('maintenance_operation_line_ids')
    def hl_update_lines_hierarchy_on_higher_plans(self):
        if not self.env.context.get('hl_constrains'):
            _logger.debug('HL_update_lines_hierarchy_on_higher_plans %s', self.id)
            plan = self
            while plan.higher_plan_ids:
                plan = plan.higher_plan_ids[-1]
                plan.with_context(hl_constrains=True).hl_update_lines_from_lower_plan()

    @api.constrains('plan_component_line_ids', 'plan_supplies_material_line_ids', 'plan_tools_eqp_line_ids')
    def hl_update_from_my_own_tmc_lines(self):
        if not self.env.context.get('hl_constrains'):
            _logger.debug('hl_update_from_my_own_tmc_lines %s', self.id)
            # if self.maintenance_plan_id and self.maintenance_plan_id == self.original_maintenance_plan_id:
            self.hl_update_lines_hierarchy_on_higher_plans()

    def hl_update_lines_from_lower_plan(self):
        self.ensure_one()
        _logger.debug(">>>>>>>> hl_update_lines_from_lower_plan %s", self.id)
        self._onchange_lower_plan_id()
        self.maintenance_operation_line_ids.filtered(
            lambda x: x.maintenance_plan_id != x.original_maintenance_plan_id
        ).hl_process_update_tmc()

    def hl_update_lines_from_map(self):
        self.ensure_one()
        # TODO: this method drop and rewrite
        # operation_lines with default values
        # --------------------------------
        self._onchange_maintenance_map_id()
        # --------------------------------
        self.hl_update_tmc_lines_for_map()
        self.maintenance_operation_line_ids.filtered(
            lambda x: x.maintenance_plan_id == x.original_maintenance_plan_id and x.is_from_maintenance_map
        ).hl_process_update_tmc()

    ######################################
    #         UPDATE METHODS END         #
    ######################################

    def button_update_from_lower_plan(self):
        self.ensure_one()
        self._onchange_lower_plan_id()

    def button_rewrite_from_map(self):
        self.ensure_one()
        self._onchange_maintenance_map_id()

    def button_update_from_map(self):
        self.ensure_one()
        self.hl_update_tmc_lines_for_map()
        self.maintenance_operation_line_ids.filtered(
            lambda x: x.maintenance_plan_id == x.original_maintenance_plan_id and x.is_from_maintenance_map
        ).hl_process_update_tmc()

    def button_update_from_operations_myself(self):
        self.ensure_one()
        self.maintenance_operation_line_ids.filtered(
            lambda x: x.maintenance_plan_id != x.original_maintenance_plan_id
        ).hl_process_update_tmc()

    def button_update_from_operations_not_myself(self):
        self.ensure_one()
        self.maintenance_operation_line_ids.filtered(
            lambda x: x.maintenance_plan_id != x.original_maintenance_plan_id
        ).hl_process_update_tmc()

    def button_update_from_operations(self):
        self.ensure_one()
        self.maintenance_operation_line_ids.hl_process_update_tmc()

    @api.depends('equipment_id')
    def _compute_start_maintenance_date(self):
        for plan in self:
            start_date = None
            if plan.equipment_id:
                plan_with_same_equip = self.search(
                    [('equipment_id', '=', plan.equipment_id.id)],
                    order='next_maintenance_date desc', limit=1,
                )
                if plan_with_same_equip:
                    start_date = (
                        plan_with_same_equip.next_maintenance_date
                    )
            plan.start_maintenance_date = start_date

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

    # @api.depends(
    #     'maintenance_map_id', 'maintenance_map_id.component_ids',
    #     'maintenance_operation_line_ids.operation_id.component_ids',
    # )
    # def _compute_plan_component_line_ids(self):
    #     for rec in self:
    #         rec.plan_component_line_ids = (
    #             self.env['plan.component.line'].recompute_components_lines(
    #                 rec.plan_component_line_ids, rec.maintenance_operation_line_ids,
    #                 rec.maintenance_map_id,
    #             ))

    # @api.depends(
    #     'maintenance_map_id', 'maintenance_map_id.supplies_material_ids',
    #     'maintenance_operation_line_ids.operation_id.supplies_material_ids',
    # )
    # def _compute_plan_supplies_material_line_ids(self):
    #     for rec in self:
    #         rec.plan_supplies_material_line_ids = (
    #             self.env['plan.supplies.material.line'].recompute_supplies_materials_lines(
    #                 rec.plan_supplies_material_line_ids, rec.maintenance_operation_line_ids,
    #                 rec.maintenance_map_id,
    #             ))

    # @api.depends('maintenance_operation_line_ids.operation_id.tools_equipment_ids')
    # def _compute_plan_tools_eqp_line_ids(self):
    #     for rec in self:
    #         rec.plan_tools_eqp_line_ids = (
    #             self.env['plan.tools.equipment.line'].recompute_tools_equipments_lines(
    #                 rec.maintenance_operation_line_ids,
    #                 rec.plan_tools_eqp_line_ids, 'maintenance.plan',
    #             ))

    @api.depends('maintenance_operation_line_ids.department_id')
    def _compute_department_ids(self):
        for rec in self:
            rec.department_ids = [Command.set(
                rec.maintenance_operation_line_ids.department_id.mapped('id')
            )]

    @api.depends('maintenance_operation_line_ids.need_contractor')
    def _compute_is_involvement_of_contractors(self):
        for rec in self:
            rec.is_involvement_of_contractors = bool(
                rec.maintenance_operation_line_ids
                .filtered(lambda x: x.need_contractor)
            )

    @api.depends(
        "interval",
        "interval_step",
        "start_maintenance_date",
        "maintenance_ids.request_date",
        "maintenance_ids.close_date",
    )
    def _compute_next_maintenance(self):
        for plan in self.filtered(lambda x: x.interval > 0):
            interval_timedelta = plan.get_relativedelta(
                plan.interval, plan.interval_step
            )
            next_maintenance_todo = self.env["maintenance.request"].search(
                [
                    ("maintenance_plan_id", "=", plan.id),
                    ("stage_id.done", "!=", True),
                    ("close_date", "=", False),
                    ("request_date", ">=",
                     plan.start_schedule_date or plan.start_maintenance_date),
                ],
                order="request_date asc",
                limit=1,
            )

            if next_maintenance_todo:
                plan.next_maintenance_date = next_maintenance_todo.request_date
            else:
                last_maintenance_done = self.env["maintenance.request"].search(
                    [
                        ("maintenance_plan_id", "=", plan.id),
                        # ("request_date", ">=", plan.start_maintenance_date),
                    ],
                    order="request_date desc",
                    limit=1,
                )
                if last_maintenance_done:
                    plan.next_maintenance_date = (
                        last_maintenance_done.request_date + interval_timedelta
                    )
                else:
                    next_date = plan.start_maintenance_date
                    if next_date:
                        while next_date < fields.Date.today():
                            next_date = next_date + interval_timedelta
                    plan.next_maintenance_date = next_date

    @api.depends('start_schedule_date', 'maintenance_plan_horizon')
    def _compute_end_schedule_date(self):
        m_plan_model = self.env['maintenance.plan'].with_user(SUPERUSER_ID)
        for rec in self:
            if rec.start_schedule_date and rec.maintenance_plan_horizon:
                rec.end_schedule_date = (
                    rec.start_schedule_date +
                    m_plan_model.get_relativedelta(
                        rec.maintenance_plan_horizon,
                        rec.planning_step or "year",
                        exclude_last_day=True,
                    )
                )
            else:
                rec.end_schedule_date = False

    @api.depends('maintenance_ids.request_date')
    def _compute_last_request_date(self):
        for rec in self:
            if rec.maintenance_ids:
                rec.last_request_date = max(
                    rec.maintenance_ids.mapped('request_date')
                )
            else:
                rec.last_request_date = None

    # @api.depends('maintenance_map_id.duration')
    # def _compute_duration(self):
    #     for rec in self:
    #         if rec.maintenance_map_id:
    #             rec.duration = rec.maintenance_map_id.duration
    #         else:
    #             rec.duration = 0

    # TODO: recomment this
    # @api.constrains('maintenance_operation_line_ids')
    # def _check_operation_line_ids(self):
    #     for record in self:
    #         if len(record.maintenance_operation_line_ids) < 1:
    #             raise ValidationError(_("One operation line is required."))

    @api.onchange('equipment_id')
    def _onchange_equipment_id(self):
        for plan in self:
            if self.equipment_id:
                plan.company_id = plan.equipment_id.company_id.id
                plan.maintenance_team_id = plan.equipment_id.maintenance_team_id

    @api.model_create_multi
    def create(self, vals_list):
        types = {}
        for vals in vals_list:
            if 'maintenance_operation_line_ids' not in vals:
                raise ValidationError(_("One operation line is required."))

            types[vals.get('maintenance_kind_id')] = vals.get('interval')

        for kind_id, interval in types.items():
            kind = self.env['maintenance.kind'].browse(kind_id)
            if kind:
                lower_kind_id = kind.lower_kind_id.id
                if lower_kind_id and lower_kind_id in types:
                    interval_lower = types[lower_kind_id]
                    if interval_lower and interval % interval_lower != 0:
                        raise ValidationError(
                            _(
                                "The maintenance interval must be a multiple of the lower maintenance interval."
                            )
                        )

        records = super(MaintenancePlan, self).create(vals_list)

        for record in records:
            if record.higher_plan_ids:
                higher_plan = record.higher_plan_ids[0] if record.higher_plan_ids else False
                higher_plan._onchange_lower_plan_id()

        return records

    def action_refresh_materials_tmc_in_future_requests(self):
        self.ensure_one()
        plans = self | self._get_higher_plans()
        for plan in plans:
            requests = plan.maintenance_ids.filtered(
                lambda x: (x.stage_id == self.env.ref('hlibodar_data.planned')
                           and not x.work_order_ids))
            for req in requests:
                req.plan_component_line_ids = [
                    Command.delete(co_line.id)
                    for co_line in req.plan_component_line_ids
                ]
                req.plan_component_line_ids = [
                    Command.create({**co_line.copy_data()[0], 'maintenance_plan_id': False})
                    for co_line in plan.plan_component_line_ids
                ]

                req.plan_supplies_material_line_ids = [
                    Command.delete(sm_line.id)
                    for sm_line in req.plan_supplies_material_line_ids
                ]
                req.plan_supplies_material_line_ids = [
                    Command.create({**sm_line.copy_data()[0], 'maintenance_plan_id': False})
                    for sm_line in plan.plan_supplies_material_line_ids
                ]

    def action_refresh_operations_in_future_requests(self):
        self.ensure_one()
        plans = self | self._get_higher_plans()
        for plan in plans:
            requests = plan.maintenance_ids.filtered(
                lambda x: (x.stage_id == self.env.ref('hlibodar_data.planned')
                           and not x.work_order_ids))
            for req in requests:
                req.maintenance_operation_line_ids = [
                    Command.delete(op_line.id)
                    for op_line in req.maintenance_operation_line_ids
                ]
                req.maintenance_operation_line_ids = [
                    Command.create(op_line.copy_data()[0])
                    for op_line in plan.maintenance_operation_line_ids
                ]

    def button_manual_request_generation(self):
        """Rewrite method for generating manually the maintenance requests."""
        vals_list = []
        for plan in self:
            equipment = plan.equipment_id
            vals_list += equipment._create_new_request(plan)
        return (
            self.env['maintenance.request']
            .with_user(SUPERUSER_ID)
            .with_context(
                mail_create_nolog=True,
                # mail_create_nosubscribe=True,
                mail_auto_subscribe_no_notify=True,
                mail_activity_quick_update=True,
            )
            .create(vals_list)
        )

    def action_open_plan_form_view(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': self._name,
            'res_id': self.id,
            'target': 'current',
        }

    def _get_higher_plans(self):
        self.ensure_one()
        res = self.env[self._name]
        plan = self
        while plan.higher_plan_ids:
            plan = plan.higher_plan_ids[-1]
            res |= plan
        return res

    def get_relativedelta(self, interval, step, exclude_last_day=False):
        result = None
        extra_days_delta = - int(exclude_last_day)
        if step == "day":
            result = relativedelta(days=interval + extra_days_delta)
        elif step == "week":
            result = relativedelta(weeks=interval, days=extra_days_delta)
        elif step == "month":
            result = relativedelta(months=interval, days=extra_days_delta)
        elif step == "year":
            result = relativedelta(years=interval, days=extra_days_delta)
        return result
