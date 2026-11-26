"""Analytics calculations and Phase 1-5 reconciliation helpers."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from src.data_loader import PhaseOutputs
from src.data_processing import LIFECYCLE_STAGE_ORDER


def compute_lifecycle_table(cleaned_df: pd.DataFrame) -> pd.DataFrame:
    """Compute per-song lifecycle metrics matching Phase 3 logic."""
    rows: list[dict[str, Any]] = []
    ordered = cleaned_df.sort_values(["song_artist_id", "date_parsed"])
    for key, grp in ordered.groupby("song_artist_id", sort=False):
        grp = grp.sort_values("date_parsed")
        entry_dt = grp["date_parsed"].min()
        exit_dt = grp["date_parsed"].max()
        peak_row = grp.loc[grp["position"].idxmin()]
        pop_peak_row = grp.loc[grp["popularity"].idxmax()]
        obs_days = int(grp["date_parsed"].nunique())
        cal_span = int((exit_dt - entry_dt).days + 1)
        gaps = grp["date_parsed"].diff().dt.days.dropna()

        explicit_mode = grp["is_explicit"].mode()
        album_mode = grp["album_type"].mode()

        rows.append(
            {
                "song_artist_id": key,
                "song": grp["song"].iloc[0],
                "artist": grp["artist"].iloc[0],
                "entry_date": entry_dt,
                "exit_date": exit_dt,
                "observed_playlist_days": obs_days,
                "calendar_span_days": cal_span,
                "days_between_entry_and_best_rank": int((peak_row["date_parsed"] - entry_dt).days),
                "best_rank": int(grp["position"].min()),
                "best_rank_date": peak_row["date_parsed"],
                "average_rank": float(grp["position"].mean()),
                "average_popularity": float(grp["popularity"].mean()),
                "maximum_popularity": float(grp["popularity"].max()),
                "peak_popularity_date": pop_peak_row["date_parsed"],
                "is_explicit": bool(explicit_mode.iloc[0]) if not explicit_mode.empty else False,
                "album_type": str(album_mode.iloc[0]) if not album_mode.empty else "unknown",
                "total_tracks": float(grp["total_tracks"].median()),
                "duration_min": float(grp["duration_min"].median()),
                "retention_stability_index_pct": float(obs_days / cal_span * 100.0) if cal_span > 0 else 0.0,
                "reappearance_gaps_count": int((gaps > 1).sum()),
            }
        )

    return pd.DataFrame(rows).sort_values(
        ["observed_playlist_days", "best_rank"], ascending=[False, True]
    ).reset_index(drop=True)


def compute_daily_stages(cleaned_df: pd.DataFrame) -> pd.DataFrame:
    """Compute per-song daily lifecycle stages matching Phase 3 definitions."""
    parts: list[pd.DataFrame] = []
    ordered = cleaned_df.sort_values(["song_artist_id", "date_parsed"])
    for _, grp in ordered.groupby("song_artist_id", sort=False):
        g = grp.sort_values("date_parsed").copy()
        g["days_since_entry"] = (g["date_parsed"] - g["date_parsed"].min()).dt.days
        g["previous_observed_rank"] = g["position"].shift()
        g["rank_change_vs_previous_observation"] = g["position"] - g["previous_observed_rank"]
        g["lifecycle_stage"] = np.select(
            [
                g["days_since_entry"] <= 6,
                g["position"] <= 10,
                g["rank_change_vs_previous_observation"] < 0,
                g["rank_change_vs_previous_observation"] > 0,
            ],
            ["New Entry", "Peak Phase", "Growth Phase", "Decline Phase"],
            default="Mature Phase",
        )
        parts.append(g)
    return pd.concat(parts, ignore_index=True)


def compute_daily_churn(cleaned_df: pd.DataFrame) -> pd.DataFrame:
    """Compute daily entries, exits, and churn strictly across consecutive calendar days."""
    sets = {d: set(g["song_artist_id"]) for d, g in cleaned_df.groupby("date_parsed")}
    dates = sorted(sets)
    records: list[dict[str, Any]] = []
    for prev_dt, curr_dt in zip(dates[:-1], dates[1:]):
        if (curr_dt - prev_dt).days == 1:
            entries = sets[curr_dt] - sets[prev_dt]
            exits = sets[prev_dt] - sets[curr_dt]
            retained = sets[prev_dt] & sets[curr_dt]
            denom = max(len(sets[prev_dt]), 1)
            records.append(
                {
                    "date": curr_dt,
                    "entries": len(entries),
                    "exits": len(exits),
                    "retained_songs": len(retained),
                    "churn_rate_pct": len(exits) / denom * 100.0,
                    "entry_rate_pct": len(entries) / max(len(sets[curr_dt]), 1) * 100.0,
                    "rotation_rate_pct": (len(entries) + len(exits)) / (denom + max(len(sets[curr_dt]), 1)) * 100.0,
                }
            )
    return pd.DataFrame(records)


def compute_monthly_rotation(daily_churn_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate consecutive-day churn and rotation metrics by calendar month."""
    if daily_churn_df.empty:
        return pd.DataFrame(columns=["month", "compared_days", "avg_entries", "avg_exits", "avg_churn_rate_pct"])
    df = daily_churn_df.copy()
    df["month"] = pd.to_datetime(df["date"]).dt.to_period("M").astype(str)
    return (
        df.groupby("month", as_index=False)
        .agg(
            compared_days=("date", "count"),
            avg_entries=("entries", "mean"),
            avg_exits=("exits", "mean"),
            avg_churn_rate_pct=("churn_rate_pct", "mean"),
        )
        .sort_values("month")
        .reset_index(drop=True)
    )


def get_daily_stages(cleaned_df: pd.DataFrame, phase_outputs: PhaseOutputs) -> pd.DataFrame:
    """Return Phase 3 daily lifecycle stages or compute from cleaned_df."""
    if phase_outputs.song_daily_stages is not None and not phase_outputs.song_daily_stages.empty:
        stages = phase_outputs.song_daily_stages.copy()
        if "song" not in stages.columns and "song_clean" in stages.columns:
            stages["song"] = stages["song_clean"]
        if "artist" not in stages.columns and "artist_clean" in stages.columns:
            stages["artist"] = stages["artist_clean"]
        if "album_type" not in stages.columns and "album_type_clean" in stages.columns:
            stages["album_type"] = stages["album_type_clean"]
        if "is_reconstructed" in stages.columns:
            stages["is_reconstructed"] = stages["is_reconstructed"].astype(str).str.lower().isin({"true", "1"})
        else:
            stages["is_reconstructed"] = False
        if "is_explicit" in stages.columns:
            stages["is_explicit"] = stages["is_explicit"].astype(str).str.lower().isin({"true", "1"})
        return stages
    return compute_daily_stages(cleaned_df)


def get_lifecycle_table(
    cleaned_df: pd.DataFrame,
    daily_stages_df: pd.DataFrame,
    phase_outputs: PhaseOutputs,
) -> pd.DataFrame:
    """Return Phase 3 song lifecycle enriched with latest/dominant stage, cover URL, and reconstruction flag."""
    if phase_outputs.song_lifecycle is not None and not phase_outputs.song_lifecycle.empty:
        life = phase_outputs.song_lifecycle.copy()
        life["is_explicit"] = life["is_explicit"].astype(str).str.lower().isin({"true", "1"})
    else:
        life = compute_lifecycle_table(cleaned_df)

    # Latest and dominant stage per song
    ordered_stages = daily_stages_df.sort_values(["song_artist_id", "date_parsed"])
    latest_stage = (
        ordered_stages.groupby("song_artist_id", as_index=False)
        .last()[["song_artist_id", "lifecycle_stage"]]
        .rename(columns={"lifecycle_stage": "latest_lifecycle_stage"})
    )
    dominant_stage = (
        ordered_stages.groupby("song_artist_id")["lifecycle_stage"]
        .agg(lambda s: s.mode().iloc[0] if not s.mode().empty else s.iloc[-1])
        .reset_index()
        .rename(columns={"lifecycle_stage": "dominant_lifecycle_stage"})
    )

    # Latest album cover URL and reconstruction flag per song
    ordered_clean = cleaned_df.sort_values(["song_artist_id", "date_parsed"])
    song_meta = (
        ordered_clean.groupby("song_artist_id", as_index=False)
        .agg(
            album_cover_url=("album_cover_url", "last"),
            has_reconstructed_snapshot=("is_reconstructed", "any"),
        )
    )

    enriched = (
        life.merge(latest_stage, on="song_artist_id", how="left")
        .merge(dominant_stage, on="song_artist_id", how="left")
        .merge(song_meta, on="song_artist_id", how="left")
    )
    enriched["latest_lifecycle_stage"] = enriched["latest_lifecycle_stage"].fillna("Mature Phase")
    enriched["dominant_lifecycle_stage"] = enriched["dominant_lifecycle_stage"].fillna("Mature Phase")
    enriched["album_cover_url"] = enriched["album_cover_url"].fillna("")
    enriched["has_reconstructed_snapshot"] = enriched["has_reconstructed_snapshot"].fillna(False).astype(bool)
    return enriched


def get_daily_churn(cleaned_df: pd.DataFrame, phase_outputs: PhaseOutputs) -> pd.DataFrame:
    """Return Phase 4 daily churn table or compute from cleaned_df."""
    if phase_outputs.daily_churn is not None and not phase_outputs.daily_churn.empty:
        churn = phase_outputs.daily_churn.copy()
        churn["date"] = pd.to_datetime(churn["date"], errors="coerce")
        return churn.dropna(subset=["date"]).sort_values("date").reset_index(drop=True)
    return compute_daily_churn(cleaned_df)


def get_monthly_rotation(daily_churn_df: pd.DataFrame, phase_outputs: PhaseOutputs) -> pd.DataFrame:
    """Return Phase 4 monthly rotation summary or compute from daily churn."""
    if phase_outputs.monthly_rotation is not None and not phase_outputs.monthly_rotation.empty:
        return phase_outputs.monthly_rotation.sort_values("month").reset_index(drop=True)
    return compute_monthly_rotation(daily_churn_df)


def get_kpi_summary(
    lifecycle_df: pd.DataFrame,
    daily_churn_df: pd.DataFrame,
    phase_outputs: PhaseOutputs,
) -> tuple[dict[str, float], pd.DataFrame]:
    """Return Phase 4 KPI dictionary and summary table (reusing Phase 4 CSV when available)."""
    if phase_outputs.kpi_summary is not None and not phase_outputs.kpi_summary.empty:
        kpi_df = phase_outputs.kpi_summary.copy()
        kpi_map = {
            str(row["KPI"]): float(row["Value"])
            for _, row in kpi_df.iterrows()
        }
        return kpi_map, kpi_df

    def _mean(series: pd.Series) -> float:
        return float(series.mean()) if len(series) else float("nan")

    single_avg = _mean(lifecycle_df.loc[lifecycle_df["album_type"] == "single", "observed_playlist_days"])
    album_avg = _mean(lifecycle_df.loc[lifecycle_df["album_type"] == "album", "observed_playlist_days"])
    explicit_avg = _mean(lifecycle_df.loc[lifecycle_df["is_explicit"], "observed_playlist_days"])
    non_explicit_avg = _mean(lifecycle_df.loc[~lifecycle_df["is_explicit"], "observed_playlist_days"])
    ratio = single_avg / album_avg if album_avg and not np.isnan(album_avg) else float("nan")

    rows = [
        ("Average Days on Playlist (observed appearances)", _mean(lifecycle_df["observed_playlist_days"]), "Mean valid daily snapshots in which a song appears."),
        ("Entry-to-Peak Time (calendar days)", _mean(lifecycle_df["days_between_entry_and_best_rank"]), "Days from first appearance to best observed rank."),
        ("Playlist Churn Rate (%)", _mean(daily_churn_df["churn_rate_pct"]), "Average exits / 50, using consecutive calendar dates only."),
        ("Retention Stability Index (%)", _mean(lifecycle_df["retention_stability_index_pct"]), "Per-song observed appearances / inclusive calendar span, averaged."),
        ("Explicit Lifecycle Score (observed days)", explicit_avg, "Mean observed days for explicit songs."),
        ("Non-Explicit Lifecycle Score (observed days)", non_explicit_avg, "Mean observed days for non-explicit songs."),
        ("Single Average Longevity (observed days)", single_avg, "Mean observed days for single tracks."),
        ("Album Average Longevity (observed days)", album_avg, "Mean observed days for album tracks."),
        ("Single-to-Album Longevity Ratio", ratio, "Single average longevity divided by album average longevity."),
        ("Average Daily Entries", _mean(daily_churn_df["entries"]), "Average new songs on consecutive-day comparisons."),
        ("Average Daily Exits", _mean(daily_churn_df["exits"]), "Average songs leaving on consecutive-day comparisons."),
    ]
    kpi_df = pd.DataFrame(rows, columns=["KPI", "Value", "Definition"])
    kpi_map = {k: float(v) for k, v, _ in rows}
    return kpi_map, kpi_df


def get_dataset_overview_metrics(
    cleaned_df: pd.DataFrame,
    lifecycle_df: pd.DataFrame,
    phase_outputs: PhaseOutputs,
) -> dict[str, Any]:
    """Return verified high-level dataset overview numbers."""
    eda = phase_outputs.eda_overview or {}
    return {
        "date_start": str(eda.get("date_start") or cleaned_df["date_parsed"].min().date()),
        "date_end": str(eda.get("date_end") or cleaned_df["date_parsed"].max().date()),
        "snapshot_dates": int(eda.get("snapshot_dates") or cleaned_df["date_parsed"].nunique()),
        "records": int(eda.get("records") or len(cleaned_df)),
        "unique_songs": int(eda.get("unique_song_artist_combinations") or lifecycle_df["song_artist_id"].nunique()),
        "unique_artists": int(eda.get("unique_artists") or cleaned_df["artist"].nunique()),
        "average_popularity": float(eda.get("average_popularity") or cleaned_df["popularity"].mean()),
        "median_popularity": float(eda.get("median_popularity") or cleaned_df["popularity"].median()),
        "average_duration_min": float(eda.get("average_song_duration_minutes") or cleaned_df["duration_min"].mean()),
        "reconstructed_records": int(eda.get("reconstructed_records") or cleaned_df["is_reconstructed"].sum()),
    }


def get_top_artists(
    cleaned_df: pd.DataFrame,
    lifecycle_df: pd.DataFrame,
    top_n: int = 15,
) -> pd.DataFrame:
    """Rank artists by total chart snapshot appearances and unique charting songs."""
    appearances = (
        cleaned_df.groupby("artist", as_index=False)
        .agg(
            total_appearances=("song_artist_id", "size"),
            unique_songs=("song_artist_id", "nunique"),
            best_rank=("position", "min"),
            avg_rank=("position", "mean"),
            avg_popularity=("popularity", "mean"),
        )
    )
    longevity = (
        lifecycle_df.groupby("artist", as_index=False)
        .agg(avg_song_longevity=("observed_playlist_days", "mean"))
    )
    merged = appearances.merge(longevity, on="artist", how="left")
    return merged.sort_values(
        ["total_appearances", "unique_songs", "best_rank"],
        ascending=[False, False, True],
    ).head(top_n).reset_index(drop=True)


def get_stage_summary(daily_stages_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate snapshot counts, share, unique songs, rank, and popularity by lifecycle stage."""
    total_obs = max(len(daily_stages_df), 1)
    summary = (
        daily_stages_df.groupby("lifecycle_stage", as_index=False)
        .agg(
            observations=("song_artist_id", "size"),
            unique_songs=("song_artist_id", "nunique"),
            avg_position=("position", "mean"),
            median_position=("position", "median"),
            avg_popularity=("popularity", "mean"),
            median_popularity=("popularity", "median"),
        )
    )
    summary["share_pct"] = summary["observations"] / total_obs * 100.0
    summary["lifecycle_stage"] = pd.Categorical(
        summary["lifecycle_stage"],
        categories=LIFECYCLE_STAGE_ORDER,
        ordered=True,
    )
    return summary.sort_values("lifecycle_stage").reset_index(drop=True)


def get_stage_trends(daily_stages_df: pd.DataFrame, freq: str = "M") -> pd.DataFrame:
    """Aggregate lifecycle stage counts and shares over time ('M' monthly or 'W' weekly)."""
    df = daily_stages_df.copy()
    if freq == "W":
        df["period"] = df["date_parsed"].dt.to_period("W").apply(lambda p: p.start_time)
    else:
        df["period"] = df["date_parsed"].dt.to_period("M").apply(lambda p: p.start_time)

    counts = (
        df.groupby(["period", "lifecycle_stage"], as_index=False)
        .agg(observations=("song_artist_id", "size"))
    )
    totals = counts.groupby("period")["observations"].transform("sum")
    counts["share_pct"] = counts["observations"] / totals * 100.0
    counts["lifecycle_stage"] = pd.Categorical(
        counts["lifecycle_stage"],
        categories=LIFECYCLE_STAGE_ORDER,
        ordered=True,
    )
    return counts.sort_values(["period", "lifecycle_stage"]).reset_index(drop=True)


def get_content_comparison_tables(
    cleaned_df: pd.DataFrame,
    lifecycle_df: pd.DataFrame,
    phase_outputs: PhaseOutputs,
) -> dict[str, pd.DataFrame]:
    """Build combined lifecycle + record-level comparison tables for Explicit and Album Type."""
    # Explicit comparison
    if phase_outputs.explicit_lifecycle_comparison is not None and not phase_outputs.explicit_lifecycle_comparison.empty:
        exp_life = phase_outputs.explicit_lifecycle_comparison.copy()
        exp_life["is_explicit"] = exp_life["is_explicit"].astype(str).str.lower().isin({"true", "1"})
    else:
        exp_life = (
            lifecycle_df.groupby("is_explicit", as_index=False)
            .agg(
                song_count=("song_artist_id", "nunique"),
                avg_observed_days=("observed_playlist_days", "mean"),
                median_observed_days=("observed_playlist_days", "median"),
                avg_best_rank=("best_rank", "mean"),
                avg_entry_to_peak_days=("days_between_entry_and_best_rank", "mean"),
            )
        )

    exp_rec = (
        cleaned_df.groupby("is_explicit", as_index=False)
        .agg(
            chart_records=("song_artist_id", "size"),
            avg_popularity=("popularity", "mean"),
            median_popularity=("popularity", "median"),
            avg_position=("position", "mean"),
            avg_duration_min=("duration_min", "mean"),
        )
    )
    explicit_summary = exp_life.merge(exp_rec, on="is_explicit", how="left")
    explicit_summary["Content Type"] = np.where(explicit_summary["is_explicit"], "Explicit", "Non-Explicit")

    # Album type comparison
    if phase_outputs.album_lifecycle_comparison is not None and not phase_outputs.album_lifecycle_comparison.empty:
        alb_life = phase_outputs.album_lifecycle_comparison.copy()
    else:
        alb_life = (
            lifecycle_df.groupby("album_type", as_index=False)
            .agg(
                song_count=("song_artist_id", "nunique"),
                avg_observed_days=("observed_playlist_days", "mean"),
                median_observed_days=("observed_playlist_days", "median"),
                avg_best_rank=("best_rank", "mean"),
                avg_entry_to_peak_days=("days_between_entry_and_best_rank", "mean"),
            )
        )

    alb_rec = (
        cleaned_df.groupby("album_type", as_index=False)
        .agg(
            chart_records=("song_artist_id", "size"),
            avg_popularity=("popularity", "mean"),
            median_popularity=("popularity", "median"),
            avg_position=("position", "mean"),
            avg_duration_min=("duration_min", "mean"),
        )
    )
    album_summary = alb_life.merge(alb_rec, on="album_type", how="left")
    album_summary["Release Format"] = album_summary["album_type"].str.title()

    return {
        "explicit": explicit_summary,
        "album": album_summary,
    }
