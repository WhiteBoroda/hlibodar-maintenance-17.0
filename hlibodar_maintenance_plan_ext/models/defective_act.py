from odoo import api, fields, models, _


class DefectiveAct(models.Model):
    _name = 'defective.act'
    _description = "Defective Act"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char("Number", default="New", readonly=True, copy=False)
    company_id = fields.Many2one(
        'res.company', string='Company',
        default=lambda self: self.env.company, readonly=True,
    )
    equipment_id = fields.Many2one(
        'maintenance.equipment', string='Equipment', required=True,
        tracking=True,
    )
    maintenance_request_id = fields.Many2one('maintenance.request', copy=False)
    fault_description = fields.Text(tracking=True)
    defective_document_ids = fields.Many2many(
        'ir.attachment', string='Documents', tracking=True,
    )
    state = fields.Selection([
        ('1_new', 'New'),
        ('2_confirmed', 'Confirmed'),
        ('3_to_request', 'TO Request Created'),
        ('4_rejected', 'Rejected')
    ], string='Status', default='1_new', readonly=True, tracking=True)

    @api.onchange('company_id')
    def hl_check_equipment_id(self):
        equipment = self.equipment_id
        if equipment.company_id.id != self.company_id.id:
            self.equipment_id = False

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('defective.act.sequence') or 'New'
        return super().create(vals_list)

    def action_confirm(self):
        self.write({'state': '2_confirmed'})

    def action_reject(self):
        self.write({'state': '4_rejected'})

    def action_create_to_request(self):
        to_request = self.env['maintenance.request'].create({
            'name': _(
                "Repair %(equipment_name)s %(defect_name)s",
                equipment_name=self.equipment_id.name,
                defect_name=self.name,),
            'company_id': self.company_id.id,
            'equipment_id': self.equipment_id.id,
            'maintenance_type': 'corrective',
            'defect_description': self.fault_description,
        })
        self.write({
            'state': '3_to_request',
            'maintenance_request_id': to_request.id,
        })
        return {
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'maintenance.request',
            'res_id': to_request.id,
            'target': 'current',
        }

    def action_view_request(self):
        return {
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'maintenance.request',
            'res_id': self.maintenance_request_id.id,
            'target': 'current',
        }
