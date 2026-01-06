from odoo import models


class ProductProduct(models.Model):
    _inherit = 'product.product'

    def action_open_component_lines(self):
        self.ensure_one()
        schedule_id = self.env.context.get('maintenance_plan_schedule_id')
        plan_component_lines = (
            self.env['maintenance.plan.schedule'].browse(schedule_id)
            .maintenance_request_ids.plan_component_line_ids
            .filtered(lambda r: r.product_id == self)
        )
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'plan.component.line',
            'view_mode': 'tree',
            'view_id': self.env.ref('hlibodar_maintenance_plan_ext.plan_hlibodar_line_view_tree').id,
            'target': 'new',
            'domain': [('id', 'in', plan_component_lines.ids)],
        }

    def action_open_component_lines_in_plan(self):
        self.ensure_one()
        schedule_id = self.env.context.get('maintenance_plan_schedule_id')
        plan_component_lines = (
            self.env['maintenance.plan.schedule'].browse(schedule_id)
            .maintenance_request_ids.maintenance_plan_id.plan_component_line_ids
            .filtered(lambda r: r.product_id == self and r.original_maintenance_plan_id == r.maintenance_plan_id)
        )
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'plan.component.line',
            'view_mode': 'tree',
            'view_id': self.env.ref('hlibodar_maintenance_plan_ext.plan_hlibodar_line_view_tree__from_plan').id,
            'target': 'new',
            'domain': [('id', 'in', plan_component_lines.ids)],
            'context': {'from_schedule': 1},
        }

    def action_open_material_lines(self):
        self.ensure_one()
        schedule_id = self.env.context.get('maintenance_plan_schedule_id')
        plan_material_lines = (
            self.env['maintenance.plan.schedule'].browse(schedule_id)
            .maintenance_request_ids.plan_supplies_material_line_ids
            .filtered(lambda r: r.product_id == self)
        )
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'plan.supplies.material.line',
            'view_mode': 'tree',
            'view_id': self.env.ref('hlibodar_maintenance_plan_ext.plan_hlibodar_line_view_tree').id,
            'target': 'new',
            'domain': [('id', 'in', plan_material_lines.ids)],
        }

    def action_open_operation_lines(self):
        self.ensure_one()
        schedule_id = self.env.context.get('maintenance_plan_schedule_id')
        maintenance_operation_lines = (
            self.env['maintenance.plan.schedule'].browse(schedule_id)
            .maintenance_request_ids.maintenance_operation_line_ids
            .filtered(lambda r: r.product_id == self)
        )
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'maintenance.operation.line',
            'view_mode': 'tree',
            'view_id': self.env.ref('hlibodar_maintenance_plan_ext.maintenance_operation_line_view_tree').id,
            'target': 'new',
            'domain': [('id', 'in', maintenance_operation_lines.ids)],
            'context': {'edit': 0}
        }
