
Example how to use:

```chatinput
         view_id = self.env.ref(
            'hlibodar_custom_confirmation_popup.view_crmium_custom_confirm_wizard',
            raise_if_not_found=False
        )

        model_record = self.env['ir.model'].search([('model', '=', 'maintenance.request')], limit=1)

        return {
            'name': _('Confirmation'),
            'type': 'ir.actions.act_window',
            'res_model': 'crmium.custom.confirm.wizard',
            'view_mode': 'form',
            'view_id': view_id.id,
            'target': 'new',
            'context': {
                'default_record_id':
                    self.id,
                'default_model_id':
                    model_record.id,
                'default_confirmation_message':
                    _("Do you confirm the cancellation"
                      " of the Application?"),
                'default_model_name':
                    'maintenance.request',
                'default_method_action':
                    'confirm_custom_wizard',
                'default_confirm_button_label':
                    _('Confirm Action'),
                'default_cancel_button_label':
                    _('Cancel Action'),
            },
        }
```
