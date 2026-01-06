from odoo import fields, models


class MaintenanceScheduleRequestRel(models.Model):
    _name = 'maintenance.schedule.request.rel'
    _description = 'Maintenance Schedule Request Rel'

    maintenance_request_id = fields.Many2one(
        'maintenance.request',
        required=True, index=True
    )
    maintenance_plan_schedule_id = fields.Many2one(
        'maintenance.plan.schedule',
        required=True
    )

    contractor_planned_execution_cost = fields.Float()
    components_planned_cost = fields.Float()
    supply_material_planned_cost = fields.Float()
    total_planned_cost = fields.Float('Planned Cost')

    maintenance_kind_id = fields.Many2one('maintenance.kind')
    major_maintenance_type = fields.Selection([
        ('current', 'Current'),
        ('major', 'Major')
    ])

    equipment_id = fields.Many2one('maintenance.equipment')
    equipment_category_id = fields.Many2one('maintenance.equipment.category')

    request_date = fields.Date()
    close_date = fields.Date()
    schedule_date = fields.Datetime()
    hl_computed = fields.Boolean(compute='_compute_all_data_field')

    def _compute_all_data_field(self):
        for rec in self:
            rec.write({
                'contractor_planned_execution_cost':
                    rec.maintenance_request_id.contractor_planned_execution_cost,
                'components_planned_cost':
                    rec.maintenance_request_id.components_planned_cost,
                'supply_material_planned_cost':
                    rec.maintenance_request_id.supply_material_planned_cost,
                'total_planned_cost':
                    rec.maintenance_request_id.total_planned_cost,
                'maintenance_kind_id':
                    rec.maintenance_request_id.maintenance_kind_id.id,
                'major_maintenance_type':
                    rec.maintenance_kind_id.major_maintenance_type,
                'equipment_id':
                    rec.maintenance_request_id.equipment_id.id,
                'equipment_category_id':
                    rec.maintenance_request_id.equipment_id.category_id.id,
                'schedule_date':
                    rec.maintenance_request_id.schedule_date,
                'request_date':
                    rec.maintenance_request_id.request_date,
                'close_date':
                    rec.maintenance_request_id.close_date,
                'hl_computed':
                    True,
            })

    def action_open_equipment_in_new_tab(self):
        self.ensure_one()
        model = 'maintenance.equipment'
        record_id = self.env.context.get('equipment_id')
        menu_id = self.env.ref('maintenance.menu_maintenance_title').id
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web#model={model}&id={record_id}&menu_id={menu_id}&view_type=form',
            'target': 'new',
        }

    def action_open_request_in_new_tab(self):
        self.ensure_one()
        model = 'maintenance.request'
        record_id = self.env.context.get('maintenance_request_id')
        menu_id = self.env.ref('maintenance.menu_maintenance_title').id
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web#model={model}&id={record_id}&menu_id={menu_id}&view_type=form',
            'target': 'new',
        }
