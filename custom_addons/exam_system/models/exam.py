# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import UserError
import json


class ExamExam(models.Model):
    _name = 'exam.exam'
    _description = 'Exam'
    _order = 'start_time'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Exam Title', required=True, tracking=True)
    subject_id = fields.Many2one('exam.subject', string='Subject', required=True, ondelete='restrict')
    level_id = fields.Many2one(related='subject_id.level_id', string='Level', store=True)
    teacher_id = fields.Many2one('exam.teacher', string='Responsible Teacher')

    start_time = fields.Datetime(string='Start Time', required=True, tracking=True)
    end_time = fields.Datetime(string='End Time', required=True, tracking=True)
    duration_minutes = fields.Integer(string='Duration (minutes)', required=True, default=60)

    status = fields.Selection([
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('delayed', 'Delayed'),
        ('finished', 'Finished'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='draft', required=True, tracking=True)

    question_ids = fields.One2many('exam.question', 'exam_id', string='Questions')
    session_ids = fields.One2many('exam.session', 'exam_id', string='Student Sessions')

    question_count = fields.Integer(compute='_compute_question_count', string='# Questions')
    session_count = fields.Integer(compute='_compute_session_count', string='# Sessions')

    instructions = fields.Html(string='Instructions')
    pass_score = fields.Integer(string='Pass Score (%)', default=50)

    def _compute_question_count(self):
        for rec in self:
            rec.question_count = len(rec.question_ids)

    def _compute_session_count(self):
        for rec in self:
            rec.session_count = len(rec.session_ids)

    def action_set_active(self):
        for rec in self:
            if not rec.question_ids:
                raise UserError('You cannot activate an exam with no questions. Please import or add questions first.')
            rec.status = 'active'

    def action_set_finished(self):
        self.write({'status': 'finished'})

    def action_set_delayed(self):
        self.write({'status': 'delayed'})

    def action_reset_to_draft(self):
        self.write({'status': 'draft'})

    def action_import_questions(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Import Exam Questions',
            'res_model': 'exam.import.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_exam_id': self.id},
        }

    def action_view_sessions(self):
        return {
            'type': 'ir.actions.act_window',
            'name': f'{self.name}  Results',
            'res_model': 'exam.session',
            'view_mode': 'tree,form',
            'domain': [('exam_id', '=', self.id)],
        }


class ExamQuestion(models.Model):
    _name = 'exam.question'
    _description = 'Exam Question'
    _order = 'sequence, id'

    exam_id = fields.Many2one('exam.exam', string='Exam', required=True, ondelete='cascade')
    sequence = fields.Integer(string='No.', default=10)
    question_text = fields.Text(string='Question', required=True)
    points = fields.Integer(string='Points', default=1)

    answer_ids = fields.One2many('exam.answer', 'question_id', string='Answer Choices')
    correct_answer_id = fields.Many2one(
        'exam.answer', string='Correct Answer',
        help='The correct answer choice for automatic grading'
    )


class ExamAnswer(models.Model):
    _name = 'exam.answer'
    _description = 'Answer Choice'
    _order = 'sequence'

    question_id = fields.Many2one('exam.question', string='Question', required=True, ondelete='cascade')
    sequence = fields.Integer(string='Order', default=10)
    label = fields.Char(string='Label', help='e.g. A, B, C, D')
    answer_text = fields.Char(string='Answer Text', required=True)


class ExamSession(models.Model):
    _name = 'exam.session'
    _description = 'Student Exam Session'
    _order = 'start_time desc'

    exam_id = fields.Many2one('exam.exam', string='Exam', required=True, ondelete='cascade')
    student_id = fields.Many2one('exam.student', string='Student', required=True, ondelete='cascade')
    start_time = fields.Datetime(string='Started At')
    end_time = fields.Datetime(string='Ended At')

    status = fields.Selection([
        ('in_progress', 'In Progress'),
        ('submitted', 'Submitted'),
        ('timed_out', 'Timed Out'),
    ], string='Status', default='in_progress')

    answers_json = fields.Text(
        string='Answers (JSON)',
        help='Stores question_id -> selected answer_id mapping as JSON'
    )
    score = fields.Float(string='Score (%)', digits=(5, 2))
    passed = fields.Boolean(string='Passed', compute='_compute_passed', store=True)

    _sql_constraints = [
        ('unique_session', 'unique(exam_id, student_id)', 'A student can only have one session per exam.')
    ]

    @api.depends('score', 'exam_id.pass_score')
    def _compute_passed(self):
        for rec in self:
            rec.passed = rec.score >= (rec.exam_id.pass_score or 50)

    def compute_score(self):
        """Calculate score based on stored answers JSON vs correct answers."""
        for rec in self:
            if not rec.answers_json:
                rec.score = 0.0
                continue
            try:
                submitted = json.loads(rec.answers_json)  # {str(question_id): answer_id}
            except Exception:
                rec.score = 0.0
                continue

            questions = rec.exam_id.question_ids
            if not questions:
                rec.score = 0.0
                continue

            total_points = sum(q.points for q in questions)
            earned_points = 0
            for q in questions:
                correct = q.correct_answer_id
                chosen_answer_id = submitted.get(str(q.id))
                if correct and chosen_answer_id and int(chosen_answer_id) == correct.id:
                    earned_points += q.points

            rec.score = (earned_points / total_points * 100) if total_points else 0.0
