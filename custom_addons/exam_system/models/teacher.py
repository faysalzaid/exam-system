# -*- coding: utf-8 -*-
from odoo import models, fields, api


class ExamTeacher(models.Model):
    _name = 'exam.teacher'
    _description = 'Teacher'
    _inherits = {'res.partner': 'partner_id'}
    _order = 'name'

    partner_id = fields.Many2one('res.partner', string='Related Partner', required=True, ondelete='cascade')
    user_id = fields.Many2one('res.users', string='Internal User', help='The Odoo user account for this teacher')
    teacher_code = fields.Char(string='Teacher ID', copy=False, default='/')
    specialization = fields.Char(string='Specialization')
    subject_ids = fields.Many2many(
        'exam.subject', 'exam_subject_teacher_rel', 'teacher_id', 'subject_id',
        string='Assigned Subjects'
    )
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('teacher_code_uniq', 'unique(teacher_code)', 'Teacher ID must be unique!')
    ]

    @api.model
    def create(self, vals):
        if not vals.get('teacher_code'):
            vals['teacher_code'] = self.env['ir.sequence'].next_by_code('exam.teacher') or 'TCH-0001'
        return super().create(vals)

    def action_grant_internal_access(self):
        """Create an internal user for the teacher."""
        self.ensure_one()
        if not self.user_id:
            user = self.env['res.users'].with_context(no_reset_password=True).create({
                'name': self.name,
                'login': self.email or self.teacher_code,
                'email': self.email,
                'partner_id': self.partner_id.id,
                'groups_id': [(6, 0, [self.env.ref('base.group_user').id])],
            })
            self.user_id = user
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Internal Access Granted',
                'message': f'Internal user created for {self.name}.',
                'type': 'success',
            }
        }
