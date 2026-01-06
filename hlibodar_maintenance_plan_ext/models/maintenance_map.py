from odoo import api, fields, models


class MaintenanceMap(models.Model):
    _inherit = 'maintenance.map'

    plan_ids = fields.One2many('maintenance.plan', 'maintenance_map_id')
    # company_ids = fields.Many2many(compute='_compute_company_ids')

    @api.constrains('operation_ids', 'component_ids', 'supplies_material_ids')
    def _check_tmc_component_ids(self):
        MP = self.env['maintenance.plan'].sudo().search([
            ('maintenance_map_id', '=', self.id)
        ])
        for plan in MP:
            # TODO: need update new operation_lines without product_id check?
            plan.hl_update_lines_from_map()
            plan.hl_update_lines_hierarchy_on_higher_plans()

    @api.depends('operation_ids.duration')
    def _compute_duration(self):
        for rec in self:
            if rec.operation_ids:
                rec.duration = sum(rec.operation_ids.mapped('duration'))
            else:
                rec.duration = 0

    # @api.depends('plan_ids.company_id')
    # def _compute_company_ids(self):
    #     for rec in self:
    #         if rec.plan_ids:
    #             rec.company_ids = rec.plan_ids.sudo().company_id
    #         else:
    #             rec.company_ids = None
