#!/usr/bin/env python3
"""
DocBot AI Health Report - Professional Redesign
Generates multi-page PDFs with age-appropriate sections, professional silhouettes, and detailed metric blocks.
"""

import json
import os
import sys
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm, cm
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle,
    PageBreak, Flowable, NextPageTemplate
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from reportlab.lib.colors import HexColor

# ─── BRAND COLORS ─────────────────────────────────────────────────────────
TEAL_SECTION  = HexColor("#0F6E56")
ORANGE_LABEL  = HexColor("#F47B20")
BLUE_SILH     = HexColor("#2A5FAC")
NAVY_HEADER   = HexColor("#042C53")
WHITE         = colors.white
GRAY_LINE     = HexColor("#D8E4E8")
GRAY_TEXT     = HexColor("#7A9A8A")
TEXT_DARK     = HexColor("#18271F")
TEXT_MID      = HexColor("#456052")
GREEN_NORMAL  = HexColor("#1D9E75")
YELLOW_BORDER = HexColor("#BA7517")
RED_ABNORMAL  = HexColor("#A32D2D")
BAR_GREEN     = HexColor("#2ECC71")
BAR_YELLOW    = HexColor("#F4C630")
BAR_RED       = HexColor("#E74C3C")
BG_LIGHT      = HexColor("#F0F9FB")

W, H = A4
SILHOUETTE_PATH = os.path.join(os.path.dirname(__file__), "assets", "silhouette.png")

_page_ctx = {}


# ─── AGE GROUP ROUTING ─────────────────────────────────────────────────────
def get_age_group(patient: dict) -> str:
    """Determine patient type: child, teen, or adult."""
    try:
        age = int(patient.get("age", 18))
    except (ValueError, TypeError):
        age = 18
    if age < 13:
        return "child"
    elif age < 18:
        return "teen"
    return "adult"


# ─── METRIC DEFINITIONS ───────────────────────────────────────────────────

METRIC_DEFS = {
    "child": [
        {
            "key": "physical",
            "title": "Physical Health",
            "emoji": "📏",
            "description": "Assesses your child's overall physical well-being, including growth, body composition, and fitness indicators.",
            "metrics": [
                {"key": "height", "name": "Height", "emoji": "📏", "unit": "cm", "ref_display": "Varies with age", "ref_low": None, "ref_high": None, "bar_type": "text", "what_it_is": "Your child's measured height in centimeters.", "why_matters": "Reflects physical growth and progress with age-specific charts.", "what_to_watch": "Unusual growth patterns may warrant medical evaluation."},
                {"key": "weight", "name": "Body Weight", "emoji": "⚖️", "unit": "kg", "ref_display": "Varies with age", "ref_low": None, "ref_high": None, "bar_type": "text", "what_it_is": "Total weight of the body in kilograms.", "why_matters": "Combined with height and body composition for health assessment.", "what_to_watch": "Rapid weight changes may indicate nutritional or health issues."},
                {"key": "bmi", "name": "BMI", "emoji": "📊", "unit": "kg/m²", "ref_display": "Varies with age", "ref_low": None, "ref_high": None, "bar_type": "text", "what_it_is": "Weight calculation relative to height.", "why_matters": "Screens for healthy weight status in children.", "what_to_watch": "Work towards healthy BMI through balanced nutrition."},
                {"key": "body_temp", "name": "Body Temperature", "emoji": "🌡️", "unit": "°C", "ref_display": "36.5 – 37.5", "ref_low": 36.5, "ref_high": 37.5, "bar_type": "range", "what_it_is": "Core body temperature in degrees Celsius.", "why_matters": "Indicates metabolic and infection status.", "what_to_watch": "Above 38°C may indicate infection."}
            ]
        },
        {
            "key": "body_composition",
            "title": "Body Composition",
            "emoji": "💪",
            "description": "Measures muscle, fat, bone, and water proportions for a complete fitness picture.",
            "metrics": [
                {"key": "lean_body_weight", "name": "Lean Body Weight", "emoji": "💪", "unit": "kg", "ref_display": "80–90% total", "ref_low": None, "ref_high": None, "bar_type": "text", "what_it_is": "Weight excluding body fat (muscle, bones, organs).", "why_matters": "Higher lean weight supports strength and development.", "what_to_watch": "Good indicator of healthy muscle development."},
                {"key": "body_fat", "name": "Body Fat %", "emoji": "🏃", "unit": "%", "ref_display": "Varies with age", "ref_low": None, "ref_high": None, "bar_type": "text", "what_it_is": "Proportion of fat in the body.", "why_matters": "Essential fat is healthy; excess raises health risks.", "what_to_watch": "Maintain healthy levels through activity and diet."},
                {"key": "muscle_mass", "name": "Muscle Mass", "emoji": "💪", "unit": "kg", "ref_display": "Varies with age", "ref_low": None, "ref_high": None, "bar_type": "text", "what_it_is": "Total weight of muscle.", "why_matters": "Supports movement, strength, and energy use.", "what_to_watch": "Adequate muscle mass key for physical activity."},
                {"key": "bone_mass", "name": "Bone Mass", "emoji": "🦴", "unit": "kg", "ref_display": "Varies with age", "ref_low": None, "ref_high": None, "bar_type": "text", "what_it_is": "Total weight of bone in body.", "why_matters": "Important for skeletal development.", "what_to_watch": "Calcium-rich foods and play maintain strong bones."},
                {"key": "body_water", "name": "Body Water %", "emoji": "💧", "unit": "%", "ref_display": "50–65", "ref_low": 50, "ref_high": 65, "bar_type": "range", "what_it_is": "Percentage of body made of water.", "why_matters": "Proper hydration affects energy and focus.", "what_to_watch": "Low hydration leads to fatigue and concentration issues."}
            ]
        },
        {
            "key": "vitals",
            "title": "Vital Signs",
            "emoji": "❤️",
            "description": "Blood pressure, pulse, and oxygen levels show cardiovascular and respiratory health.",
            "metrics": [
                {"key": "bp_systolic", "name": "Systolic BP", "emoji": "💓", "unit": "mmHg", "ref_display": "Varies with age", "ref_low": None, "ref_high": None, "bar_type": "text", "what_it_is": "Pressure when heart beats.", "why_matters": "Elevated pressure indicates cardiovascular stress.", "what_to_watch": "Monitor for hypertension development."},
                {"key": "bp_diastolic", "name": "Diastolic BP", "emoji": "💓", "unit": "mmHg", "ref_display": "Varies with age", "ref_low": None, "ref_high": None, "bar_type": "text", "what_it_is": "Pressure between heartbeats.", "why_matters": "Reflects resting cardiovascular health.", "what_to_watch": "High diastolic suggests cardiovascular concerns."},
                {"key": "pulse", "name": "Pulse Rate", "emoji": "❤️", "unit": "bpm", "ref_display": "60–100", "ref_low": 60, "ref_high": 100, "bar_type": "range", "what_it_is": "Heart rate in beats per minute.", "why_matters": "Indicates cardiovascular fitness.", "what_to_watch": "Elevated resting pulse may suggest poor fitness."},
                {"key": "spo2", "name": "Oxygen Saturation", "emoji": "🫁", "unit": "%", "ref_display": "95–100", "ref_low": 95, "ref_high": 100, "bar_type": "range", "what_it_is": "Percentage of oxygen in blood.", "why_matters": "Shows lung oxygen delivery function.", "what_to_watch": "Below 95% may indicate respiratory issues."}
            ]
        }
    ],
    "teen": [
        {
            "key": "physical",
            "title": "Physical Health",
            "emoji": "📏",
            "description": "Assesses overall physical well-being, growth, body composition, and fitness.",
            "metrics": [
                {"key": "height", "name": "Height", "emoji": "📏", "unit": "cm", "ref_display": "Varies", "ref_low": None, "ref_high": None, "bar_type": "text", "what_it_is": "Measured height in centimeters.", "why_matters": "Indicates developmental stage and growth progress.", "what_to_watch": "Unusual patterns may need medical evaluation."},
                {"key": "weight", "name": "Body Weight", "emoji": "⚖️", "unit": "kg", "ref_display": "Varies with height", "ref_low": None, "ref_high": None, "bar_type": "text", "what_it_is": "Total body weight in kilograms.", "why_matters": "Combined with height assesses health status.", "what_to_watch": "Rapid changes may indicate issues."},
                {"key": "bmi", "name": "BMI", "emoji": "📊", "unit": "kg/m²", "ref_display": "Varies with age", "ref_low": None, "ref_high": None, "bar_type": "text", "what_it_is": "Weight relative to height for teens.", "why_matters": "Indicates healthy weight status.", "what_to_watch": "Work towards healthy BMI range."}
            ]
        },
        {
            "key": "body_composition",
            "title": "Body Composition",
            "emoji": "💪",
            "description": "Muscle, fat, and bone proportions during adolescent development.",
            "metrics": [
                {"key": "muscle_mass", "name": "Muscle Mass", "emoji": "💪", "unit": "kg", "ref_display": "Varies", "ref_low": None, "ref_high": None, "bar_type": "text", "what_it_is": "Total muscle weight.", "why_matters": "Supports strength and metabolism.", "what_to_watch": "Teen years key for building lifelong muscle."},
                {"key": "body_fat", "name": "Body Fat %", "emoji": "🏃", "unit": "%", "ref_display": "Varies", "ref_low": None, "ref_high": None, "bar_type": "text", "what_it_is": "Body fat proportion.", "why_matters": "Healthy balance is important.", "what_to_watch": "Maintain healthy levels through exercise."},
                {"key": "lean_body_weight", "name": "Lean Body Weight", "emoji": "💪", "unit": "kg", "ref_display": "80–90%", "ref_low": None, "ref_high": None, "bar_type": "text", "what_it_is": "Non-fat weight.", "why_matters": "Indicates healthy tissue proportion.", "what_to_watch": "Build lean mass through activity."}
            ]
        },
        {
            "key": "vitals",
            "title": "Vital Signs",
            "emoji": "❤️",
            "description": "Cardiovascular and respiratory function indicators.",
            "metrics": [
                {"key": "pulse", "name": "Pulse Rate", "emoji": "❤️", "unit": "bpm", "ref_display": "60–100", "ref_low": 60, "ref_high": 100, "bar_type": "range", "what_it_is": "Heart rate in beats per minute.", "why_matters": "Shows cardiovascular fitness.", "what_to_watch": "Elevated resting pulse may indicate poor fitness."},
                {"key": "bp_systolic", "name": "Systolic BP", "emoji": "💓", "unit": "mmHg", "ref_display": "<120", "ref_low": None, "ref_high": 120, "bar_type": "range", "what_it_is": "Pressure when heart beats.", "why_matters": "High pressure increases health risks.", "what_to_watch": "Maintain healthy BP through lifestyle."},
                {"key": "spo2", "name": "Oxygen Saturation", "emoji": "🫁", "unit": "%", "ref_display": "95–100", "ref_low": 95, "ref_high": 100, "bar_type": "range", "what_it_is": "Blood oxygen percentage.", "why_matters": "Indicates lung function.", "what_to_watch": "Below 95% may indicate issues."}
            ]
        }
    ],
    "adult": [
        {
            "key": "physical",
            "title": "Physical Health & Vitals",
            "emoji": "❤️",
            "description": "Comprehensive assessment of body composition and cardiovascular health.",
            "metrics": [
                {"key": "height", "name": "Height", "emoji": "📏", "unit": "cm", "ref_display": "Baseline", "ref_low": None, "ref_high": None, "bar_type": "text", "what_it_is": "Measured height in centimeters.", "why_matters": "Used for BMI and body composition.", "what_to_watch": "Baseline measurement for tracking."},
                {"key": "weight", "name": "Body Weight", "emoji": "⚖️", "unit": "kg", "ref_display": "Varies", "ref_low": None, "ref_high": None, "bar_type": "text", "what_it_is": "Total body weight.", "why_matters": "Combined with height for health assessment.", "what_to_watch": "Sudden changes need attention."},
                {"key": "bmi", "name": "BMI", "emoji": "📊", "unit": "kg/m²", "ref_display": "18.5 – 24.9", "ref_low": 18.5, "ref_high": 24.9, "bar_type": "range", "what_it_is": "Weight relative to height.", "why_matters": "Indicates obesity risk.", "what_to_watch": "High BMI increases disease risk."},
                {"key": "pulse", "name": "Pulse Rate", "emoji": "❤️", "unit": "bpm", "ref_display": "60–100", "ref_low": 60, "ref_high": 100, "bar_type": "range", "what_it_is": "Heart rate in beats per minute.", "why_matters": "Shows cardiovascular fitness.", "what_to_watch": "Elevated resting pulse suggests poor fitness."},
                {"key": "bp_systolic", "name": "Systolic BP", "emoji": "💓", "unit": "mmHg", "ref_display": "<120", "ref_low": None, "ref_high": 120, "bar_type": "range", "what_it_is": "Pressure when heart beats.", "why_matters": "Elevated increases heart disease risk.", "what_to_watch": "Keep below 120 for health."},
                {"key": "bp_diastolic", "name": "Diastolic BP", "emoji": "💓", "unit": "mmHg", "ref_display": "<80", "ref_low": None, "ref_high": 80, "bar_type": "range", "what_it_is": "Resting pressure between beats.", "why_matters": "Reflects cardiovascular health.", "what_to_watch": "Keep below 80 to reduce risk."}
            ]
        },
        {
            "key": "lipids",
            "title": "Lipid Profile",
            "emoji": "🩸",
            "description": "Cholesterol and triglycerides assessment for heart disease risk.",
            "metrics": [
                {"key": "tc", "name": "Total Cholesterol", "emoji": "🩸", "unit": "mg/dL", "ref_display": "<200", "ref_low": None, "ref_high": 200, "bar_type": "range", "what_it_is": "Sum of all blood cholesterol.", "why_matters": "High cholesterol increases heart disease risk.", "what_to_watch": "Keep below 200 through diet and exercise."},
                {"key": "ldl", "name": "LDL Cholesterol", "emoji": "📉", "unit": "mg/dL", "ref_display": "<100", "ref_low": None, "ref_high": 100, "bar_type": "range", "what_it_is": "Low-density lipoprotein ('bad').", "why_matters": "High LDL causes arterial plaque buildup.", "what_to_watch": "Aim below 100 to reduce heart attack risk."},
                {"key": "hdl", "name": "HDL Cholesterol", "emoji": "📈", "unit": "mg/dL", "ref_display": ">60", "ref_low": 60, "ref_high": None, "bar_type": "range", "what_it_is": "High-density lipoprotein ('good').", "why_matters": "High HDL protects against heart disease.", "what_to_watch": "Increase through exercise and healthy fats."},
                {"key": "trig", "name": "Triglycerides", "emoji": "🫀", "unit": "mg/dL", "ref_display": "<150", "ref_low": None, "ref_high": 150, "bar_type": "range", "what_it_is": "Fatty substances providing energy.", "why_matters": "High triglycerides increase heart disease risk.", "what_to_watch": "Reduce by limiting sugar and carbs."}
            ]
        },
        {
            "key": "glucose",
            "title": "Blood Glucose",
            "emoji": "🍬",
            "description": "Blood sugar levels assessment for diabetes risk.",
            "metrics": [
                {"key": "fbg", "name": "Fasting Glucose", "emoji": "🍬", "unit": "mg/dL", "ref_display": "70 – 99", "ref_low": 70, "ref_high": 99, "bar_type": "range", "what_it_is": "Blood sugar after 8+ hours fasting.", "why_matters": "Shows glucose management at rest.", "what_to_watch": "Above 125 suggests diabetes."},
                {"key": "hba1c", "name": "HbA1c", "emoji": "📊", "unit": "%", "ref_display": "<5.7%", "ref_low": None, "ref_high": 5.7, "bar_type": "range", "what_it_is": "Average blood sugar over 2-3 months.", "why_matters": "Shows long-term glucose control.", "what_to_watch": "Above 6.5% indicates diabetes."}
            ]
        },
        {
            "key": "kidney",
            "title": "Kidney & Uric Acid",
            "emoji": "🫘",
            "description": "Kidney function and uric acid levels assessment.",
            "metrics": [
                {"key": "creat", "name": "Creatinine", "emoji": "🫘", "unit": "mg/dL", "ref_display": "0.7 – 1.2", "ref_low": 0.7, "ref_high": 1.2, "bar_type": "range", "what_it_is": "Kidney waste product.", "why_matters": "High levels indicate reduced function.", "what_to_watch": "Above 1.2 suggests kidney issues."},
                {"key": "uric", "name": "Uric Acid", "emoji": "⚠️", "unit": "mg/dL", "ref_display": "<7.0", "ref_low": None, "ref_high": 7.0, "bar_type": "range", "what_it_is": "Purine metabolism byproduct.", "why_matters": "High increases gout and stone risk.", "what_to_watch": "Reduce through diet adjustments."}
            ]
        },
        {
            "key": "liver",
            "title": "Liver Function",
            "emoji": "🫗",
            "description": "Liver enzyme levels detecting inflammation or damage.",
            "metrics": [
                {"key": "sgot", "name": "SGOT/AST", "emoji": "🫗", "unit": "U/L", "ref_display": "10 – 40", "ref_low": 10, "ref_high": 40, "bar_type": "range", "what_it_is": "Enzyme released with liver damage.", "why_matters": "Elevated indicates inflammation.", "what_to_watch": "Above 40 warrants investigation."},
                {"key": "sgpt", "name": "SGPT/ALT", "emoji": "🫗", "unit": "U/L", "ref_display": "7 – 40", "ref_low": 7, "ref_high": 40, "bar_type": "range", "what_it_is": "Liver-specific enzyme.", "why_matters": "More specific liver damage indicator.", "what_to_watch": "Above 40 suggests dysfunction."},
                {"key": "bili", "name": "Bilirubin", "emoji": "💛", "unit": "mg/dL", "ref_display": "0.2 – 1.2", "ref_low": 0.2, "ref_high": 1.2, "bar_type": "range", "what_it_is": "Hemoglobin breakdown byproduct.", "why_matters": "High causes jaundice and disease.", "what_to_watch": "Above 1.2 suggests liver issues."}
            ]
        },
        {
            "key": "cbc",
            "title": "Complete Blood Count",
            "emoji": "🩸",
            "description": "Red/white blood cells and platelets assessment.",
            "metrics": [
                {"key": "hgb", "name": "Haemoglobin", "emoji": "🩸", "unit": "g/dL", "ref_display": "M:13.5–17.5 F:12–15.5", "ref_low": None, "ref_high": None, "bar_type": "text", "what_it_is": "Oxygen-carrying blood protein.", "why_matters": "Low indicates anemia.", "what_to_watch": "Fatigue may indicate low levels."},
                {"key": "wbc", "name": "White Blood Cells", "emoji": "🛡️", "unit": "×10³/µL", "ref_display": "4.5 – 11.0", "ref_low": 4.5, "ref_high": 11.0, "bar_type": "range", "what_it_is": "Immune cells fighting infection.", "why_matters": "High suggests infection.", "what_to_watch": "Abnormal levels need testing."},
                {"key": "plt", "name": "Platelets", "emoji": "🩸", "unit": "×10³/µL", "ref_display": "150 – 400", "ref_low": 150, "ref_high": 400, "bar_type": "range", "what_it_is": "Blood clotting cells.", "why_matters": "Low increases bleeding risk.", "what_to_watch": "Abnormal indicates disorders."}
            ]
        },
        {
            "key": "thyroid",
            "title": "Thyroid Function",
            "emoji": "🦋",
            "description": "Thyroid hormone levels regulating metabolism and energy.",
            "metrics": [
                {"key": "tsh", "name": "TSH", "emoji": "🦋", "unit": "µIU/mL", "ref_display": "0.4 – 4.0", "ref_low": 0.4, "ref_high": 4.0, "bar_type": "range", "what_it_is": "Pituitary signal to thyroid.", "why_matters": "Abnormal indicates thyroid dysfunction.", "what_to_watch": "High suggests hypothyroidism."}
            ]
        },
        {
            "key": "vitamins",
            "title": "Vitamins & Minerals",
            "emoji": "💊",
            "description": "Essential nutrients for energy, immunity, and bone health.",
            "metrics": [
                {"key": "vitd", "name": "Vitamin D3", "emoji": "☀️", "unit": "ng/mL", "ref_display": "30 – 100", "ref_low": 30, "ref_high": 100, "bar_type": "range", "what_it_is": "Vitamin regulating bone health.", "why_matters": "Low increases osteoporosis risk.", "what_to_watch": "Get sunlight and supplement if needed."},
                {"key": "vitb12", "name": "Vitamin B12", "emoji": "🥚", "unit": "pg/mL", "ref_display": "200 – 900", "ref_low": 200, "ref_high": 900, "bar_type": "range", "what_it_is": "Nerve function and cell formation.", "why_matters": "Deficiency causes fatigue.", "what_to_watch": "Vegetarians should supplement."}
            ]
        }
    ]
}


# ─── HELPER FUNCTIONS ──────────────────────────────────────────────────────

def _extract_value(lab_data: dict, key: str):
    """Search through lab_data sections for a metric value."""
    for sub in ("physical", "vitals", "labs", "sdq"):
        v = lab_data.get(sub, {}).get(key)
        if v is not None:
            try:
                return float(v)
            except (ValueError, TypeError):
                pass
    return None


def _format_value(value, unit: str) -> str:
    """Format a numeric value with optional unit."""
    if value is None:
        return "—"
    if unit:
        return f"{value:g} {unit}"
    return f"{value:g}"


def _get_status_color(value, ref_low, ref_high) -> HexColor:
    """Determine color bar status."""
    if value is None:
        return GRAY_LINE
    if ref_low is not None and value < ref_low:
        return RED_ABNORMAL
    if ref_high is not None and value > ref_high:
        return RED_ABNORMAL
    if ref_low is not None and value < ref_low * 1.10:
        return YELLOW_BORDER
    if ref_high is not None and value > ref_high * 0.90:
        return YELLOW_BORDER
    return GREEN_NORMAL


def _draw_range_bar(c, x: float, y: float, bar_w: float, ref_low, ref_high, value):
    """Draw a color-coded horizontal range bar with yellow|green|red segments."""
    bar_h = 10
    seg_w = bar_w / 4

    # Three segments: yellow (low) | green (normal) | red (high)
    c.setFillColor(BAR_YELLOW)
    c.rect(x, y, seg_w, bar_h, fill=1, stroke=0)
    c.setFillColor(BAR_GREEN)
    c.rect(x + seg_w, y, seg_w * 2, bar_h, fill=1, stroke=0)
    c.setFillColor(BAR_RED)
    c.rect(x + seg_w * 3, y, seg_w, bar_h, fill=1, stroke=0)

    # Value pointer triangle
    if value is not None and ref_low is not None and ref_high is not None:
        if ref_high > ref_low:
            ratio = (value - ref_low) / (ref_high - ref_low)
            ratio = max(0, min(1, ratio))
        else:
            ratio = 0.5
        px = x + ratio * bar_w

        c.setFillColor(TEXT_DARK)
        p = c.beginPath()
        p.moveTo(px, y - 2)
        p.lineTo(px - 3, y - 7)
        p.lineTo(px + 3, y - 7)
        p.close()
        c.drawPath(p, fill=1, stroke=0)

    # Range labels below bar
    c.setFont("Helvetica", 6)
    c.setFillColor(GRAY_TEXT)
    if ref_low is not None:
        c.drawString(x, y - 8, str(ref_low))
    if ref_high is not None:
        c.drawRightString(x + bar_w, y - 8, str(ref_high))


# ─── CUSTOM FLOWABLES ─────────────────────────────────────────────────────

class CoverPageFlowable(Flowable):
    """Full-page cover with silhouette, labels, patient box, and photo."""

    def __init__(self, patient: dict, lab_data: dict, age_group: str, width: float = W, height: float = H):
        Flowable.__init__(self)
        self.patient = patient
        self.lab_data = lab_data
        self.age_group = age_group
        self.w = width
        self.h = height

    def wrap(self, *args):
        return self.w, self.h

    def draw(self):
        c = self.canv
        cx, cy = self.w / 2, self.h * 0.65  # Move silhouette higher (reduced white space)

        # ─── SILHOUETTE BODY (solid blue filled) ──────────────────────────

        c.setFillColor(BLUE_SILH)
        c.setStrokeColor(BLUE_SILH)

        # Head
        p = c.beginPath()
        p.circle(cx, cy + 100, 24)
        c.drawPath(p, fill=1, stroke=0)

        # Neck
        p = c.beginPath()
        p.rect(cx - 8, cy + 70, 16, 20)
        c.drawPath(p, fill=1, stroke=0)

        # Torso
        p = c.beginPath()
        p.roundRect(cx - 28, cy - 20, 56, 90, 12)
        c.drawPath(p, fill=1, stroke=0)

        # Left arm
        p = c.beginPath()
        p.moveTo(cx - 28, cy + 50)
        p.lineTo(cx - 65, cy + 10)
        p.lineTo(cx - 60, cy + 20)
        p.lineTo(cx - 25, cy + 50)
        p.close()
        c.drawPath(p, fill=1, stroke=0)

        # Right arm
        p = c.beginPath()
        p.moveTo(cx + 28, cy + 50)
        p.lineTo(cx + 65, cy + 10)
        p.lineTo(cx + 60, cy + 20)
        p.lineTo(cx + 25, cy + 50)
        p.close()
        c.drawPath(p, fill=1, stroke=0)

        # Left leg
        p = c.beginPath()
        p.rect(cx - 18, cy - 100, 14, 80)
        c.drawPath(p, fill=1, stroke=0)

        # Right leg
        p = c.beginPath()
        p.rect(cx + 4, cy - 100, 14, 80)
        c.drawPath(p, fill=1, stroke=0)

        # ─── SILHOUETTE LABELS ────────────────────────────────────────────

        if self.age_group == "child":
            # Top center: SDQ metric
            labels = [
                ("Hyperactivity/Inattention", _extract_value(self.lab_data, "sdq_hyperactivity"), cx, cy + 130, "TC"),
                # Left column
                ("Peer Problems", _extract_value(self.lab_data, "sdq_peer"), cx - 140, cy + 80, "L"),
                ("Pro-Social", _extract_value(self.lab_data, "sdq_prosocial"), cx - 140, cy + 50, "L"),
                ("BMI", _extract_value(self.lab_data, "bmi"), cx - 140, cy + 20, "L"),
                ("Weight", _extract_value(self.lab_data, "weight"), cx - 140, cy - 10, "L"),
                ("Bone Mass", _extract_value(self.lab_data, "bone_mass"), cx - 140, cy - 40, "L"),
                ("Metabolism", _extract_value(self.lab_data, "metabolism"), cx - 140, cy - 70, "L"),
                # Right column
                ("Emotional", _extract_value(self.lab_data, "sdq_emotional"), cx + 140, cy + 80, "R"),
                ("Conduct", _extract_value(self.lab_data, "sdq_conduct"), cx + 140, cy + 50, "R"),
                ("Muscle", _extract_value(self.lab_data, "muscle_mass"), cx + 140, cy + 20, "R"),
                ("Lean Weight", _extract_value(self.lab_data, "lean_body_weight"), cx + 140, cy - 10, "R"),
                ("Body Fat", _extract_value(self.lab_data, "body_fat"), cx + 140, cy - 40, "R"),
                ("Protein", _extract_value(self.lab_data, "protein"), cx + 140, cy - 70, "R"),
                # Bottom
                ("Body Temp", _extract_value(self.lab_data, "body_temp"), cx - 110, cy - 120, "BL"),
                ("BP", _extract_value(self.lab_data, "bp_systolic"), cx - 110, cy - 145, "BL"),
                ("Pulse", _extract_value(self.lab_data, "pulse"), cx + 110, cy - 120, "BR"),
                ("SpO2", _extract_value(self.lab_data, "spo2"), cx + 110, cy - 145, "BR"),
            ]
        else:
            # Teen/Adult: simpler labels
            labels = [
                # Left column
                ("BMI", _extract_value(self.lab_data, "bmi"), cx - 140, cy + 80, "L"),
                ("Weight", _extract_value(self.lab_data, "weight"), cx - 140, cy + 50, "L"),
                ("Height", _extract_value(self.lab_data, "height"), cx - 140, cy + 20, "L"),
                ("Bone Mass", _extract_value(self.lab_data, "bone_mass"), cx - 140, cy - 10, "L"),
                # Right column
                ("Muscle", _extract_value(self.lab_data, "muscle_mass"), cx + 140, cy + 80, "R"),
                ("Lean Weight", _extract_value(self.lab_data, "lean_body_weight"), cx + 140, cy + 50, "R"),
                ("Body Fat", _extract_value(self.lab_data, "body_fat"), cx + 140, cy + 20, "R"),
                ("Protein", _extract_value(self.lab_data, "protein"), cx + 140, cy - 10, "R"),
                # Bottom
                ("Body Temp", _extract_value(self.lab_data, "body_temp"), cx - 110, cy - 120, "BL"),
                ("BP", _extract_value(self.lab_data, "bp_systolic"), cx - 110, cy - 145, "BL"),
                ("Pulse", _extract_value(self.lab_data, "pulse"), cx + 110, cy - 120, "BR"),
                ("SpO2", _extract_value(self.lab_data, "spo2"), cx + 110, cy - 145, "BR"),
            ]

        for label_name, val, lx, ly, side in labels:
            val_str = _format_value(val, "") if isinstance(val, (int, float)) else (str(val) if val else "—")

            # Draw dot at body edge
            c.setFillColor(ORANGE_LABEL)
            if side in ("L", "R"):
                p = c.beginPath()
                dot_x = cx - 35 if side == "L" else cx + 35
                p.circle(dot_x, ly, 3)
                c.drawPath(p, fill=1, stroke=0)
                # Line to label
                c.setStrokeColor(GRAY_LINE)
                c.setLineWidth(0.5)
                c.line(dot_x, ly, lx + (8 if side == "L" else -8), ly)
            elif side in ("BL", "BR"):
                p = c.beginPath()
                p.circle(cx - 30 if side == "BL" else cx + 30, ly, 3)
                c.drawPath(p, fill=1, stroke=0)

            # Label text (name)
            c.setFont("Helvetica", 6.5)
            c.setFillColor(ORANGE_LABEL)
            if side == "L":
                c.drawRightString(lx - 5, ly + 7, label_name)
            elif side == "R":
                c.drawString(lx + 5, ly + 7, label_name)
            elif side == "TC":
                c.drawCentredString(cx, ly + 8, label_name)
            elif side == "BL":
                c.drawRightString(lx - 5, ly + 7, label_name)
            elif side == "BR":
                c.drawString(lx + 5, ly + 7, label_name)

            # Value text
            c.setFont("Helvetica-Bold", 9)
            c.setFillColor(TEXT_DARK)
            if side == "L":
                c.drawRightString(lx - 5, ly - 4, val_str)
            elif side == "R":
                c.drawString(lx + 5, ly - 4, val_str)
            elif side == "TC":
                c.drawCentredString(cx, ly - 6, val_str)
            elif side == "BL":
                c.drawRightString(lx - 5, ly - 4, val_str)
            elif side == "BR":
                c.drawString(lx + 5, ly - 4, val_str)

        # ─── PATIENT INFO BOX ──────────────────────────────────────────────

        box_x, box_y, box_w, box_h = 30, 30, 240, 110
        c.setFillColor(WHITE)
        c.setStrokeColor(GRAY_LINE)
        c.roundRect(box_x, box_y, box_w, box_h, 6, fill=1, stroke=1)

        y = box_y + box_h - 15
        row_h = 16
        rows = [
            ("Student Name:", self.patient.get("name", "—")),
            ("Grade:", self.patient.get("grade", "—") if self.age_group == "child" else self.patient.get("profession", "—")),
            ("Age:", str(self.patient.get("age", "—"))),
            ("Pid No:", self.patient.get("pid_no", "—")),
            ("Date of Checkup:", self.patient.get("date", "—")),
            ("Test conducted by:", self.patient.get("examiner", "—")),
        ]

        for label, value in rows:
            c.setFont("Helvetica-Bold", 7.5)
            c.setFillColor(TEXT_DARK)
            c.drawString(box_x + 8, y, label)
            c.setFont("Helvetica", 7.5)
            c.setFillColor(TEXT_MID)
            c.drawString(box_x + 100, y, str(value))
            y -= row_h

        # ─── PATIENT PHOTO ────────────────────────────────────────────────

        photo_x, photo_y = self.w - 110, 30
        photo_w, photo_h = 80, 110

        if self.patient.get("photo_path") and os.path.exists(self.patient.get("photo_path", "")):
            try:
                c.drawImage(self.patient["photo_path"], photo_x, photo_y, width=photo_w, height=photo_h, mask="auto")
            except Exception:
                c.setFillColor(GRAY_LINE)
                c.rect(photo_x, photo_y, photo_w, photo_h, fill=1)
        else:
            c.setFillColor(GRAY_LINE)
            c.rect(photo_x, photo_y, photo_w, photo_h, fill=1)


class SectionTitleBlock(Flowable):
    """Section title with description."""

    def __init__(self, section: dict, width: float = 535, height: float = 100):
        Flowable.__init__(self)
        self.section = section
        self.w = width
        self.h = height

    def wrap(self, *args):
        return self.w, self.h

    def draw(self):
        c = self.canv

        c.setFont("Helvetica-Bold", 16)
        c.setFillColor(TEAL_SECTION)
        title = f"{self.section.get('emoji', '')} {self.section.get('title', '')}"
        c.drawCentredString(self.w / 2, self.h - 25, title)

        c.setFont("Helvetica", 8)
        c.setFillColor(TEXT_MID)
        desc = self.section.get("description", "")
        c.drawString(20, 20, desc[:100])


class MetricBlock(Flowable):
    """Per-metric card."""

    def __init__(self, metric_def: dict, value=None, age_group: str = "adult", width: float = 535, height: float = 110):
        Flowable.__init__(self)
        self.metric_def = metric_def
        self.value = value
        self.age_group = age_group
        self.w = width
        self.h = height

    def wrap(self, *args):
        return self.w, self.h

    def draw(self):
        c = self.canv
        metric = self.metric_def
        value = self.value

        y_pos = self.h - 15

        # Title
        emoji = metric.get("emoji", "")
        name = metric.get("name", "")
        c.setFont("Helvetica-Bold", 11)
        c.setFillColor(TEXT_DARK)
        c.drawString(20, y_pos, f"{emoji} {name}")

        y_pos -= 18

        # Info rows
        info_items = [
            ("What it is:", metric.get("what_it_is", "")),
            ("Why it matters:", metric.get("why_matters", "")),
            ("What to watch:", metric.get("what_to_watch", "")),
        ]

        for prefix, text in info_items:
            if not text:
                continue
            c.setFont("Helvetica-Bold", 8)
            c.setFillColor(TEAL_SECTION)
            c.drawString(20, y_pos, prefix)
            c.setFont("Helvetica", 8)
            c.setFillColor(TEXT_MID)
            text = text[:110] + ("..." if len(text) > 110 else "")
            c.drawString(100, y_pos, text)
            y_pos -= 14

        y_pos -= 5

        # Data bar
        status_col = _get_status_color(value, metric.get("ref_low"), metric.get("ref_high"))
        c.setFillColor(status_col)
        c.rect(20, y_pos - 10, 3, 20, fill=1, stroke=0)

        c.setFont("Helvetica", 9)
        c.setFillColor(TEXT_DARK)
        c.drawString(28, y_pos, metric.get("name", ""))

        unit = metric.get("unit", "")
        val_str = _format_value(value, unit)
        c.setFont("Helvetica-Bold", 10)
        c.drawString(180, y_pos, val_str)

        # Range bar or text
        if metric.get("bar_type") == "range" and metric.get("ref_low") is not None and metric.get("ref_high") is not None:
            _draw_range_bar(c, 280, y_pos - 5, 200, metric.get("ref_low"), metric.get("ref_high"), value)
        else:
            c.setFont("Helvetica", 8)
            c.setFillColor(GRAY_TEXT)
            c.drawString(280, y_pos, metric.get("ref_display", ""))

        y_pos -= 20

        # Divider
        c.setStrokeColor(GRAY_LINE)
        c.setLineWidth(0.5)
        c.line(20, y_pos, self.w - 20, y_pos)


# ─── PAGE TEMPLATES ───────────────────────────────────────────────────────

def _draw_cover_template(canvas, doc):
    """Cover page template."""
    canvas.saveState()
    canvas.setFillColor(WHITE)
    canvas.rect(0, 0, W, H, fill=1, stroke=0)
    canvas.restoreState()


def _draw_section_template(canvas, doc):
    """Section page template."""
    canvas.saveState()

    canvas.setFillColor(BG_LIGHT)
    canvas.rect(0, 0, W, H, fill=1, stroke=0)

    canvas.setFillColor(WHITE)
    canvas.rect(0, H - 74, W, 74, fill=1, stroke=0)
    canvas.setStrokeColor(GRAY_LINE)
    canvas.line(0, H - 74, W, H - 74)

    patient = _page_ctx.get("patient", {})

    canvas.setFont("Helvetica-Bold", 14)
    canvas.setFillColor(NAVY_HEADER)
    canvas.drawString(30, H - 42, "Docbot")
    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(GRAY_TEXT)
    canvas.drawString(30, H - 54, "PRECISION HEALTH INTELLIGENCE")

    school_name = patient.get("school_name", patient.get("clinic_name", ""))
    canvas.setFont("Helvetica-Bold", 12)
    canvas.setFillColor(NAVY_HEADER)
    canvas.drawCentredString(W / 2, H - 42, school_name or "General Health Report")

    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(GRAY_TEXT)
    canvas.drawCentredString(W / 2, 18, "Powered by Docbot")

    canvas.restoreState()


# ─── MAIN BUILDER ─────────────────────────────────────────────────────────

def build_pdf(patient: dict, lab_data: dict, ai_report: dict, output_path: str) -> None:
    """Build multi-page health report PDF."""
    age_group = get_age_group(patient)
    _page_ctx["patient"] = patient

    sections = METRIC_DEFS.get(age_group, METRIC_DEFS["child"])

    doc = BaseDocTemplate(
        output_path,
        pagesize=A4,
        topMargin=0,
        bottomMargin=0,
        leftMargin=0,
        rightMargin=0,
    )

    cover_frame = Frame(0, 0, W, H, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    section_frame = Frame(30, 36, W - 60, H - 74 - 36, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)

    doc.addPageTemplates([
        PageTemplate(id="Cover", frames=[cover_frame], onPage=_draw_cover_template),
        PageTemplate(id="Section", frames=[section_frame], onPage=_draw_section_template),
    ])

    story = []

    # PAGE 1: COVER
    story.append(CoverPageFlowable(patient, lab_data, age_group, W, H))

    # PAGES 2+: SECTIONS
    for section in sections:
        story.append(NextPageTemplate("Section"))
        story.append(PageBreak())
        story.append(SectionTitleBlock(section))
        story.append(Spacer(1, 10))

        headers = ["Test", "Result", "Range"]
        header_table = Table(
            [[h for h in headers]],
            colWidths=[180, 90, 265],
            rowHeights=[20],
        )
        header_table.setStyle(TableStyle([
            ("FONT", (0, 0), (-1, -1), "Helvetica-Bold", 9),
            ("TEXTCOLOR", (0, 0), (-1, -1), TEXT_DARK),
            ("LINEBELOW", (0, 0), (-1, 0), 1, GRAY_LINE),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ]))
        story.append(header_table)

        legend_text = '<font size=7 color="#1D9E75">● Normal</font> &nbsp; <font size=7 color="#BA7517">● Borderline</font> &nbsp; <font size=7 color="#A32D2D">● Abnormal</font>'
        story.append(Paragraph(legend_text, ParagraphStyle(name="Legend", fontSize=8, alignment=TA_LEFT)))
        story.append(Spacer(1, 8))

        for metric_def in section.get("metrics", []):
            value = _extract_value(lab_data, metric_def.get("key", ""))
            story.append(MetricBlock(metric_def, value, age_group))
            story.append(Spacer(1, 4))

    doc.build(story)
    print(f"✅ PDF generated: {output_path}")


# ─── CLI ──────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("json_path", nargs="?")
    parser.add_argument("output_path", nargs="?", default="DocBot_Report.pdf")
    parser.add_argument("--data", type=str)
    parser.add_argument("--output", type=str)
    args = parser.parse_args()

    if args.data:
        try:
            data = json.loads(args.data)
        except json.JSONDecodeError as e:
            print(f"Error parsing JSON: {e}")
            sys.exit(1)
        out = args.output or "DocBot_Report.pdf"
    elif args.json_path:
        try:
            with open(args.json_path) as f:
                data = json.load(f)
        except Exception as e:
            print(f"Error reading file: {e}")
            sys.exit(1)
        out = args.output or args.output_path
    else:
        # Demo run
        data = {
            "patient": {
                "name": "Aman Sharma",
                "age": "11",
                "gender": "Male",
                "date": "2025-05-14",
                "grade": "6th D",
                "pid_no": "1000234545NGFF",
                "examiner": "Roohi Patel",
                "school_name": "Delhi Public School",
            },
            "lab_data": {
                "physical": {"height": "138", "weight": "36", "bmi": "18.4", "body_temp": "37.2"},
                "vitals": {"pulse": "78", "bp_systolic": "115", "bp_diastolic": "75", "spo2": "98"},
                "labs": {},
                "sdq": {},
            },
            "ai_report": {
                "overallSummary": "Aman is a healthy 11-year-old.",
                "abnormalTests": [],
                "nextSteps": ["Annual checkup"],
            },
        }
        out = "DocBot_Child_Report.pdf"

    build_pdf(data.get("patient", {}), data.get("lab_data", {}), data.get("ai_report", {}), out)
