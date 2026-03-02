"""
Answer PDF Generator — generates answer-filled PDFs using ReportLab.
Creates a FORM style document with metadata header, page numbers, and MCQ highlighting.
"""
import os
from datetime import datetime, timezone
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, cm
from reportlab.lib.colors import HexColor, lightgrey, black, white, Color
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.platypus import PageTemplate, Frame
from reportlab.platypus.doctemplate import BaseDocTemplate


# ---------------------------------------------------------------------------
# Page template with header + footer (page numbers)
# ---------------------------------------------------------------------------

class _AnswerSheetDoc(BaseDocTemplate):
    """Custom doc template that stamps footer on every page."""

    def __init__(self, filename, exam_title='VaaniPariksha', **kwargs):
        self.exam_title = exam_title
        BaseDocTemplate.__init__(self, filename, **kwargs)
        frame = Frame(
            self.leftMargin, self.bottomMargin,
            self.width, self.height,
            id='normal',
        )
        template = PageTemplate(id='main', frames=frame, onPage=self._draw_header_footer)
        self.addPageTemplates([template])

    def _draw_header_footer(self, canvas, doc):
        canvas.saveState()

        # ── Header ──
        canvas.setFont('Helvetica-Bold', 9)
        canvas.setFillColor(HexColor('#444444'))
        canvas.drawString(doc.leftMargin, doc.height + doc.topMargin - 10, self.exam_title)
        canvas.setFont('Helvetica', 9)
        canvas.drawRightString(
            doc.width + doc.leftMargin,
            doc.height + doc.topMargin - 10,
            'VaaniPariksha — Official Answer Sheet',
        )
        canvas.setStrokeColor(HexColor('#cccccc'))
        canvas.line(doc.leftMargin, doc.height + doc.topMargin - 14,
                    doc.width + doc.leftMargin, doc.height + doc.topMargin - 14)

        # ── Footer ──
        canvas.setFont('Helvetica', 8)
        canvas.setFillColor(HexColor('#888888'))
        canvas.drawCentredString(
            doc.width / 2 + doc.leftMargin,
            doc.bottomMargin - 16,
            f'Page {doc.page}',
        )
        canvas.setStrokeColor(HexColor('#cccccc'))
        canvas.line(doc.leftMargin, doc.bottomMargin - 10,
                    doc.width + doc.leftMargin, doc.bottomMargin - 10)

        canvas.restoreState()


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_answer_pdf(exam_data, responses_data, output_path):
    """
    Generate an answer-filled PDF from exam data and student responses.

    exam_data      : dict from prepare_exam_data()
    responses_data : dict {question_id: answer_text | None}
    output_path    : full path to write the PDF
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    exam_title = exam_data.get('title', 'VaaniPariksha Examination')

    doc = _AnswerSheetDoc(
        output_path,
        exam_title=exam_title,
        pagesize=A4,
        rightMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        topMargin=1.0 * inch,
        bottomMargin=0.75 * inch,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'ExamTitle', parent=styles['Title'],
        fontSize=18, spaceAfter=6,
        textColor=black, alignment=TA_CENTER, fontName='Helvetica-Bold',
    )
    subtitle_style = ParagraphStyle(
        'ExamSubtitle', parent=styles['Normal'],
        fontSize=10, spaceAfter=4,
        textColor=HexColor('#555555'), alignment=TA_CENTER,
    )
    meta_style = ParagraphStyle(
        'MetaInfo', parent=styles['Normal'],
        fontSize=9, spaceAfter=16,
        textColor=HexColor('#777777'), alignment=TA_CENTER,
    )
    question_style = ParagraphStyle(
        'QuestionText', parent=styles['Normal'],
        fontSize=11, textColor=black,
        fontName='Helvetica-Bold', leading=14,
    )
    answer_style = ParagraphStyle(
        'AnswerText', parent=styles['Normal'],
        fontSize=11, textColor=HexColor('#1a1a2e'),
        leading=14, fontName='Helvetica',
    )
    not_answered_style = ParagraphStyle(
        'NotAnswered', parent=styles['Normal'],
        fontSize=11, textColor=HexColor('#cc0000'),
        fontName='Helvetica-Oblique',
    )
    option_style = ParagraphStyle(
        'Option', parent=styles['Normal'],
        fontSize=10, textColor=HexColor('#333333'),
        leading=13, fontName='Helvetica',
    )
    option_selected_style = ParagraphStyle(
        'OptionSelected', parent=styles['Normal'],
        fontSize=10, textColor=HexColor('#005500'),
        leading=13, fontName='Helvetica-Bold',
    )

    content = []

    # ── Title block ───────────────────────────────────────────────────────
    content.append(Paragraph(exam_title, title_style))
    content.append(Paragraph('Official Answer Sheet — Form View', subtitle_style))

    # Metadata line: duration | total marks | generated timestamp
    duration = exam_data.get('duration_minutes')
    total_marks = exam_data.get('total_marks')
    generated_ts = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    meta_parts = []
    if duration:
        meta_parts.append(f'Duration: {duration} min')
    if total_marks:
        meta_parts.append(f'Total Marks: {total_marks}')
    meta_parts.append(f'Generated: {generated_ts}')
    content.append(Paragraph(' | '.join(meta_parts), meta_style))
    content.append(HRFlowable(width='100%', thickness=1, color=HexColor('#cccccc'), spaceAfter=12))

    # ── Questions ─────────────────────────────────────────────────────────
    questions = exam_data.get('questions', [])
    for q in questions:
        q_id = q.get('id', '')
        q_num = q.get('question_number', q.get('number', ''))
        q_text = q.get('question_text', q.get('text', ''))
        marks = q.get('marks')
        q_type = q.get('question_type', '')

        marks_str = f' [{marks} marks]' if marks else ''
        q_header = f'Q{q_num}.{marks_str} {_escape_html(q_text)}'

        answer = responses_data.get(q_id)

        # Build question paragraph
        question_p = Paragraph(q_header, question_style)

        # Build answer paragraph (or MCQ option list)
        answer_p = _build_answer_paragraph(
            q_type=q_type,
            answer=answer,
            options=q.get('options', []),
            answer_style=answer_style,
            not_answered_style=not_answered_style,
            option_style=option_style,
            option_selected_style=option_selected_style,
        )

        # 2-row form table
        t = _build_question_table(question_p, answer_p, col_width=6.7 * inch)
        content.append(t)
        content.append(Spacer(1, 0.22 * inch))

        # Sub-questions
        for sq in q.get('sub_questions', []):
            sq_id = sq.get('id', '')
            sq_label = sq.get('sub_label', sq.get('label', ''))
            sq_text = sq.get('question_text', sq.get('text', ''))
            sq_answer = responses_data.get(sq_id)
            sq_type = sq.get('question_type', 'short_answer')

            sq_header = f'Part ({sq_label}) {_escape_html(sq_text)}'
            sq_p = Paragraph(sq_header, question_style)
            sq_ans_p = _build_answer_paragraph(
                q_type=sq_type,
                answer=sq_answer,
                options=sq.get('options', []),
                answer_style=answer_style,
                not_answered_style=not_answered_style,
                option_style=option_style,
                option_selected_style=option_selected_style,
            )
            sq_t = _build_question_table(sq_p, sq_ans_p, col_width=6.3 * inch, is_sub=True)
            content.append(sq_t)
            content.append(Spacer(1, 0.12 * inch))

    doc.build(content)
    return output_path


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _build_answer_paragraph(q_type, answer, options, answer_style, not_answered_style,
                             option_style, option_selected_style):
    """
    Return a Paragraph (or list of paragraphs concatenated via a mini-table) for the answer cell.
    For MCQ: render full option list; highlight the selected one in green.
    """
    if q_type == 'mcq' and options:
        # Build side-by-side option display
        rows = []
        for opt in options:
            label = opt.get('label', '').upper()
            text = opt.get('text', '')
            is_selected = answer and answer.strip().upper() == label
            style = option_selected_style if is_selected else option_style
            prefix = '✓ ' if is_selected else '   '
            rows.append(Paragraph(f'{prefix}<b>({label})</b> {_escape_html(text)}', style))

        if not rows:
            return Paragraph('Not Answered', not_answered_style)

        # Stack options vertically inside a single 1-column table so they wrap cleanly
        data = [[r] for r in rows]
        t = Table(data, colWidths=[6.3 * inch])
        t.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('TOPPADDING', (0, 0), (-1, -1), 2),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
            ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ]))
        return t

    if answer and answer.strip():
        return Paragraph(_escape_html(answer), answer_style)
    return Paragraph('Not Answered', not_answered_style)


def _build_question_table(question_para, answer_content, col_width, is_sub=False):
    """Return a 2-row ReportLab Table for a question + answer pair."""
    q_bg = HexColor('#fafafa') if is_sub else HexColor('#f5f5f5')
    q_border = HexColor('#dddddd') if is_sub else HexColor('#cccccc')

    data = [[question_para], [answer_content]]
    t = Table(data, colWidths=[col_width])
    t.setStyle(TableStyle([
        # Question row
        ('BACKGROUND', (0, 0), (0, 0), q_bg),
        ('TEXTCOLOR', (0, 0), (0, 0), black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (0, 0), 8),
        ('BOTTOMPADDING', (0, 0), (0, 0), 8),
        ('LEFTPADDING', (0, 0), (0, 0), 10),
        ('RIGHTPADDING', (0, 0), (0, 0), 10),
        ('BOX', (0, 0), (0, 0), 1, q_border),
        # Answer row
        ('BACKGROUND', (0, 1), (0, 1), white),
        ('TOPPADDING', (0, 1), (0, 1), 12),
        ('BOTTOMPADDING', (0, 1), (0, 1), 12),
        ('LEFTPADDING', (0, 1), (0, 1), 10),
        ('RIGHTPADDING', (0, 1), (0, 1), 10),
        ('BOX', (0, 1), (0, 1), 1, black),
    ]))
    return t


def _escape_html(text):
    """Escape HTML special characters for ReportLab Paragraph."""
    if not text:
        return ''
    return (str(text)
            .replace('&', '&amp;')
            .replace('<', '&lt;')
            .replace('>', '&gt;')
            .replace('"', '&quot;'))
