from odoo import fields, models, tools


class MaintenanceScheduleReport(models.Model):
    _name = 'maintenance.schedule.report'
    _description = "Current Maintenance Schedule"
    _auto = False
    _order = "id desc"

    name = fields.Char()
    maintenance_request_id = fields.Many2one(
        'maintenance.request', string='Request for TO',
    )
    equipment_id = fields.Many2one(
        'maintenance.equipment', string='Equipments',
    )
    equipment_category_id = fields.Many2one(
        'maintenance.equipment.category', string='Equipment Category',
    )
    maintenance_kind_id = fields.Many2one('maintenance.kind')
    maintenance_type = fields.Char()
    major_maintenance_type = fields.Selection([
        ('current', 'Current'),
        ('major', 'Major')
    ], default="current", string="Maintenance type")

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
    operation_actual_cost_works = fields.Float(
        "Operation Actual Cost", compute='_compute_actual_costs', store=True,
    )
    tmc_actual_cost = fields.Float(
        "TMC Actual Cost", compute='_compute_actual_costs', store=True,
    )
    total_actual_cost = fields.Float(
        compute='_compute_actual_costs', store=True,
    )

    def init(self):
        tools.drop_view_if_exists(self._cr, 'maintenance_schedule_report')
        stage_draft = self.env.ref('hlibodar_data.draft')
        (
            self.sudo().with_context(context_today=fields.Date.today())
            ._cr.execute(
                """
                CREATE OR REPLACE VIEW maintenance_schedule_report AS (
                    select
                        main.id as id,
                        main.id as maintenance_request_id,
                        main.name as name,
                        main.maintenance_type as maintenance_type,
                        main.operation_actual_cost_works
                            as operation_actual_cost_works,
                        main.components_planned_cost
                            as components_planned_cost,
                        main.tmc_actual_cost as tmc_actual_cost,
                        main.total_actual_cost as total_actual_cost,
                        main.supply_material_planned_cost
                            as supply_material_planned_cost,
                        main.contractor_planned_execution_cost
                            as contractor_planned_execution_cost,
                        main.total_planned_cost as total_planned_cost,
                        main.request_date as request_date,
                        main.close_date as close_date,
                        main.schedule_date as schedule_date,
                        m_kind.major_maintenance_type
                            as major_maintenance_type,
                        eq.category_id as equipment_category_id,
                        main.equipment_id as equipment_id,
                        main.maintenance_kind_id as maintenance_kind_id

                        from maintenance_request as main
                        join maintenance_kind as m_kind
                        on main.maintenance_kind_id = m_kind.id
                        join maintenance_equipment as eq
                        on main.equipment_id = eq.id
                        join maintenance_stage as stage
                        on main.stage_id = stage.id
                        where
                            main.archive = false
                            and main.maintenance_type = 'preventive'
                            and main.stage_id != %s
                        group by
                            m_kind.major_maintenance_type, eq.category_id,
                            main.equipment_id, main.maintenance_kind_id,
                            main.id
                        order by
                            m_kind.major_maintenance_type, eq.category_id,
                            main.equipment_id, main.maintenance_kind_id
                )
                """, (stage_draft.id,)
            )
        )
