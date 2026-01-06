{
    'name': 'HD Timesheet for Maintenance module',
    'version': '17.0.0.1.1',
    'author': 'Hlibodar',
    'summary': 'Extension of Timesheets with Maintenance module',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'analytic',
        'hr_timesheet',

        'hlibodar_maintenance_plan_ext',
    ],
    'data': [
        'data/project_project_data.xml',
        'views/account_analytic_line_views.xml',
        'views/work_order_views.xml',
        'report/hr_timesheet_report_view.xml',
        'views/hr_timesheet_menus.xml',
    ],
}
