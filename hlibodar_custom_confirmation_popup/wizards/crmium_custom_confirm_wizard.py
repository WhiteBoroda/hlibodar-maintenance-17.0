from odoo import models, fields, api, _


class CrmiumCustomConfirmWizard(models.TransientModel):
    _name = 'crmium.custom.confirm.wizard'
    _description = 'Crmium Custom Confirm Wizard'

    model_id = fields.Many2one('ir.model')
    record_id = fields.Integer()
    method_action = fields.Char()
    confirmation_message = fields.Char(translate=True)
    confirm_button_label = fields.Char()
    cancel_button_label = fields.Char()

    @api.model
    def default_get(self, fields_list):
        res = super(CrmiumCustomConfirmWizard, self).default_get(fields_list)
        context = self.env.context
        res.update({
            'confirmation_message': context.get(
                'default_confirmation_message', _('Do you confirm operation?')
            ),
            'confirm_button_label': context.get(
                'default_confirm_button_label', _('Confirm')
            ),
            'cancel_button_label': context.get(
                'default_cancel_button_label', _('Cancel')
            ),
        })
        return res

    def action_confirm(self):
        model_name = self.sudo().model_id.model
        if model_name:
            model = self.env[model_name].browse(self.record_id)
            method = getattr(model, self.method_action)
            method()

        return {'type': 'ir.actions.act_window_close'}

    def action_cancel(self):
        return {'type': 'ir.actions.act_window_close'}
