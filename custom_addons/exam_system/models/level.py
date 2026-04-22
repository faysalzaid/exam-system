# -*- coding: utf-8 -*-
from odoo import models, fields


class ExamLevel(models.Model):
    _name = 'exam.level'
    _description = 'Examination Level / Grade'
    _order = 'sequence, name'

    name = fields.Char(string='Level Name', required=True, help='e.g. Grade 9, Grade 10, University Year 1')
    code = fields.Char(string='Code', required=True, help='Short code, e.g. G9, G10')
    sequence = fields.Integer(string='Sequence', default=10)
    description = fields.Text(string='Description')
    active = fields.Boolean(string='Active', default=True)

    subject_ids = fields.One2many('exam.subject', 'level_id', string='Subjects')
    subject_count = fields.Integer(string='Subjects', compute='_compute_subject_count')
    student_count = fields.Integer(string='Students', compute='_compute_student_count')

    def _compute_subject_count(self):
        for rec in self:
            rec.subject_count = len(rec.subject_ids)

    def _compute_student_count(self):
        for rec in self:
            rec.student_count = self.env['exam.student'].search_count([('level_id', '=', rec.id)])

    def action_view_subjects(self):
        return {
            'type': 'ir.actions.act_window',
            'name': f'{self.name}  Subjects',
            'res_model': 'exam.subject',
            'view_mode': 'tree,form',
            'domain': [('level_id', '=', self.id)],
            'context': {'default_level_id': self.id},
        }
