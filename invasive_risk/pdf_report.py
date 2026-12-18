"""PDF report of one assessment (fpdf2, core fonts only)."""

from datetime import date

from fpdf import FPDF

from .analysis import INPUT_KEYS, INPUT_NAMES, NUMERIC_KEYS, monotone_note
from .fuzzy_model import MODEL_NAMES

# Core PDF fonts only cover Latin-1, so map the few other characters we use.
_REPLACE = {
    "—": "-", "–": "-", "−": "-", "→": "->", "≤": "<=", "≥": ">=",
    "◀": "<", "’": "'", "‘": "'", "“": '"', "”": '"', "…": "...",
}


def _t(text):
    text = str(text)
    for a, b in _REPLACE.items():
        text = text.replace(a, b)
    return text.encode("latin-1", "replace").decode("latin-1")


class _PDF(FPDF):
    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(110)
        self.cell(0, 6, _t(f"Invasive species risk assessment - page {self.page_no()}"), align="C")


def _table(pdf, header, rows, widths):
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_fill_color(230, 240, 250)
    for h, w in zip(header, widths):
        pdf.cell(w, 7, _t(h), border=1, fill=True)
    pdf.ln()
    pdf.set_font("Helvetica", "", 9)
    for row in rows:
        for v, w in zip(row, widths):
            pdf.cell(w, 6, _t(v), border=1)
        pdf.ln()
    pdf.ln(3)


def _heading(pdf, text):
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(3, 105, 161)
    pdf.cell(0, 8, _t(text), new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0)


def _para(pdf, text, size=10, style=""):
    pdf.set_font("Helvetica", style, size)
    pdf.multi_cell(0, 5, _t(text), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)


def pdf_report(inputs, result, species="", extras=None):
    """Return the report as PDF bytes.

    extras: optional list of (heading, [lines]) sections, e.g. input ranges or
    the experts' individual ratings.
    """
    pdf = _PDF(format="A4")
    pdf.set_margins(18, 16, 18)
    pdf.set_auto_page_break(True, 18)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 17)
    pdf.cell(0, 10, _t("Invasion risk assessment report"), new_x="LMARGIN", new_y="NEXT")
    _para(pdf, f"Species: {species or 'not given'}    Date: {date.today().isoformat()}")
    _para(pdf, f"Model: {MODEL_NAMES[result['model']]}")

    pdf.set_font("Helvetica", "B", 15)
    pdf.set_fill_color(254, 243, 199)
    pdf.cell(0, 12, _t(f"Risk level: {result['risk']}"), border=1, fill=True, align="C",
             new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    _para(pdf, f"2-tuple value (extension, not in the paper): {result['two_tuple']['text']}", 9, "I")
    if monotone_note(result):
        _para(pdf, monotone_note(result), 9, "I")

    _heading(pdf, "Inputs")
    rows = [[INPUT_NAMES[k], f"{inputs[k]:g}" if k in NUMERIC_KEYS else inputs[k]] for k in INPUT_KEYS]
    _table(pdf, ["Input", "Value"], rows, [110, 64])

    d = result["dispersal"]
    _heading(pdf, "Dispersal sub-model")
    rows = [[k, f"{d['raw'][k]:.4f}", f"{d['adjusted'][k]:.4f}"] for k in ("SF", "ASR", "VIA", "LDD")]
    _table(pdf, ["Sub-factor", "Membership", f"After category {d['category']} adjustment"], rows, [40, 50, 84])
    _para(pdf, f"Hamacher intersection (p = {result['hamacher_p']:.2f}) = {d['intersection']:.4f}; "
               f"dispersal score = 1 - intersection = {d['score']:.4f} -> {d['label']}")

    _heading(pdf, "Aggregation")
    rows = [[k, v] for k, v in result["main_factors"].items()]
    _table(pdf, ["Main factor", "Level"], rows, [60, 60])
    weights = ", ".join(f"{w:.3f}" for w in result["quantifier_weights"])
    _para(pdf, f"Quantifier: {result['quantifier']} ({result['case']}); weights [{weights}]")

    for heading, lines in extras or []:
        _heading(pdf, heading)
        for line in lines:
            _para(pdf, line)

    _heading(pdf, "Method and limitations")
    _para(pdf, "Method: Peiris, Chakraverty, Perera & Ranwala (2017), Novel fuzzy linguistic based "
               "mathematical model to assess risk of invasive alien plant species, Applied Soft "
               "Computing 59, 326-339.", 9)
    _para(pdf, "The models were developed and validated against Sri Lanka's National Risk Assessment "
               "for 37 species. This is a decision-support result: combine it with expert judgement "
               "and local ecological knowledge.", 9)
    return bytes(pdf.output())
