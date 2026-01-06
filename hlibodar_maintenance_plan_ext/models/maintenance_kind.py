from odoo import fields, models, api, _
from odoo.exceptions import ValidationError


class MaintenanceKind(models.Model):

    _inherit = "maintenance.kind"
    _description = "Maintenance Kind"
    _order = "sequence"

    major_maintenance_type = fields.Selection(
        selection=[
            ('current', 'Current'),
            ('major', 'Major')
        ],
        default="current", string="Maintenance type",
    )

    lower_kind_id = fields.Many2one(
        'maintenance.kind',
        domain="[('id', '!=', id)]",
        ondelete='restrict',
    )
    higher_kind_ids = fields.One2many(
        'maintenance.kind',
        'lower_kind_id',
        readonly=True,
    )
    sequence = fields.Integer()

    @api.onchange('lower_kind_id')
    def onchange_lower_kind_id(self):
        if not self.lower_kind_id:
            return

        lower_kind_exists = self.env['maintenance.kind'].search([
            ('lower_kind_id', '=', self.lower_kind_id.id)
        ])
        if lower_kind_exists:
            raise ValidationError(_('Such lower kind already exists.'))

    def fix_main_line_in_plans(self):
        plans = self.env['maintenance.plan'].search([])
        for plan in plans:
            plan.update_original_plans()

    def set_hierarchy_for_existing_records(self):
        plans = self.env['maintenance.plan'].search([('lower_plan_id', '=', False)])
        for plan in plans:
            if plan.maintenance_kind_id and plan.interval:
                lower_plan_id = plan.get_default_lower_plan_id()
                if lower_plan_id and lower_plan_id.interval:
                    if plan.interval % lower_plan_id.interval == 0:
                        plan.lower_plan_id = lower_plan_id

    def update_lines_hierarchy_on_higher_plans(self):
        plans = self.env['maintenance.plan'].search([
            ('lower_plan_id', '=', False),
            # ('maintenance_kind_id', '=', self.id)
        ])
        for plan in plans:
            plan.hl_update_lines_hierarchy_on_higher_plans()
