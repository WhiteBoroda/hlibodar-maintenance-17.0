import logging
import random

import deepl

from odoo import Command, _, api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class MaintenanceOperations(models.Model):
    _name = "maintenance.operations"
    _description = "Maintenance Operations"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    # _order = "id DESC"
    _order = "name"

    name = fields.Char(required=True, translate=True, tracking=True)
    active = fields.Boolean(default=True)
    duration = fields.Float(
        string='Regulatory duration of works (h)', tracking=True
    )
    description = fields.Html(
        translate=True, sanitize_style=True,
    )
    description_ua = fields.Html('Description (UA)', sanitize_style=True)
    # m_operation_labor_cost_line_ids = fields.One2many(
    #     'maintenance.operation.labor.cost', 'maintenance_operation_id',
    #     'Duration', limit=1
    # )

    component_ids = fields.One2many(
        'maintenance.component', 'operation_id', string='Components', copy=True,
    )
    components_product_bl_domain = fields.One2many(
        'product.product', compute='_compute_components_product_bl_domain',
    )
    supplies_material_ids = fields.One2many(
        'maintenance.supplies.material', 'operation_id', string='Supplies and Material', copy=True,
    )
    materials_product_bl_domain = fields.One2many(
        'product.product', compute='_compute_materials_product_bl_domain',
    )
    tools_equipment_ids = fields.One2many(
        'maintenance.tools.equipment', 'operation_id', string='Tools and Equipment', copy=True,
    )
    product_id = fields.Many2one(
        'product.product', string="Service", domain=[('hd_is_service', '=', True)],
    )

    # employee_skill_ids = fields.One2many(
    #     'hr.employee.skill', 'operation_id',
    #     string="Necessary qualification", required=True
    # )
    qualification_ids = fields.Many2many('qualification',
                                         'operation_qualification_rel',
                                         'operation_id',
                                         'qualification_id',
                                         string="Necessary qualifications",
                                         required=True)
    number_of_employees = fields.Integer(string="Number of employees", required=True, default=1)
    map_ids = fields.Many2many('maintenance.map', string='Technological maps')
    maps_count = fields.Integer(compute='_compute_maps_count')
    # hd_company_ids = fields.Many2many(
    #     'res.company', string='Companies',
    # )

    @api.depends('component_ids', 'component_ids.product_id')
    def _compute_components_product_bl_domain(self):
        for rec in self:
            rec.components_product_bl_domain = [Command.set(rec.component_ids.product_id.ids)]

    @api.depends('supplies_material_ids', 'supplies_material_ids.product_id')
    def _compute_materials_product_bl_domain(self):
        for rec in self:
            rec.materials_product_bl_domain = [Command.set(rec.supplies_material_ids.product_id.ids)]

    @api.depends('map_ids')
    def _compute_maps_count(self):
        for rec in self:
            if rec.map_ids:
                rec.maps_count = len(rec.map_ids)
            else:
                rec.maps_count = 0

    @api.constrains('duration')
    def _check_duration(self):
        for rec in self:
            if rec.duration <= 0:
                raise UserError(_('Duration must be greater than 0!'))

    @api.constrains('number_of_employees')
    def _check_number_of_employees(self):
        for rec in self:
            if rec.number_of_employees <= 0:
                raise UserError(_('Number of employees must be greater than 0!'))

    def write(self, values):
        result = super(MaintenanceOperations, self).write(values)
        for rec in self:
            if rec.duration <= 0:
                raise UserError(_("Duration must be greater than 0!"))
            if rec.number_of_employees <= 0:
                raise UserError(_(
                    "Number of employees must be greater than 0!"
                ))
        return result

    # Todo: Need to drop after
    # @api.model_create_multi
    # def create(self, vals_list):
    #     for record in vals_list:
    #         if ('m_operation_labor_cost_line_ids' not in record
    #             or len(record.get('m_operation_labor_cost_line_ids')) < 1):
    #             raise UserError(_("Add at least one labor cost line!"))
    #     result = super(MaintenanceOperations, self).create(vals_list)
    #     for rec in result:
    #         for line in rec.m_operation_labor_cost_line_ids:
    #             rec.duration = line.regulatory_duration_of_works
    #     return result

    def action_maps_by_operation(self):
        return {
            'name': _('Technological maps'),
            'type': 'ir.actions.act_window',
            'res_model': 'maintenance.map',
            'view_mode': 'tree,form',
            'domain': [('operation_ids', '=', self.id)],
            'target': 'current',
        }

    def translate_to_ua(self, auth_key):
        if not self:
            return
        translator = deepl.Translator(auth_key)
        # records_to_translate = self.mapped(
        #     lambda x: re.sub('^<p>|</p>$', '', x.description)
        # )
        results = translator.translate_text(
            self.mapped('description'), target_lang='UK',
            preserve_formatting=True, tag_handling='html',
        )
        billed_chars = 0
        for record, result in zip(self, results):
            billed_chars += result.billed_characters
            # record.description_ua = '<p>{}</p>'.format(result.text)
            record.description_ua = result.text
            # _logger.info('INITIAL: %s', record.description)
            # _logger.info('TRANSLATED: %s', result.text)
        _logger.info('BILLED CHARS: %s', billed_chars)

    def set_random_qualifications(self):
        power_qual = self.env['qualification'].search([
            ('name', '=', 'Енергетика Електромонтер рем. і осбл. електрооблад. 4 Розряд')
        ])
        mech_qual = self.env['qualification'].search([
            ('name', '=', 'Механіка Слюсар-ремонтник 4 Розряд')
        ])
        for rec in self:
            qual_to_write = random.choice([power_qual, mech_qual])  # nosec B311
            rec.qualification_ids = [Command.set([qual_to_write.id])]
