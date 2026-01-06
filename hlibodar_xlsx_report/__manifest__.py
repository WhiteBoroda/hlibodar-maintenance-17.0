{
    'name': "Hlibodar XLSX Reports",

    'summary': """Add Hlibodar XLSX Reports""",

    'author': "CRMiUM",
    'website': "https://crmium.com",
    'license': 'LGPL-3',
    "category": "Reporting",
    'version': '17.0.0.1.1',
    'depends': [
        'report_xlsx',
        'hlibodar_maintenance_plan_ext',
    ],
    'data': [
        "views/work_order_reports.xml",
    ],
    'external_dependencies': {
        'python': ['num2words'],
    },
    "installable": True,
}
