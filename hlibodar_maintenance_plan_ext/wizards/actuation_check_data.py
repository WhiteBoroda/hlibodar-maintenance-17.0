from odoo import fields, models


class ActuationCheckData(models.TransientModel):

    _name = "actuation.check.data"
    _description = "Actuation Check Data"

    message = fields.Text(readonly=True)
    work_order_id = fields.Many2one('work.order')

    def action_confirm_work_order(self):
        self.ensure_one()
        self.work_order_id.stage = 'done'
