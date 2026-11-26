"""Relative-path data loader with Streamlit caching and Phase 1-5 output integration."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from src.data_processing import DataValidationError, clean_and_normalize_playlist

PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent
DATA_DIR: Path = PROJECT_ROOT / "data"
OUTPUTS_DIR: Path = PROJECT_ROOT / "outputs"
ASSETS_DIR: Path = PROJECT_ROOT / "assets"


class DataLoadError(FileNotFoundError):
    """Raised when the required primary dataset cannot be located or loaded."""


@dataclass
class PhaseOutputs:
    """Container for optional precomputed Phase 1-5 output artifacts."""

    validation_summary: pd.DataFrame | None = None
    reconstruction_audit: pd.DataFrame | None = None
    eda_overview: dict[str, Any] = field(default_factory=dict)
    album_type_eda: pd.DataFrame | None = None
    explicit_eda: pd.DataFrame | None = None
    duration_eda: pd.DataFrame | None = None
    daily_trends: pd.DataFrame | None = None
    song_lifecycle: pd.DataFrame | None = None
    song_daily_stages: pd.DataFrame | None = None
    kpi_summary: pd.DataFrame | None = None
    daily_churn: pd.DataFrame | None = None
    monthly_rotation: pd.DataFrame | None = None
    explicit_lifecycle_comparison: pd.DataFrame | None = None
    album_lifecycle_comparison: pd.DataFrame | None = None
    duration_lifespan_correlation: pd.DataFrame | None = None
    findings_and_methodology: dict[str, Any] = field(default_factory=dict)


def resolve_cleaned_dataset_path() -> Path:
    """Locate cleaned_valid_playlist.csv via relative repository paths."""
    candidates = [
        DATA_DIR / "cleaned_valid_playlist.csv",
        OUTPUTS_DIR / "cleaned_valid_playlist.csv",
    ]
    for path in candidates:
        if path.exists() and path.is_file():
            return path
    raise DataLoadError(
        "Required dataset `cleaned_valid_playlist.csv` was not found. "
        "Please place it in `data/cleaned_valid_playlist.csv` (see `data/README.md`)."
    )


def _read_csv_optional(
    filename: str,
    parse_dates: list[str] | None = None,
) -> pd.DataFrame | None:
    """Read an optional CSV file from outputs/ if present."""
    path = OUTPUTS_DIR / filename
    if not path.exists() or not path.is_file():
        return None
    df = pd.read_csv(path)
    if parse_dates:
        for col in parse_dates:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], errors="coerce")
    return df


def _read_json_optional(filename: str) -> dict[str, Any]:
    """Read an optional JSON file from outputs/ if present."""
    path = OUTPUTS_DIR / filename
    if not path.exists() or not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def load_cleaned_playlist() -> pd.DataFrame:
    """Load, validate, and normalize the cleaned Spain Top 50 playlist dataset."""
    csv_path = resolve_cleaned_dataset_path()
    try:
        raw_df = pd.read_csv(csv_path)
    except Exception as exc:
        raise DataLoadError(f"Failed to read `{csv_path.name}`: {exc}") from exc

    try:
        return clean_and_normalize_playlist(raw_df)
    except DataValidationError:
        raise
    except Exception as exc:
        raise DataValidationError(f"Error processing `{csv_path.name}`: {exc}") from exc


@st.cache_data(show_spinner=False)
def load_phase_outputs() -> PhaseOutputs:
    """Load all available Phase 1-5 CSV and JSON outputs from outputs/."""
    song_lifecycle = _read_csv_optional(
        "phase3_song_lifecycle.csv",
        parse_dates=["entry_date", "exit_date", "best_rank_date", "peak_popularity_date"],
    )
    song_daily_stages = _read_csv_optional(
        "phase3_song_daily_stages.csv",
        parse_dates=["date_parsed"],
    )
    if song_daily_stages is not None and "date_parsed" not in song_daily_stages.columns and "date" in song_daily_stages.columns:
        song_daily_stages["date_parsed"] = pd.to_datetime(song_daily_stages["date"], format="%d-%m-%Y", errors="coerce")

    daily_trends = _read_csv_optional("phase2_daily_trends.csv", parse_dates=["date_parsed"])
    daily_churn = _read_csv_optional("phase4_daily_churn.csv", parse_dates=["date"])

    return PhaseOutputs(
        validation_summary=_read_csv_optional("phase1_validation_summary.csv"),
        reconstruction_audit=_read_csv_optional("phase1_march_1_reconstruction_audit.csv"),
        eda_overview=_read_json_optional("phase2_eda_overview.json"),
        album_type_eda=_read_csv_optional("phase2_album_type_eda.csv"),
        explicit_eda=_read_csv_optional("phase2_explicit_eda.csv"),
        duration_eda=_read_csv_optional("phase2_duration_eda.csv"),
        daily_trends=daily_trends,
        song_lifecycle=song_lifecycle,
        song_daily_stages=song_daily_stages,
        kpi_summary=_read_csv_optional("phase4_kpi_summary.csv"),
        daily_churn=daily_churn,
        monthly_rotation=_read_csv_optional("phase4_monthly_rotation.csv"),
        explicit_lifecycle_comparison=_read_csv_optional("phase4_explicit_lifecycle_comparison.csv"),
        album_lifecycle_comparison=_read_csv_optional("phase4_album_lifecycle_comparison.csv"),
        duration_lifespan_correlation=_read_csv_optional("phase4_duration_lifespan_correlation.csv"),
        findings_and_methodology=_read_json_optional("phase5_findings_and_methodology.json"),
    )


def load_placeholder_svg() -> str:
    """Load the local SVG album placeholder as a string."""
    svg_path = ASSETS_DIR / "album_placeholder.svg"
    if svg_path.exists():
        return svg_path.read_text(encoding="utf-8")
    return ""
