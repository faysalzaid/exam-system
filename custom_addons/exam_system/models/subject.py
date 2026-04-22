# -*- coding: utf-8 -*-
from odoo import models, fields, api


class ExamSubject(models.Model):
    _name = 'exam.subject'
    _description = 'Subject'
    _order = 'level_id, name'

    name = fields.Char(string='Subject Name', required=True)
    code = fields.Char(string='Subject Code', required=True)
    level_id = fields.Many2one('exam.level', string='Level / Grade', required=True, ondelete='restrict')
    teacher_ids = fields.Many2many(
        'exam.teacher', 'exam_subject_teacher_rel', 'subject_id', 'teacher_id',
        string='Teachers'
    )
    student_ids = fields.Many2many(
        'exam.student', 'exam_subject_student_rel', 'subject_id', 'student_id',
        string='Students'
    )
    active_exam_id = fields.Many2one(
        'exam.exam', string='Active Exam', compute='_compute_active_exam', store=False
    )
    exam_ids = fields.One2many('exam.exam', 'subject_id', string='Exams')
    description = fields.Text(string='Description')
    active = fields.Boolean(default=True)

    student_count = fields.Integer(compute='_compute_student_count', string='# Students')
    exam_count = fields.Integer(compute='_compute_exam_count', string='# Exams')

    def _compute_student_count(self):
        for rec in self:
            rec.student_count = len(rec.student_ids)

    def _compute_exam_count(self):
        for rec in self:
            rec.exam_count = len(rec.exam_ids)

    def _compute_active_exam(self):
        for rec in self:
            exam = self.env['exam.exam'].search(
                [('subject_id', '=', rec.id), ('status', '=', 'active')], limit=1
            )
            rec.active_exam_id = exam

    def action_view_students(self):
        return {
            'type': 'ir.actions.act_window',
            'name': f'{self.name}  Students',
            'res_model': 'exam.student',
            'view_mode': 'tree,form',
            'domain': [('subject_ids', 'in', [self.id])],
        }
