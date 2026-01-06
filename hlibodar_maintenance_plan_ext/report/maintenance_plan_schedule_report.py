from odoo import fields, models, tools


class MaintenancePlanScheduleReport(models.Model):
    _name = 'maintenance.plan.schedule.report'
    _description = "Current Plan Maintenance Schedule"
    _auto = False
    _order = "id desc"

    maintenance_request_id = fields.Many2one(
        'maintenance.request', string='Request for TO',
    )
    equipment_id = fields.Many2one(
        'maintenance.equipment', string='Equipments',
    )
    equipment_category_id = fields.Many2one(
        'maintenance.equipment.category', string='Equipment Category',
    )
    schedule_id = fields.Many2one(
        'maintenance.plan.schedule', string="Schedule"
    )
    maintenance_kind_id = fields.Many2one('maintenance.kind')
    major_maintenance_type = fields.Selection([
        ('current', 'Current'),
        ('major', 'Major'),
    ], default="current", string='Maintenance type')

    components_planned_cost = fields.Float("Planned components Cost")
    contractor_planned_execution_cost = fields.Float("Planned contractor Cost")
    supply_material_planned_cost = fields.Float("Planned Supply material Cost")
    total_planned_cost = fields.Float("Planned Cost")

    request_date = fields.Date(
        help="Date requested for the maintenance to happen",
    )
    close_date = fields.Date(
        help="Date the maintenance was finished.",
    )
    schedule_date = fields.Datetime('Scheduled Date')

    start_schedule_date = fields.Date()
    end_schedule_date = fields.Date()

    def init(self):
        tools.drop_view_if_exists(self._cr, 'maintenance_plan_schedule_report')
        self._cr.execute(
            """
            CREATE OR REPLACE VIEW maintenance_plan_schedule_report AS (
                select
                    sch.maintenance_request_id as id,
                    main.id as maintenance_request_id,
                    main.name as name,
                    main.components_planned_cost as components_planned_cost,
                    main.supply_material_planned_cost
                        as supply_material_planned_cost,
                    main.contractor_planned_execution_cost
                        as contractor_planned_execution_cost,
                    main.total_planned_cost as total_planned_cost,
                    main.request_date as request_date,
                    main.close_date as close_date,
                    main.schedule_date as schedule_date,
                    m_kind.major_maintenance_type as major_maintenance_type,
                    eq.category_id as equipment_category_id,
                    main.equipment_id as equipment_id,
                    main.maintenance_kind_id as maintenance_kind_id,
                    main_sch.id as schedule_id

                    from maintenance_schedule_request_rel as sch
                    join maintenance_plan_schedule as main_sch
                    on sch.maintenance_plan_schedule_id = main_sch.id
                    join maintenance_request as main
                    on sch.maintenance_request_id = main.id
                    join maintenance_kind as m_kind
                    on main.maintenance_kind_id = m_kind.id
                    join maintenance_equipment as eq
                    on main.equipment_id = eq.id
                    join maintenance_stage as stage
                    on main.stage_id = stage.id
                    where
                        main.maintenance_type = 'preventive'
            )
            """
        )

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
