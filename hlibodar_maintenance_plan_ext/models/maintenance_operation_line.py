from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class MaintenanceOperationLine(models.Model):
    _name = "maintenance.operation.line"
    _description = "Maintenance Operation Line"
    # _rec_name = 'operation_name'
    # _order = "id DESC"

    operation_id = fields.Many2one(
        "maintenance.operations", string="Operation", required=True, index=True,
    )
    maintenance_map_id = fields.Many2one('maintenance.map', 'Maintenance map')
    is_from_maintenance_map = fields.Boolean(compute='_compute_is_from_maintenance_map')
    # operation_name = fields.Char(related='operation_id.name')
    qualification_ids = fields.Many2many(
        'qualification', 'operation_line_qualification_rel',
        'operation_line_id', 'qualification_id',
        string='Qualifications', related='operation_id.qualification_ids',
    )
    maintenance_plan_id = fields.Many2one(
        'maintenance.plan', string="Maintenance Plan",
        ondelete='cascade', copy=False,
    )
    department_id = fields.Many2one(
        'hr.department', string="Department", readonly=False,
    )
    department_id_domain = fields.Binary(
        compute='_compute_department_id_domain',
    )
    need_contractor = fields.Boolean(
        string="Contractor", readonly=False,
    )
    product_id = fields.Many2one(
        'product.product', string="Service", domain=[('hd_is_service', '=', True)], readonly=False,
    )
    duration = fields.Float('Duration (h)')
    maintenance_request_id = fields.Many2one(
        'maintenance.request', ondelete='cascade', index=True, copy=False,
    )
    contractor_id = fields.Many2one(
        'res.partner', index=True,
    )
    domain_contractor_ids = fields.Many2many(
        'res.partner', compute='_compute_partner_ids'
    )
    is_m_o_line_done = fields.Boolean("Is Done?", readonly=True)
    actual_duration = fields.Float('Duration (actual)', readonly=True)
    planned_execution_cost = fields.Float('Planned Cost', digits='Product Price')
    actual_execution_cost = fields.Float('Actual Cost', digits='Product Price')
    work_order_id = fields.Many2one('work.order', string='Work Order')
    plan_component_line_ids = fields.One2many(
        'plan.component.line', 'maintenance_operation_line_id',
    )
    plan_supplies_material_line_ids = fields.One2many(
        'plan.supplies.material.line', 'maintenance_operation_line_id',
    )
    plan_tool_line_ids = fields.One2many(
        'plan.tools.equipment.line', 'maintenance_operation_line_id',
    )
    original_maintenance_plan_id = fields.Many2one(
        'maintenance.plan',
        help="is used only for hierarchy in plans - don't use it in maintenance request",
        ondelete="cascade", copy=False,
    )
    original_maintenance_kind_id = fields.Many2one(
        'maintenance.kind', related='original_maintenance_plan_id.maintenance_kind_id',
    )
    original_operation_line_id = fields.Many2one(
        'maintenance.operation.line',
        ondelete="cascade", index=True, copy=False,
    )
    child_operation_line_ids = fields.One2many(
        'maintenance.operation.line',
        'original_operation_line_id',
    )
    is_readonly_record = fields.Boolean(compute='_compute_readonly_record')

    # fields for reports
    # stage = fields.Selection(
    #     selection=[
    #         ('draft', 'Draft'),
    #         ('planned', 'Planned'),
    #         ('in work', 'In Work'),
    #         ('done', 'Done'),
    #         ('cancelled', 'Cancelled'),
    #     ],
    #     compute='_compute_stage', store=True,
    # )
    stage_id = fields.Many2one('maintenance.stage', compute='_compute_stage_id', store=True,)
    request_company_id = fields.Many2one(
        'res.company', related='maintenance_request_id.company_id', store=True,
    )
    request_type = fields.Selection(
        related='maintenance_request_id.maintenance_type', store=True,
    )
    request_kind_id = fields.Many2one(
        'maintenance.kind', related='maintenance_request_id.maintenance_kind_id', store=True,
    )
    request_equipment_id = fields.Many2one(
        'maintenance.equipment', related='maintenance_request_id.equipment_id', store=True,
    )
    request_date = fields.Date(related='maintenance_request_id.request_date', store=True)
    request_schedule_date = fields.Datetime(related='maintenance_request_id.schedule_date', store=True)

    @api.constrains('maintenance_plan_id')
    def _onchange_maintenance_operation_line_ids(self):
        if self.maintenance_plan_id and not self.original_maintenance_plan_id:
            self.original_maintenance_plan_id = self.maintenance_plan_id

    def _compute_readonly_record(self):
        for record in self:
            record.is_readonly_record = (record.original_maintenance_plan_id.id != record.maintenance_plan_id.id
                                         and not isinstance(record.id, models.NewId))

    def write(self, vals):
        plan = self.maintenance_plan_id
        if plan:
            copy_vals = vals.copy()
            if 'child_operation_line_ids' in vals:
                copy_vals.pop('child_operation_line_ids')
            if 'maintenance_plan_id' in vals:
                copy_vals.pop('maintenance_plan_id')

            # This arguments in constrains are not used in write
            # --------------------------------------------------
            if 'plan_supplies_material_line_ids' in vals:
                copy_vals.pop('plan_supplies_material_line_ids')
            if 'plan_component_line_ids' in vals:
                copy_vals.pop('plan_component_line_ids')
            if 'plan_tool_line_ids' in vals:
                copy_vals.pop('plan_tool_line_ids')
            # --------------------------------------------------

            if copy_vals and self.child_operation_line_ids:
                vals['child_operation_line_ids'] = [(1, line.id, copy_vals) for line in self.child_operation_line_ids]

        return super().write(vals)

    @api.depends('maintenance_map_id')
    def _compute_is_from_maintenance_map(self):
        for rec in self:
            rec.is_from_maintenance_map = bool(rec.maintenance_map_id)

    @api.depends('qualification_ids')
    def _compute_partner_ids(self):
        """
        In each line if there is a need for a contractor and skills are set,
        we search all partners with such skills
        and add them to contractor domain
        """
        for line in self:
            needed_qualification_ids = line.qualification_ids
            if line.maintenance_request_id.equipment_id:
                needed_qualification_ids |= (line.maintenance_request_id
                                             .equipment_id.competence_ids)
            partners_with_skills = (
                line.qualification_ids
                .get_partners_with_higher_levels_qualifications(
                    needed_qualification_ids)
            ).ids

            if (line.qualification_ids
                    and line.need_contractor and partners_with_skills):
                line.update({
                    'domain_contractor_ids':
                        [(6, 0, partners_with_skills)]
                        if partners_with_skills
                        else False,
                })
            else:
                line.update({
                    'domain_contractor_ids':
                        [(5, 0, 0)]
                })

    @api.onchange('operation_id')
    @api.constrains('operation_id')
    def hl_process_update_operation_lines(self):
        for rec in self:
            department_id_domain = rec._get_department_id_domain()
            if rec.operation_id:
                avail_departments = self.env['hr.department'].search(department_id_domain)
                rec.department_id = avail_departments[0] if avail_departments else None
                rec.need_contractor = not bool(avail_departments)

                if rec.need_contractor and not rec.product_id:
                    if rec.operation_id.product_id:
                        rec.product_id = rec.operation_id.product_id
                    else:
                        def_service = (self.env['ir.config_parameter'].sudo()
                                       .get_param('hlibodar_maintenance_ext.def_service'))
                        rec.product_id = int(def_service) if def_service else None
            else:
                rec.department_id = None
                rec.need_contractor = False

    @api.depends('operation_id')
    def _compute_department_id_domain(self):
        for rec in self:
            dep_aliases = ['main_mechanic_department', 'main_chief_energy_department', 'building_group']
            rec.department_id_domain = [
                ('hd_alias', 'in', dep_aliases),
                ('company_id', '=', rec.maintenance_request_id.company_id.id)
            ]
            # rec.department_id_domain = rec._get_department_id_domain()

    @api.depends('maintenance_request_id.stage_id', 'is_m_o_line_done')
    def _compute_stage_id(self):
        for rec in self:
            if not rec.maintenance_request_id:
                continue

            if rec.maintenance_request_id.stage_id in (
                    self.env.ref('hlibodar_data.in_work'), self.env.ref('hlibodar_data.done')):
                rec.stage_id = (
                    self.env.ref('hlibodar_data.done')
                    if rec.is_m_o_line_done
                    else self.env.ref('hlibodar_data.in_work')
                )
            else:
                rec.stage_id = rec.maintenance_request_id.stage_id

    @api.onchange('need_contractor')
    def _onchange_need_contractor(self):
        if self.need_contractor:
            self.department_id = False
        else:
            self.contractor_id = False

    # @api.constrains('need_contractor', 'product_id')
    # def _check_product_id_required(self):
    #     for record in self:
    #         if record.need_contractor and not record.product_id:
    #             raise ValidationError(_("The Product field is required"))

    # @api.constrains('need_contractor', 'department_id')
    # def _check_department_id_required(self):
    #     for record in self:
    #         if not record.need_contractor and not record.department_id:
    #             raise ValidationError(_("The Department field is required"))

    @api.onchange('product_id')
    def _onchange_product_id(self):
        self._calculate_planned_execution_cost()

    # TODO: Think about better way to do this
    @api.onchange('operation_id')
    @api.constrains('operation_id')
    def hl_process_update_tmc(self):
        for rec in self:
            rec.write({
                'plan_supplies_material_line_ids': rec.hl_update_tmc_command(rec.operation_id.supplies_material_ids),
                'plan_component_line_ids': rec.hl_update_tmc_command(rec.operation_id.component_ids),
                'plan_tool_line_ids': rec.hl_update_tmc_command(rec.operation_id.tools_equipment_ids)
            })

    @api.constrains('plan_supplies_material_line_ids', 'plan_component_line_ids', 'plan_tool_line_ids')
    def hl_process_update_higher_tmc(self):
        for rec in self:
            for higher in rec.child_operation_line_ids:
                higher.hl_process_update_tmc()

    def hl_update_tmc_command(self, lines_from_operation):
        delete_command = [(2, line.id) for line in lines_from_operation]
        create_command = self.hl_lines_create_command(
            vals={
                'operation_id': self.operation_id.id,
                'maintenance_plan_id': self.maintenance_plan_id.id,
                'original_maintenance_plan_id': self.original_maintenance_plan_id.id,
                'maintenance_request_id': self.maintenance_request_id.id,
                'maintenance_map_id': self.maintenance_map_id.id
            },
            lines_from_operation=lines_from_operation
        )

        return delete_command + create_command

    def hl_lines_create_command(self, vals, lines_from_operation):
        return [
            (0, 0, {
                'operation_id': vals.get('operation_id'),
                'maintenance_plan_id': vals.get('maintenance_plan_id'),
                'original_maintenance_plan_id': vals.get('original_maintenance_plan_id'),
                'maintenance_request_id': vals.get('maintenance_request_id'),
                'maintenance_map_id': vals.get('maintenance_map_id'),
                'product_categ_id': line.product_id.categ_id.id,
                'product_id': line.product_id.id,
                'quantity': line.quantity,
                'product_uom': line.product_uom.id,
            })
            for line in lines_from_operation
        ]

    @api.model_create_multi
    def create(self, vals_list):

        MP = self.env['maintenance.plan']
        MR = self.env['maintenance.request']
        # MO = self.env['maintenance.operations']

        for vals in vals_list:
            if 'original_maintenance_plan_id' not in vals and 'maintenance_plan_id' in vals:
                vals['original_maintenance_plan_id'] = vals['maintenance_plan_id']

            request = MR.browse(vals.get('maintenance_request_id')) if vals.get('maintenance_request_id') else None
            plan = MP.browse(vals.get('maintenance_plan_id')) if vals.get('maintenance_plan_id') else None
            # operation = MO.browse(vals.get('operation_id')) if vals.get('operation_id') else None

            if (request and not request.equipment_id) or (plan and not plan.equipment_id):
                raise ValidationError(_('Add Equipment!'))

            # # Move tmc_line without operation_line in ierarchy
            # if plan.id and plan.id == vals.get('origin_plan_id'):
            #     copy_vals = vals.copy()
            #     child_ids = []
            #     for p in plan.higher_plan_ids:
            #         copy_vals['maintenance_plan_id'] = p.id
            #         child_ids.append((0, 0, copy_vals))
            #     vals['child_operation_line_ids'] = child_ids

            # vals['plan_component_line_ids'] = self.hl_lines_create_command(
            #     vals, operation.component_ids)
            # vals['plan_supplies_material_line_ids'] = self.hl_lines_create_command(
            #     vals, operation.supplies_material_ids)
            # vals['plan_tool_line_ids'] = self.hl_lines_create_command(
            #     vals, operation.tools_equipment_ids)
            # childs = []
            # for p in plan.higher_plan_id:
            #     vals_for_higher_plan = vals.copy()
            #     for line in vals_for_higher_plan['plan_component_line_ids']:
            #         vals['maintenance_plan_id'] = p.id
            #         line[2]['maintenance_plan_id'] = p.id
            #     for line in vals_for_higher_plan['plan_supplies_material_line_ids']:
            #         line[2]['maintenance_plan_id'] = p.id
            #     for line in vals_for_higher_plan['plan_tool_line_ids']:
            #         line[2]['maintenance_plan_id'] = p.id
            #     childs.append(vals_for_higher_plan)
            # if childs:
            #     vals['child_operation_line_ids'] = childs

        return super().create(vals_list)
        # records._calculate_planned_execution_cost()
        # return records

    def unlink(self):
        for record in self.sudo():
            for work_order_operation_line in (
                    self.sudo().env['work.order.operation.line'].search([
                        ('maintenance_operation_line_id', '=', record.id),
                    ])
            ):
                work_order_operation_line.unlink()
        return super(MaintenanceOperationLine, self.sudo()).unlink()

    @api.constrains('product_id')
    def _calculate_planned_execution_cost(self):
        for rec in self:
            company = rec.maintenance_plan_id.company_id or rec.maintenance_request_id.company_id
            rec.planned_execution_cost = rec.product_id.with_company(company).hl_planned_price

    def _get_department_id_domain(self):
        company = (
                self.maintenance_request_id.company_id
                or self.maintenance_plan_id.company_id
                or self.env.company
        )
        if self.operation_id:
            needed_qualification_ids = self.operation_id.qualification_ids
            if self.maintenance_request_id.equipment_id:
                needed_qualification_ids |= (
                    self.maintenance_request_id.equipment_id.competence_ids)
            employees_with_skills = (
                needed_qualification_ids
                .get_employees_with_higher_levels_qualifications(
                    needed_qualification_ids
                )
            )
            departments = (
                employees_with_skills.mapped('department_id')
                .filtered(lambda a: a.hd_alias)
                .filtered(lambda x: x.company_id.id == company.id)
            ).ids
        else:
            departments = []

        return [('id', 'in', departments)]

    def remove_any_line_default_method(
            self, unlink_model, search_ids, search_field
    ):
        for operation_line in self:
            existing_records = self.env[unlink_model].search([
                (search_field, 'in', search_ids),
                ('maintenance_operation_line_id', '=', operation_line.id)
            ])
            existing_records.unlink()
