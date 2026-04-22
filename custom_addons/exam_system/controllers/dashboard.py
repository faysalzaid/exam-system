# -*- coding: utf-8 -*-
from odoo import http, fields
from odoo.http import request
import logging

_logger = logging.getLogger(__name__)

class ExamDashboardController(http.Controller):

    @http.route('/exam/dashboard_data', type='json', auth='user')
    def get_dashboard_data(self, **kwargs):
        """Fetch stats for the backend dashboard."""
        # Stats
        levels = request.env['exam.level'].search_count([])
        subjects = request.env['exam.subject'].search_count([])
        students = request.env['exam.student'].search_count([])
        teachers = request.env['exam.teacher'].search_count([])
        exams_active = request.env['exam.exam'].search_count([('status', '=', 'active')])
        exams_total = request.env['exam.exam'].search_count([])
        sessions = request.env['exam.session'].search_count([])

        # Recent activities (last 5 exams)
        recent_exams = request.env['exam.exam'].search([], limit=5, order='create_date desc')
        exam_list = [{
            'id': e.id,
            'name': e.name,
            'subject': e.subject_id.name,
            'status': e.status,
            'start': e.start_time,
        } for e in recent_exams]

        return {
            'levels': levels,
            'subjects': subjects,
            'students': students,
            'teachers': teachers,
            'exams_active': exams_active,
            'exams_total': exams_total,
            'sessions': sessions,
            'recent_exams': exam_list,
            'user_name': request.env.user.name,
        }
