{
    'name': "Contacts Extension",

    'summary': """Extension for contacts module""",

    'author': "Coodo-erp",
    'website': "https://codoo-erp.com/",
    'license': 'LGPL-3',
    'category': 'Uncategorized',
    'version': '17.0.0.1.6',
    'depends': [
        'base',
        'hr',
        'hr_skills',
        'contacts',
        'hd_base',
    ],
    'data': [
        'security/hr_employee_skill_security.xml',
        'security/ir.model.access.csv',

        'views/res_partner_views.xml',
        'views/res_company_views.xml',
        'views/qualification_views.xml',
    ],
}
