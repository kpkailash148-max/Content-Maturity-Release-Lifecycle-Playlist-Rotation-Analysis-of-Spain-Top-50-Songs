"""UI styling, color tokens, and reusable dashboard HTML components."""

from __future__ import annotations

import base64
import html
from typing import Any

import streamlit as st

from src.data_processing import is_valid_image_url

PALETTE: dict[str, str] = {
    "primary": "#0F766E",
    "accent": "#10B981",
    "indigo": "#4F46E5",
    "sky": "#0284C7",
    "amber": "#D97706",
    "coral": "#DC2626",
    "slate_900": "#0F172A",
    "slate_700": "#334155",
    "slate_600": "#475569",
    "slate_400": "#94A3B8",
    "slate_200": "#E2E8F0",
    "bg_canvas": "#F8FAFC",
    "bg_card": "#FFFFFF",
}

STAGE_COLORS: dict[str, str] = {
    "New Entry": "#0284C7",
    "Growth Phase": "#10B981",
    "Peak Phase": "#4F46E5",
    "Mature Phase": "#D97706",
    "Decline Phase": "#EF4444",
}


def inject_custom_css() -> None:
    """Apply clean, executive-grade CSS styling across the Streamlit app."""
    st.markdown(
        """
        <style>
        /* Layout & Typography */
        .block-container {
            padding-top: 1.4rem;
            padding-bottom: 2.5rem;
            max-width: 1380px;
        }
        html, body, [class*="css"] {
            font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        }
        /* Sidebar Polish */
        section[data-testid="stSidebar"] {
            background-color: #FFFFFF;
            border-right: 1px solid #E2E8F0;
        }
        section[data-testid="stSidebar"] .stRadio > div {
            gap: 0.25rem;
        }
        section[data-testid="stSidebar"] .stRadio label {
            padding: 0.45rem 0.7rem;
            border-radius: 8px;
            transition: background-color 0.15s ease;
            font-weight: 500;
        }
        section[data-testid="stSidebar"] .stRadio label:hover {
            background-color: #F1F5F9;
        }

        /* Hero / Page Header */
        .page-hero {
            background: linear-gradient(135deg, #FFFFFF 0%, #F0FDFA 100%);
            border: 1px solid #E2E8F0;
            border-left: 5px solid #0F766E;
            border-radius: 12px;
            padding: 1.15rem 1.4rem;
            margin-bottom: 1.1rem;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
        }
        .page-eyebrow {
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: #0F766E;
            margin-bottom: 0.2rem;
        }
        .page-title {
            font-size: 1.65rem;
            font-weight: 700;
            color: #0F172A;
            margin: 0;
            line-height: 1.25;
        }
        .page-subtitle {
            font-size: 0.92rem;
            color: #475569;
            margin-top: 0.32rem;
            margin-bottom: 0;
            line-height: 1.45;
        }

        /* KPI Cards */
        .kpi-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 0.95rem 1.05rem;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
            height: 100%;
            transition: transform 0.12s ease, box-shadow 0.12s ease;
        }
        .kpi-card:hover {
            box-shadow: 0 4px 12px rgba(15, 23, 42, 0.07);
            transform: translateY(-1px);
        }
        .kpi-label {
            font-size: 0.76rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: #475569;
            margin-bottom: 0.35rem;
        }
        .kpi-value {
            font-size: 1.72rem;
            font-weight: 700;
            color: #0F172A;
            font-variant-numeric: tabular-nums;
            line-height: 1.15;
            margin-bottom: 0.3rem;
        }
        .kpi-hint {
            font-size: 0.78rem;
            color: #64748B;
            line-height: 1.35;
        }

        /* Context Strip */
        .context-strip {
            display: flex;
            flex-wrap: wrap;
            gap: 0.6rem;
            margin-bottom: 1rem;
        }
        .context-pill {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 999px;
            padding: 0.35rem 0.85rem;
            font-size: 0.82rem;
            color: #334155;
            font-weight: 500;
        }
        .context-pill strong {
            color: #0F172A;
            font-weight: 700;
        }

        /* Data Quality Warning Banner */
        .dq-banner {
            background: #FFFBEB;
            border: 1px solid #FDE68A;
            border-left: 4px solid #D97706;
            border-radius: 10px;
            padding: 0.8rem 1rem;
            margin-bottom: 1rem;
            color: #78350F;
            font-size: 0.86rem;
            line-height: 1.45;
        }
        .dq-banner strong {
            color: #92400E;
        }

        /* Methodology Callout */
        .method-box {
            background: #F8FAFC;
            border: 1px solid #CBD5E1;
            border-left: 4px solid #4F46E5;
            border-radius: 10px;
            padding: 0.85rem 1.05rem;
            margin-bottom: 1rem;
            font-size: 0.86rem;
            color: #334155;
            line-height: 1.5;
        }
        .method-box-title {
            font-weight: 700;
            color: #0F172A;
            margin-bottom: 0.25rem;
            font-size: 0.9rem;
        }

        /* Song Profile Card */
        .song-profile-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 14px;
            padding: 1.1rem 1.2rem;
            display: flex;
            gap: 1.2rem;
            align-items: center;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
            margin-bottom: 1rem;
        }
        .song-cover {
            width: 112px;
            height: 112px;
            border-radius: 10px;
            object-fit: cover;
            border: 1px solid #E2E8F0;
            flex-shrink: 0;
            background: #0F172A;
        }
        .badge {
            display: inline-block;
            padding: 0.2rem 0.6rem;
            border-radius: 999px;
            font-size: 0.74rem;
            font-weight: 600;
            margin-right: 0.35rem;
            margin-top: 0.25rem;
        }
        .badge-explicit { background: #FEE2E2; color: #991B1B; }
        .badge-clean { background: #DCFCE7; color: #166534; }
        .badge-format { background: #E0E7FF; color: #3730A3; }
        .badge-stage { background: #F1F5F9; color: #0F172A; border: 1px solid #CBD5E1; }
        .badge-warn { background: #FEF3C7; color: #92400E; }

        /* Section Subheader */
        .section-title {
            font-size: 1.08rem;
            font-weight: 700;
            color: #0F172A;
            margin-top: 0.6rem;
            margin-bottom: 0.25rem;
        }
        .section-caption {
            font-size: 0.83rem;
            color: #64748B;
            margin-bottom: 0.7rem;
        }

        /* Sidebar Brand Card */
        .sidebar-brand {
            background: linear-gradient(135deg, #0F172A 0%, #134E4A 100%);
            color: #FFFFFF;
            border-radius: 12px;
            padding: 0.95rem 1rem;
            margin-bottom: 0.9rem;
        }
        .sidebar-brand-title {
            font-size: 1.02rem;
            font-weight: 700;
            margin: 0;
            color: #FFFFFF;
        }
        .sidebar-brand-sub {
            font-size: 0.77rem;
            color: #CBD5E1;
            margin-top: 0.2rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(eyebrow: str, title: str, subtitle: str) -> None:
    """Render a consistent top hero header for a dashboard page."""
    st.markdown(
        f"""
        <div class="page-hero">
            <div class="page-eyebrow">{html.escape(eyebrow)}</div>
            <h1 class="page-title">{html.escape(title)}</h1>
            <p class="page-subtitle">{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: str,
    hint: str = "",
    accent_color: str = "#0F766E",
) -> None:
    """Render a styled KPI metric card with tabular numerals."""
    st.markdown(
        f"""
        <div class="kpi-card" style="border-top: 3px solid {accent_color};">
            <div class="kpi-label">{html.escape(label)}</div>
            <div class="kpi-value">{html.escape(value)}</div>
            <div class="kpi-hint">{html.escape(hint)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_quality_banner(reconstructed_info: dict[str, Any], missing_calendar_days: int = 4) -> None:
    """Display a transparent data-quality notice when reconstructed records exist."""
    if not reconstructed_info.get("has_reconstructed"):
        return
    dates_str = ", ".join(reconstructed_info.get("dates", []))
    count = reconstructed_info.get("record_count", 0)
    st.markdown(
        f"""
        <div class="dq-banner">
            <strong>Data Quality & Reconstruction Notice:</strong>
            This dataset preserves <strong>{count} reconstructed chart records</strong> on
            <strong>{html.escape(dates_str)}</strong> (rebuilt via adjacent-day minimum-cost rank assignment after overlapping source pulls; documented in <code>phase1_march_1_reconstruction_audit.csv</code>).
            Additionally, <strong>{missing_calendar_days} calendar dates</strong> had no source snapshot and were left missing rather than fabricated.
            Observed playlist days reflect appearances in valid snapshots, not guaranteed uninterrupted real-world presence.
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_methodology_box(title: str, body_html: str) -> None:
    """Render a clean methodology callout card."""
    st.markdown(
        f"""
        <div class="method-box">
            <div class="method-box-title">{html.escape(title)}</div>
            <div>{body_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_song_profile_card(
    song_row: pd.Series,
    placeholder_svg: str,
) -> None:
    """Render the Song Explorer profile header with safe album art and SVG fallback."""
    svg_b64 = base64.b64encode(placeholder_svg.encode("utf-8")).decode("ascii") if placeholder_svg else ""
    fallback_data_uri = f"data:image/svg+xml;base64,{svg_b64}" if svg_b64 else ""

    raw_url = str(song_row.get("album_cover_url", "") or "").strip()
    img_src = html.escape(raw_url) if is_valid_image_url(raw_url) else fallback_data_uri

    song_name = html.escape(str(song_row.get("song", "Unknown")))
    artist_name = html.escape(str(song_row.get("artist", "Unknown")))
    album_type = html.escape(str(song_row.get("album_type", "unknown")).title())
    total_tracks = int(round(float(song_row.get("total_tracks", 1) or 1)))
    duration_min = float(song_row.get("duration_min", 0.0) or 0.0)
    is_explicit = bool(song_row.get("is_explicit", False))
    stage = html.escape(str(song_row.get("latest_lifecycle_stage", "Unknown")))
    has_recon = bool(song_row.get("has_reconstructed_snapshot", False))

    explicit_badge = (
        '<span class="badge badge-explicit">Explicit</span>'
        if is_explicit
        else '<span class="badge badge-clean">Non-Explicit</span>'
    )
    recon_badge = (
        '<span class="badge badge-warn">Includes 2025-03-01 Reconstructed Snapshot</span>'
        if has_recon
        else ""
    )
    onerror_attr = (
        f"this.onerror=null;this.src='{fallback_data_uri}';"
        if fallback_data_uri
        else ""
    )

    st.markdown(
        f"""
        <div class="song-profile-card">
            <img class="song-cover" src="{img_src}" alt="Album cover for {song_name}" onerror="{onerror_attr}" />
            <div style="min-width: 0; flex: 1;">
                <div style="font-size: 1.32rem; font-weight: 700; color: #0F172A; line-height: 1.25;">{song_name}</div>
                <div style="font-size: 0.96rem; color: #475569; margin-top: 0.15rem;">by <strong style="color:#0F172A;">{artist_name}</strong></div>
                <div style="margin-top: 0.45rem;">
                    {explicit_badge}
                    <span class="badge badge-format">{album_type} &bull; {total_tracks} track{"s" if total_tracks != 1 else ""}</span>
                    <span class="badge badge-stage">Latest Stage: {stage}</span>
                    <span class="badge badge-stage">{duration_min:.2f} min</span>
                    {recon_badge}
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
