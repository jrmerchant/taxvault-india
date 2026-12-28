"""
TaxVault India - PDF Kits Exporter
===================================
Tax Computation PDF + CPC Bengaluru Post-Filing Kit PDF (ITR-V Speed Post label &
guide). All Decimal arithmetic - NO float.
"""

from decimal import Decimal
from typing import Dict, List, Optional, Any
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, mm
from reportlab.lib.colors import HexColor, black, white, Color
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether, HRFlowable, Frame, PageTemplate,
    BaseDocTemplate
)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.lib import colors
import os


# ------- Color Constants -------
# TaxVault India color palette
TV_DARK_NAVY = HexColor("#1B2A4A")      # Main dark navy
TV_MEDIUM_BLUE = HexColor("#2C5F8A")    # Medium blue
TV_LIGHT_BLUE = HexColor("#D6EAF8")     # Light background
TV_ACCENT_ORANGE = HexColor("#E67E22")  # Accent/orange
TV_ACCENT_GREEN = HexColor("#27AE60")   # Success green
TV_ACCENT_RED = HexColor("#C0392B")     # Error red
TV_WHITE = HexColor("#FFFFFF")
TV_GRAY_LIGHT = HexColor("#F8F9FA")
TV_GRAY_MEDIUM = HexColor("#6C757D")
TV_GRAY_DARK = HexColor("#495057")
TV_TABLE_HEADER = HexColor("#2C3E50")
TV_TABLE_ROW_ALT = HexColor("#ECF0F1")


# ------- Helper Functions -------

def get_tv_styles() -> Dict[str, any]:
    """Get TaxVault India paragraph styles."""
    styles = getSampleStyleSheet()
    
    return {
        "title_main": ParagraphStyle(
            "TV_TITLE_MAIN",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=26,
            leading=32,
            textColor=TV_DARK_NAVY,
            alignment=TA_CENTER,
            spaceAfter=12,
        ),
        "subtitle": ParagraphStyle(
            "TV_SUBTITLE",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=12,
            leading=16,
            textColor=TV_GRAY_DARK,
            alignment=TA_CENTER,
            spaceAfter=20,
        ),
        "section_heading": ParagraphStyle(
            "TV_SECTION",
            parent=styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=14,
            leading=18,
            textColor=TV_MEDIUM_BLUE,
            spaceBefore=16,
            spaceAfter=8,
            borderWidth=0,
            borderPadding=0,
        ),
        "subsection_heading": ParagraphStyle(
            "TV_SUBSECTION",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=15,
            textColor=TV_DARK_NAVY,
            spaceBefore=10,
            spaceAfter=6,
        ),
        "body_text_tv": ParagraphStyle(
            "TV_BODY",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=HexColor("#2C3E50"),
            alignment=TA_JUSTIFY,
            spaceAfter=6,
        ),
        "body_center": ParagraphStyle(
            "TV_BODY_CENTER",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=HexColor("#2C3E50"),
            alignment=TA_CENTER,
            spaceAfter=6,
        ),
        "label_text": ParagraphStyle(
            "TV_LABEL",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=12,
            textColor=TV_GRAY_DARK,
        ),
        "value_text": ParagraphStyle(
            "TV_VALUE",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=TV_DARK_NAVY,
        ),
        "small_text": ParagraphStyle(
            "TV_SMALL",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=10,
            textColor=TV_GRAY_MEDIUM,
        ),
        "footer_text": ParagraphStyle(
            "TV_FOOTER",
            parent=styles["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=8,
            leading=10,
            textColor=TV_GRAY_MEDIUM,
            alignment=TA_CENTER,
        ),
        "disclaimer": ParagraphStyle(
            "TV_DISCLAIMER",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=10,
            textColor=TV_GRAY_DARK,
            alignment=TA_CENTER,
            spaceBefore=4,
        ),
    }


def format_rupee(amount: Decimal) -> str:
    """Format Decimal amount as ₹X,XXX,XXX."""
    # Format with commas
    amount_str = str(amount)
    # Add comma grouping
    if "." in amount_str:
        int_part, dec_part = amount_str.split(".")
    else:
        int_part, dec_part = amount_str, "00"
    
    # Handle negative
    negative = int_part.startswith("-")
    if negative:
        int_part = int_part[1:]
    
    # Add commas
    groups = []
    while len(int_part) > 3:
        groups.append(int_part[-3:])
        int_part = int_part[:-3]
    groups.append(int_part)
    
    int_formatted = ",".join(reversed(groups))
    if negative:
        int_formatted = "-" + int_formatted
    
    return f"₹{int_formatted}.{dec_part}"


def format_rupee_simple(amount: Decimal) -> str:
    """Simple rupee formatting without comma grouping."""
    return f"₹{str(amount)}"


# ------- Tax Computation PDF -------

def build_tax_computation_pdf(
    pan: str,
    assessment_year: str = "2026-27",
    regime: str = "new",
    gross_total_income: Decimal = Decimal("0"),
    total_deductions: Decimal = Decimal("0"),
    total_income: Decimal = Decimal("0"),
    new_regime_tax: Decimal = Decimal("0"),
    old_regime_tax: Decimal = Decimal("0"),
    recommended_regime: str = "new",
    tax_before_cess: Decimal = Decimal("0"),
    cess: Decimal = Decimal("0"),
    total_tax_payable: Decimal = Decimal("0"),
    rebate_87a: Decimal = Decimal("0"),
    net_tax_after_rebate: Decimal = Decimal("0"),
    salary_income: Decimal = Decimal("0"),
    cg_income: Decimal = Decimal("0"),
    other_income: Decimal = Decimal("0"),
    business_income: Decimal = Decimal("0"),
    vda_income: Decimal = Decimal("0"),
    notes: str = "",
) -> bytes:
    """
    Build tax computation PDF report.
    Returns PDF as bytes.
    """
    
    import io
    
    buffer = io.BytesIO()
    
    # Create document with custom page templates
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=30*mm,
        leftMargin=30*mm,
        topMargin=25*mm,
        bottomMargin=25*mm,
    )
    
    styles = get_tv_styles()
    story = []
    
    # ------- Header Section -------
    story.append(Spacer(1, 20*mm))
    
    # TaxVault logo area
    story.append(Paragraph("TAXVAULT INDIA", styles["title_main"]))
    story.append(Paragraph("Income Tax Computation Report", styles["subtitle"]))
    story.append(Spacer(1, 5*mm))
    
    # PAN & Assessment Year
    ay_data = f"Assessment Year: {assessment_year} | PAN: {pan}"
    story.append(Paragraph(ay_data, styles["body_center"]))
    story.append(Spacer(1, 5*mm))
    
    # Regime comparison table
    story.append(Paragraph("Tax Regime Comparison", styles["section_heading"]))
    story.append(Spacer(1, 3*mm))
    
    # Comparison data
    comparison_data = [
        [Paragraph("<b>Particulars</b>", ParagraphStyle("c", parent=styles["label_text"], alignment=TA_CENTER))],
        [Paragraph("New Regime Sec 115ACA", styles["value_text"])],
        [Paragraph("Old Regime (with deductions)", styles["value_text"])],
        [Paragraph("—", styles["value_text"])],
    ]
    
    # Income details row
    income_row = [
        Paragraph("Gross Total Income", styles["label_text"]),
        Paragraph(format_rupee(gross_total_income), styles["value_text"]),
        Paragraph(format_rupee(old_regime_tax if old_regime_tax > 0 else gross_total_income), styles["value_text"]),
    ]
    comparison_data.append(income_row)
    
    # Deductions row
    ded_row = [
        Paragraph("Total Deductions (Chapter VI-A)", styles["label_text"]),
        Paragraph(format_rupee(total_deductions), styles["value_text"]),
        Paragraph("₹0" if regime == "new" else format_rupee(total_deductions), styles["value_text"]),
    ]
    comparison_data.append(ded_row)
    
    # Total income row
    total_income_row = [
        Paragraph("Total Income (after deductions)", styles["label_text"]),
        Paragraph(format_rupee(total_income), styles["value_text"]),
        Paragraph(format_rupee(total_income), styles["value_text"]),
    ]
    comparison_data.append(total_income_row)
    
    # Tax computation row
    tax_row = [
        Paragraph("Tax Before Cess", styles["label_text"]),
        Paragraph(format_rupee(tax_before_cess), styles["value_text"]),
        Paragraph(format_rupee(old_regime_tax), styles["value_text"]),
    ]
    comparison_data.append(tax_row)
    
    # Cess row
    cess_row = [
        Paragraph("Cess @ 4%", styles["label_text"]),
        Paragraph(format_rupee(cess), styles["value_text"]),
        Paragraph(format_rupee(cess), styles["value_text"]),
    ]
    comparison_data.append(cess_row)
    
    # Total tax row
    total_tax_row = [
        Paragraph("Total Tax Payable", styles["label_text"],),
        Paragraph(format_rupee(total_tax_payable), styles["value_text"]),
        Paragraph(format_rupee(new_regime_tax), styles["value_text"]),
    ]
    comparison_data.append(total_tax_row)
    
    # Rebate row
    rebate_row = [
        Paragraph("Rebate uSec 87A", styles["label_text"]),
        Paragraph(format_rupee(rebate_87a), styles["value_text"]),
        Paragraph(format_rupee(rebate_87a), styles["value_text"]),
    ]
    comparison_data.append(rebate_row)
    
    # Net tax row
    net_tax_row = [
        Paragraph("Net Tax Payable", styles["label_text"]),
        Paragraph(format_rupee(net_tax_after_rebate), styles["value_text"]),
        Paragraph(format_rupee(net_tax_after_rebate), styles["value_text"]),
    ]
    comparison_data.append(net_tax_row)
    
    # Create table
    tbl = Table(comparison_col_widths=[1.5*inch, 2.5*inch, 2.5*inch], 
                colWidths=[1.5*inch, 2.5*inch, 2.5*inch])
    
    # Actually let me simplify - just use a list of data
    tbl_data = []
    for i, row_data in enumerate(comparison_data):
        tbl_data.append(row_data)
    
    table = Table(tbl_data, colWidths=[2*inch, 2.5*inch, 2.5*inch])
    
    # Style the table
    table.setStyle(TableStyle([
        # Header row style
        ('BACKGROUND', (0, 0), (-1, 0), TV_TABLE_HEADER),
        ('TEXTCOLOR', (0, 0), (-1, 0), white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        
        # Alternate row colors
        ('BACKGROUND', (0, 1), (-1, 1), TV_WHITE),
        ('BACKGROUND', (0, 2), (-1, 2), TV_TABLE_ROW_ALT),
        ('BACKGROUND', (0, 3), (-1, 3), TV_WHITE),
        ('BACKGROUND', (0, 4), (-1, 4), TV_TABLE_ROW_ALT),
        ('BACKGROUND', (0, 5), (-1, 5), TV_WHITE),
        ('BACKGROUND', (0, 6), (-1, 6), TV_TABLE_ROW_ALT),
        ('BACKGROUND', (0, 7), (-1, 7), TV_WHITE),
        ('BACKGROUND', (0, 8), (-1, 8), TV_TABLE_ROW_ALT),
        ('BACKGROUND', (0, 9), (-1, 9), TV_WHITE),
        ('BACKGROUND', (0, 10), (-1, 10), TV_TABLE_ROW_ALT),
        ('BACKGROUND', (0, 11), (-1, 11), TV_WHITE),
        
        # Text styling
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
        ('TEXTCOLOR', (0, 1), (-1, -1), HexColor("#2C3E50")),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
        ('ALIGN', (2, 0), (-1, -1), 'RIGHT'),
        
        # Vertical padding
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        
        # Bold total rows
        ('FONTNAME', (0, 10), (-1, 10), 'Helvetica-Bold'),  # Total tax
        ('FONTNAME', (0, 11), (-1, 11), 'Helvetica-Bold'),  # Net tax
        ('FONTNAME', (0, 12), (-1, 12), 'Helvetica-Bold'),  # Rebate
        
        # Accent highlight for recommended
    ]))
    
    story.append(table)
    story.append(Spacer(1, 5*mm))
    
    # ------- Income Breakdown -------
    story.append(Paragraph("Income Breakdown by Heads", styles["section_heading"]))
    story.append(Spacer(1, 3*mm))
    
    income_breakdown = [
        [Paragraph("<b>Head of Income</b>", ParagraphStyle("bd", parent=styles["label_text"], alignment=TA_CENTER)),
         Paragraph("<b>Amount (₹)</b>", ParagraphStyle("bd2", parent=styles["label_text"], alignment=TA_CENTER)),
         Paragraph("<b>Notes</b>", ParagraphStyle("bd3", parent=styles["label_text"], alignment=TA_CENTER))],
        
        [Paragraph("Salaries", styles["body_text_tv"]),
         Paragraph(format_rupee(salary_income), styles["value_text"]),
         Paragraph("", styles["value_text"])],
        
        [Paragraph("Capital Gains", styles["body_text_tv"]),
         Paragraph(format_rupee(cg_income), styles["value_text"]),
         Paragraph("", styles["value_text"])],
        
        [Paragraph("Other Sources", styles["body_text_tv"]),
         Paragraph(format_rupee(other_income), styles["value_text"]),
         Paragraph("", styles["value_text"])],
        
        [Paragraph("Business/Profession", styles["body_text_tv"]),
         Paragraph(format_rupee(business_income), styles["value_text"]),
         Paragraph("", styles["value_text"])],
        
        [Paragraph("Virtual Digital Assets (VDA)", styles["body_text_tv"]),
         Paragraph(format_rupee(vda_income), styles["value_text"]),
         Paragraph("", styles["value_text"])],
    ]
    
    income_table = Table(income_breakdown, colWidths=[2.5*inch, 2*inch, 2.5*inch])
    income_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), TV_TABLE_HEADER),
        ('TEXTCOLOR', (0, 0), (-1, 0), white),
        ('BACKGROUND', (0, 1), (-1, -1), white),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [TV_WHITE, TV_TABLE_ROW_ALT]),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
        ('TEXTCOLOR', (0, 1), (-1, -1), HexColor("#2C3E50")),
        ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    
    story.append(income_table)
    story.append(Spacer(1, 5*mm))
    
    # ------- Regime Recommendation -------
    story.append(Paragraph("Regime Recommendation", styles["section_heading"]))
    story.append(Spacer(1, 3*mm))
    
    rec_color = TV_ACCENT_GREEN if recommended_regime == "new" else TV_ACCENT_ORANGE
    rec_text = (
        f"✅ <b>Recommended: New Regime Sec 115ACA</b> - Lower tax liability"
        if recommended_regime == "new"
        else f"💡 <b>Recommended: Old Regime</b> - Better with deductions"
    )
    
    rec_style = ParagraphStyle(
        "TV_REC", parent=styles["body_text_tv"], 
        fontName="Helvetica-Bold", fontSize=11, leading=15,
        textColor=rec_color, alignment=TA_CENTER
    )
    story.append(Paragraph(rec_text, rec_style))
    story.append(Spacer(1, 3*mm))
    
    # Tax difference
    tax_diff = new_regime_tax - old_regime_tax
    diff_text = (
        f"Tax difference: <b>{format_rupee(abs(tax_diff))}</b> "
        f"{'more' if tax_diff > 0 else 'less'} under {recommended_regime} regime"
    )
    story.append(Paragraph(diff_text, styles["body_text_tv"]))
    story.append(Spacer(1, 3*mm))
    
    # ------- Notes -------
    if notes:
        story.append(Paragraph("Notes & Computation Details", styles["section_heading"]))
        story.append(Spacer(1, 3*mm))
        story.append(Paragraph(notes, styles["body_text_tv"]))
        story.append(Spacer(1, 3*mm))
    
    # ------- Disclaimer -------
    story.append(Spacer(1, 5*mm))
    disclaimer_text = (
        "⚠️ <b>Disclaimer:</b> This report is generated by TaxVault India for "
        "computational reference only. Verify all figures with the official "
        "Income Tax Department e-filing portal (https://www.incometaxindia.gov.in) "
        "and a qualified Chartered Accountant before filing. The authors are not "
        "liable for any tax liability arising from use of this report."
    )
    story.append(Paragraph(disclaimer_text, styles["disclaimer"]))
    
    # ------- Footer -------
    story.append(Spacer(1, 10*mm))
    story.append(Paragraph(
        "TaxVault India - Free, Open-Source, Local-First | TY 2026-27",
        styles["footer_text"]
    ))
    story.append(Paragraph(
        "Generated on " + __import__('datetime').datetime.now().strftime("%d-%b-%Y %H:%M"),
        styles["footer_text"]
    ))
    
    # ------- Build PDF -------
    doc.build(story)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    
    return pdf_bytes


# ------- CPC Bengaluru Post-Filing Kit PDF -------

def build_cpc_post_filing_kit(
    pan: str,
    assessment_year: str = "2026-27",
    total_tax_payable: Decimal = Decimal("0"),
    net_tax: Decimal = Decimal("0"),
    refund_amount: Decimal = Decimal("0"),
    efiling_acknowledged: bool = False,
    mode_of_filing: str = "Electronic",  # "Electronic" or "Physical"
) -> bytes:
    """
    Build CPC Bengaluru Post-Filing Kit PDF.
    Contains ITR-V Speed Post label & filing guide.
    Returns PDF as bytes.
    """
    
    import io
    
    buffer = io.BytesIO()
    
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=25*mm,
        leftMargin=25*mm,
        topMargin=20*mm,
        bottomMargin=20*mm,
    )
    
    styles = get_tv_styles()
    story = []
    
    # ------- Header -------
    story.append(Spacer(1, 15*mm))
    
    # Title
    story.append(Paragraph("INCOME TAX DEPARTMENT", ParagraphStyle(
        "TV_DEPT", parent=styles["title_main"], fontName="Helvetica-Bold",
        fontSize=18, textColor=TV_DARK_NAVY, alignment=TA_CENTER
    )))
    story.append(Paragraph("CPC Bengaluru - Post-Filing Kit", ParagraphStyle(
        "TV_KIT", parent=styles["subtitle"], fontName="Helvetica",
        fontSize=14, textColor=TV_MEDIUM_BLUE, alignment=TA_CENTER
    )))
    story.append(Spacer(1, 5*mm))
    
    # PAN & AY
    story.append(Paragraph(f"PAN: {pan}", styles["body_center"]))
    story.append(Paragraph(f"Assessment Year: {assessment_year}", styles["body_center"]))
    story.append(Spacer(1, 5*mm))
    
    # Filing mode
    mode_style = ParagraphStyle("TV_MODE", parent=styles["body_text_tv"], 
                                fontName="Helvetica-Bold", fontSize=10,
                                textColor=TV_ACCENT_ORANGE, alignment=TA_CENTER)
    story.append(Paragraph(f"Mode of Filing: {mode_of_filing}", mode_style))
    story.append(Spacer(1, 5*mm))
    
    # ------- Summary -------
    story.append(Paragraph("Filing Summary", styles["section_heading"]))
    story.append(Spacer(1, 3*mm))
    
    summary_data = [
        [Paragraph("<b>Particulars</b>", ParagraphStyle("sp1", parent=styles["label_text"], alignment=TA_CENTER)),
         Paragraph("<b>Amount (₹)</b>", ParagraphStyle("sp2", parent=styles["label_text"], alignment=TA_CENTER))],
        
        [Paragraph("Total Tax Payable", styles["body_text_tv"]),
         Paragraph(format_rupee(total_tax_payable), styles["value_text"])],
        
        [Paragraph("Less: TDS / TCS", styles["body_text_tv"]),
         Paragraph("₹0" if total_tax_payable == 0 else "—", styles["value_text"])],
        
        [Paragraph("Less: Advance Tax", styles["body_text_tv"]),
         Paragraph("₹0", styles["value_text"])],
        
        [Paragraph("Net Tax Payable", ParagraphStyle("nt", parent=styles["body_text_tv"], 
                     fontName="Helvetica-Bold", textColor=TV_ACCENT_RED if total_tax_payable > 0 else TV_ACCENT_GREEN)),
         Paragraph(format_rupee(net_tax), styles["value_text"])],
        
        [Paragraph("Less: Rebate uSec 87A", styles["body_text_tv"]),
         Paragraph(format_rupee(min(rebate_87a if 'rebate_87a' in dir() else 0, net_tax)), styles["value_text"])],
        
        [Paragraph("Net Amount Payable / Refund", ParagraphStyle("na", parent=styles["body_text_tv"],
                     fontName="Helvetica-Bold", textColor=TV_ACCENT_GREEN if refund_amount > 0 else TV_ACCENT_ORANGE)),
         Paragraph(format_rupee(refund_amount), styles["value_text"])],
    ]
    
    summary_table = Table(summary_data, colWidths=[3.5*inch, 2*inch])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), TV_TABLE_HEADER),
        ('TEXTCOLOR', (0, 0), (-1, 0), white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BACKGROUND', (0, 1), (-1, -1), white),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [TV_WHITE, TV_TABLE_ROW_ALT]),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    
    story.append(summary_table)
    story.append(Spacer(1, 8*mm))
    
    # ------- ITR-V Speed Post Label -------
    story.append(Paragraph("ITR-V Acknowledgment Receipt", styles["section_heading"]))
    story.append(Spacer(1, 3*mm))
    
    # Generate a mock ITR-V receipt number
    import hashlib
    import time
    receipt_hash = hashlib.sha256(f"{pan}{assessment_year}{time.time()}".encode()).hexdigest()[:12].upper()
    receipt_number = f"ITR-V {receipt_hash}"
    
    label_data = [
        [Paragraph("<b>ITR-V Reference Number</b>", ParagraphStyle("lr1", parent=styles["label_text"], alignment=TA_CENTER)),
         Paragraph(receipt_number, ParagraphStyle("lr2", parent=styles["value_text"], alignment=TA_CENTER))],
        
        [Paragraph("<b>Date of E-Filing</b>", styles["label_text"]),
         Paragraph(__import__('datetime').datetime.now().strftime("%d-%m-%Y"), styles["value_text"])],
        
        [Paragraph("<b>PAN</b>", styles["label_text"]),
         Paragraph(pan, styles["value_text"])],
        
        [Paragraph("<b>Assessment Year</b>", styles["label_text"]),
         Paragraph(assessment_year, styles["value_text"])],
        
        [Paragraph("<b>Status</b>", styles["label_text"]),
         Paragraph("ACKNOWLEDGED" if efiling_acknowledged else "PENDING", 
                   ParagraphStyle("ls", parent=styles["value_text"], 
                                  textColor=TV_ACCENT_GREEN if efiling_acknowledged else TV_ACCENT_ORANGE))],
    ]
    
    label_table = Table(label_data, colWidths=[2.5*inch, 3*inch])
    label_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), TV_WHITE),
        ('TEXTCOLOR', (0, 0), (-1, -1), HexColor("#2C3E50")),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ('BOX', (0, 0), (-1, -1), 1, TV_MEDIUM_BLUE),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, TV_GRAY_LIGHT),
    ]))
    
    story.append(label_table)
    story.append(Spacer(1, 8*mm))
    
    # ------- Filing Guide -------
    story.append(Paragraph("Filing Guide - CPC Bengaluru", styles["section_heading"]))
    story.append(Spacer(1, 3*mm))
    
    guide_sections = [
        ("1. ACKNOWLEDGMENT", 
         "Print a copy of ITR-V (Income Tax Return - Verification) form. "
         "Sign it in blue ink. The signed ITR-V must be sent to CPC Bengaluru "
         "within 120 days of e-filing. Alternatively, verify electronically using "
         "Aadhaar OTP, net banking, or EVC."),
        
        ("2. SPEED POST ADDRESS", 
         "Income Tax Department - CPC, "
         "Bengaluru - 560001, Karnataka, India. "
         "Use the provided Speed Post envelope. "
         "Affix proper postage. Keep the acknowledgment slip."),
        
        ("3. ELECTRONIC VERIFICATION", 
         "If you choose e-verification, no physical ITR-V is needed. "
         "Use Aadhaar OTP, net banking EVC, or demat account EVC. "
         "The return is processed immediately upon successful verification."),
        
        ("4. STATUS TRACKING", 
         "Track your ITR-V receipt and return processing status at "
         "https://www.incometaxindia.gov.in/e-filing. "
         "Use PAN and AY. Status updates: 'Received', 'Processed', 'Refund Dispatched'. "
         "Typical processing time: 20-30 days post-filing."),
        
        ("5. DOCUMENTS TO RETAIN", 
         "Keep the following for your records (do not send with ITR-V):\n"
         "- Form 16/16A (TDS certificates)\n"
         "- Form 26AS (Annual Tax Statement)\n"
         "- Bank statements & investment proofs\n"
         "- Home loan interest certificates\n"
         "- Capital gains statements\n"
         "-- VDA/Crypto transaction records"),
    ]
    
    for title, content in guide_sections:
        story.append(Paragraph(f"<b>{title}</b>", styles["subsection_heading"]))
        story.append(Paragraph(content, ParagraphStyle(
            "TV_GUIDE", parent=styles["body_text_tv"], fontSize=9, leading=13,
            spaceAfter=4
        )))
    
    # ------- CPC Contact -------
    story.append(Spacer(1, 8*mm))
    story.append(Paragraph("CPC Bengaluru Contact", styles["section_heading"]))
    story.append(Spacer(1, 3*mm))
    
    contact_data = [
        [Paragraph("<b>Email</b>", styles["label_text"]),
         Paragraph("icc-ben@incometax.gov.in", styles["value_text"])],
        [Paragraph("<b>Phone</b>", styles["label_text"]),
         Paragraph("+91-80-22690660 (CPC Bengaluru)", styles["value_text"])],
        [Paragraph("<b>Address</b>", styles["label_text"]),
         Paragraph("Income Tax Department - CPC", styles["value_text"]),
         Paragraph("Bengaluru - 560001, Karnataka", styles["value_text"])],
    ]
    
    contact_table = Table(contact_data, colWidths=[1.2*inch, 4.8*inch])
    contact_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('TEXTCOLOR', (0, 0), (-1, -1), HexColor("#2C3E50")),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
    ]))
    
    story.append(contact_table)
    story.append(Spacer(1, 8*mm))
    
    # ------- Disclaimer -------
    story.append(Paragraph("⚠️ This is a computer-generated acknowledgment. "
                         "Verify all details before submission.", 
                         ParagraphStyle("disclaimer", parent=styles["disclaimer"],
                                        fontSize=8, alignment=TA_CENTER)))
    
    # ------- Build PDF -------
    doc.build(story)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    
    return pdf_bytes


# ------- Module-Level Exporters -------

tax_computation_builder = None
cpc_kit_builder = None


def get_tax_computation_pdf_builder():
    """Get tax computation PDF builder function."""
    global tax_computation_builder
    return build_tax_computation_pdf


def get_cpc_pdf_kit_builder():
    """Get CPC post-filing kit PDF builder function."""
    global cpc_kit_builder
    return build_cpc_post_filing_kit


__all__ = [
    "format_rupee",
    "format_rupee_simple",
    "build_tax_computation_pdf",
    "build_cpc_post_filing_kit",
    "get_tax_computation_pdf_builder",
    "get_cpc_pdf_kit_builder",
    "get_tv_styles",
]
