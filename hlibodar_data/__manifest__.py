{
    'name': "hlibodar data",

    'summary': """Some changes in product module""",

    'author': "Coodo-erp",
    'website': "https://codoo-erp.com/",
    'license': 'LGPL-3',
    'category': 'Sales/Sales',
    'version': '17.0.0.1.3',
    'depends': [
        'base',
        'product',
        'hr',
        'base_maintenance',
        'hd_product',
    ],
    'data': [
        'data/product_category_data.xml',
        "data/maintenance_data.xml",
    ],
}
