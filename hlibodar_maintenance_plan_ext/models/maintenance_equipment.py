from odoo import api, fields, models, Command, _
from odoo.exceptions import UserError


class MaintenanceEquipment(models.Model):
    _inherit = "maintenance.equipment"

    maintenance_plan_ids = fields.One2many(context={'active_test': False})
    department_ids = fields.Many2many(
        compute="_compute_departments_from_plans", store=True,
    )
    contractor_ids = fields.Many2many(
        compute='_compute_contractors_from_requests', store=True,
    )
    plan_component_line_ids = fields.One2many(
        "plan.component.line", "maintenance_equipment_id",
        string="Components", compute='_compute_plan_component_line_ids',
        readonly=False, copy=True,
    )
    plan_tools_eqp_line_ids = fields.One2many(
        "plan.tools.equipment.line", "maintenance_equipment_id",
        string="Tools and Equipment", copy=True,
    )
    plan_supplies_material_line_ids = fields.One2many(
        "plan.supplies.material.line", "maintenance_equipment_id",
        string="Supplies and Materials", compute='_compute_plan_supplies_material_line_ids',
        readonly=False, copy=True,
    )

    @api.depends('maintenance_plan_ids')
    def _compute_departments_from_plans(self):
        for rec in self:
            rec.department_ids = [Command.set(
                rec.maintenance_plan_ids.department_ids.mapped('id')
            )]

    @api.depends('maintenance_request_ids')
    def _compute_contractors_from_requests(self):
        for rec in self:
            rec.contractor_ids = [Command.set(
                rec.maintenance_request_ids
                .maintenance_operation_line_ids
                .filtered(lambda x: x.need_contractor)
                .contractor_id.mapped('id')
            )]
            rec.is_involvement_of_contractors = bool(rec.contractor_ids)

    @api.depends('maintenance_plan_ids.plan_component_line_ids')
    def _compute_plan_component_line_ids(self):
        for rec in self:
            rec.plan_component_line_ids = (
                self.env['plan.component.line']
                .search([('maintenance_equipment_id', '=', rec.id)])
                .filtered(lambda x: x.original_maintenance_plan_id == x.maintenance_plan_id)
            )

    @api.depends('maintenance_plan_ids.plan_supplies_material_line_ids')
    def _compute_plan_supplies_material_line_ids(self):
        for rec in self:
            rec.plan_supplies_material_line_ids = (
                self.env['plan.supplies.material.line']
                .search([('maintenance_equipment_id', '=', rec.id)])
                .filtered(lambda x: x.original_maintenance_plan_id == x.maintenance_plan_id)
            )

    @api.constrains('plan_component_line_ids', 'plan_supplies_material_line_ids')
    def hl_update_from_my_own_tmc_lines(self):
        if not self.env.context.get('hl_constrains'):
            lowest_plan = self.maintenance_plan_ids.filtered(lambda x: not x.lower_plan_id)[0]
            lowest_plan.hl_update_lines_hierarchy_on_higher_plans()

    def write(self, vals):
        context = dict(self.env.context)
        if 'disable_plan_interval_constraint' not in context:
            context['disable_plan_interval_constraint'] = True
            result = super().with_context(**context).write(vals)
        else:
            result = super().write(vals)
        if 'maintenance_plan_ids' in vals:
            self.maintenance_plan_ids._check_lower_plan_interval()
        return result

    def hl_lines_create_command(self, lines_from_operation):
        return [
            Command.create({
                'original_maintenance_plan_id': line.original_maintenance_plan_id.id,
                'maintenance_map_id': line.maintenance_map_id.id,
                'product_categ_id': line.product_id.categ_id.id,
                'product_id': line.product_id.id,
                'quantity': line.quantity,
                'product_uom': line.product_uom.id
            })
            for line in lines_from_operation
        ]

    def _prepare_request_from_plan(
        self, maintenance_plan, next_maintenance_date
    ):
        self.ensure_one()
        data = super()._prepare_request_from_plan(
            maintenance_plan, next_maintenance_date
        )
        data['maintenance_operation_line_ids'] = [
            Command.create(operation.copy_data()[0])
            for operation in maintenance_plan.maintenance_operation_line_ids
        ]

        data['plan_component_line_ids'] = self.hl_lines_create_command(
            maintenance_plan.plan_component_line_ids.filtered(lambda x: not x.maintenance_operation_line_id)
        )
        data['plan_supplies_material_line_ids'] = self.hl_lines_create_command(
            maintenance_plan.plan_supplies_material_line_ids.filtered(lambda x: not x.maintenance_operation_line_id)
        )
        data['plan_tools_eqp_line_ids'] = self.hl_lines_create_command(
            maintenance_plan.plan_tools_eqp_line_ids.filtered(lambda x: not x.maintenance_operation_line_id)
        )

        data['name'] = '{kind} | {equipment} | {date}'.format(
            kind=maintenance_plan.maintenance_kind_id.name or '[NO KIND]',
            equipment=maintenance_plan.equipment_id.display_name or '[NO EQUIPMENT]',
            date=data.get('schedule_date') or '[NO DATE]'
        )

        return data

    def get_previous_request_for_plan(self, mtn_plan_id, schedule_start_date):
        return self.env["maintenance.request"].search(
            [
                ('archive', '=', False),
                ('stage_id', 'in', [
                    self.env.ref('hlibodar_data.in_work').id,
                    self.env.ref('hlibodar_data.done').id,
                ]),
                ("maintenance_plan_id", "=", mtn_plan_id),
                ("request_date", "<", schedule_start_date),
            ], order="request_date desc", limit=1,
        )

    def _replanning_from_schedule(self, mtn_plan, mps, previous_vals_list=None):
        """
        Method to create requests from maintenance.plan.schedule
        starting from needed start_maintenance_date
        """
        # Compute horizon date adding to start_maintenance_date
        # the planning horizon
        interval_timedelta = mtn_plan.get_relativedelta(
            mtn_plan.interval, mtn_plan.interval_step or "year"
        )

        previous_request = self.get_previous_request_for_plan(mtn_plan.id,  mps.start_replanning_date)
        # if previous_request:
        #     next_maintenance_date = previous_request.request_date + interval_timedelta
        #     if next_maintenance_date > mps.start_replanning_date:
        #         next_maintenance_date = mps.start_replanning_date
        # elif mtn_plan.start_maintenance_date > mps.start_replanning_date:
        #     next_maintenance_date = mtn_plan.start_maintenance_date
        # else:
        #     next_maintenance_date = mtn_plan.start_maintenance_date
        #     while next_maintenance_date < mps.start_replanning_date:
        #         next_maintenance_date = next_maintenance_date + interval_timedelta

        if previous_request:
            next_maintenance_date = previous_request.request_date + interval_timedelta
        else:
            next_maintenance_date = mtn_plan.start_maintenance_date

        while next_maintenance_date < mps.start_replanning_date:
            next_maintenance_date = next_maintenance_date + interval_timedelta

        vals_list = []

        # Create maintenance request until we reach planning horizon
        if not previous_vals_list:
            while next_maintenance_date <= mps.end_schedule_date:

                if next_maintenance_date >= mps.start_replanning_date:
                    vals_list.append(self._prepare_requests_from_plan(mtn_plan, next_maintenance_date))

                next_maintenance_date = next_maintenance_date + interval_timedelta

            # Recursive call
            higher_plan = mtn_plan.higher_plan_ids[-1] if mtn_plan.higher_plan_ids else False
            if higher_plan:
                vals_list = self._replanning_from_schedule(higher_plan, mps, vals_list)

        # we have previous_vals_list so we need to generate only requests which are replaced in the previous_vals_list
        else:
            vals_list = self.hl_recalculate_dict_vals_for_schedule(mtn_plan, previous_vals_list, next_maintenance_date)
            if vals_list:
                # Recursive call
                higher_plan = mtn_plan.higher_plan_ids[-1] if mtn_plan.higher_plan_ids else False
                if higher_plan:
                    vals_list = self._replanning_from_schedule(higher_plan, mps, vals_list)
            vals_list = previous_vals_list + vals_list

        return vals_list

    def button_create_replanning(self):
        self.ensure_one()
        previous_schedule = self.env["maintenance.plan.schedule"].search([
            ('company_id', '=', self.company_id.id),
            ('next_schedule_ids', '=', False),
            ('stage', '=', 'scheduled'),
            ('start_schedule_date', '<=', fields.Date.today()),
            ('end_schedule_date', '>', fields.Date.today()),
        ], limit=1)
        if not previous_schedule:
            raise UserError(
                _("There is no scheduled maintenance plan for replanning.")
            )
        return previous_schedule.button_create_replanning(self)

    def _create_new_request(self, mtn_plan, start_date_plan=False, horizon_date=False, previous_vals_list=None):
        # pylint: disable=R0912
        """
        Rewriting method to create requests
        starting from needed start_schedule_date
        """
        # Compute horizon date adding to start_schedule_date the planning horizon
        if not start_date_plan:
            start_date_plan = mtn_plan.start_schedule_date
        if not horizon_date:
            horizon_date = start_date_plan + mtn_plan.get_relativedelta(
                            mtn_plan.maintenance_plan_horizon,
                            mtn_plan.planning_step or "year",
                            exclude_last_day=True,
            )
        # We check maintenance request already created and create until planning horizon is met
        interval_timedelta = mtn_plan.get_relativedelta(
            mtn_plan.interval, mtn_plan.interval_step or "year"
        )

        furthest_maintenance_request = self.env["maintenance.request"].search(
            [
                ("maintenance_plan_id", "=", mtn_plan.id),
                ("request_date", ">=", start_date_plan),
            ],
            order="request_date desc",
            # limit=1,
        )
        if furthest_maintenance_request:
            msg = "{} {} {}".format(
                _('There are requests with ids'),
                str(furthest_maintenance_request.mapped('id')),
                _('for this period')
            )
            raise UserError(msg)

        previous_request = self.get_previous_request_for_plan(mtn_plan.id,  start_date_plan)
        if previous_request:
            next_maintenance_date = previous_request.request_date + interval_timedelta
            if next_maintenance_date > start_date_plan:
                next_maintenance_date = start_date_plan
        elif mtn_plan.start_maintenance_date > start_date_plan:
            next_maintenance_date = mtn_plan.start_maintenance_date
        else:
            next_maintenance_date = mtn_plan.start_maintenance_date
            while next_maintenance_date < start_date_plan:
                next_maintenance_date = next_maintenance_date + interval_timedelta

        # Create maintenance request until we reach planning horizon
        vals_list = []
        if not previous_vals_list:
            while next_maintenance_date <= horizon_date:
                if next_maintenance_date >= start_date_plan:
                    vals_list.append(self._prepare_requests_from_plan(mtn_plan, next_maintenance_date))
                    # requests |= request_model.create(vals)
                next_maintenance_date = next_maintenance_date + interval_timedelta

            # Recursive call
            higher_plan = mtn_plan.higher_plan_ids[-1] if mtn_plan.higher_plan_ids else False
            if higher_plan:
                vals_list = self._create_new_request(higher_plan, start_date_plan, horizon_date, vals_list)

        # we have previous_vals_list so we need to generate only requests which are replaced in the previous_vals_list
        else:
            vals_list = self.hl_recalculate_dict_vals_for_schedule(mtn_plan, previous_vals_list, next_maintenance_date)
            if vals_list:
                # Recursive call
                higher_plan = mtn_plan.higher_plan_ids[-1] if mtn_plan.higher_plan_ids else False
                if higher_plan:
                    vals_list = self._create_new_request(higher_plan, start_date_plan, horizon_date, vals_list)
            vals_list = previous_vals_list + vals_list

        return vals_list

    def action_open_new_plan_form_view(self):
        self.ensure_one()

        return {
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'maintenance.plan',
            'target': 'current',
            'context': {
                'default_equipment_id': self.id,
                'maintenance_team_id': self.maintenance_team_id,
                'company_id': self.company_id
            },
        }

    def hl_recalculate_dict_vals_for_schedule(self, mtn_plan, previous_vals_list, next_maintenance_date):
        self.ensure_one()
        step_back, step_front = False, False
        vals_list, pop_indexes = [], []
        ratio = int(mtn_plan.interval_ratio) or 1
        position = 0

        half_lower_interval = mtn_plan.get_relativedelta(
            mtn_plan.lower_plan_id.interval, mtn_plan.lower_plan_id.interval_step or "day"
            ) / 2
        if not half_lower_interval:
            return UserError(_("Lower plan interval is not defined"))

        step_back = next_maintenance_date - half_lower_interval
        step_front = next_maintenance_date + half_lower_interval
        # next_with_delay = next_maintenance_date + mtn_plan.get_relativedelta(
        #     mtn_plan.delay_interval, mtn_plan.delay_interval_step or "year"
        # )

        # Get first position where schedule_date is greater than next_maintenance_date
        for i, vals in enumerate(previous_vals_list):
            if step_back <= vals.get('request_date') <= step_front:
                position = i
                break
            elif i == len(previous_vals_list)-1:
                return []
            # elif vals.get('request_date') > next_maintenance_date:
            #     position = i-1 if i > 0 else 0
            #     break

        # Replace maintenance request in previous_vals_list
        if position <= len(previous_vals_list):
            for i, vals in enumerate(previous_vals_list):
                if i == position:
                    vals_list.append(self._prepare_requests_from_plan(mtn_plan, vals.get('request_date')))
                    pop_indexes.append(i)
                    position += ratio

            for index in sorted(pop_indexes, reverse=True):
                del previous_vals_list[index]

        return vals_list
