"""Annual historical decomposition for Appendix B, in percentage points (Q4/Q4)."""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from reportlab.lib.colors import HexColor
from reportlab.pdfgen import canvas

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import COUNTRIES, DEFAULT_GENERATED_DIR, DEFAULT_OUTPUTS_DIR

NAMES = dict(zip(COUNTRIES, ["EU-27", "Poland", "Czechia", "Hungary", "Slovakia", "Romania"]))
GROUPS = {
    "Energy": ["Energy"],
    "Foreign and trade": ["Foreign and trade"],
    "Private demand and pandemic": ["Private demand", "Pandemic"],
    "Fiscal and monetary policy": ["Fiscal policy", "Monetary policy"],
    "Domestic supply and prices": ["Domestic supply", "Consumer-price wedge"],
    "Initial conditions": ["Initial conditions"],
}
COLORS = ["#c36119", "#3378a6", "#62a89b", "#9675ae", "#d7b34c", "#9da4ab"]
YEARS = list(range(2020, 2026))


def contributions(folder, variable):
    annual = pd.read_csv(folder / f"annual_contributions_{variable}.csv", index_col="year").loc[YEARS]
    quarterly = pd.read_csv(folder / f"decomposition_{variable}.csv", index_col="period")
    quarterly.index = pd.PeriodIndex(quarterly.index, freq="Q")
    quarterly = quarterly.loc["2020":"2025"]
    assert quarterly.index.equals(pd.period_range("2020Q1", "2025Q4", freq="Q"))
    np.testing.assert_allclose(100 * quarterly.groupby(quarterly.index.year).sum(), annual, atol=1e-8)
    expected = {key for keys in GROUPS.values() for key in keys} | {"Other", "total"}
    if set(annual.columns) != expected or quarterly["Other"].abs().max() > 1e-10:
        raise ValueError(f"Unclassified contributions in {folder}, {variable}")
    data = pd.DataFrame({group: annual[cols].sum(axis=1) for group, cols in GROUPS.items()})
    np.testing.assert_allclose(data.sum(axis=1), annual["total"], atol=1e-8)
    data["Total"] = annual["total"]
    return data


def draw_page(data, filename):
    pdf = canvas.Canvas(str(filename), pagesize=(600, 455))
    pdf.setTitle(filename.stem.replace("_", " "))
    for i, (label, color) in enumerate(zip(GROUPS, COLORS)):
        x, y = 18 + 197 * (i % 3), 437 - 17 * (i // 3)
        pdf.setFillColor(HexColor(color))
        pdf.rect(x, y, 11, 8, fill=1, stroke=0)
        pdf.setFillColor(HexColor("#20262b"))
        pdf.setFont("Helvetica", 12)
        pdf.drawString(x + 16, y, label)
    pdf.setFont("Helvetica", 12)
    pdf.drawString(18, 399, "Percentage points, Q4/Q4")
    pdf.line(398, 402, 420, 402)
    pdf.circle(409, 402, 2, fill=1)
    pdf.drawString(426, 399, "Smoothed total")
    values = data[list(GROUPS)]
    low = 5 * math.floor(values.clip(upper=0).sum(axis=1).min() / 5)
    high = 5 * math.ceil(values.clip(lower=0).sum(axis=1).max() / 5)
    for i, country in enumerate(COUNTRIES):
        left, bottom = 32 + 297 * (i % 2), 284 - 132 * (i // 2)
        width, height = 249, 84
        def ordinate(value):
            return bottom + height * (value - low) / (high - low)
        pdf.setFillColor(HexColor("#20262b"))
        pdf.setFont("Helvetica-Bold", 11)
        pdf.drawString(left, bottom + height + 9, NAMES[country])
        series = data.loc[country]
        for tick in range(low, high + 1, 5):
            y = ordinate(tick)
            pdf.setStrokeColor(HexColor("#89939a" if tick == 0 else "#dce0e3"))
            pdf.setLineWidth(0.6 if tick == 0 else 0.35)
            pdf.line(left, y, left + width, y)
            pdf.setFont("Helvetica", 8)
            pdf.drawRightString(left - 4, y - 3, str(tick))
        points = []
        for j, (year, row) in enumerate(series.iterrows()):
            center = left + width * (j + .5) / len(series)
            pos = neg = 0
            for group, color in zip(GROUPS, COLORS):
                value = row[group]
                base = pos if value >= 0 else neg
                if value >= 0:
                    pos += value
                else:
                    neg += value
                pdf.setFillColor(HexColor(color))
                pdf.rect(center - 12, ordinate(min(base, base + value)), 24,
                         abs(ordinate(base + value) - ordinate(base)), fill=1, stroke=0)
            points.append((center, ordinate(row["Total"])))
            pdf.setFillColor(HexColor("#20262b"))
            pdf.setFont("Helvetica", 8)
            pdf.drawCentredString(center, bottom - 11, str(year))
        pdf.setStrokeColor(HexColor("#20262b"))
        pdf.setLineWidth(1.2)
        for a, b in zip(points, points[1:]):
            pdf.line(*a, *b)
        for x, y in points:
            pdf.circle(x, y, 2.0, fill=1, stroke=0)
    pdf.save()


def build_decomposition(outputs_dir=DEFAULT_OUTPUTS_DIR, dest_dir=None):
    dest_dir = dest_dir or DEFAULT_GENERATED_DIR / "charts"
    dest_dir.mkdir(parents=True, exist_ok=True)
    for variable, suffix in [("E_PHIC", "inflation"), ("E_GY", "gdp")]:
        data = pd.concat({c: contributions(outputs_dir / c / "tables", variable) for c in COUNTRIES},
                         names=["economy", "year"])
        stem = dest_dir / f"appendix_B_{suffix}"
        data.to_csv(stem.with_suffix(".csv"))
        draw_page(data, stem.with_suffix(".pdf"))


if __name__ == "__main__":
    build_decomposition()
