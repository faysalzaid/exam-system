# -*- coding: utf-8 -*-
{
    'name': 'Examination System',
    'version': '16.0.1.0.0',
    'category': 'Education',
    'summary': 'Full examination management: students, teachers, subjects, exams and lockdown exam portal.',
    'description': """
        Examination System for Odoo 16
        ==============================
        - Level & Subject management
        - Student & Teacher registration
        - Excel-based exam import (template download + upload)
        - Locked-down full-screen exam portal for students
        - Dashboard showing upcoming exams
    """,
    'author': 'Custom',
    'depends': ['base', 'web', 'portal', 'mail'],
    'data': [
        'views/dashboard_views.xml',
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/level_data.xml',
        'views/level_views.xml',
        'views/subject_views.xml',
        'views/student_views.xml',
        'views/teacher_views.xml',
        'views/exam_views.xml',
        'views/menus.xml',
        'views/portal_templates.xml',
        'views/login_templates.xml',
        'data/user_dashboard_redirect.xml',
        'wizards/exam_import_wizard_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'exam_system/static/src/css/dashboard_backend.css',
            'exam_system/static/src/js/dashboard.js',
            'exam_system/static/src/xml/dashboard.xml',
        ],
        'web.assets_frontend': [
            'exam_system/static/src/css/exam_styles.css',
            'exam_system/static/src/js/exam_lockdown.js',
        ],
    },
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
