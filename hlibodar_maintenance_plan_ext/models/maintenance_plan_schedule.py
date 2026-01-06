import datetime
import logging
from pytz import timezone

# from time import time
from odoo import api, fields, models, _, SUPERUSER_ID
from odoo.exceptions import UserError, ValidationError
from dateutil.relativedelta import relativedelta

_logger = logging.getLogger(__name__)

START_TIME = datetime.time(7, 0, 0)
STOPT_TIME = datetime.time(19, 0, 0)


class MaintenancePlanSchedule(models.Model):
    _name = 'maintenance.plan.schedule'
    _description = "Maintenance Plan Schedule"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = "id desc"

    name = fields.Char()
    active = fields.Boolean(default=True)
    type = fields.Selection([
        ('plan', 'Main Plan'),
        ('replanning', "Replanning")
    ], default='plan')  # , readonly=True
    stage = fields.Selection([
        ('new', 'New'),
        ('under_approval', 'Under approval'),
        ('under_revision', 'Under revision'),
        ('approved', 'Approved'),
        ('scheduled', 'Scheduled')
    ], default="new")
    start_schedule_date = fields.Date()
    end_schedule_date = fields.Date(
        readonly=True, compute="_compute_end_schedule_date", store=True,
    )
    start_replanning_date = fields.Date("Replanning Start Date")
    last_request_date = fields.Date(
        readonly=True, compute='_compute_last_request_date', store=True,
    )
    comment = fields.Text("Last comment")
    # maintenance_request_schedule_ids = fields.One2many(
    #     'maintenance.request.schedule', 'maintenance_plan_schedule_id'
    # )
    equipment_id = fields.Many2one('maintenance.equipment', string="Equipment",
                                   domain="[('company_id', '=', company_id)]")
    maintenance_request_count = fields.Integer(
        compute='_compute_maintenance_count', string='Maintenance requests',
    )
    maintenance_request_ids = fields.Many2many(
        comodel_name='maintenance.request',
        relation='maintenance_schedule_request_rel',
        column1='maintenance_plan_schedule_id',
        column2='maintenance_request_id',
        string='Requests for TO',
    )

    maintenance_plan_horizon = fields.Integer(
        string="Planning Horizon period",
        default=1,
        help="Maintenance planning horizon. Only the maintenance requests "
             "inside the horizon will be created.",
    )
    planning_step = fields.Selection(
        [
            ("day", "Day(s)"),
            ("week", "Week(s)"),
            ("month", "Month(s)"),
            ("year", "Year(s)"),
        ],
        string="Planning Horizon step",
        default="year",
        help="Let the event automatically repeat at that interval",
    )
    is_current_schedule = fields.Boolean(
        default=False, compute='_compute_is_current', store=True,
    )
    today = fields.Date(
        default=fields.Date.today(), compute='_compute_today', store=True,
    )
    sch_approve_line_ids = fields.One2many(
        'schedule.approve.line',
        'm_plan_schedule_id',
        "Approving"
    )
    sch_approver_employee_id = fields.Many2one('hr.employee')
    iam_approver = fields.Boolean(compute="_compute_iam_approver")
    company_id = fields.Many2one(
        comodel_name='res.company',
        required=True,
        default=lambda self: self.env.company,
    )
    main_schedule_id = fields.Many2one(
        comodel_name="maintenance.plan.schedule",
        string="Main Plan Schedule",
        readonly=True
    )
    replannind_ids = fields.One2many(
        comodel_name="maintenance.plan.schedule",
        inverse_name="main_schedule_id",
        string="Replanning",
        readonly=True
    )
    previous_schedule_id = fields.Many2one(
        comodel_name="maintenance.plan.schedule",
        string="Previous Schedule",
        readonly=True
    )
    next_schedule_ids = fields.One2many(
        comodel_name="maintenance.plan.schedule",
        inverse_name="previous_schedule_id",
        string="Next Schedule",
        readonly=True
    )
    is_recalc_button_invisible = fields.Boolean(default=True)

    def _compute_iam_approver(self):
        for record in self:
            record.iam_approver = (
                record.sch_approver_employee_id.user_id == self.env.user
                if record.sch_approver_employee_id else False
            )

    def _compute_today(self):
        self.today = fields.Date.today()

    @api.depends('stage', 'next_schedule_ids.stage')
    def _compute_is_current(self):
        for rec in self:
            if (rec.stage == 'scheduled' and
                    not any(x == 'scheduled' for x in rec.next_schedule_ids.mapped('stage'))):
                rec.is_current_schedule = True
                if rec.previous_schedule_id:
                    rec.previous_schedule_id.is_current_schedule = False

    @api.depends('start_schedule_date', 'maintenance_plan_horizon', 'planning_step')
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

    @api.depends('maintenance_request_ids.request_date')
    def _compute_last_request_date(self):
        for rec in self:
            if rec.maintenance_request_ids:
                rec.last_request_date = max(
                    rec.maintenance_request_ids.mapped('request_date')
                )
            else:
                rec.last_request_date = None

    @api.depends('maintenance_request_ids')
    def _compute_maintenance_count(self):
        for rec in self:
            rec.maintenance_request_count = len(rec.maintenance_request_ids)

    @api.constrains('start_replanning_date')
    def _check_start_replanning_date(self):
        for rec in self:
            if rec.start_replanning_date and rec.start_replanning_date < fields.Date.today():
                raise UserError(_("Start replanning date can't be before today."))

    @api.onchange('start_replanning_date')
    def _onchange_start_replanning_date(self):
        for record in self:
            if not record.start_replanning_date:
                continue
            if record.start_replanning_date > record.end_schedule_date:
                record.end_schedule_date = record.start_replanning_date
            # if record.start_replanning_date < fields.Date.today():
            #     record.start_replanning_date = fields.Date.today()
            if record.end_schedule_date < record.start_schedule_date:
                record.end_schedule_date = record.start_schedule_date

    def unlink(self):
        if self.stage in ('approved', 'scheduled'):
            raise UserError(
                _("Approved schedule can`t be deleted")
            )
        self.maintenance_request_ids.unlink()
        return super(MaintenancePlanSchedule, self).unlink()

    def button_plan_requests(self):
        self.ensure_one()

        if self.type == 'replanning' and self.maintenance_request_count:
            msg = "{} {} {}".format(
                _('There are requests with ids'),
                str(self.maintenance_request_ids.mapped('id')),
                _('for this period')
            )
            raise UserError(msg)

        plan_domain = [
            ('company_id', '=', self.company_id.id),
            ('active', '=', True),
            ('lower_plan_id', '=', False),
        ]
        if self.equipment_id:
            plan_domain.append(('equipment_id', '=', self.equipment_id.id))

        plans = self.env['maintenance.plan'].with_user(SUPERUSER_ID).search(
            plan_domain
        )
        # requests = self.env['maintenance.request'].with_user(SUPERUSER_ID)

        vals_list = []
        for plan in plans:
            if self.type == 'replanning':
                equipment = plan.equipment_id
                vals_list += equipment._replanning_from_schedule(plan, self)

            elif self.type == 'plan':
                plan.update({
                    "start_schedule_date": self.start_schedule_date,
                    "end_schedule_date": self.end_schedule_date,
                    # "start_maintenance_date": self.start_schedule_date,
                    "maintenance_plan_horizon": self.maintenance_plan_horizon,
                    "planning_step": self.planning_step,
                })
                equipment = plan.equipment_id
                vals_list += equipment._create_new_request(plan, self.start_schedule_date, self.end_schedule_date)
                # plan.start_maintenance_date = self.start_schedule_date

        # Create requests skipping creation log, assigned and activity mails
        requests = (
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
        self.maintenance_request_ids = ([(6, 0, requests.ids)])

    def button_replanning(self):
        self.ensure_one()
        cancel_stage = self.env.ref('hlibodar_data.cancel')
        planned_stage = self.env.ref('hlibodar_data.planned')
        previous_requests = self.previous_schedule_id.maintenance_request_ids

        if not self.equipment_id:
            old_requests = previous_requests.filtered(
                lambda r: r.request_date < self.start_replanning_date
                and r.stage_id != cancel_stage
            )

            replanned_requests = previous_requests.filtered(
                lambda r: r.request_date >= self.start_replanning_date
            )
        else:
            old_requests = previous_requests.filtered(
                lambda r: r.equipment_id != self.equipment_id
                or (r.request_date < self.start_replanning_date
                    and r.stage_id != cancel_stage)
            )

            replanned_requests = previous_requests.filtered(
                lambda r: r.equipment_id == self.equipment_id
                and r.request_date >= self.start_replanning_date
            )

        self.maintenance_request_ids.write({
            'stage_id': planned_stage.id,
            'kanban_state': 'normal',
            'archive': False,
        })

        replanned_requests.write({
            'stage_id': cancel_stage.id,
            'archive': True
        })

        # for request in old_requests:
        self.maintenance_request_ids |= old_requests

    def button_create_replanning(self, equipment=False):
        self.ensure_one()
        name = _("Replanning ") + self.name
        if equipment:
            name += " " + equipment.name
        return {
            "type": "ir.actions.act_window",
            "res_model": "maintenance.plan.schedule",
            "view_mode": "form",
            'res_id': 0,
            'context': {
                'default_name': name,
                'default_type': 'replanning',
                'default_company_id':
                    self.company_id.id,
                'default_start_schedule_date':
                    self.start_schedule_date,
                'default_end_schedule_date':
                    self.end_schedule_date,
                'default_start_maintenance_date':
                    self.start_schedule_date,
                'default_maintenance_plan_horizon':
                    self.maintenance_plan_horizon,
                'default_planning_step':
                    self.planning_step,
                'default_main_schedule_id':
                    self.main_schedule_id.id or self.id,
                'default_previous_schedule_id': self.id,
                'default_equipment_id': equipment.id if equipment else False,
            }}

    def button_submit_for_approval(self):
        self.ensure_one()

        self.create_approver_lines()

        approver_line_model = self.env['schedule.approve.line']
        if (self.stage in ['new', 'under_revision']
                and self.maintenance_request_ids):
            if self.sch_approve_line_ids:
                approvers = dict()
                for line in self.sch_approve_line_ids:
                    approvers[line.number] = {
                        "is_approving": line.is_approving,
                        "is_approved": line.is_approved,
                        "employee_id": line.employee_id.id,
                        "line": line.id
                    }
                first_approver_number = min(approvers.keys())
                first_approver = approvers[first_approver_number]
                line = approver_line_model.browse(first_approver["line"])
                line.is_approving = True
                self.update({
                    'stage': 'under_approval',
                    'sch_approver_employee_id': first_approver["employee_id"]
                })
                self.activity_for_approver()
        else:
            raise UserError(_("Plan maintenance first!"))

    def button_approve(self):
        self.ensure_one()
        if self.stage in ['under_approval', 'under_revision']:
            # Approve logic
            if self.sch_approve_line_ids:
                if all(self.sch_approve_line_ids.mapped("is_approved")):
                    self.update({
                        'stage': 'approved',
                        'sch_approver_employee_id': None
                    })
                    self.activity_schedule_is_approved_for_creator()
                approvers = dict()
                for line in self.sch_approve_line_ids:
                    if not line.is_approved:
                        if line.is_approving:
                            line.update({
                                "is_approving": False,
                                "is_approved": True,
                                "date_approved": fields.Datetime.now(),
                            })
                        else:
                            approvers[line.number] = {
                                "is_approving": line.is_approving,
                                "is_approved": line.is_approved,
                                "employee_id": line.employee_id,
                                "line": line
                            }
                if approvers:
                    next_approver_number = min(approvers.keys())
                    next_approver = approvers[next_approver_number]
                    next_approver["line"].is_approving = True
                    self.update({
                        'stage': 'under_approval',
                        'sch_approver_employee_id':
                            next_approver["employee_id"].id,
                    })
                    self.activity_for_approver()
                else:
                    self.update({
                        'stage': 'approved',
                        'sch_approver_employee_id': None
                    })
                    self.activity_schedule_is_approved_for_creator()

    def button_for_revision(self):
        # from under_revision_comment_wizard
        self.ensure_one()
        if self.stage == 'under_approval':
            self.stage = 'under_revision'
            if self.sch_approve_line_ids:
                for line in self.sch_approve_line_ids:
                    line.update({
                        "is_approving": False,
                        "is_approved": False,
                        "date_approved": False,
                    })

    def button_schedule_requests(self):
        self.ensure_one()

        if self.type == 'replanning':
            self.button_replanning()

        else:
            requests = self.maintenance_request_ids
            for request in requests:
                request.action_plan()

        activity_type_id = self.env.ref('hlibodar_maintenance_plan_ext.mail_activity_maintenance_schedule')  # noqa E501
        mail_activity_id = self.activity_ids.filtered(
            lambda s: s.activity_type_id == activity_type_id
        ).filtered(
            lambda s: s.state != 'done'
        )
        if mail_activity_id:
            mail_activity_id.with_user(SUPERUSER_ID)._action_done()
        # save to history
        self.stage = 'scheduled'

    def action_get_maintenance_requests(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Maintenance requests'),
            'view_mode': 'tree',
            'view_id': self.env.ref('hlibodar_maintenance_plan_ext.maintenance_request_view_tree_from_schedule').id,
            'res_model': 'maintenance.request',
            'domain': [('id', 'in', self.maintenance_request_ids.ids)],
        }

    def button_move_requests_to_working_days(self):
        self.ensure_one()
        MT_RQ = (
            self.maintenance_request_ids
            .filtered(lambda x: x.maintenance_team_id)
            .grouped('maintenance_team_id')
        )

        for team, team_requests in MT_RQ.items():
            _logger.info(team.name)
            permanent_working = team.hlibodar_permanent_working
            _logger.info(f'IS PERMANENT: {permanent_working}')
            workind_days = team._get_working_hours()
            _logger.info(f' WORKING DAYS: {workind_days.items()}')

            for request in team_requests:
                # _logger.info(request)
                if not team.hlibodar_permanent_working:
                    if not team._works_on_date(request.request_date):
                        potential_date = request.request_date
                        while not team._works_on_date(potential_date):
                            potential_date = self.hl_plus_day(potential_date)
                        _logger.info(
                            f'REQUEST [{request.name}] DATE WILL BE CHANGED {request.request_date} -> {potential_date}'
                        )
                        request.write({
                            'request_date': potential_date,
                            'schedule_date': potential_date
                        })  # request.request_date = potential_date

    def hl_plus_day(self, date):
        return date + relativedelta(days=1)

    def button_move_requests_to_working_time(self):
        self.ensure_one()
        tz = timezone(self.env.user.tz)

        MT_RQ = self.maintenance_request_ids.grouped('maintenance_team_id')

        for team, team_requests in MT_RQ.items():

            next_datetime = fields.Datetime.to_datetime('1900-01-01 00:00:00')
            new_datetime = next_datetime

            for request in team_requests.sorted('request_date'):
                R_DATE = request.schedule_date.date()
                need_handling = False

                # Check if it's the first request for this date
                if R_DATE > next_datetime.date():
                    if team.id and not team.hlibodar_permanent_working:
                        working_hours = team.get_working_hours_at_date(R_DATE)[False]
                        if not working_hours:
                            continue
                        FIRST_DT = working_hours._items[0][0].replace(tzinfo=None)
                        END_DT = working_hours._items[-1][1].replace(tzinfo=None)
                    else:
                        FIRST_DT = tz.localize(fields.datetime.combine(R_DATE, START_TIME)).replace(tzinfo=None)
                        END_DT = tz.localize(fields.datetime.combine(R_DATE, STOPT_TIME)).replace(tzinfo=None)

                    next_datetime = FIRST_DT

                # If next_datetime is already greater than END_DT,
                # set next_datetime to START_TIME and mark need_handling flag to True
                if next_datetime >= END_DT:
                    new_datetime = FIRST_DT
                    need_handling = True
                else:
                    new_datetime = next_datetime
                    next_datetime += relativedelta(hours=request.duration)
                    # If next_datetime is already greater than request.request_date, set next_datetime to START_TIME
                    if next_datetime.date() > R_DATE:
                        next_datetime = fields.datetime.combine(
                            new_datetime.date(), datetime.time(23, 59, 59)
                        )

                request.write({
                    # 'request_date': new_datetime.date(), # Date Object, not in use
                    'schedule_date': new_datetime,
                    'need_handling': need_handling
                })

    def action_plan_schedule_report(self, domain=None):
        self.ensure_one()
        if domain is None:
            domain = [('schedule_id', '=', self.id)]

        return {
            "type": "ir.actions.act_window",
            "name": _("Maintenance Schedule"),
            "res_model": "maintenance.plan.schedule.report",
            "view_mode": "pivot",
            "view_id": self.env.ref('hlibodar_maintenance_plan_ext.maintenance_plan_schedule_report_view_pivot').id,
            "target": "current",
            "context": {'open_pivot_measure_in_new_window': True},
            "domain": domain,
        }

    def action_maintenance_schedule_components(self):
        self.ensure_one()
        domain = [
            ('maintenance_request_id', 'in', self.maintenance_request_ids.ids),
        ]
        return {
            "type": "ir.actions.act_window",
            "name": _("Maintenance Schedule"),
            "res_model": "plan.component.line",
            "view_mode": "pivot",
            "view_id": self.env.ref('hlibodar_maintenance_plan_ext.maintenance_schedule_components_pivot_view').id,
            "search_view_id": self.env.ref(
                'hlibodar_maintenance_plan_ext.maintenance_schedule_components_pivot_view_search'
            ).id,
            "target": "current",
            "domain": domain,
            "context": {'search_default_filter_schedule_request_date': 1},

        }

    def action_open_tmc_plan_actual_report(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Plan-Actual MTO'),
            'res_model': 'tmc.plan.actual.report',
            'view_mode': 'pivot',
            'view_id': self.env.ref('hlibodar_maintenance_plan_ext.tmc_plan_actual_report_view_pivot').id,
            'target': 'current',
            'domain': [('schedule_id', '=', self.id)],
            'context': {'search_default_filter_request_date': 1},
        }

    def action_open_tmc_plan_report(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Plan MTO'),
            'res_model': 'tmc.plan.actual.report',
            'view_mode': 'pivot',
            'view_id': self.env.ref('hlibodar_maintenance_plan_ext.tmc_plan_report_view_pivot').id,
            'target': 'current',
            'domain': [('schedule_id', '=', self.id)],
            'context': {'search_default_filter_request_date': 1},
        }

    def action_previous_plan_compare_report(self):
        self.ensure_one()
        return self.action_plan_schedule_report(
            [('schedule_id', 'in', (self.id, self.previous_schedule_id.id))])

    def action_main_plan_compare_report(self):
        self.ensure_one()
        return self.action_plan_schedule_report(
            [('schedule_id', 'in', (self.id, self.main_schedule_id.id))])

    def action_plan_schedule_pivot(self, domain=None):
        # start = time()
        # print(f"start {time() - start}")
        self.ensure_one()

        if not domain:
            domain = [('maintenance_plan_schedule_id', '=', self.id)]
        if self.stage != 'scheduled' and self.start_replanning_date:
            domain += [('maintenance_request_id.request_date', '>=', self.start_replanning_date)]
        rels = self.env['maintenance.schedule.request.rel'].sudo().search(
            domain
        )
        # print(f"search {time() - start}")
        rels._compute_all_data_field()
        # print(f"compute {time() - start}")
        if not rels:
            raise UserError(_("No records found!"))
        # print(f"return {time() - start}")
        return {
            "type": "ir.actions.act_window",
            "name": _("Maintenance Schedule"),
            "res_model": "maintenance.schedule.request.rel",
            "view_mode": "pivot",
            "target": "current",
            "context": {'open_pivot_measure_in_new_window': True},
            "domain": domain,
            # "domain": [('id', 'in', rels.ids)],
        }

    def action_plan_schedule_pivot_previous(self):
        return self.action_plan_schedule_pivot(domain=[(
            'maintenance_plan_schedule_id',
            'in',
            [self.previous_schedule_id.id, self.id]
        )])

    def action_plan_schedule_pivot_main(self):
        return self.action_plan_schedule_pivot(domain=[(
            'maintenance_plan_schedule_id',
            'in',
            [self.main_schedule_id.id, self.id]
        )])

    def action_plan_schedule_pivot_main_and_previous(self):
        return self.action_plan_schedule_pivot(domain=[(
            'maintenance_plan_schedule_id',
            'in',
            (self.main_schedule_id.id, self.previous_schedule_id.id, self.id)
        )])

    def button_open_operation_product_planned_costs_tree(self):
        self.is_recalc_button_invisible = False
        self.ensure_one()
        MR = self.maintenance_request_ids
        product_template_ids = MR.maintenance_operation_line_ids.mapped('product_id').ids

        return self.open_product_planned_costs_tree(product_template_ids, {'show_tmc_buttons': False})

    def button_open_tmc_product_planned_costs_tree(self):
        self.is_recalc_button_invisible = False
        self.ensure_one()
        MR = self.maintenance_request_ids
        product_ids = (
            MR.plan_supplies_material_line_ids.mapped('product_id')
            |
            MR.plan_component_line_ids.mapped('product_id')
        ).filtered(
            lambda rec: rec.type in ('product', 'consu')
        ).ids

        return self.open_product_planned_costs_tree(product_ids, {'show_tmc_buttons': True})

    def open_product_planned_costs_tree(self, product_ids, context=None):
        if not product_ids:
            raise UserError(_("No product templates found!"))

        return {
            "type": "ir.actions.act_window",
            "name": _("Planned Costs") + self.name,
            "view_mode": "tree",
            "view_id": self.env.ref(
                'hlibodar_maintenance_plan_ext.hl_product_planned_costs_tree'
            ).id,
            "res_model": "product.product",
            "domain": [('id', 'in', product_ids)],
            'context': {'maintenance_plan_schedule_id': self.id} | (context or {})
        }

    def button_recalculate_planned_costs_in_requests(self):
        self.ensure_one()
        self.is_recalc_button_invisible = True
        MR = self.maintenance_request_ids
        MR.plan_supplies_material_line_ids._calculate_planned_cost()
        MR.plan_component_line_ids._calculate_planned_cost()
        MR.maintenance_operation_line_ids._calculate_planned_execution_cost()

    def activity_schedule_is_approved_for_creator(self):
        self.ensure_one()
        activity_type_id = self.env.ref('hlibodar_maintenance_plan_ext.mail_activity_maintenance_schedule')  # noqa E501
        res_model_id = self.env['ir.model'].with_user(SUPERUSER_ID).search([
            ('model', '=', 'maintenance.plan.schedule')
        ])
        mail_activity_id = self.activity_ids.filtered(
            lambda s: s.activity_type_id == activity_type_id
        ).filtered(
            lambda s: s.state != 'done'
        )
        if mail_activity_id:
            mail_activity_id.with_user(SUPERUSER_ID)._action_done()
        self.with_user(SUPERUSER_ID).write({
            'activity_ids': [(0, 0, {
                'activity_type_id': activity_type_id.id,
                'date_deadline':
                    datetime.datetime.now() + datetime.timedelta(days=5),
                'user_id': self.create_uid.id,
                'res_model_id': res_model_id.id,
                'note':
                    _("<p>Please check schedule. It was approved %s.</p>")
                    % self.env.user.name
            })]
        })

    def activity_for_approver(self):
        self.ensure_one()
        if not self.sch_approver_employee_id.user_id:
            raise UserError(_(
                "This employee does not have created user! "
                "You cannot create activity for him"
            ))
        activity_type_id = self.env.ref('hlibodar_maintenance_plan_ext.mail_activity_maintenance_schedule')  # noqa E501
        res_model_id = self.env['ir.model'].with_user(SUPERUSER_ID).search([
            ('model', '=', 'maintenance.plan.schedule')
        ])
        mail_activity_id = self.activity_ids.filtered(
            lambda s: s.activity_type_id == activity_type_id
        ).filtered(
            lambda s: s.state != 'done'
        )
        if mail_activity_id:
            mail_activity_id.with_user(SUPERUSER_ID)._action_done()
        self.with_user(SUPERUSER_ID).write({
            'activity_ids': [(0, 0, {
                'activity_type_id': activity_type_id.id,
                'date_deadline':
                    datetime.datetime.now() + datetime.timedelta(days=5),
                'user_id': self.sch_approver_employee_id.user_id.id,
                'res_model_id': res_model_id.id,
                'note': _("<p>Please approve the schedule.</p>")
            })]
        })

    def create_approver_lines(self):
        main_company = self.env['res.company'].sudo().search(
            [('is_main', '=', True)], limit=1
        )
        lines = []

        for record in self:
            approvers = self.env['schedule.approver'].sudo().search(
                [('local', '=', False)] if not record.equipment_id else [('local', '=', True)])
            if not approvers:
                raise ValidationError(_("No approvers found!"))

            for approver in approvers:
                if approver.is_from_main_company:
                    company_id = main_company.id
                else:
                    company_id = (
                            record.company_id.id
                            or self.env.context.get('default_company_id')
                            or self.env.company.id
                    )

                employee_ids = self.env['hr.employee'].sudo().search([
                    ('active', '=', True),
                    ('hd_job_position_id', '=', approver.job_position_id.id),
                    ('company_id', '=', company_id),
                ])

                if not employee_ids:
                    raise ValidationError(_("No employees found!"))

                for employee_id in employee_ids:
                    lines.append((0, 0, {
                        "number": 1 + len(record.sch_approve_line_ids),
                        "approver_id": approver.id,
                        "employee_id": employee_id.id
                    }))

            record.sch_approve_line_ids.unlink()
            record.sch_approve_line_ids = lines

            return lines

    def open_current_plan(self):
        record = self.env['maintenance.plan.schedule'].search([
            ('company_id', '=', self.env.company.id),
            ('is_current_schedule', '=', True)
        ])
        return {
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': self._name,
            'res_id': record.id,
            'target': 'current',
        }
