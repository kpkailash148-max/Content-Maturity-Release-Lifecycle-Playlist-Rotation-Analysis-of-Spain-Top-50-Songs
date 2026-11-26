"""Data validation, normalization, and quality checks for Spain Top 50 snapshots."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

import numpy as np
import pandas as pd

REQUIRED_COLUMNS: list[str] = [
    "date",
    "position",
    "song",
    "artist",
    "popularity",
    "duration_ms",
    "album_type",
    "total_tracks",
    "is_explicit",
    "album_cover_url",
]

LIFECYCLE_STAGE_ORDER: list[str] = [
    "New Entry",
    "Growth Phase",
    "Peak Phase",
    "Mature Phase",
    "Decline Phase",
]


class DataValidationError(ValueError):
    """Raised when the playlist dataset fails structural validation."""


def validate_required_columns(df: pd.DataFrame) -> None:
    """Ensure all required source columns exist in the DataFrame."""
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise DataValidationError(
            f"Dataset is missing required columns: {', '.join(missing)}"
        )
    if df.empty:
        raise DataValidationError("Dataset is empty (0 rows).")


def _parse_bool_series(series: pd.Series) -> pd.Series:
    """Coerce mixed boolean/string/numeric values into clean booleans."""
    if pd.api.types.is_bool_dtype(series):
        return series.fillna(False).astype(bool)
    mapping = {
        "true": True,
        "1": True,
        "yes": True,
        "false": False,
        "0": False,
        "no": False,
    }
    return (
        series.astype(str)
        .str.strip()
        .str.casefold()
        .map(mapping)
        .fillna(False)
        .astype(bool)
    )


def _parse_dates(series: pd.Series) -> pd.Series:
    """Parse DD-MM-YYYY chart snapshot dates with ISO fallback."""
    if pd.api.types.is_datetime64_any_dtype(series):
        return series
    parsed = pd.to_datetime(series, format="%d-%m-%Y", errors="coerce")
    if parsed.isna().any():
        fallback = pd.to_datetime(series[parsed.isna()], errors="coerce")
        parsed.loc[parsed.isna()] = fallback
    return parsed


def clean_and_normalize_playlist(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Validate, clean, and normalize playlist snapshot records without modifying source files."""
    validate_required_columns(raw_df)
    df = raw_df.copy()

    df["date_parsed"] = _parse_dates(df["date"])
    df = df.dropna(subset=["date_parsed"]).copy()

    df["song"] = (
        df["song"].fillna("Unknown Song").astype(str).str.strip().str.replace(r"\s+", " ", regex=True)
    )
    df["artist"] = (
        df["artist"].fillna("Unknown Artist").astype(str).str.strip().str.replace(r"\s+", " ", regex=True)
    )
    df["album_type"] = (
        df["album_type"]
        .fillna("unknown")
        .astype(str)
        .str.strip()
        .str.casefold()
    )

    # Consistent song identity using normalized song title and artist
    df["song_artist_id"] = df["song"].str.casefold() + " | " + df["artist"].str.casefold()

    for col in ("position", "popularity", "duration_ms", "total_tracks"):
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=["position"]).copy()
    df["position"] = df["position"].astype(int)
    df["popularity"] = df["popularity"].fillna(df["popularity"].median() if df["popularity"].notna().any() else 0.0)
    df["duration_ms"] = df["duration_ms"].fillna(df["duration_ms"].median() if df["duration_ms"].notna().any() else 0.0)
    df["total_tracks"] = df["total_tracks"].fillna(1.0)

    if "duration_min" not in df.columns:
        df["duration_min"] = df["duration_ms"] / 60000.0
    else:
        df["duration_min"] = pd.to_numeric(df["duration_min"], errors="coerce").fillna(
            df["duration_ms"] / 60000.0
        )

    df["is_explicit"] = _parse_bool_series(df["is_explicit"])

    if "is_reconstructed" in df.columns:
        df["is_reconstructed"] = _parse_bool_series(df["is_reconstructed"])
    else:
        df["is_reconstructed"] = False

    if "data_quality_flag" in df.columns:
        df["data_quality_flag"] = (
            df["data_quality_flag"].fillna("validated_original").astype(str).str.strip()
        )
    else:
        df["data_quality_flag"] = np.where(
            df["is_reconstructed"],
            "reconstructed_neighbor_rank_assignment",
            "validated_original",
        )

    df["album_cover_url"] = df["album_cover_url"].fillna("").astype(str).str.strip()

    # Deduplicate safely while preserving reconstructed flags
    df = df.sort_values(["date_parsed", "position", "song_artist_id"]).drop_duplicates(
        subset=["date_parsed", "position", "song_artist_id"], keep="first"
    )
    df = df.drop_duplicates(subset=["date_parsed", "song_artist_id"], keep="first").reset_index(drop=True)
    df["date_str"] = df["date_parsed"].dt.strftime("%Y-%m-%d")
    return df


def get_reconstruction_summary(df: pd.DataFrame) -> dict[str, Any]:
    """Summarize reconstructed snapshot records present in the loaded dataset."""
    if df.empty or "is_reconstructed" not in df.columns:
        return {"has_reconstructed": False, "record_count": 0, "dates": []}

    rec = df[df["is_reconstructed"]]
    dates = sorted(rec["date_parsed"].dt.strftime("%Y-%m-%d").unique().tolist()) if not rec.empty else []
    return {
        "has_reconstructed": not rec.empty,
        "record_count": int(len(rec)),
        "dates": dates,
    }


def is_valid_image_url(url: Any) -> bool:
    """Return True if a URL has a valid HTTP/HTTPS scheme and host."""
    if not isinstance(url, str):
        return False
    cleaned = url.strip()
    if not cleaned or cleaned.casefold() in {"nan", "none", "null"}:
        return False
    parsed = urlparse(cleaned)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)
