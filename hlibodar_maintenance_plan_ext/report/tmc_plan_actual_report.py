from odoo import fields, models, tools


class TmcPlanActualReport(models.Model):
    _name = 'tmc.plan.actual.report'
    _description = 'TMC Plan Actual Report'
    _auto = False

    schedule_id = fields.Many2one('maintenance.plan.schedule')
    maintenance_request_id = fields.Many2one('maintenance.request')
    maintenance_kind_id = fields.Many2one('maintenance.kind')
    maintenance_equipment_id = fields.Many2one("maintenance.equipment")
    request_date = fields.Date()
    product_id = fields.Many2one('product.product', 'Product')
    product_uom_id = fields.Many2one('uom.uom', 'Unit of Measure')
    planned_quantity = fields.Float()
    actual_quantity = fields.Float()
    planned_cost = fields.Float(digits='Product Price')
    actual_cost = fields.Float(digits='Product Price')

    def init(self):
        tools.drop_view_if_exists(self._cr, self._table)
        self._cr.execute(
            """
            create or replace view tmc_plan_actual_report as (
                select
                    ROW_NUMBER() OVER () AS id,
                    sch_req_rel.maintenance_plan_schedule_id as schedule_id,
                    req.id as maintenance_request_id,
                    req.equipment_id as maintenance_equipment_id,
                    req.maintenance_kind_id as maintenance_kind_id,
                    req.request_date as request_date,
                    plan_data.product_id AS product_id,
                    plan_data.product_uom_id AS product_uom_id,
                    plan_data.planned_quantity AS planned_quantity,
                    plan_data.planned_cost AS planned_cost,
                    COALESCE(actual_data.actual_quantity, 0) AS actual_quantity,
                    COALESCE(actual_data.actual_cost, 0) AS actual_cost
                from
                    maintenance_schedule_request_rel as sch_req_rel
                inner join
                    maintenance_request as req
                    on req.id = sch_req_rel.maintenance_request_id
                inner join
                    (
                        select
                            maintenance_request_id,
                            product_id,
                            product_uom as product_uom_id,
                            sum(quantity) as planned_quantity,
                            sum(planned_cost) as planned_cost
                        from
                            plan_component_line
                        group by
                            maintenance_request_id,
                            product_id,
                            product_uom
                    ) as plan_data
                    on plan_data.maintenance_request_id = req.id
                left join
                    (
                        select
                            wo.maintenance_request_id,
                            wo_tmc.product_id,
                            wo_tmc.product_uom as product_uom_id,
                            sum(wo_tmc.actual_used) as actual_quantity,
                            sum(wo_tmc.real_cost) as actual_cost
                        from
                            work_order as wo
                        inner join
                            work_order_tmc_line as wo_tmc
                            on wo_tmc.work_order_id = wo.id
                        where stage = 'done'
                        group by
                            wo.maintenance_request_id,
                            wo_tmc.product_id,
                            wo_tmc.product_uom
                    ) as actual_data
                    on actual_data.maintenance_request_id = req.id
                        and actual_data.product_id = plan_data.product_id
                        and actual_data.product_uom_id = plan_data.product_uom_id
            )
            """,
        )

    def action_open_tmc_plan_actual_report(self):
        cur_schedule = self.env['maintenance.plan.schedule'].search([
            ('company_id', '=', self.env.company.id),
            ('is_current_schedule', '=', True),
        ])
        if not cur_schedule:
            return None
        return cur_schedule.action_open_tmc_plan_actual_report()
