from odoo import api, models, fields, _
from odoo.exceptions import ValidationError


class TechnologicalPosition(models.Model):
    _name = 'technological.position'
    _description = 'Technological Position'
    _parent_name = 'parent_id'
    _parent_store = True
    # _rec_name = 'complete_name'
    _order = 'complete_name'

    name = fields.Char()
    active = fields.Boolean(default=True)
    parent_id = fields.Many2one(
        'technological.position', 'Parent technological position', index=True,
    )
    parent_path = fields.Char(index=True, readonly=True, unaccent=False)
    child_ids = fields.One2many(
        'technological.position', 'parent_id', 'Child records',
    )
    complete_name = fields.Char(
        'Complete name', compute='_compute_complete_name',
        store=True, recursive=True,
    )
    equipment_ids = fields.One2many(
        'maintenance.equipment', 'technological_position_id'
    )
    top_level_parent_id = fields.Many2one(
        'technological.position', compute='_compute_top_level_parent_id',
        store=True,
    )
    company_id = fields.Many2one(
        'res.company', compute='_compute_company_id', store=True, recursive=True,
    )

    @api.depends('name', 'parent_id.complete_name')
    def _compute_complete_name(self):
        for rec in self:
            if not rec.name:
                rec.complete_name = False
            elif rec.parent_id:
                rec.complete_name = (
                    rec.parent_id.complete_name + ' / ' + rec.name
                )
            else:
                rec.complete_name = rec.name

    @api.depends('parent_id')
    def _compute_top_level_parent_id(self):
        for rec in self:
            position = rec.parent_id
            while position.parent_id:
                position = position.parent_id
            rec.top_level_parent_id = position

    @api.depends('top_level_parent_id.company_id')
    def _compute_company_id(self):
        for rec in self:
            if rec.top_level_parent_id:
                rec.company_id = rec.top_level_parent_id.company_id

    @api.constrains('parent_id')
    def _check_parent_id(self):
        if not self._check_recursion():
            raise ValidationError(_('You can not create recursive records.'))

    def name_get(self):
        """
        If ``context['technological_position_display']`` is ``'short'``,
        the short version of the category name (without the direct parent)
        is used.
        The default is the long version.
        """
        if self._context.get('technological_position_display') == 'short':
            return [(rec.id, rec.name) for rec in self]
        return [(rec.id, rec.complete_name) for rec in self]
