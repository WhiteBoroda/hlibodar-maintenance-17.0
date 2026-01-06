{
    'name': "hlibodar_maintenance_ext",

    'summary': """Some changes in maintenance module""",

    'author': "Coodo-erp",
    'website': "https://codoo-erp.com/",
    'license': 'LGPL-3',
    'category': 'Uncategorized',
    'version': '17.0.0.1.12',
    'depends': [
        'account',
        'account_asset',
        'base',
        'maintenance',
        'product',
        'hr_skills',
        'hd_hr',
        'hd_asset',
        'hd_product',
        'hlibodar_data',
        'hlibodar_contacts_ext',
        'maintenance_equipment_hierarchy',
    ],
    'data': [
        'security/maintenance_equipment_security.xml',
        'security/maintenance_request_security.xml',
        'security/hd_maintenance_groups.xml',
        'security/ir.model.access.csv',

        'data/maintenance_equipment_stage.xml',

        'views/maintenance_operations_views.xml',
        'views/maintenance_map_views.xml',
        'views/maintenance_component_views.xml',
        'views/measureable_indicators_views.xml',
        'views/technological_position.xml',
        'views/maintenance_equipment_views.xml',
        'wizard/equipment_indicators_change.xml',
        'views/maintenance_equipment_stage_views.xml',
        'views/maintenance_request_views.xml',
        'views/maintenance_menus.xml',
        'views/res_config_settings_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'hlibodar_maintenance_ext/static/src/**/*'
        ]
    },
    'external_dependencies': {
        'python': [
            'deepl',
        ],
    },
}
