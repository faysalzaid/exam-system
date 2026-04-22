# -*- coding: utf-8 -*-
import json
from datetime import datetime
from odoo import http, fields
from odoo.http import request
from odoo.exceptions import AccessError
import logging

_logger = logging.getLogger(__name__)


class ExamController(http.Controller):

    # 
    # Dashboard
    # 
    @http.route('/exams', type='http', auth='user', website=True)
    def exam_dashboard(self, **kwargs):
        student = self._get_current_student()
        
        # Base domains
        upcoming_domain = [('status', 'in', ['draft', 'delayed'])]
        active_domain = [('status', '=', 'active')]
        finished_ids = []

        if student:
            # Filter upcoming and active by student subjects
            upcoming_domain += [('subject_id', 'in', student.subject_ids.ids)]
            active_domain += [('subject_id', 'in', student.subject_ids.ids)]
            
            # Find exams already finished by this student
            sessions = request.env['exam.session'].sudo().search([
                ('student_id', '=', student.id),
                ('status', 'in', ('submitted', 'timed_out'))
            ])
            finished_ids = sessions.mapped('exam_id.id')
            
            # Remove finished from active/upcoming
            upcoming_domain += [('id', 'not in', finished_ids)]
            active_domain += [('id', 'not in', finished_ids)]

        exams_upcoming = request.env['exam.exam'].sudo().search(upcoming_domain, order='start_time asc')
        exams_active = request.env['exam.exam'].sudo().search(active_domain, order='start_time asc')
        
        # Get actual session records for finished exams
        finished_sessions = []
        if student:
            finished_sessions = request.env['exam.session'].sudo().search([
                ('student_id', '=', student.id),
                ('status', 'in', ('submitted', 'timed_out'))
            ], order='end_time desc')

        is_admin = request.env.user.has_group('base.group_system')

        return request.render('exam_system.portal_dashboard', {
            'exams_active': exams_active,
            'exams_upcoming': exams_upcoming,
            'finished_sessions': finished_sessions,
            'student': student,
            'is_admin': is_admin,
            'now': fields.Datetime.now(),
        })

    # 
    # Exam Taking Page
    # 
    @http.route('/exam/take/<int:exam_id>', type='http', auth='user', website=True)
    def take_exam(self, exam_id, **kwargs):
        exam = request.env['exam.exam'].sudo().browse(exam_id)
        if not exam.exists():
            return request.redirect('/exams')

        student = self._get_current_student()
        is_admin = request.env.user.has_group('base.group_system')

        # Access check: only enrolled students and admins
        if not is_admin:
            if not student:
                return request.redirect('/web/login?redirect=/exam/take/%d' % exam_id)
            if exam.subject_id not in student.subject_ids:
                return request.render('exam_system.portal_access_denied', {'exam': exam})

        # Check existing session
        session = None
        if student:
            session = request.env['exam.session'].sudo().search(
                [('exam_id', '=', exam_id), ('student_id', '=', student.id)], limit=1
            )

        # If exam is not active (and not admin), redirect
        if not is_admin and exam.status != 'active':
            return request.render('exam_system.portal_exam_not_active', {'exam': exam, 'student': student})

        # If session already submitted, show results
        if session and session.status in ('submitted', 'timed_out'):
            return request.render('exam_system.portal_exam_result', {
                'exam': exam, 'student': student, 'session': session
            })

        # Create session if not exists
        if student and not session:
            session = request.env['exam.session'].sudo().create({
                'exam_id': exam_id,
                'student_id': student.id,
                'start_time': fields.Datetime.now(),
                'status': 'in_progress',
            })

        now = fields.Datetime.now()
        return request.render('exam_system.portal_exam_page', {
            'exam': exam,
            'student': student,
            'session': session,
            'is_admin': is_admin,
            'now': now,
        })

    # 
    # Submit Exam
    # 
    @http.route('/exam/submit/<int:exam_id>', type='http', auth='user', website=True, methods=['POST'], csrf=True)
    def submit_exam(self, exam_id, **kwargs):
        _logger.info("Submitting exam %s for student", exam_id)
        student = self._get_current_student()
        if not student:
            _logger.warning("No student found for submit_exam")
            return request.redirect('/exams')

        exam = request.env['exam.exam'].sudo().browse(exam_id)
        session = request.env['exam.session'].sudo().search(
            [('exam_id', '=', exam_id), ('student_id', '=', student.id)], limit=1
        )

        if not session:
            _logger.warning("No session found for exam %s and student %s", exam_id, student.id)
            return request.redirect('/exams')
            
        if session.status in ('submitted', 'timed_out'):
            _logger.warning("Session already submitted for exam %s", exam_id)
            return request.redirect('/exams')

        # Collect answers from POST data
        answers = {}
        for key, value in kwargs.items():
            if key.startswith('question_'):
                try:
                    q_id = key.replace('question_', '')
                    answers[q_id] = int(value)
                except (ValueError, TypeError):
                    pass

        _logger.info("Saving answers: %s", answers)
        timeout = kwargs.get('timed_out') == '1'
        session.write({
            'end_time': fields.Datetime.now(),
            'answers_json': json.dumps(answers),
            'status': 'timed_out' if timeout else 'submitted',
        })
        session.compute_score()
        _logger.info("Exam submitted successfully, score: %s", session.score)

        return request.redirect('/exam/result/%d' % session.id)

    # 
    # Result Page
    # 
    @http.route('/exam/result/<int:session_id>', type='http', auth='user', website=True)
    def exam_result(self, session_id, **kwargs):
        session = request.env['exam.session'].sudo().browse(session_id)
        if not session.exists():
            return request.redirect('/exams')

        student = self._get_current_student()
        is_admin = request.env.user.has_group('base.group_system')

        if not is_admin and (not student or session.student_id.id != student.id):
            return request.redirect('/exams')

        submitted = {}
        if session.answers_json:
            try:
                submitted = json.loads(session.answers_json)
            except Exception:
                pass

        return request.render('exam_system.portal_exam_result', {
            'exam': session.exam_id,
            'student': session.student_id,
            'session': session,
            'submitted': submitted,
            'is_admin': is_admin,
        })

    # 
    # Helper
    # 
    def _get_current_student(self):
        """Return the exam.student record for the logged-in user, or None."""
        if request.env.user._is_public():
            return None
        student = request.env['exam.student'].sudo().search(
            [('user_id', '=', request.env.uid)], limit=1
        )
        return student or None
