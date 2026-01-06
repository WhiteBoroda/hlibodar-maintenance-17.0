import logging

from odoo import api, models, _, SUPERUSER_ID
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class Skill(models.Model):
    _inherit = 'hr.skill'

    @api.model_create_multi
    def create(self, vals_list):
        skills = super().create(vals_list)
        skill_type_id = skills.skill_type_id
        skill_level_ids = skill_type_id.skill_level_ids
        qualification = self.env['qualification'].with_user(SUPERUSER_ID)
        data = []
        existed_qualifications = qualification.search([
            ('skill_type_id', '=', skill_type_id.id),
            ('skill_id', 'in', skills.ids),
        ])
        if not existed_qualifications:
            for skill in skills:
                for level in skill_level_ids:
                    data.append({
                        'name': f"{skill_type_id.name} {skill.name} "
                                f"{level.name}",
                        'skill_type_id': skill_type_id.id,
                        'skill_id': skill.id,
                        'skill_level_id': level.id,
                    })
        else:
            raise UserError(_("Such skill already exists"))
        new_data = sorted(data, key=lambda d: d['skill_id'])
        qualification.create(new_data)
        return skills

    def write(self, values):
        # rename qualification if skill name was changed
        _logger.info(f"\nWRITE Skill\n{values}")
        old_name = self.name
        skills = super().write(values)
        if 'name' in values:
            new_name = self.name
            skill_type_id = self.skill_type_id
            existed_qualifications = (
                self.env['qualification'].with_user(SUPERUSER_ID).search([
                    ('skill_type_id', '=', skill_type_id.id),
                    ('skill_id', '=', self.id),
                ])
            )
            for q in existed_qualifications:
                q_new_name = q.name.replace(old_name, new_name)
                q.name = q_new_name
        return skills
