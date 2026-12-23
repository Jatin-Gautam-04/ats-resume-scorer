"""Portable PDF export with no native DLLs or remote resource fetching."""
import io
from html import escape
from pathlib import Path
from bs4 import BeautifulSoup
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak


def generate_combined_pdf(html_docs: dict[str, str]) -> bytes:
    styles = getSampleStyleSheet()
    candidates = [Path('C:/Windows/Fonts/arial.ttf'), Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')]
    font = next((p for p in candidates if p.exists()), None)
    if font:
        if 'ATSUnicode' not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont('ATSUnicode', str(font)))
        for style in styles.byName.values():
            style.fontName = 'ATSUnicode'
    styles['BodyText'].fontSize = 9.5
    styles['BodyText'].leading = 12.5
    styles['BodyText'].spaceBefore = 0
    styles['BodyText'].spaceAfter = 0
    styles['Heading1'].textColor = colors.HexColor('#1e40af')
    story = []
    for index, (name, markup) in enumerate(html_docs.items()):
        if index:
            story.append(PageBreak())
        soup = BeautifulSoup(markup, 'html.parser')
        for tag in soup(['style', 'script', 'head']):
            tag.decompose()
        blocks = ('h1', 'h2', 'h3', 'p', 'li', 'div', 'tr')
        for element in (soup.body or soup).find_all(blocks):
            if element.find(blocks):
                continue
            text = element.get_text(separator=' ', strip=True)
            if not text:
                continue
            style = styles[{'h1': 'Heading1', 'h2': 'Heading2', 'h3': 'Heading3'}.get(element.name, 'BodyText')]
            story.append(Paragraph(escape(text), style))
            story.append(Spacer(1, 2))
    if not story:
        raise ValueError('No report content supplied')
    output = io.BytesIO()
    def footer(canvas, doc):
        canvas.setFont('Helvetica', 8)
        canvas.drawString(42, 24, 'ATS Resume Analysis | Advisory score, not a hiring decision')
        canvas.drawRightString(doc.pagesize[0] - 42, 24, str(doc.page))
    SimpleDocTemplate(output, rightMargin=42, leftMargin=42, topMargin=40, bottomMargin=42,
                      title='ATS Resume Analysis').build(story, onFirstPage=footer, onLaterPages=footer)
    return output.getvalue()
