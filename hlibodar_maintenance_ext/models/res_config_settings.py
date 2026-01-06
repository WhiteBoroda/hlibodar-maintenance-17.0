from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    hl_maintenance_ext_def_service = fields.Many2one(comodel_name='product.product',
                                                     string='Default Service',
                                                     domain=[('hd_is_service', '=', True)],
                                                     config_parameter='hlibodar_maintenance_ext.def_service')
    hl_maintenance_ext_energetic_qualif = fields.Many2one(comodel_name='qualification',
                                                          string='Default energetic qualification',
                                                          config_parameter='hlibodar_maintenance_ext.energetic_qualif'
                                                          )
    hl_maintenance_ext_mechanic_qualif = fields.Many2one(comodel_name='qualification',
                                                         string='Default mechanic qualification',
                                                         config_parameter='hlibodar_maintenance_ext.mechanic_qualif'
                                                         )
    # maintenance_ext_is_def_service = fields.Boolean(string='Should be used default service',
    #                                                 config_parameter='hlibodar_maintenance_ext.is_def_service')
