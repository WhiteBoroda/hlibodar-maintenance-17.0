from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class Qualification(models.Model):
    _name = 'qualification'
    _description = "Qualification"
    # _order = "skill_type_id, skill_id, skill_level_id"

    name = fields.Char()
    skill_type_id = fields.Many2one(
        'hr.skill.type', 'Skill Type', required=True, ondelete='cascade'
    )
    skill_id = fields.Many2one(
        'hr.skill', 'Skill', compute='_compute_skill_id', store=True,
        domain="[('skill_type_id', '=', skill_type_id)]", readonly=False,
        required=True, ondelete='cascade'
    )
    skill_level_id = fields.Many2one(
        'hr.skill.level', 'Skill Level', compute='_compute_skill_level_id',
        domain="[('skill_type_id', '=', skill_type_id)]", store=True,
        readonly=False, required=True, ondelete='cascade'
    )
    level_progress = fields.Integer(related='skill_level_id.level_progress')
    partner_ids = fields.Many2many(
        'res.partner', 'partner_hr_qualification_rel', string='Partners',
        store=True
    )
    employee_ids = fields.Many2many(
        'hr.employee', 'employee_hr_skill_qualification_rel',
        string='Employees', store=True
    )

    # _sql_constraints = [
    #     (
    #         '_unique_skill', 'unique (employee_id, skill_id)',
    #         "Two levels for the same skill is not allowed"
    #     ),
    # ]

    @api.constrains('skill_id', 'skill_type_id')
    def _check_skill_type(self):
        for record in self:
            if record.skill_id not in record.skill_type_id.skill_ids:
                raise ValidationError(_(
                    "The skill %(name)s and skill type %(type)s doesn't match",
                    name=record.skill_id.name, type=record.skill_type_id.name
                ))

    @api.constrains('skill_type_id', 'skill_level_id')
    def _check_skill_level(self):
        for record in self:
            if (record.skill_level_id not in
                    record.skill_type_id.skill_level_ids):
                raise ValidationError(_(
                    "The skill level %(level)s is not valid for "
                    "skill type: %(type)s", level=record.skill_level_id.name,
                    type=record.skill_type_id.name)
                )

    @api.onchange('skill_id', 'skill_type_id', 'skill_level_id')
    def _onchange_skills(self):
        self.name = (
            f"{self.skill_type_id.name} {self.skill_id.name} "
            f"{self.skill_level_id.name}"
        )

    @api.depends('skill_type_id')
    def _compute_skill_id(self):
        for record in self:
            if record.skill_id.skill_type_id != record.skill_type_id:
                record.skill_id = False

    @api.depends('skill_id')
    def _compute_skill_level_id(self):
        for record in self:
            if not record.skill_id:
                record.skill_level_id = False
            else:
                skill_levels = record.skill_type_id.skill_level_ids
                record.skill_level_id = (
                    skill_levels.filtered('default_level') or skill_levels[0]
                    if skill_levels
                    else False
                )

    @api.model
    def get_employees_with_higher_levels_qualifications(
        self, needed_qualification_ids
    ):
        """Search all employees, who have the same or higher skill level"""
        higher_levels_qualifications = (
            self._get_higher_levels_qualifications(needed_qualification_ids)
        )
        result = dict()
        for q in higher_levels_qualifications:
            for e in q.employee_ids:
                if result.get(e):
                    result[e] += q
                else:
                    result[e] = q
        employees_with_skills = self.env['hr.employee']
        for empl_id, qual in result.items():
            intersection = higher_levels_qualifications & qual
            if (intersection
                    and len(intersection) == len(needed_qualification_ids)):
                employees_with_skills += empl_id
        return employees_with_skills

    @api.model
    def get_partners_with_higher_levels_qualifications(
        self, needed_qualification_ids
    ):
        """Search all partners, who have the same or higher skill level"""
        higher_levels_qualifications = (
            self._get_higher_levels_qualifications(needed_qualification_ids)
        )
        result = dict()
        for q in higher_levels_qualifications:
            for e in q.partner_ids:
                if result.get(e):
                    result[e] += q
                else:
                    result[e] = q
        partners_with_skills = self.env['res.partner']
        for partner_id, qualification in result.items():
            intersection = higher_levels_qualifications & qualification
            if (intersection
                    and len(intersection) == len(needed_qualification_ids)):
                partners_with_skills += partner_id
        return partners_with_skills

    def _get_higher_levels_qualifications(self, needed_qualification_ids):
        """Search all qualifications that has the same type and skill,
        and the same skill level or higher"""
        higher_levels_qualifications = self.env['qualification']
        for q in needed_qualification_ids:
            qualifications = self.env['qualification'].search([
                ('skill_type_id', '=', q.skill_type_id.id),
                ('skill_id', '=', q.skill_id.id),
                (
                    'skill_level_id.level_progress',
                    '>=',
                    q.skill_level_id.level_progress
                ),
            ])
            higher_levels_qualifications += qualifications
        return higher_levels_qualifications
