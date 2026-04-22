# -*- coding: utf-8 -*-
import base64
import io
from odoo import models, fields, api
from odoo.exceptions import UserError


class ExamImportWizard(models.TransientModel):
    _name = 'exam.import.wizard'
    _description = 'Exam Questions Import Wizard'

    exam_id = fields.Many2one('exam.exam', string='Exam', required=True)
    template_file = fields.Binary(string='Upload Completed Template', attachment=False)
    template_filename = fields.Char(string='Filename')
    clear_existing = fields.Boolean(
        string='Clear Existing Questions',
        default=False,
        help='If checked, all existing questions in this exam will be deleted before importing.'
    )
    import_result = fields.Text(string='Import Result', readonly=True)

    def action_download_template(self):
        """Generate and return an Excel template for the teacher to fill in."""
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        except ImportError:
            raise UserError(
                'The Python library "openpyxl" is required to generate the template. '
                'Please run: pip install openpyxl'
            )

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = 'Exam Questions'

        # Styles
        header_font = Font(bold=True, color='FFFFFF', size=11)
        header_fill_blue = PatternFill('solid', fgColor='2563EB')
        header_fill_green = PatternFill('solid', fgColor='16A34A')
        header_fill_orange = PatternFill('solid', fgColor='EA580C')
        center = Alignment(horizontal='center', vertical='center', wrap_text=True)
        left = Alignment(horizontal='left', vertical='center', wrap_text=True)
        thin_border = Border(
            left=Side(style='thin'), right=Side(style='thin'),
            top=Side(style='thin'), bottom=Side(style='thin')
        )

        #  Instructions sheet 
        ws_inst = wb.create_sheet('Instructions')
        instructions = [
            ('Examination System  Excel Import Guide', None),
            ('', None),
            ('Column', 'Description'),
            ('A  No.', 'Question number (integer). Each question must have a unique number.'),
            ('B  Question', 'The full text of the question.'),
            ('C  Points', 'How many points this question is worth (integer, e.g. 1, 2, 5).'),
            ('D  Choice A', 'Text for answer choice A.'),
            ('E  Choice B', 'Text for answer choice B.'),
            ('F  Choice C', 'Text for answer choice C (optional).'),
            ('G  Choice D', 'Text for answer choice D (optional).'),
            ('H  Correct Answer', 'Write the LETTER of the correct answer: A, B, C, or D.'),
            ('', None),
            ('IMPORTANT RULES:', None),
            ('1. Do NOT add or remove columns.', None),
            ('2. Do NOT change the header row (Row 1).', None),
            ('3. The Correct Answer column (H) MUST contain A, B, C, or D only.', None),
            ('4. Every question must have at least Choice A and Choice B filled.', None),
            ('5. Rows with an empty Question cell will be skipped.', None),
        ]
        for r_idx, (col_a, col_b) in enumerate(instructions, 1):
            ws_inst.cell(row=r_idx, column=1, value=col_a)
            if col_b:
                ws_inst.cell(row=r_idx, column=2, value=col_b)

        ws_inst.column_dimensions['A'].width = 30
        ws_inst.column_dimensions['B'].width = 70
        ws_inst['A1'].font = Font(bold=True, size=14)
        ws_inst['A3'].font = Font(bold=True)
        ws_inst['B3'].font = Font(bold=True)

        #  Questions sheet 
        headers = ['No.', 'Question', 'Points', 'Choice A', 'Choice B', 'Choice C', 'Choice D', 'Correct Answer (A/B/C/D)']
        col_widths = [6, 55, 8, 25, 25, 25, 25, 22]
        fills = [
            header_fill_blue, header_fill_blue, header_fill_blue,
            header_fill_green, header_fill_green, header_fill_green, header_fill_green,
            header_fill_orange
        ]

        for col_idx, (header, width, fill) in enumerate(zip(headers, col_widths, fills), 1):
            cell = ws.cell(row=1, column=col_idx, value=header)
            cell.font = header_font
            cell.fill = fill
            cell.alignment = center
            cell.border = thin_border
            ws.column_dimensions[cell.column_letter].width = width

        ws.row_dimensions[1].height = 35

        # Sample rows
        samples = [
            (1, 'What is the capital of France?', 2, 'Berlin', 'Paris', 'Madrid', 'Rome', 'B'),
            (2, 'Which planet is closest to the Sun?', 1, 'Earth', 'Mars', 'Mercury', 'Venus', 'C'),
            (3, 'What is 7  8?', 1, '54', '56', '58', '60', 'B'),
        ]
        row_fill_light = PatternFill('solid', fgColor='EFF6FF')
        row_fill_white = PatternFill('solid', fgColor='FFFFFF')
        for r_idx, row_data in enumerate(samples, 2):
            fill = row_fill_light if r_idx % 2 == 0 else row_fill_white
            for c_idx, value in enumerate(row_data, 1):
                cell = ws.cell(row=r_idx, column=c_idx, value=value)
                cell.fill = fill
                cell.alignment = left if c_idx == 2 else center
                cell.border = thin_border

        ws.freeze_panes = 'A2'

        # Save
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        xls_data = base64.b64encode(buffer.read()).decode()

        # Create attachment and return download action
        attachment = self.env['ir.attachment'].create({
            'name': 'Exam_Template.xlsx',
            'type': 'binary',
            'datas': xls_data,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }

    def action_import(self):
        """Parse the uploaded Excel file and create questions and answers."""
        self.ensure_one()
        if not self.template_file:
            raise UserError('Please upload a completed template file before importing.')

        try:
            import openpyxl
        except ImportError:
            raise UserError('The Python library "openpyxl" is required. Please run: pip install openpyxl')

        try:
            file_data = base64.b64decode(self.template_file)
            wb = openpyxl.load_workbook(io.BytesIO(file_data))
        except Exception as e:
            raise UserError(f'Could not read the uploaded file. Make sure it is a valid .xlsx file.\n\nError: {e}')

        try:
            ws = wb['Exam Questions']
        except KeyError:
            raise UserError('The uploaded file does not contain a sheet named "Exam Questions". Please use the provided template.')

        if self.clear_existing:
            self.exam_id.question_ids.unlink()

        question_model = self.env['exam.question']
        answer_model = self.env['exam.answer']

        LETTER_MAP = {'A': 0, 'B': 1, 'C': 2, 'D': 3}
        imported = 0
        skipped = 0
        errors = []

        for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
            if len(row) < 8:
                continue
            seq, question_text, points, a, b, c, d, correct_letter = row[:8]

            if not question_text or str(question_text).strip() == '':
                skipped += 1
                continue

            correct_letter = str(correct_letter).strip().upper() if correct_letter else ''
            if correct_letter not in LETTER_MAP:
                errors.append(f'Row {row_idx}: Invalid correct answer "{correct_letter}". Must be A, B, C, or D. Row skipped.')
                skipped += 1
                continue

            choices = [a, b, c, d]
            choice_texts = [str(ch).strip() if ch else '' for ch in choices]
            labels = ['A', 'B', 'C', 'D']

            if not choice_texts[0] or not choice_texts[1]:
                errors.append(f'Row {row_idx}: Choice A and B are required. Row skipped.')
                skipped += 1
                continue

            question = question_model.create({
                'exam_id': self.exam_id.id,
                'sequence': int(seq) if seq else (row_idx - 1) * 10,
                'question_text': str(question_text).strip(),
                'points': int(points) if points and str(points).isdigit() else 1,
            })

            correct_answer_rec = None
            for label_idx, (label, text) in enumerate(zip(labels, choice_texts)):
                if not text:
                    continue
                ans = answer_model.create({
                    'question_id': question.id,
                    'sequence': label_idx * 10,
                    'label': label,
                    'answer_text': text,
                })
                if label == correct_letter:
                    correct_answer_rec = ans

            if correct_answer_rec:
                question.correct_answer_id = correct_answer_rec

            imported += 1

        result_lines = [f' Successfully imported {imported} question(s).']
        if skipped:
            result_lines.append(f'  Skipped {skipped} row(s).')
        if errors:
            result_lines.append('\nErrors:')
            result_lines.extend(errors)
        self.import_result = '\n'.join(result_lines)

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'exam.import.wizard',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
            'context': self.env.context,
        }
