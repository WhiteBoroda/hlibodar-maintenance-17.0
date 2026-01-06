import datetime

from odoo import _, fields, models, SUPERUSER_ID


class UnderRevisionComment(models.TransientModel):
    _name = "under.revision.comment"
    _description = "Under Revision Comment"

    comment = fields.Text(required=True)

    def action_confirm_comment(self):
        author_id = self.env.user
        res_model_id = self.env['ir.model'].sudo().search([
            ('model', '=', 'maintenance.plan.schedule'),
        ])
        activity_type_id = self.env.ref('hlibodar_maintenance_plan_ext.mail_activity_maintenance_schedule')  # noqa E501
        m_plan_schedule_id = self.env['maintenance.plan.schedule'].browse(
            self.env.context.get('active_id')
        )
        mail_activity_id = m_plan_schedule_id.activity_ids.filtered(
            lambda s: s.activity_type_id == activity_type_id
        ).filtered(
            lambda s: s.state != 'done'
        )
        if mail_activity_id:
            mail_activity_id.with_user(SUPERUSER_ID)._action_done(
                feedback=_(
                    "Cancelled with %(author)s comment: %(comment)s",
                    author=author_id.name, comment=self.comment
                )
            )
        if m_plan_schedule_id:
            m_plan_schedule_id.with_user(SUPERUSER_ID).write({
                'activity_ids': [(0, 0, {
                    'activity_type_id': activity_type_id.id,
                    'date_deadline':
                        datetime.datetime.now() +
                        datetime.timedelta(days=5),
                    'user_id': m_plan_schedule_id.create_uid.id,
                    'res_model_id': res_model_id.id,
                    'note': _(
                        "<p>Schedule is on revision with comment "
                        "from %(author)s:</p><p>%(author)s</p>",
                        author=author_id.name, comment=self.comment)
                })]
            })
        m_plan_schedule_id.button_for_revision()
