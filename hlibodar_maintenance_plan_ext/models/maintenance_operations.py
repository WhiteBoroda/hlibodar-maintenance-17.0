from odoo import api, models


class MaintenanceOperation(models.Model):
    _inherit = "maintenance.operations"

    # hd_company_ids = fields.Many2many(compute='_compute_company_ids')
    #
    # def _compute_company_ids(self):
    #     for rec in self:
    #         rec.hd_company_ids = self.env['maintenance.operation.line'].sudo().search([
    #                 ('maintenance_plan_id', '!=', False),
    #                 ('operation_id', '=', rec.id),
    #             ]).maintenance_plan_id.sudo().company_id
    @api.constrains('component_ids', 'supplies_material_ids', 'tools_equipment_ids')
    def _check_tmc_component_ids(self):
        MOL = self.env['maintenance.operation.line']
        for rec in self:

            operation_lines = MOL.search([
                ('operation_id', '=', rec.id),
                ('maintenance_plan_id', '!=', False),
                ('maintenance_request_id', '=', False)
            ]).filtered(
                lambda x: x.maintenance_plan_id == x.original_maintenance_plan_id
            )
            operation_lines.hl_process_update_tmc()
            for plan in operation_lines.mapped('maintenance_plan_id'):
                plan.hl_update_lines_from_lower_plan()
                plan.hl_update_lines_from_map()
                plan.hl_update_lines_hierarchy_on_higher_plans()
