from odoo import fields, models


class ResCompany(models.Model):

    _inherit = 'res.company'

    is_main = fields.Boolean(string="Main Company", default=False)

    def write(self, vals):
        if 'is_main' in vals:
            if vals['is_main']:
                self.env['res.company'].search(
                    [('id', '!=', self.id), ('is_main', '=', 'True')]
                ).write({'is_main': False})
        return super().write(vals)
