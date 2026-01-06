from odoo import models, fields


class MeasurableIndicatorsRule(models.Model):
    _name = "measurable.indicators.rule"
    _description = "Measurable Indicators Rule"

    measurable_indicator_id = fields.Many2one(
        'measurable.indicators', string='Measurable Indicator'
    )
    control_type = fields.Selection([
        ('work_norm', 'Work Norm'),
        ('normative_limits', 'Normative Limits'),
    ])
    interval_index = fields.Float()
    min_index = fields.Float()
    max_index = fields.Float()
    action_on_achievement = fields.Selection([
        ('notification', 'Notification'),
        ('schedule_change', 'Schedule Change'),
    ], string='Action on Achievement')
    min_days_to_maintenance = fields.Integer(
        string="Minimum Days to Next Maintenance"
    )
    schedule_change_rule = fields.Selection([
        (
            'change_all_scheduled_maintenance',
            'Change All Scheduled Maintenance'
        ),
        ('change_nearest_maintenance', 'Change Nearest Maintenance')
    ])
