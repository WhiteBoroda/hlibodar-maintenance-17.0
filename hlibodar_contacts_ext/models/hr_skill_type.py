from odoo import models, SUPERUSER_ID


class SkillType(models.Model):
    _inherit = 'hr.skill.type'

    def write(self, values):
        # rename qualification if skill type name was changed
        old_name = self.name
        result = super().write(values)
        if 'name' in values:
            existed_qualifications = (
                self.env['qualification'].with_user(SUPERUSER_ID).search([
                    ('skill_type_id', '=', self.id)
                ])
            )
            new_name = self.name
            for q in existed_qualifications:
                q_new_name = q.name.replace(old_name, new_name)
                q.name = q_new_name
        return result
