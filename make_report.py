import sys, pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import analyze_survey as a
from engine import *
import os
FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")   # bundled DejaVu fonts (works on Mac, Windows, Linux)
pdfmetrics.registerFont(TTFont("DV", os.path.join(FONT_DIR, "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DVB", os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")))
NAVY, MID, LIGHT, GREY = colors.HexColor("#1f4e79"), colors.HexColor("#5b9bd5"), colors.HexColor("#bcd4e6"), colors.HexColor("#666666")
def report(ans, out, label="Sample Investor"):
    s, lv, fl = score(ans); o = recommend(lv, fl)
    st = lambda **k: ParagraphStyle("x", fontName=k.pop("f", "DV"), fontSize=k.pop("s", 9.5), leading=k.pop("l", 13), textColor=k.pop("c", colors.HexColor("#222")), **k)
    H1, H2, B, SM = st(f="DVB", s=20, l=24, c=NAVY), st(f="DVB", s=12, l=16, c=NAVY, spaceBefore=10, spaceAfter=4), st(), st(s=7.5, l=10, c=GREY)
    doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=18*mm, rightMargin=18*mm, topMargin=16*mm, bottomMargin=16*mm, title="Smart-Strategy Personal Investment Behavior Report")
    E = [Paragraph("Smart-Strategy", st(f="DVB", s=9, c=MID)), Paragraph("Your Investment Behavior Report", H1),
         Paragraph(f"{label} &nbsp;|&nbsp; Educational decision support, not investment advice", SM), Spacer(1, 6)]
    # 1 profile
    E.append(Paragraph("1. Your behavioral profile", H2))
    names = {"RT": "Risk Tolerance", "IH": "Investment Horizon", "ID": "Investment Discipline", "PCT": "Portfolio Concentration", "IDB": "Investment Decision Basis", "CAB": "Capital Allocation", "MDB": "Market Downturn Behavior"}
    rows = []
    for d in DIMS:
        v = s[d] / 3; bar = Table([[""]], colWidths=[max(v, 1) * .6 * mm], rowHeights=[4*mm]); bar.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), [LIGHT, MID, NAVY][lv[d]])]))
        rows.append([names[d], bar, f"{v:.0f}", LV[lv[d]]])
    t = Table(rows, colWidths=[52*mm, 62*mm, 12*mm, 22*mm]); t.setStyle(TableStyle([("FONT", (0, 0), (-1, -1), "DV", 9), ("FONT", (3, 0), (3, -1), "DVB", 9), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 0), (-1, -2), .3, colors.HexColor("#dddddd")), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    E += [t, Paragraph("Each dimension is scored 0-100 and reported separately. Higher scores mean a stronger tendency, not better behavior.", SM)]
    # 2 categorical
    E.append(Paragraph("2. Your strategy framework", H2))
    cards = [("Total risky asset exposure", o["exposure"]), ("Lower-risk asset allocation", o["lower_risk"]), ("Maximum single position size", o["position"])]
    ct = Table([[Paragraph(n, st(s=8, c=GREY)) for n, _ in cards], [Paragraph(v, st(f="DVB", s=16, l=20, c=NAVY)) for _, v in cards]], colWidths=[58*mm]*3)
    ct.setStyle(TableStyle([("BOX", (0, 0), (0, -1), .6, LIGHT), ("BOX", (1, 0), (1, -1), .6, LIGHT), ("BOX", (2, 0), (2, -1), .6, LIGHT), ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f4f8fb")), ("LEFTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    E.append(ct)
    why = [f"Your risk tolerance sets a starting level of <b>{o['baseline']}</b>."]
    names_r = {"A1": "low investment discipline", "A2": "low discipline combined with a low decision basis", "A3": "a need for the money within three years", "P1": "low investment discipline", "P2": "a low decision basis", "P3": "low discipline combined with a low decision basis"}
    seen = []
    for r, k, v in o["trace"]:
        if names_r[r] not in seen: seen.append(names_r[r])
    if seen: why.append("It was lowered because of: " + "; ".join(seen) + ". The same reason is counted once.")
    else: why.append("No rule lowered it.")
    E += [Spacer(1, 4), Paragraph(" ".join(why), B), Paragraph("Levels describe relative guidance. They are not portfolio percentages or optimized allocations.", SM)]
    # 3 guidance
    E.append(Paragraph("3. Guidance for your situation", H2))
    areas = ["Diversification", "Cash Reserve", "Capital Deployment", "Exit Strategy", "Market Downturn"]
    for ar in areas:
        txt = [t for _, a_, t in o["qualitative"] if a_ == ar]
        E.append(KeepTogether([Paragraph(ar, st(f="DVB", s=9.5, c=NAVY, spaceBefore=3)), Paragraph("<br/>".join("&bull; " + x for x in txt) if txt else "&bull; No specific guidance triggered; keep your current approach.", B)]))
    # 4 warnings
    E.append(Paragraph("4. Behavioral warnings", H2))
    if o["warnings"]:
        wt = Table([[Paragraph(f"<b>{i}</b>", st(s=9, c=colors.HexColor("#c0504d"))), Paragraph(t, B)] for i, t in o["warnings"]], colWidths=[12*mm, 150*mm])
        wt.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fbf1f0")), ("LINEBELOW", (0, 0), (-1, -2), .5, colors.white), ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)])); E.append(wt)
    else: E.append(Paragraph("No warnings were triggered.", B))
    E += [Spacer(1, 10), Paragraph("About this report: it is generated by a rule-based prototype from 21 questionnaire answers. It does not assess your income, wealth or debts, does not recommend specific securities, and is not licensed investment advice. Questionnaire is a project-specific instrument, not a validated psychometric scale.", SM)]
    doc.build(E)
if __name__ == "__main__":
    raw, q = a.load("anket_SENTETIK_TEST_111.xlsx"); report(q.loc[int(sys.argv[1])].to_dict(), sys.argv[2], "Sample Investor A")
