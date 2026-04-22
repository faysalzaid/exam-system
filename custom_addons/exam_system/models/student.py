# -*- coding: utf-8 -*-
from odoo import models, fields, api


class ExamStudent(models.Model):
    _name = 'exam.student'
    _description = 'Student'
    _inherits = {'res.partner': 'partner_id'}
    _order = 'name'

    partner_id = fields.Many2one('res.partner', string='Related Partner', required=True, ondelete='cascade')
    user_id = fields.Many2one('res.users', string='Portal User', help='The Odoo user this student logs in as')
    student_code = fields.Char(string='Student ID', copy=False, default='/')
    level_id = fields.Many2one('exam.level', string='Level / Grade', required=True)
    date_of_birth = fields.Date(string='Date of Birth')
    gender = fields.Selection([('male', 'Male'), ('female', 'Female'), ('other', 'Other')], string='Gender')
    subject_ids = fields.Many2many(
        'exam.subject', 'exam_subject_student_rel', 'student_id', 'subject_id',
        string='Enrolled Subjects'
    )
    session_ids = fields.One2many('exam.session', 'student_id', string='Exam Sessions')
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('student_code_uniq', 'unique(student_code)', 'Student ID must be unique!')
    ]

    @api.model
    def create(self, vals):
        if not vals.get('student_code'):
            vals['student_code'] = self.env['ir.sequence'].next_by_code('exam.student') or 'STU-0001'
        return super().create(vals)

    def action_grant_portal_access(self):
        """Create a portal user for the student and link it."""
        self.ensure_one()
        if not self.user_id:
            user = self.env['res.users'].with_context(no_reset_password=True).create({
                'name': self.name,
                'login': self.email or self.student_code,
                'email': self.email,
                'partner_id': self.partner_id.id,
                'groups_id': [(6, 0, [self.env.ref('base.group_portal').id])],
            })
            self.user_id = user
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Portal Access Granted',
                'message': f'Portal user created for {self.name}.',
                'type': 'success',
            }
        }
