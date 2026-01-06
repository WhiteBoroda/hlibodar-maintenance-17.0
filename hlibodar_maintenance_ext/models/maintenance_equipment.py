from odoo import _, api, fields, models
from odoo.osv import expression


class MaintenanceEquipmentInherit(models.Model):
    _inherit = 'maintenance.equipment'
    _description = 'Maintenance Repair Object'
    _order = 'name'

    def _get_default_stage_id(self):
        stage_id = self.env['maintenance.equipment.stage'].search([], limit=1)
        return stage_id
        # TODO подумать над более конкретной реализацией
        # return self.env.ref('hlibodar_maintenance_ext.new').id

    equipment_indicators_line_ids = fields.One2many(
        "equipment.indicators.line", 'maintenance_equipment_id'
    )
    cost = fields.Float(
        # related='basic_product_id.hd_asset_cost', readonly=False, store=True,
    )
    period_of_useful_use = fields.Integer(
        # related='basic_product_id.hd_asset_period_of_useful_use', readonly=False, store=True,
    )
    commissioning_date = fields.Date(
        # related='basic_product_id.hd_asset_date_of_commissioning', readonly=False, store=True,
        default=fields.Date.today,
    )
    resource_calendar_id = fields.Many2one(
        'resource.calendar',
        domain="['|', ('company_id', '=', False), "
               "('company_id', '=', company_id)]",
    )
    model = fields.Char(
        related='basic_product_id.hd_asset_model', readonly=False, store=True,
    )
    manufacturing_plant = fields.Char(
        related='basic_product_id.hd_asset_manufacturer', readonly=False, store=True,
    )
    release_date = fields.Date(
        related='basic_product_id.hd_asset_date_of_manufacture',
        readonly=False, store=True,
    )
    passport_number = fields.Char(
        related='basic_product_id.hd_asset_passport_no', readonly=False, store=True,
    )
    factory_number = fields.Char(
        related='basic_product_id.hd_asset_serial_no', readonly=False, store=True,
    )
    technological_number = fields.Char()
    inventory_no = fields.Char(
        'Inventory number',
    )

    equipment_document_ids = fields.Many2many(
        'ir.attachment', 'equipment_document_rel',
        string='Equipment Documents', tracking=True)

    owner_partner_id = fields.Many2one(
        'res.partner', domain="[('type', 'in', ['company', 'counterparty'])]"
    )
    is_rented = fields.Boolean('Rented', default=False)
    basic_product_id = fields.Many2one(
        'product.product', string="Basic Asset",
        domain=[('type', '=', 'assets')]
    )
    downtime_without_rescheduling = fields.Integer(default=7)
    date_set_idle = fields.Date()
    department_ids = fields.Many2many(
        'hr.department', string="Departments Involved", readonly=True,
    )
    competence_ids = fields.Many2many(
        'qualification',
        'equipment_qualification_rel',
        'equipment_id',
        'qualification_id',
        string="Competencies"
    )
    is_involvement_of_contractors = fields.Boolean(
        string="Involvement of contractors", readonly=True
    )
    contractor_ids = fields.Many2many(
        'res.partner', 'partner_equipment_rel',
        'partner_id', 'equipment_id',
        string="Contractors"
    )
    maintenance_request_ids = fields.One2many(
        'maintenance.request', 'equipment_id',
    )
    technological_position_id = fields.Many2one(
        'technological.position', tracking=True,
    )
    stage_id = fields.Many2one(
        string="Status",
        comodel_name="maintenance.equipment.stage",
        tracking=True,
        default=_get_default_stage_id,
        group_expand='_read_group_stage_ids',
    )
    hb_maintenance_requests_count = fields.Integer(
        compute="_compute_hb_maintenance_requests_count", store=True
    )
    is_request_in_progress = fields.Boolean(
        compute="_compute_is_request_in_progress"
    )
    equipment_assign_to = fields.Selection(default='department')
    department_id = fields.Many2one(check_company=True)
    maintenance_team_id = fields.Many2one(string='Team')

    @api.model
    def name_search(self, name='', args=None, operator='ilike', limit=100):
        """
        Add inventory number to equipment name search domain
        """
        if not args:
            args = []
        if name:
            custom_domain = expression.OR([
                [('name', 'ilike', name)],
                [('inventory_no', 'ilike', name)]
            ])
            domain = expression.AND([custom_domain, args])
        else:
            domain = args

        return self.search(domain, limit=limit).name_get()

    @api.depends('name', 'inventory_no', 'parent_id.complete_name')
    def _compute_complete_name(self):
        """
        Include inventory number in complete_name
        together with parent equipment name
        """
        for equipment in self:
            if equipment.inventory_no:
                equipment_name = '[{}] {}'.format(
                    equipment.inventory_no, equipment.name
                )
            else:
                equipment_name = equipment.name

            if equipment.parent_id:
                parent_name = equipment.parent_id.complete_name
                equipment.complete_name = parent_name + " / " + equipment_name
            else:
                equipment.complete_name = equipment_name

    @api.model
    def _read_group_stage_ids(self, stages, domain, order):
        """ Read group customization in order to display all the stages in the
            kanban view, even if they are empty
        """
        stage_ids = stages.sudo()._search([], order=order)
        return stages.browse(stage_ids)

    @api.depends('maintenance_ids.archive')
    def _compute_hb_maintenance_requests_count(self):
        for record in self:
            maintenance_request_ids = record.maintenance_ids.filtered(
                lambda r: not r.archive
            )
            record.hb_maintenance_requests_count = len(maintenance_request_ids)

    def _compute_is_request_in_progress(self):
        in_progress = self.env.ref('hlibodar_data.in_work').id
        for record in self:
            record.is_request_in_progress = \
                record.maintenance_ids.filtered(
                    lambda r: r.stage_id.id == in_progress
                )

    @api.onchange('is_rented')
    def _onchange_is_rented(self):
        if self.is_rented and self.basic_product_id:
            self.basic_product_id = None

    # @api.onchange('basic_product_id')
    # def _onchange_basic_product_id(self):
    #     if self.basic_product_id:
    #         self.name = self.basic_product_id.name
        #     self.company_id = self.basic_product_id.company_id
        # else:
        #     self.name = ''
        #     self.company_id = None

    def action_to_new(self):
        self.stage_id = self.stage_id.get_default_stage_by_reference('new')
        return True

    def action_to_in_operation(self):
        if self.stage_id == self.stage_id.get_default_stage_by_reference('idle'):
            # idle_period = (
            #     relativedelta(fields.Date.today(), self.date_set_idle).days
            # )
            # done_stage_id = self.env.ref(
            #     'hlibodar_data.done', raise_if_not_found=False
            # )
            # if self.maintenance_ids.check_requests_in_progres():
            #     raise ValidationError(_(
            #         'There is a Maintenance Request in progress '
            #         'for this Repair Object, complete the Maintenance Request '
            #         'to put the Equipment into operation'
            #     ))
            # if idle_period > self.downtime_without_rescheduling:
            #     for request in self.maintenance_ids:
            #         if (request.maintenance_type == "preventive"
            #                 and request.stage_id.id != done_stage_id.id):
            #             request.update({
            #                 'request_date':
            #                     request.request_date +
            #                     relativedelta(days=idle_period),
            #                 'schedule_date':
            #                     request.schedule_date +
            #                     relativedelta(days=idle_period)
            #             })
            self.date_set_idle = None

        if self.stage_id == self.env.ref('hlibodar_maintenance_ext.conservation'):
            self.maintenance_plan_ids.action_unarchive()

        self.stage_id = self.stage_id.get_default_stage_by_reference('in_operation')

    def action_to_idle(self):
        self.stage_id = self.stage_id.get_default_stage_by_reference('idle')
        self.date_set_idle = fields.Date.today()

    def action_to_conservation(self):
        self.ensure_one()
        self.maintenance_plan_ids.action_archive()
        self.stage_id = self.env.ref('hlibodar_maintenance_ext.conservation')

    def action_to_out_of_service(self):
        done = self.env.ref('hlibodar_data.done').id
        calcel = self.env.ref('hlibodar_data.cancel').id
        to_archive_requests = self.maintenance_ids.filtered(
            lambda r: r.stage_id.id != done
        )
        to_archive_requests.write({
            'archive': True,
            'stage_id': calcel,
        })
        self.maintenance_plan_ids.action_archive()
        self.stage_id = (
            self.stage_id.get_default_stage_by_reference('out_of_service')
        )

    def hl_request_action_preventive(self):
        return self.hl_request_action_from_equipment(
            maintenance_type='preventive'
        )

    def hl_request_action_corrective(self):
        return self.hl_request_action_from_equipment(
            maintenance_type='corrective'
        )

    def hl_request_action_from_equipment(self, maintenance_type=False):
        """
        This function returns the action to request maintenance from equipment.
        :return: The action to request maintenance from equipment.
        """
        self.ensure_one()
        action = self.env["ir.actions.actions"]._for_xml_id(
            "maintenance.hr_equipment_request_action_from_equipment"
        )
        action['domain'] = [('id', 'in', self.maintenance_ids.ids)]
        if maintenance_type:
            action['domain'].append(
                ('maintenance_type', '=', maintenance_type)
            )
        action['context'] = {
            'default_equipment_id': self.id,
            'company_id': self.company_id.id,
            'default_company_id': self.company_id.id,
            'active_test': False,
            # 'create': False
        }
        return action

    def show_maintenance_requests(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "res_model": "maintenance.request",
            "name": _("Maintenance Requests"),
            "view_mode": "tree,form",
            "domain": [
                ('equipment_id', '=', self.id),
                ('archive', '=', False)
            ],
            "context": dict(
                self.env.context,
                manual_create_stage_id='hlibodar_data.planned',
                default_equipment_id=self.id
            )
        }


class EquipmentIndicatorsLine(models.Model):
    _name = 'equipment.indicators.line'
    _description = 'Equipment Indicators Line'

    maintenance_equipment_id = fields.Many2one('maintenance.equipment')
    measurable_indicator_id = fields.Many2one('measurable.indicators')
    measurable_indicator_uom_id = fields.Many2one(
        "uom.uom", related="measurable_indicator_id.uom_id"
    )
    # TODO changes automatically when filling in such an indicator
    #  in the "Work order" (Наряду на роботи) card
    current_value = fields.Float(default=1)
    last_change_date = fields.Datetime(
        readonly=True, default=fields.Datetime.now
    )

    def action_change_equipment_indicator_value(self):
        xml_id = (
            "hlibodar_maintenance_ext.action_change_equipment_indicator_wizard"
        )
        action = self.env["ir.actions.actions"]._for_xml_id(xml_id)
        action['context'] = dict(
            self.env.context,
            default_maintenance_equipment_id=self.maintenance_equipment_id.id,
            default_measurable_indicator_id=self.measurable_indicator_id.id,
            default_measurable_indicator_uom_id=(
                self.measurable_indicator_uom_id.id
            ),
            default_current_value=self.current_value,
            equipment_indicators_line_id=self.id
        )
        return action

    def write(self, vals):
        if 'current_value' in vals:
            old_indicator_value = self.current_value
            new_indicator_value = vals['current_value']
            self.maintenance_equipment_id.message_post(
                author_id=self.env.user.id,
                body=_(
                    "%(user)s changed %(indicator)s "
                    "from %(old_value)s to %(new_value)s",
                    user=self.env.user.name,
                    indicator=self.measurable_indicator_id.name,
                    old_value=old_indicator_value,
                    new_value=new_indicator_value
                )
            )
        return super().write(vals)
