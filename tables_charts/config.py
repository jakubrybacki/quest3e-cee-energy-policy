"""Shared configuration, paths, and styling for reproducing all paper tables and charts."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "matplotlib"))

TABLES_CHARTS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = TABLES_CHARTS_DIR.parent

# Optional bundled runtime path if running with a minimal Python installation
_RUNTIME_PY = PROJECT_ROOT / "model" / ".runtime" / "python"
if _RUNTIME_PY.is_dir() and str(_RUNTIME_PY) not in sys.path:
    sys.path.append(str(_RUNTIME_PY))

DEFAULT_OUTPUTS_DIR = PROJECT_ROOT / "outputs"
DEFAULT_GENERATED_DIR = TABLES_CHARTS_DIR / "generated"

COUNTRIES = ["EU28", "PL", "CZ", "HU", "SK", "RO"]

COL_HEADERS = {
    "EU28": "EU-27",
    "PL": "PL",
    "CZ": "CZ",
    "HU": "HU",
    "SK": "SK",
    "RO": "RO",
}

ROW_LABELS = {
    "EU28": "EU-27",
    "PL": "Poland (PL)",
    "CZ": "Czechia (CZ)",
    "HU": "Hungary (HU)",
    "SK": "Slovakia (SK)",
    "RO": "Romania (RO)",
}

CHART_LABELS = {
    "EU28": "EU-27 Benchmark",
    "PL": "Poland (PL)",
    "CZ": "Czechia (CZ)",
    "HU": "Hungary (HU)",
    "SK": "Slovakia (SK)",
    "RO": "Romania (RO)",
}

COLORS = {
    "EU28": "#111111",
    "PL": "#d62728",
    "CZ": "#1f77b4",
    "HU": "#2ca02c",
    "SK": "#9467bd",
    "RO": "#ff7f0e",
}

LINESTYLES = {
    "EU28": "--",
    "PL": "-",
    "CZ": "-",
    "HU": "-",
    "SK": "-.",
    "RO": ":",
}

LINEWIDTHS = {
    "EU28": 2.3,
    "PL": 2.2,
    "CZ": 1.9,
    "HU": 1.9,
    "SK": 1.9,
    "RO": 2.0,
}

MPL_RCPARAMS = {
    "font.size": 9.5,
    "axes.titlesize": 10.5,
    "axes.labelsize": 9.5,
    "legend.fontsize": 15,
    "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5,
    "figure.dpi": 300,
}


def fmt_math(val: float, decimals: int = 3, signed: bool = False, bold: bool = False) -> str:
    """Format a number for LaTeX math mode."""
    spec = f"+.{decimals}f" if signed else f".{decimals}f"
    txt = format(float(val), spec)
    if bold:
        return f"$\\mathbf{{{txt}}}$"
    return f"${txt}$"


def configure_matplotlib():
    """Import and configure matplotlib with the paper's publication styling."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(MPL_RCPARAMS)
    return plt


def save_figure(fig, dest_dir: Path, stem: str) -> tuple[Path, Path]:
    """Save a matplotlib figure as both PDF and 300-DPI PNG."""
    import matplotlib.pyplot as plt

    dest_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = dest_dir / f"{stem}.pdf"
    png_path = dest_dir / f"{stem}.png"
    fig.savefig(pdf_path, bbox_inches="tight")
    fig.savefig(png_path, bbox_inches="tight", dpi=300)
    plt.close(fig)
    return pdf_path, png_path
