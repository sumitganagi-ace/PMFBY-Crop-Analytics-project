from pathlib import Path
from datetime import datetime
from uuid import uuid4
from xml.sax.saxutils import escape
from urllib.parse import quote

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    Image as RLImage, PageBreak, KeepTogether
)


def _safe(value, fallback="Not provided"):
    if value is None or str(value).strip() == "":
        value = fallback
    return escape(str(value))


def _number(value, suffix=""):
    try:
        return f"{float(value):.2f}{suffix}"
    except (TypeError, ValueError):
        return "Not available"


def _get(data, *keys, default=None):
    for key in keys:
        if isinstance(data, dict) and key in data and data[key] is not None:
            return data[key]
    return default


def _make_table(rows, widths=None, header=True):
    table = Table(rows, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    commands = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D7DEE8")),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]
    if header:
        commands += [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#183B56")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ]
    for row_index in range(1 if header else 0, len(rows)):
        if row_index % 2 == 0:
            commands.append(("BACKGROUND", (0, row_index), (-1, row_index), colors.HexColor("#F3F6F9")))
    table.setStyle(TableStyle(commands))
    return table


def _footer(canvas, doc, report_id):
    canvas.saveState()
    width, height = A4
    canvas.setStrokeColor(colors.HexColor("#D7DEE8"))
    canvas.line(1.6 * cm, 1.35 * cm, width - 1.6 * cm, 1.35 * cm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#64748B"))
    canvas.drawString(1.6 * cm, 0.95 * cm, f"Preliminary crop evidence report | {report_id}")
    canvas.drawRightString(width - 1.6 * cm, 0.95 * cm, f"Page {doc.page}")
    canvas.restoreState()


def generate_crop_report(report_data, report_path):
    """
    Create a detailed PDF report.

    Expected report_data keys:
      farmer, farm, weather, analyses, report_id, map_url
    Each analysis may contain:
      filename, image_path, ai_analysis, damage_analysis, image_quality
    """
    report_path = Path(report_path)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    report_id = str(_get(report_data, "report_id", default=f"PMFBY-{uuid4().hex[:10].upper()}"))
    farmer = _get(report_data, "farmer", default={}) or {}
    farm = _get(report_data, "farm", default={}) or {}
    weather = _get(report_data, "weather", default={}) or {}
    analyses = _get(report_data, "analyses", default=[]) or []

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="ReportTitle", parent=styles["Title"], fontName="Helvetica-Bold",
        fontSize=22, leading=27, textColor=colors.HexColor("#183B56"),
        alignment=TA_CENTER, spaceAfter=8
    ))
    styles.add(ParagraphStyle(
        name="SectionHeading", parent=styles["Heading2"], fontName="Helvetica-Bold",
        fontSize=13, leading=16, textColor=colors.HexColor("#183B56"),
        spaceBefore=10, spaceAfter=7
    ))
    styles.add(ParagraphStyle(
        name="SmallNote", parent=styles["BodyText"], fontSize=8.5, leading=12,
        textColor=colors.HexColor("#475569")
    ))
    styles.add(ParagraphStyle(
        name="BodyCompact", parent=styles["BodyText"], fontSize=9, leading=13
    ))

    story = []
    generated_at = datetime.now().astimezone().strftime("%d %b %Y, %I:%M %p %Z")

    story.append(Spacer(1, 1.0 * cm))
    story.append(Paragraph("AI-ASSISTED CROP INSURANCE", styles["ReportTitle"]))
    story.append(Paragraph("Preliminary Crop Image Analytics Report", styles["Heading2"]))
    story.append(Spacer(1, 0.25 * cm))
    story.append(Paragraph(f"<b>Report ID:</b> {_safe(report_id)}", styles["BodyText"]))
    story.append(Paragraph(f"<b>Generated:</b> {_safe(generated_at)}", styles["BodyText"]))
    story.append(Spacer(1, 0.5 * cm))

    healthy = damaged = 0
    confidences = []
    discolorations = []
    for item in analyses:
        ai = _get(item, "ai_analysis", default={}) or {}
        prediction = str(_get(ai, "prediction", "label", "class", default="Unknown")).upper()
        if "HEALTHY" in prediction:
            healthy += 1
        elif "DAMAGED" in prediction:
            damaged += 1
        confidence = _get(ai, "confidence", "confidence_score", "model_confidence")
        try:
            confidences.append(float(confidence))
        except (TypeError, ValueError):
            pass
        damage = _get(item, "damage_analysis", default={}) or {}
        discoloration = _get(damage, "discoloration_percentage", "visible_discoloration", "damage_percentage")
        try:
            discolorations.append(float(discoloration))
        except (TypeError, ValueError):
            pass

    avg_conf = sum(confidences) / len(confidences) if confidences else None
    avg_discoloration = sum(discolorations) / len(discolorations) if discolorations else None
    summary_rows = [
        ["Images analysed", "Healthy predictions", "Damaged predictions", "Average model confidence"],
        [str(len(analyses)), str(healthy), str(damaged),
         f"{avg_conf:.2f}%" if avg_conf is not None else "Not available"],
    ]
    story.append(_make_table(summary_rows, [4.2*cm, 4.2*cm, 4.2*cm, 4.2*cm]))
    if avg_discoloration is not None:
        story.append(Spacer(1, 0.2 * cm))
        story.append(Paragraph(
            f"<b>Average experimental visible-discoloration indicator:</b> {avg_discoloration:.2f}%",
            styles["BodyCompact"]
        ))

    story.append(Paragraph("1. Farmer and farm information", styles["SectionHeading"]))
    farmer_rows = [
        ["Field", "Details"],
        ["Farmer name", _safe(_get(farmer, "name", "farmer_name"))],
        ["Mobile number", _safe(_get(farmer, "mobile", "farmer_mobile", "phone"))],
        ["Farm ID", _safe(_get(farm, "id", "farm_id"))],
        ["Farm name", _safe(_get(farm, "farm_name", "name"))],
        ["Crop", _safe(_get(farm, "crop", "crop_name"))],
        ["Land area", _safe(_get(farm, "land_area", "area"), "Not provided")],
        ["Village / location", _safe(_get(farm, "village", "location"))],
        ["GPS coordinates", _safe(
            f'{_get(farm, "latitude", "lat", default="—")}, {_get(farm, "longitude", "lon", "lng", default="—")}'
        )],
    ]
    story.append(_make_table(farmer_rows, [4.5*cm, 12.3*cm]))

    map_url = _get(report_data, "map_url")
    lat = _get(farm, "latitude", "lat")
    lon = _get(farm, "longitude", "lon", "lng")
    if not map_url and lat is not None and lon is not None:
        map_url = f"https://www.openstreetmap.org/?mlat={quote(str(lat))}&mlon={quote(str(lon))}#map=16/{quote(str(lat))}/{quote(str(lon))}"
    if map_url:
        story.append(Spacer(1, 0.2 * cm))
        story.append(Paragraph(
            f'<link href="{_safe(map_url)}" color="#1769AA">Open farm coordinates in OpenStreetMap</link>',
            styles["BodyCompact"]
        ))

    story.append(Paragraph("2. Weather context", styles["SectionHeading"]))
    weather_rows = [
        ["Weather field", "Recorded value"],
        ["Temperature", _safe(_get(weather, "temperature", "temperature_c"), "Not available") + (" °C" if _get(weather, "temperature", "temperature_c") is not None else "")],
        ["Humidity", _safe(_get(weather, "humidity"), "Not available") + (" %" if _get(weather, "humidity") is not None else "")],
        ["Rainfall", _safe(_get(weather, "rainfall", "precipitation"), "Not available") + (" mm" if _get(weather, "rainfall", "precipitation") is not None else "")],
        ["Wind speed", _safe(_get(weather, "wind_speed", "windspeed"), "Not available")],
        ["Observation time", _safe(_get(weather, "observation_time", "time", "timestamp"))],
    ]
    story.append(_make_table(weather_rows, [5*cm, 11.8*cm]))

    story.append(Paragraph("3. Preliminary assessment", styles["SectionHeading"]))
    story.append(Paragraph(
        "The AI prediction is a model-generated image classification. The visible-discoloration "
        "value is a separate experimental pixel-based indicator. They measure different things "
        "and may disagree; neither should be interpreted alone as confirmed crop loss.",
        styles["BodyCompact"]
    ))
    story.append(Paragraph(
        "<b>Review status:</b> Human verification is required before any insurance or claim decision.",
        styles["BodyCompact"]
    ))

    story.append(PageBreak())
    story.append(Paragraph("4. Image-wise evidence and analysis", styles["SectionHeading"]))

    for index, item in enumerate(analyses, start=1):
        ai = _get(item, "ai_analysis", default={}) or {}
        damage = _get(item, "damage_analysis", default={}) or {}
        quality = _get(item, "image_quality", default={}) or {}

        prediction = _get(ai, "prediction", "label", "class", default="Not available")
        confidence = _get(ai, "confidence", "confidence_score", "model_confidence")
        if confidence is not None:
            try:
                confidence_text = f"{float(confidence):.2f}%"
            except (TypeError, ValueError):
                confidence_text = _safe(confidence)
        else:
            confidence_text = "Not available"

        discoloration = _get(damage, "discoloration_percentage", "visible_discoloration", "damage_percentage")
        discoloration_text = f"{_number(discoloration, '%')}" if discoloration is not None else "Not available"

        filename = _get(item, "filename", default=f"Image {index}")
        block = [
            Paragraph(f"Image {index}: {_safe(filename)}", styles["Heading3"]),
        ]

        image_path = _get(item, "image_path", "path")
        if image_path:
            try:
                image_file = Path(image_path)
                if image_file.is_file():
                    photo = RLImage(str(image_file))
                    max_w, max_h = 7.0*cm, 5.4*cm
                    scale = min(max_w / photo.imageWidth, max_h / photo.imageHeight, 1)
                    photo.drawWidth = photo.imageWidth * scale
                    photo.drawHeight = photo.imageHeight * scale
                    block.extend([photo, Spacer(1, 0.12*cm)])
            except Exception:
                block.append(Paragraph("Photo could not be embedded in this report.", styles["SmallNote"]))

        result_rows = [
            ["Analysis field", "Result"],
            ["AI crop prediction", _safe(prediction)],
            ["Model confidence (not model accuracy)", confidence_text],
            ["Experimental visible discoloration", discoloration_text],
            ["Image quality", _safe(_get(quality, "message", "status", "quality_status"))],
            ["Resolution", _safe(_get(quality, "resolution", "dimensions"))],
            ["Brightness", _safe(_get(quality, "brightness"))],
            ["Sharpness", _safe(_get(quality, "sharpness"))],
        ]
        block.append(_make_table(result_rows, [7.0*cm, 9.8*cm]))
        block.append(Spacer(1, 0.35*cm))
        story.append(KeepTogether(block))

    story.append(Paragraph("5. Important limitations and disclaimer", styles["SectionHeading"]))
    story.append(Paragraph(
        "This application is an academic prototype and decision-support demonstration. "
        "It is not an official PMFBY system and does not approve, reject, settle, or calculate "
        "insurance claims, eligibility, compensation, or insured acreage. AI predictions may be "
        "incorrect and must be checked by a qualified human reviewer. Model confidence is not "
        "the same as model accuracy. The visible-discoloration percentage is an experimental "
        "image-pixel measure, not a validated disease-severity score, field-area loss estimate, "
        "or compensation percentage. Weather data is contextual and does not independently "
        "establish crop damage. This report must not be used as the sole basis for a claim decision.",
        styles["BodyCompact"]
    ))
    story.append(Spacer(1, 0.25*cm))
    story.append(Paragraph(
        "Prototype note: the current image classifier was trained for Paddy crop images. "
        "Predictions for other crops are not validated by that training dataset.",
        styles["SmallNote"]
    ))

    doc = SimpleDocTemplate(
        str(report_path), pagesize=A4,
        rightMargin=1.6*cm, leftMargin=1.6*cm,
        topMargin=1.6*cm, bottomMargin=1.8*cm,
        title="Preliminary Crop Image Analytics Report",
        author="AI Crop Insurance Analytics Prototype"
    )
    doc.build(
        story,
        onFirstPage=lambda canvas, document: _footer(canvas, document, report_id),
        onLaterPages=lambda canvas, document: _footer(canvas, document, report_id)
    )
    return str(report_path)
