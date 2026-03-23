from __future__ import annotations

from datetime import datetime
from io import BytesIO
from textwrap import wrap
from urllib.error import URLError
from urllib.request import urlopen

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

WIZARD_QUESTION_TREE = {
    "hazardous_substance": [
        {"key": "activity", "question": "Welche Taetigkeit wird ausgefuehrt?"},
        {"key": "substance", "question": "Welcher Gefahrstoff wird eingesetzt?"},
        {"key": "exposure", "question": "Welche Exposition besteht?"},
        {"key": "ppe", "question": "Welche PSA ist erforderlich?"},
        {"key": "emergency", "question": "Wie ist im Notfall zu handeln?"},
    ],
    "biological_agent": [
        {"key": "activity", "question": "Welche Taetigkeit mit Biostoffen wird ausgefuehrt?"},
        {"key": "risk_group", "question": "Welche Risikogruppe ist betroffen?"},
        {"key": "hygiene", "question": "Welche Hygienemassnahmen gelten?"},
        {"key": "ppe", "question": "Welche PSA ist erforderlich?"},
        {"key": "emergency", "question": "Welche Notfallmassnahmen gelten?"},
    ],
    "work_equipment": [
        {"key": "equipment", "question": "Welches Arbeitsmittel wird genutzt?"},
        {"key": "hazards", "question": "Welche Gefaehrdungen bestehen?"},
        {"key": "operation", "question": "Wie ist sicher zu bedienen?"},
        {"key": "maintenance", "question": "Welche Wartung ist vorgeschrieben?"},
        {"key": "fault", "question": "Was ist bei Stoerung zu tun?"},
    ],
}

BA_PROFILES = {
    "hazardous_substance": {
        "label": "Gefahrstoff",
        "title": "Betriebsanweisung nach § 14 GefStoffV / TRGS 555",
        "frame_color": colors.HexColor("#B91C1C"),
        "meta_fields": [
            ("anwendungsbereich", "Anwendungsbereich"),
            ("arbeitsbereich", "Arbeitsbereich"),
            ("arbeitsplatz", "Arbeitsplatz"),
            ("taetigkeit", "Taetigkeit"),
            ("gefahrstoff_bezeichnung", "Gefahrstoffbezeichnung"),
            ("signalwort", "Signalwort (Gefahr/Achtung)"),
            ("h_hinweise", "H-Hinweise"),
            ("p_hinweise", "P-Hinweise"),
            ("notruf", "Notruf"),
            ("ersthelfer", "Ersthelfer/in"),
        ],
        "required_meta": ["taetigkeit", "gefahrstoff_bezeichnung"],
        "sections": [
            ("gefahren_mensch_umwelt", "Gefahren fuer Mensch und Umwelt", True),
            ("schutzmassnahmen_verhaltensregeln", "Schutzmassnahmen und Verhaltensregeln", True),
            ("verhalten_im_gefahrfall", "Verhalten im Gefahrfall", True),
            ("erste_hilfe", "Erste Hilfe", True),
            ("sachgerechte_entsorgung", "Sachgerechte Entsorgung", True),
            ("unterweisung_hinweis", "Unterweisung / Weitere Hinweise", False),
        ],
        "aliases": {
            "gefahren": "gefahren_mensch_umwelt",
            "schutzmassnahmen": "schutzmassnahmen_verhaltensregeln",
            "notfall": "verhalten_im_gefahrfall",
            "entsorgung": "sachgerechte_entsorgung",
            "activity": "taetigkeit",
            "substance": "gefahrstoff_bezeichnung",
        },
    },
    "biological_agent": {
        "label": "Biostoff",
        "title": "Betriebsanweisung nach § 14 BioStoffV",
        "frame_color": colors.HexColor("#15803D"),
        "meta_fields": [
            ("anwendungsbereich", "Anwendungsbereich"),
            ("arbeitsbereich", "Arbeitsbereich"),
            ("arbeitsplatz", "Arbeitsplatz"),
            ("taetigkeit", "Taetigkeit"),
            ("biostoff_risikogruppe", "Biostoff / Risikogruppe"),
            ("uebertragungswege", "Uebertragungswege"),
            ("notruf", "Notruf"),
            ("ersthelfer", "Ersthelfer/in"),
        ],
        "required_meta": ["taetigkeit", "biostoff_risikogruppe"],
        "sections": [
            ("gefahren_mensch", "Gefahren fuer Mensch", True),
            ("schutzmassnahmen_verhaltensregeln", "Schutzmassnahmen und Verhaltensregeln", True),
            ("verhalten_im_gefahrfall", "Verhalten im Gefahrfall", True),
            ("erste_hilfe", "Erste Hilfe", True),
            ("sachgerechte_entsorgung", "Sachgerechte Entsorgung", True),
            ("weitere_informationen", "Weitere Informationen", False),
        ],
        "aliases": {
            "gefahren": "gefahren_mensch",
            "schutzmassnahmen": "schutzmassnahmen_verhaltensregeln",
            "hygiene": "schutzmassnahmen_verhaltensregeln",
            "notfall": "verhalten_im_gefahrfall",
            "entsorgung": "sachgerechte_entsorgung",
            "activity": "taetigkeit",
            "risk_group": "biostoff_risikogruppe",
        },
    },
    "work_equipment": {
        "label": "Arbeitsmittel",
        "title": "Betriebsanweisung Arbeitsmittel (§ 12 BetrSichV i.V.m. § 12 ArbSchG)",
        "frame_color": colors.HexColor("#1D4ED8"),
        "meta_fields": [
            ("anwendungsbereich", "Anwendungsbereich"),
            ("arbeitsbereich", "Arbeitsbereich"),
            ("arbeitsplatz", "Arbeitsplatz"),
            ("taetigkeit", "Taetigkeit"),
            ("arbeitsmittel", "Arbeitsmittel / Maschine"),
            ("notruf", "Notruf"),
            ("ersthelfer", "Ersthelfer/in"),
        ],
        "required_meta": ["taetigkeit", "arbeitsmittel"],
        "sections": [
            ("gefaehrdungen", "Gefaehrdungen bei der Verwendung", True),
            ("schutzmassnahmen_verhaltensregeln", "Schutzmassnahmen und Verhaltensregeln", True),
            ("verhalten_bei_betriebsstoerungen", "Verhalten bei Betriebsstoerungen / Notfaellen", True),
            ("erste_hilfe", "Erste Hilfe", True),
            ("wartung_instandhaltung", "Wartung und Instandhaltung", False),
            ("weitere_informationen", "Weitere Informationen", False),
        ],
        "aliases": {
            "gefahren": "gefaehrdungen",
            "hazards": "gefaehrdungen",
            "schutzmassnahmen": "schutzmassnahmen_verhaltensregeln",
            "operation": "schutzmassnahmen_verhaltensregeln",
            "fault": "verhalten_bei_betriebsstoerungen",
            "notfall": "verhalten_bei_betriebsstoerungen",
            "maintenance": "wartung_instandhaltung",
            "equipment": "arbeitsmittel",
            "activity": "taetigkeit",
        },
    },
}


def get_profile(ba_type: str) -> dict:
    return BA_PROFILES.get(ba_type, BA_PROFILES["work_equipment"])


def get_questions_for_type(ba_type: str):
    return WIZARD_QUESTION_TREE.get(ba_type, [])


def build_ai_suggestion(section_key: str, context: dict) -> str:
    activity = context.get("activity") or context.get("equipment") or "der definierten Taetigkeit"
    ppe = context.get("ppe", "geeignete PSA gemaess Gefaehrdungsbeurteilung")
    emergency = context.get("emergency", "Notfallplan des Unternehmens")

    snippets = {
        "schutzmassnahmen": f"Bei {activity} sind technische und organisatorische Schutzmassnahmen umzusetzen. PSA: {ppe}.",
        "notfall": f"Im Notfall sind Arbeiten sofort einzustellen und nach {emergency} vorzugehen.",
        "gefahren": "Gefaehrdungen sind aus der Gefaehrdungsbeurteilung abzuleiten und vor Arbeitsbeginn zu unterweisen.",
    }
    return snippets.get(section_key, "Abschnitt anhand der Wizard-Antworten pruefen und fachlich konkretisieren.")


def empty_content(ba_type: str) -> dict:
    profile = get_profile(ba_type)
    return {
        "meta": {key: "" for key, _ in profile["meta_fields"]},
        "sections": {key: "" for key, _, _ in profile["sections"]},
    }


def normalize_document_content(ba_type: str, raw_content: dict | None) -> dict:
    profile = get_profile(ba_type)
    normalized = empty_content(ba_type)

    if not isinstance(raw_content, dict):
        return normalized

    # Already normalized structure.
    if isinstance(raw_content.get("meta"), dict) or isinstance(raw_content.get("sections"), dict):
        for key in normalized["meta"]:
            value = raw_content.get("meta", {}).get(key, "") if isinstance(raw_content.get("meta"), dict) else ""
            if isinstance(value, (str, int, float)):
                normalized["meta"][key] = str(value).strip()

        for key in normalized["sections"]:
            value = raw_content.get("sections", {}).get(key, "") if isinstance(raw_content.get("sections"), dict) else ""
            if isinstance(value, (str, int, float)):
                normalized["sections"][key] = str(value).strip()

        # Allow backward-compat extra top-level keys.
        remaining = {k: v for k, v in raw_content.items() if k not in {"meta", "sections"}}
        raw_content = remaining

    aliases = profile.get("aliases", {})
    meta_keys = set(normalized["meta"].keys())
    section_keys = set(normalized["sections"].keys())

    for key, value in raw_content.items():
        if not isinstance(value, (str, int, float)):
            continue
        text_value = str(value).strip()
        if not text_value:
            continue

        target = aliases.get(key, key)
        if target in meta_keys:
            normalized["meta"][target] = text_value
        elif target in section_keys:
            normalized["sections"][target] = text_value

    return normalized


def validate_required_content(ba_type: str, content: dict) -> dict:
    profile = get_profile(ba_type)
    normalized = normalize_document_content(ba_type, content)

    missing_meta = []
    for key in profile.get("required_meta", []):
        label = dict(profile["meta_fields"]).get(key, key)
        if not normalized["meta"].get(key, "").strip():
            missing_meta.append(label)

    missing_sections = []
    for key, heading, required in profile["sections"]:
        if required and not normalized["sections"].get(key, "").strip():
            missing_sections.append(heading)

    return {
        "missing_meta": missing_meta,
        "missing_sections": missing_sections,
        "is_valid": not missing_meta and not missing_sections,
    }


def build_wizard_draft_content(ba_type: str, answers: dict) -> dict:
    base = empty_content(ba_type)

    if ba_type == "hazardous_substance":
        base["meta"]["taetigkeit"] = answers.get("activity", "")
        base["meta"]["gefahrstoff_bezeichnung"] = answers.get("substance", "")
        base["sections"]["gefahren_mensch_umwelt"] = answers.get("exposure") or build_ai_suggestion("gefahren", answers)
        base["sections"]["schutzmassnahmen_verhaltensregeln"] = build_ai_suggestion("schutzmassnahmen", answers)
        base["sections"]["verhalten_im_gefahrfall"] = build_ai_suggestion("notfall", answers)
        base["sections"]["erste_hilfe"] = "Erstversorgung gemaess betrieblichem Notfallplan und Sicherheitsdatenblatt durchfuehren."
        base["sections"]["sachgerechte_entsorgung"] = "Entsorgung nach Sicherheitsdatenblatt und betrieblichem Entsorgungskonzept."
        base["sections"]["unterweisung_hinweis"] = "Automatisch erzeugter Entwurf. Vor Freigabe fachlich pruefen."

    elif ba_type == "biological_agent":
        base["meta"]["taetigkeit"] = answers.get("activity", "")
        base["meta"]["biostoff_risikogruppe"] = answers.get("risk_group", "")
        base["sections"]["gefahren_mensch"] = build_ai_suggestion("gefahren", answers)
        base["sections"]["schutzmassnahmen_verhaltensregeln"] = answers.get("hygiene") or build_ai_suggestion("schutzmassnahmen", answers)
        base["sections"]["verhalten_im_gefahrfall"] = build_ai_suggestion("notfall", answers)
        base["sections"]["erste_hilfe"] = "Bei Exposition oder Verletzung sofort Erstversorgung und betriebliche Meldekette einleiten."
        base["sections"]["sachgerechte_entsorgung"] = "Kontaminierte Materialien gemaess Hygiene- und Entsorgungsvorgaben entsorgen."
        base["sections"]["weitere_informationen"] = "Automatisch erzeugter Entwurf. Vor Freigabe fachlich pruefen."

    else:
        base["meta"]["taetigkeit"] = answers.get("activity", "")
        base["meta"]["arbeitsmittel"] = answers.get("equipment", "")
        base["sections"]["gefaehrdungen"] = answers.get("hazards") or build_ai_suggestion("gefahren", answers)
        base["sections"]["schutzmassnahmen_verhaltensregeln"] = answers.get("operation") or build_ai_suggestion("schutzmassnahmen", answers)
        base["sections"]["verhalten_bei_betriebsstoerungen"] = answers.get("fault") or build_ai_suggestion("notfall", answers)
        base["sections"]["erste_hilfe"] = "Erste-Hilfe-Massnahmen gemaess betrieblicher Notfallorganisation und Unterweisung durchführen."
        base["sections"]["wartung_instandhaltung"] = answers.get("maintenance", "")
        base["sections"]["weitere_informationen"] = "Automatisch erzeugter Entwurf. Vor Freigabe fachlich pruefen."

    return base


def _draw_wrapped_text(pdf: canvas.Canvas, text: str, x: float, y: float, width_chars: int = 95, line_height: int = 12):
    if not text:
        return y

    text_lines = []
    for paragraph in str(text).splitlines():
        line = paragraph.strip()
        if not line:
            text_lines.append("")
            continue
        text_lines.extend(wrap(line, width=width_chars) or [""])

    for line in text_lines:
        pdf.drawString(x, y, line)
        y -= line_height
        if y < 60:
            pdf.showPage()
            y = A4[1] - 70
            pdf.setFont("Helvetica", 9)
    return y


def _draw_logo_if_available(pdf: canvas.Canvas, logo_url: str, x: float, y: float, width: float = 90, height: float = 45):
    if not logo_url:
        return
    try:
        with urlopen(logo_url, timeout=2.0) as response:
            img_data = response.read()
        if not img_data:
            return
        image = ImageReader(BytesIO(img_data))
        pdf.drawImage(image, x, y, width=width, height=height, preserveAspectRatio=True, mask="auto")
    except (URLError, OSError, ValueError):
        return


def render_document_pdf(
    *,
    document_title: str,
    version_number: int,
    ba_type: str,
    content: dict,
    tenant_name: str,
    document_status: str,
    created_by: str,
    approved_by: str = "",
    approved_at: datetime | None = None,
    brand_theme: object | None = None,
) -> bytes:
    profile = get_profile(ba_type)
    normalized = normalize_document_content(ba_type, content)

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    frame_color = profile["frame_color"]
    left = 36
    right = width - 36
    y = height - 36

    pdf.setStrokeColor(frame_color)
    pdf.setLineWidth(1.5)
    pdf.rect(left, 36, right - left, height - 72, stroke=1, fill=0)

    pdf.setFillColor(frame_color)
    pdf.rect(left + 1.5, y - 68, right - left - 3, 66, stroke=0, fill=1)

    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica-Bold", 15)
    pdf.drawString(left + 12, y - 24, "BETRIEBSANWEISUNG")
    pdf.setFont("Helvetica", 10)
    pdf.drawString(left + 12, y - 42, profile["title"])

    if brand_theme is not None:
        _draw_logo_if_available(pdf, getattr(brand_theme, "logo_url", ""), right - 104, y - 56)

    y -= 82

    pdf.setFillColor(colors.black)
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(left + 12, y, document_title)
    y -= 15

    pdf.setFont("Helvetica", 9)
    status_label = {
        "draft": "Entwurf",
        "in_review": "In Pruefung",
        "approved": "Freigegeben",
        "rejected": "Abgelehnt",
    }.get(document_status, document_status)

    pdf.drawString(left + 12, y, f"Firma: {tenant_name}")
    pdf.drawString(left + 220, y, f"BA-Typ: {profile['label']}")
    y -= 12
    pdf.drawString(left + 12, y, f"Version: {version_number}")
    pdf.drawString(left + 220, y, f"Status: {status_label}")
    y -= 12
    pdf.drawString(left + 12, y, f"Erstellt durch: {created_by or '-'}")
    if approved_by:
        approved_date = approved_at.strftime("%d.%m.%Y") if approved_at else "-"
        pdf.drawString(left + 220, y, f"Freigegeben durch: {approved_by} ({approved_date})")

    y -= 18

    # Metadata block
    pdf.setFillColor(colors.HexColor("#F3F4F6"))
    pdf.rect(left + 10, y - 82, right - left - 20, 78, stroke=0, fill=1)
    pdf.setFillColor(colors.black)
    pdf.setFont("Helvetica-Bold", 9)
    pdf.drawString(left + 16, y - 14, "Anwendungsdaten")

    meta_fields = profile["meta_fields"]
    row_y = y - 28
    col_split = left + ((right - left) / 2)

    for idx, (key, label) in enumerate(meta_fields[:8]):
        value = normalized["meta"].get(key, "") or "-"
        col_x = left + 16 if idx % 2 == 0 else col_split
        if idx % 2 == 0 and idx > 0:
            row_y -= 14
        pdf.setFont("Helvetica-Bold", 8)
        pdf.drawString(col_x, row_y, f"{label}:")
        pdf.setFont("Helvetica", 8)
        pdf.drawString(col_x + 85, row_y, value[:42])

    y -= 94

    for index, (section_key, section_title, required) in enumerate(profile["sections"], start=1):
        if y < 120:
            pdf.showPage()
            y = height - 60
            pdf.setFont("Helvetica", 9)

        pdf.setFillColor(colors.HexColor("#E5E7EB"))
        pdf.rect(left + 10, y - 14, right - left - 20, 14, stroke=0, fill=1)
        pdf.setFillColor(colors.black)
        pdf.setFont("Helvetica-Bold", 9)
        pdf.drawString(left + 14, y - 10, f"{index}. {section_title}")
        y -= 24

        text = normalized["sections"].get(section_key, "")
        if not text:
            text = "[Noch nicht ausgefuellt]" if required else ""

        pdf.setFont("Helvetica", 9)
        y = _draw_wrapped_text(pdf, text, left + 18, y, width_chars=103, line_height=11)
        y -= 6

    if y < 120:
        pdf.showPage()
        y = height - 70

    pdf.setFont("Helvetica", 8)
    pdf.setFillColor(colors.HexColor("#111827"))
    pdf.drawString(left + 12, 70, f"Stand: {datetime.now().strftime('%d.%m.%Y')}   Dokument-ID: {document_title}")
    pdf.drawString(left + 12, 58, "Verbindlich nach Unterweisung und Freigabe durch Unternehmer/Vorgesetzte.")

    pdf.line(left + 12, 44, left + 220, 44)
    pdf.line(left + 260, 44, right - 12, 44)
    pdf.setFont("Helvetica", 7)
    pdf.drawString(left + 12, 34, "Datum / Unterschrift erstellt")
    pdf.drawString(left + 260, 34, "Datum / Unterschrift freigegeben")

    pdf.save()
    buffer.seek(0)
    return buffer.read()
