# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _, SUPERUSER_ID
from odoo.exceptions import UserError


class EmployeeSkill(models.Model):
    _inherit = 'hr.employee.skill'

    partner_id = fields.Many2one('res.partner', ondelete='cascade')
    employee_id = fields.Many2one(
        'hr.employee', required=False, ondelete='cascade'
    )

    @api.model_create_multi
    def create(self, vals_list):
        result = super(EmployeeSkill, self.sudo()).create(vals_list)
        qualification = self.env['qualification'].with_user(SUPERUSER_ID)
        for rec in result:
            qualification_id = qualification.search([
                ('skill_type_id', '=', rec.skill_type_id.id),
                ('skill_id', '=', rec.skill_id.id),
                ('skill_level_id', '=', rec.skill_level_id.id),
            ])
            if not qualification_id:
                data = {
                    'name': f"{rec.skill_type_id.name} {rec.skill_id.name} "
                            f"{rec.skill_level_id.name}",
                    'skill_type_id': rec.skill_type_id.id,
                    'skill_id': rec.skill_id.id,
                    'skill_level_id': rec.skill_level_id.id,
                }
                if rec.partner_id:
                    data['partner_ids'] = [(4, rec.partner_id.id)]
                elif rec.employee_id:
                    data['employee_ids'] = [(4, rec.employee_id.id)]
                qualification_id = qualification.create(data)
            else:
                qualification_id.ensure_one()
                if rec.partner_id:
                    qualification_id.update({
                        'partner_ids': [(4, rec.partner_id.id)],
                    })
                elif rec.employee_id:
                    qualification_id.update({
                        'employee_ids': [(4, rec.employee_id.id)]
                    })
        return result

    def write(self, vals):
        qualification_model = self.env['qualification'].with_user(SUPERUSER_ID)
        if ('skill_type_id' or 'skill_id' or 'skill_level_id' or 'partner_id'
                or 'employee_id' in vals):
            old_qualification = qualification_model.search([
                ('skill_type_id', '=', self.skill_type_id.id),
                ('skill_id', '=', self.skill_id.id),
                ('skill_level_id', '=', self.skill_level_id.id),
            ])
            partner_id = self.partner_id
            employee_id = self.employee_id
            result = super().write(vals)
            new_qualification = (
                self.env['qualification'].with_user(SUPERUSER_ID).search([
                    ('skill_type_id', '=', self.skill_type_id.id),
                    ('skill_id', '=', self.skill_id.id),
                    ('skill_level_id', '=', self.skill_level_id.id),
                ])
            )

            if not new_qualification:
                raise UserError(_("There is no such qualification! "))

            if partner_id:
                is_in_old_qualification = (
                    partner_id.id in old_qualification.partner_ids.ids
                )
                is_in_new_qualification = (
                    partner_id.id in new_qualification.partner_ids.ids
                )
                if is_in_old_qualification and not is_in_new_qualification:
                    old_qualification.partner_ids = [(3, partner_id.id)]
                    new_qualification.partner_ids = [(4, partner_id.id)]
            elif employee_id:
                is_in_old_qualification = (
                    employee_id.id in old_qualification.employee_ids.ids
                )
                is_in_new_qualification = (
                    employee_id.id in new_qualification.employee_ids.ids
                )
                if is_in_old_qualification and not is_in_new_qualification:
                    old_qualification.employee_ids = [(3, employee_id.id)]
                    new_qualification.employee_ids = [(4, employee_id.id)]
            return result
        return super().write(vals)

    def unlink(self):
        for rec in self:
            qualification = (
                self.env['qualification'].with_user(SUPERUSER_ID).search([
                    ('skill_type_id', '=', rec.skill_type_id.id),
                    ('skill_id', '=', rec.skill_id.id),
                    ('skill_level_id', '=', rec.skill_level_id.id),
                ])
            )
            if rec.partner_id:
                qualification.partner_ids = [(3, rec.partner_id.id)]
            if rec.employee_id:
                qualification.employee_ids = [(3, rec.employee_id.id)]
        return super().unlink()
