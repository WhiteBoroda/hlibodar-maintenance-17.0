from odoo import api, models, _, SUPERUSER_ID
from odoo.exceptions import UserError


class SkillLevelInherit(models.Model):
    _inherit = 'hr.skill.level'

    @api.model_create_multi
    def create(self, vals_list):
        # In this model we have all three id - skill_type_id, skill_id,
        # skill_level_id, so we are able to create a qualification
        levels = super().create(vals_list)
        skill_type_id = levels.skill_type_id
        qualification = self.env['qualification'].with_user(SUPERUSER_ID)
        skills = self.env['hr.skill'].with_user(SUPERUSER_ID)
        data = []
        skill_ids = skills.search([('skill_type_id', '=', skill_type_id.id)])
        existed_qualifications = qualification.search([
            ('skill_type_id', '=', skill_type_id.id),
            ('skill_id', 'in', skill_ids.ids),
            ('skill_level_id', 'in', levels.ids)
        ])
        if not existed_qualifications:
            for rec in levels:
                for skill in skill_ids:
                    data.append({
                        'name': f"{rec.skill_type_id.name} {skill.name} "
                                f"{rec.name}",
                        'skill_type_id': rec.skill_type_id.id,
                        'skill_id': skill.id,
                        'skill_level_id': rec.id,
                    })
        else:
            raise UserError(_("Such level already exists"))
        new_data = sorted(data, key=lambda d: d['skill_id'])
        qualification.create(new_data)
        return levels

    def write(self, values):
        # rename qualification if level name was changed
        old_name = self.name if len(self.ids) == 1 else ''
        levels = super().write(values)
        if 'name' in values:
            new_name = self.name
            skill_type_id = self.skill_type_id
            qualification = self.env['qualification'].with_user(SUPERUSER_ID)
            skills = self.env['hr.skill'].with_user(SUPERUSER_ID)
            skill_ids = skills.search([
                ('skill_type_id', '=', skill_type_id.id)
            ])
            existed_qualifications = qualification.search([
                ('skill_type_id', '=', skill_type_id.id),
                ('skill_id', 'in', skill_ids.ids),
                ('skill_level_id', '=', self.id),
            ])
            for q in existed_qualifications:
                q_new_name = q.name.replace(old_name, new_name)
                q.name = q_new_name
        return levels
