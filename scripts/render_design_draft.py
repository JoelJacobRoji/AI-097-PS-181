"""Render the editable, plain-Markdown team design draft as a PDF."""

from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "design_draft.md"
OUTPUT = ROOT / "output" / "pdf" / "AI-097-PS-181_Design_Draft.pdf"


def footer(canvas, document):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#526475"))
    canvas.drawString(20 * mm, 13 * mm, "AI-097 / PS-181  |  DRAFT - subject to team review")
    canvas.drawRightString(A4[0] - 20 * mm, 13 * mm, str(document.page))
    canvas.restoreState()


def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="DraftTitle", parent=styles["Title"], fontName="Helvetica-Bold",
                              fontSize=19, leading=23, textColor=colors.HexColor("#163d5c"),
                              spaceAfter=12, alignment=TA_CENTER))
    styles.add(ParagraphStyle(name="DraftHeading", parent=styles["Heading2"], fontName="Helvetica-Bold",
                              fontSize=12, leading=15, textColor=colors.HexColor("#176584"),
                              spaceBefore=10, spaceAfter=6, keepWithNext=True))
    styles.add(ParagraphStyle(name="DraftBody", parent=styles["BodyText"], fontName="Helvetica",
                              fontSize=10, leading=14, spaceAfter=7))
    styles.add(ParagraphStyle(name="DraftBullet", parent=styles["DraftBody"], leftIndent=12,
                              firstLineIndent=-9, spaceAfter=5))

    story = []
    for line in SOURCE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        if line == "---":
            story.append(PageBreak())
        elif line.startswith("# "):
            story.append(Paragraph(escape(line[2:]), styles["DraftTitle"]))
        elif line.startswith("## "):
            story.append(Paragraph(escape(line[3:]), styles["DraftHeading"]))
        elif line.startswith("- "):
            story.append(Paragraph("&#8226; " + escape(line[2:]), styles["DraftBullet"]))
        else:
            story.append(Paragraph(escape(line), styles["DraftBody"]))
    story.append(Spacer(1, 4 * mm))
    document = SimpleDocTemplate(str(OUTPUT), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                                 topMargin=18 * mm, bottomMargin=21 * mm,
                                 title="AI-097 PS-181 Design Draft")
    document.build(story, onFirstPage=footer, onLaterPages=footer)
    print(OUTPUT)


if __name__ == "__main__":
    main()
