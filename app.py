"""Spain Top 50 Songs — Content Maturity, Release Lifecycle & Playlist Rotation Dashboard."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from src.calculations import (
    get_content_comparison_tables,
    get_daily_churn,
    get_daily_stages,
    get_dataset_overview_metrics,
    get_kpi_summary,
    get_lifecycle_table,
    get_monthly_rotation,
    get_stage_summary,
    get_stage_trends,
    get_top_artists,
)
from src.data_loader import (
    DataLoadError,
    load_cleaned_playlist,
    load_phase_outputs,
    load_placeholder_svg,
)
from src.data_processing import (
    LIFECYCLE_STAGE_ORDER,
    DataValidationError,
    get_reconstruction_summary,
)
from src.styles import (
    PALETTE,
    inject_custom_css,
    render_kpi_card,
    render_methodology_box,
    render_page_header,
    render_quality_banner,
    render_song_profile_card,
)
from src.visualizations import (
    plot_best_peak_positions,
    plot_daily_churn_trend,
    plot_daily_popularity_trend,
    plot_distribution_histogram,
    plot_duration_band_performance,
    plot_entries_exits_and_stability,
    plot_group_longevity_box,
    plot_group_popularity_violin,
    plot_lifecycle_timeline,
    plot_monthly_rotation,
    plot_song_popularity_history,
    plot_song_rank_history,
    plot_stage_distribution,
    plot_stage_rank_and_popularity,
    plot_stage_trends,
    plot_top_artists_bar,
    plot_top_songs_bar,
)

st.set_page_config(
    page_title="Spain Top 50 Analytics | Lifecycle & Rotation",
    page_icon="🎵",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_custom_css()


def _format_lifecycle_display(df: pd.DataFrame) -> pd.DataFrame:
    """Format lifecycle DataFrame columns for clean table presentation."""
    cols = [
        "song",
        "artist",
        "entry_date",
        "exit_date",
        "observed_playlist_days",
        "calendar_span_days",
        "best_rank",
        "days_between_entry_and_best_rank",
        "average_rank",
        "average_popularity",
        "latest_lifecycle_stage",
        "retention_stability_index_pct",
        "reappearance_gaps_count",
        "album_type",
        "is_explicit",
    ]
    available = [c for c in cols if c in df.columns]
    out = df[available].copy()
    for dcol in ("entry_date", "exit_date"):
        if dcol in out.columns:
            out[dcol] = pd.to_datetime(out[dcol]).dt.strftime("%Y-%m-%d")
    return out.rename(
        columns={
            "song": "Song",
            "artist": "Artist",
            "entry_date": "Entry Date",
            "exit_date": "Exit Date",
            "observed_playlist_days": "Observed Days",
            "calendar_span_days": "Calendar Span",
            "best_rank": "Peak Rank",
            "days_between_entry_and_best_rank": "Time to Peak (d)",
            "average_rank": "Avg Rank",
            "average_popularity": "Avg Popularity",
            "latest_lifecycle_stage": "Latest Stage",
            "retention_stability_index_pct": "Retention Index (%)",
            "reappearance_gaps_count": "Re-entry Gaps",
            "album_type": "Format",
            "is_explicit": "Explicit",
        }
    )


def render_executive_overview(
    cleaned_df: pd.DataFrame,
    lifecycle_df: pd.DataFrame,
    daily_churn_df: pd.DataFrame,
    phase_outputs,
    recon_info: dict,
) -> None:
    """Page 1: Executive Overview."""
    render_page_header(
        eyebrow="Phase 1–5 Executive Summary",
        title="Spain Top 50 — Lifecycle, Content Maturity & Rotation Overview",
        subtitle=(
            "Strategic view of chart longevity, daily turnover, retention stability, and top-performing "
            "tracks across historical Spain Top 50 playlist snapshots."
        ),
    )

    overview = get_dataset_overview_metrics(cleaned_df, lifecycle_df, phase_outputs)
    kpi_map, kpi_df = get_kpi_summary(lifecycle_df, daily_churn_df, phase_outputs)

    # Brief data-quality note + reconstruction warning
    render_quality_banner(recon_info, missing_calendar_days=4)

    # Dataset Context Strip
    st.markdown(
        f"""
        <div class="context-strip">
            <div class="context-pill"><strong>{overview['unique_songs']:,}</strong> Unique Song-Artist Tracks</div>
            <div class="context-pill"><strong>{overview['unique_artists']:,}</strong> Unique Artists</div>
            <div class="context-pill"><strong>{overview['snapshot_dates']:,}</strong> Valid Chart Snapshots</div>
            <div class="context-pill"><strong>{overview['records']:,}</strong> Verified Records</div>
            <div class="context-pill">Window: <strong>{html.escape(overview['date_start'])}</strong> to <strong>{html.escape(overview['date_end'])}</strong></div>
            <div class="context-pill">Avg Popularity: <strong>{overview['average_popularity']:.1f}</strong> (Median {overview['median_popularity']:.0f})</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Primary KPI Grid (7 required KPIs)
    st.markdown('<div class="section-title">Core Playlist & Lifecycle KPIs</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="section-caption">Values sourced directly from verified Phase 4 KPI outputs (`phase4_kpi_summary.csv`).</div>',
        unsafe_allow_html=True,
    )

    row1 = st.columns(4)
    with row1[0]:
        render_kpi_card(
            "Avg Days on Playlist",
            f"{kpi_map.get('Average Days on Playlist (observed appearances)', 0):.2f} d",
            "Mean valid daily snapshots per song",
            PALETTE["primary"],
        )
    with row1[1]:
        render_kpi_card(
            "Avg Entry-to-Peak Time",
            f"{kpi_map.get('Entry-to-Peak Time (calendar days)', 0):.2f} d",
            "Mean calendar days from entry to best rank",
            PALETTE["sky"],
        )
    with row1[2]:
        render_kpi_card(
            "Playlist Churn Rate",
            f"{kpi_map.get('Playlist Churn Rate (%)', 0):.2f}%",
            "Mean daily exits / 50 (consecutive days only)",
            PALETTE["coral"],
        )
    with row1[3]:
        render_kpi_card(
            "Retention Stability Index",
            f"{kpi_map.get('Retention Stability Index (%)', 0):.2f}%",
            "Observed appearances / inclusive span",
            PALETTE["indigo"],
        )

    st.markdown("<div style='height: 0.7rem;'></div>", unsafe_allow_html=True)
    row2 = st.columns(4)
    with row2[0]:
        render_kpi_card(
            "Average Daily Entries",
            f"{kpi_map.get('Average Daily Entries', 0):.2f}",
            "New tracks entering per consecutive day",
            PALETTE["accent"],
        )
    with row2[1]:
        render_kpi_card(
            "Average Daily Exits",
            f"{kpi_map.get('Average Daily Exits', 0):.2f}",
            "Tracks exiting per consecutive day",
            PALETTE["amber"],
        )
    with row2[2]:
        render_kpi_card(
            "Single-to-Album Longevity",
            f"{kpi_map.get('Single-to-Album Longevity Ratio', 0):.2f}x",
            f"Single {kpi_map.get('Single Average Longevity (observed days)', 0):.1f}d vs Album {kpi_map.get('Album Average Longevity (observed days)', 0):.1f}d",
            PALETTE["primary"],
        )
    with row2[3]:
        render_kpi_card(
            "Non-Explicit vs Explicit",
            f"{kpi_map.get('Non-Explicit Lifecycle Score (observed days)', 0):.1f}d vs {kpi_map.get('Explicit Lifecycle Score (observed days)', 0):.1f}d",
            "Mean observed playlist days by maturity",
            PALETTE["slate_700"],
        )

    st.markdown("<div style='height: 0.9rem;'></div>", unsafe_allow_html=True)

    # Top Songs & Top Artists
    col_left, col_right = st.columns(2)
    with col_left:
        st.plotly_chart(
            plot_top_songs_bar(lifecycle_df, top_n=15),
            width="stretch",
        )
    with col_right:
        top_artists_df = get_top_artists(cleaned_df, lifecycle_df, top_n=15)
        st.plotly_chart(
            plot_top_artists_bar(top_artists_df),
            width="stretch",
        )

    # Trend Overview
    st.plotly_chart(plot_daily_popularity_trend(cleaned_df), width="stretch")

    # Tables & Phase 1 Audit Expander
    tab_songs, tab_artists, tab_kpis, tab_audit = st.tabs(
        [
            "Top Performing Songs",
            "Most Frequent Artists",
            "KPI Definitions",
            "Phase 1 Validation & 1 March Reconstruction Audit",
        ]
    )
    with tab_songs:
        top_songs_tbl = _format_lifecycle_display(lifecycle_df.head(20))
        st.dataframe(top_songs_tbl, width="stretch", hide_index=True)

    with tab_artists:
        artist_tbl = top_artists_df.rename(
            columns={
                "artist": "Artist",
                "total_appearances": "Total Appearances",
                "unique_songs": "Unique Charting Songs",
                "best_rank": "Best Peak Rank",
                "avg_rank": "Avg Chart Rank",
                "avg_popularity": "Avg Popularity",
                "avg_song_longevity": "Avg Song Longevity (d)",
            }
        )
        st.dataframe(
            artist_tbl.style.format(
                {"Avg Chart Rank": "{:.1f}", "Avg Popularity": "{:.1f}", "Avg Song Longevity (d)": "{:.1f}"}
            ),
            width="stretch",
            hide_index=True,
        )

    with tab_kpis:
        st.dataframe(
            kpi_df.style.format({"Value": "{:.2f}"}),
            width="stretch",
            hide_index=True,
        )

    with tab_audit:
        c1, c2 = st.columns([1, 1.3])
        with c1:
            st.markdown("**Phase 1 Validation Summary**")
            if phase_outputs.validation_summary is not None:
                st.dataframe(phase_outputs.validation_summary, width="stretch", hide_index=True)
            else:
                st.info("`phase1_validation_summary.csv` not found in `outputs/`.")
        with c2:
            st.markdown("**1 March 2025 Reconstruction Audit (50 Selected + 1 Unselected Candidate)**")
            if phase_outputs.reconstruction_audit is not None:
                st.dataframe(phase_outputs.reconstruction_audit, width="stretch", hide_index=True)
            else:
                st.info("`phase1_march_1_reconstruction_audit.csv` not found in `outputs/`.")


def render_song_lifecycle_page(lifecycle_df: pd.DataFrame) -> None:
    """Page 2: Song Lifecycle Analysis."""
    render_page_header(
        eyebrow="Phase 3 Lifecycle Analytics",
        title="Song Lifecycle & Longevity Analysis",
        subtitle=(
            "Explore song entry/exit windows, observed playlist days vs. calendar span, "
            "entry-to-peak acceleration, and top-performing tracks."
        ),
    )

    with st.expander("Filter & Search Song Lifecycle Records", expanded=True):
        f1, f2, f3, f4 = st.columns([1.4, 1, 1, 1])
        search_q = f1.text_input("Search song or artist", placeholder="e.g. Quevedo, La Bachata, Feid...")
        album_filter = f2.multiselect(
            "Album Type",
            options=sorted(lifecycle_df["album_type"].unique()),
            default=sorted(lifecycle_df["album_type"].unique()),
        )
        stage_filter = f3.multiselect(
            "Latest Lifecycle Stage",
            options=LIFECYCLE_STAGE_ORDER,
            default=LIFECYCLE_STAGE_ORDER,
        )
        min_days = f4.slider(
            "Min Observed Days",
            min_value=1,
            max_value=int(lifecycle_df["observed_playlist_days"].max()),
            value=1,
        )

        # Optional explicit song selection for timeline spotlight
        filtered = lifecycle_df[
            lifecycle_df["album_type"].isin(album_filter)
            & lifecycle_df["latest_lifecycle_stage"].isin(stage_filter)
            & (lifecycle_df["observed_playlist_days"] >= min_days)
        ].copy()
        if search_q.strip():
            q = search_q.strip().casefold()
            filtered = filtered[
                filtered["song"].str.casefold().str.contains(q, regex=False)
                | filtered["artist"].str.casefold().str.contains(q, regex=False)
            ]

        song_options = (filtered["song"] + " — " + filtered["artist"]).tolist()
        selected_labels = st.multiselect(
            "Spotlight specific songs on Timeline (optional — defaults to top 20 filtered songs)",
            options=song_options,
        )

    if filtered.empty:
        st.warning("No songs match the selected lifecycle filters. Try broadening your criteria.")
        return

    # Summary KPIs for filtered selection
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Matching Songs", f"{len(filtered):,}", f"Out of {len(lifecycle_df):,} total tracks", PALETTE["primary"])
    with k2:
        render_kpi_card("Avg Observed Days", f"{filtered['observed_playlist_days'].mean():.1f} d", f"Median: {filtered['observed_playlist_days'].median():.0f} d", PALETTE["indigo"])
    with k3:
        render_kpi_card("Avg Time to Peak", f"{filtered['days_between_entry_and_best_rank'].mean():.1f} d", f"Median: {filtered['days_between_entry_and_best_rank'].median():.0f} d", PALETTE["sky"])
    with k4:
        render_kpi_card("#1 Peak Achievers", f"{int((filtered['best_rank'] == 1).sum()):,}", "Songs reaching #1 in filtered set", PALETTE["accent"])

    st.markdown("<div style='height: 0.7rem;'></div>", unsafe_allow_html=True)

    # Timeline Chart
    if selected_labels:
        filtered["__label"] = filtered["song"] + " — " + filtered["artist"]
        timeline_subset = filtered[filtered["__label"].isin(selected_labels)]
    else:
        timeline_subset = filtered.head(20)
    st.plotly_chart(plot_lifecycle_timeline(timeline_subset, max_songs=25), width="stretch")

    # Distributions
    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(
            plot_distribution_histogram(
                filtered,
                col="observed_playlist_days",
                title="Distribution of Observed Days on Playlist",
                xaxis_title="Observed Playlist Days",
                color=PALETTE["primary"],
            ),
            width="stretch",
        )
    with c2:
        st.plotly_chart(
            plot_distribution_histogram(
                filtered,
                col="days_between_entry_and_best_rank",
                title="Distribution of Entry-to-Peak Time (Calendar Days)",
                xaxis_title="Days from Entry to Best Rank",
                color=PALETTE["indigo"],
            ),
            width="stretch",
        )

    # Top Longevity vs Best Peak Positions
    c3, c4 = st.columns(2)
    with c3:
        st.plotly_chart(
            plot_top_songs_bar(filtered, title="Top Songs by Playlist Longevity (Filtered)", top_n=15),
            width="stretch",
        )
    with c4:
        st.plotly_chart(
            plot_best_peak_positions(filtered, top_n=15),
            width="stretch",
        )

    # Full Lifecycle Table + Download
    st.markdown('<div class="section-title">Song Lifecycle Table</div>', unsafe_allow_html=True)
    display_tbl = _format_lifecycle_display(filtered)
    st.dataframe(
        display_tbl.style.format(
            {"Avg Rank": "{:.1f}", "Avg Popularity": "{:.1f}", "Retention Index (%)": "{:.1f}%"}
        ),
        width="stretch",
        hide_index=True,
    )
    st.download_button(
        label="Download Filtered Lifecycle Table (CSV)",
        data=display_tbl.to_csv(index=False).encode("utf-8"),
        file_name="spain_top50_song_lifecycle_filtered.csv",
        mime="text/csv",
    )


def render_rotation_churn_page(
    daily_churn_df: pd.DataFrame,
    monthly_rotation_df: pd.DataFrame,
) -> None:
    """Page 3: Playlist Rotation and Churn."""
    render_page_header(
        eyebrow="Phase 4 Turnover & Stability",
        title="Playlist Rotation & Daily Churn Analysis",
        subtitle=(
            "Track daily song entries, exits, retained core stability, and monthly rotation cycles "
            "across consecutive chart snapshots."
        ),
    )

    render_methodology_box(
        "How Playlist Churn & Rotation Are Calculated",
        (
            "Comparisons are evaluated strictly across <strong>consecutive calendar dates</strong> "
            "(<code>date[t] - date[t-1] == 1 day</code>; 550 valid consecutive pairs, leaving the 4 missing source dates un-fabricated). "
            "For each 50-song snapshot: "
            "<strong>Churn Rate (%)</strong> = <code>exits / 50 × 100</code>; "
            "<strong>Entry Rate (%)</strong> = <code>entries / 50 × 100</code>; "
            "<strong>Rotation Rate (%)</strong> = <code>(entries + exits) / 100 × 100</code>; "
            "and <strong>Retained Songs</strong> = <code>50 - exits</code>."
        ),
    )

    # Date & rolling controls
    min_dt = daily_churn_df["date"].min().date()
    max_dt = daily_churn_df["date"].max().date()
    c_ctrl1, c_ctrl2 = st.columns([2, 1])
    date_range = c_ctrl1.date_input(
        "Filter Comparison Date Range",
        value=(min_dt, max_dt),
        min_value=min_dt,
        max_value=max_dt,
    )
    rolling_window = c_ctrl2.select_slider("Rolling Average Window (Days)", options=[3, 7, 14, 30], value=7)

    if isinstance(date_range, tuple) and len(date_range) == 2:
        start_d, end_d = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
        churn_view = daily_churn_df[(daily_churn_df["date"] >= start_d) & (daily_churn_df["date"] <= end_d)].copy()
    else:
        churn_view = daily_churn_df.copy()

    if churn_view.empty:
        st.warning("No consecutive-day churn records fall inside the selected date window.")
        return

    peak_row = churn_view.loc[churn_view["churn_rate_pct"].idxmax()]
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Mean Daily Churn", f"{churn_view['churn_rate_pct'].mean():.2f}%", f"{len(churn_view)} consecutive day pairs", PALETTE["coral"])
    with k2:
        render_kpi_card("Avg Daily Entries / Exits", f"{churn_view['entries'].mean():.2f}", "Balanced 50-slot replacement", PALETTE["primary"])
    with k3:
        render_kpi_card("Avg Retained Songs", f"{churn_view['retained_songs'].mean():.2f} / 50", f"{churn_view['retained_songs'].mean() / 50 * 100:.1f}% daily retention", PALETTE["indigo"])
    with k4:
        render_kpi_card(
            "Peak Single-Day Churn",
            f"{peak_row['churn_rate_pct']:.1f}%",
            f"{int(peak_row['exits'])} exits on {pd.Timestamp(peak_row['date']).strftime('%Y-%m-%d')}",
            PALETTE["amber"],
        )

    st.markdown("<div style='height: 0.7rem;'></div>", unsafe_allow_html=True)

    st.plotly_chart(plot_daily_churn_trend(churn_view, rolling_window=rolling_window), width="stretch")

    c1, c2 = st.columns([1.15, 1])
    with c1:
        st.plotly_chart(plot_entries_exits_and_stability(churn_view, rolling_window=rolling_window), width="stretch")
    with c2:
        st.plotly_chart(plot_monthly_rotation(monthly_rotation_df), width="stretch")

    t1, t2 = st.tabs(["Monthly Rotation Summary", "Highest Turnover Days & Daily Log"])
    with t1:
        m_disp = monthly_rotation_df.rename(
            columns={
                "month": "Month",
                "compared_days": "Consecutive Days",
                "avg_entries": "Avg Daily Entries",
                "avg_exits": "Avg Daily Exits",
                "avg_churn_rate_pct": "Avg Churn Rate (%)",
            }
        )
        st.dataframe(
            m_disp.style.format({"Avg Daily Entries": "{:.2f}", "Avg Daily Exits": "{:.2f}", "Avg Churn Rate (%)": "{:.2f}%"}),
            width="stretch",
            hide_index=True,
        )
    with t2:
        d_disp = churn_view.sort_values("churn_rate_pct", ascending=False).copy()
        d_disp["date"] = d_disp["date"].dt.strftime("%Y-%m-%d")
        d_disp = d_disp.rename(
            columns={
                "date": "Date",
                "entries": "New Entries",
                "exits": "Exits",
                "retained_songs": "Retained Songs",
                "churn_rate_pct": "Churn Rate (%)",
                "entry_rate_pct": "Entry Rate (%)",
                "rotation_rate_pct": "Rotation Rate (%)",
            }
        )
        st.dataframe(d_disp, width="stretch", hide_index=True)
        st.download_button(
            "Download Daily Churn Data (CSV)",
            data=d_disp.to_csv(index=False).encode("utf-8"),
            file_name="spain_top50_daily_churn.csv",
            mime="text/csv",
        )


def render_content_maturity_page(
    daily_stages_df: pd.DataFrame,
    lifecycle_df: pd.DataFrame,
) -> None:
    """Page 4: Content Maturity & Lifecycle Stages."""
    render_page_header(
        eyebrow="Phase 3 Content Maturity",
        title="Content Maturity & Lifecycle Stage Dynamics",
        subtitle=(
            "Analyze how songs transition across New Entry, Growth Phase, Peak Phase, Mature Phase, "
            "and Decline Phase—and how chart rank and popularity evolve at each stage."
        ),
    )

    render_methodology_box(
        "Phase 3 Lifecycle Stage Definitions (Evaluated in Priority Order)",
        (
            "1. <strong>New Entry</strong>: First 7 calendar days since initial chart appearance (<code>days_since_entry <= 6</code>).<br>"
            "2. <strong>Peak Phase</strong>: Charting inside the Top 10 after day 6 (<code>position <= 10</code>).<br>"
            "3. <strong>Growth Phase</strong>: Improving chart position vs. previous observation outside Top 10 (<code>rank_change < 0</code>).<br>"
            "4. <strong>Decline Phase</strong>: Worsening chart position vs. previous observation outside Top 10 (<code>rank_change > 0</code>).<br>"
            "5. <strong>Mature Phase</strong>: Holding steady at the same position outside Top 10 (<code>rank_change == 0</code>)."
        ),
    )

    stage_summary = get_stage_summary(daily_stages_df)

    # Top stage share KPI cards
    cols = st.columns(5)
    stage_color_list = [PALETTE["sky"], PALETTE["accent"], PALETTE["indigo"], PALETTE["amber"], PALETTE["coral"]]
    for idx, (_, row) in enumerate(stage_summary.iterrows()):
        with cols[idx]:
            render_kpi_card(
                str(row["lifecycle_stage"]),
                f"{row['share_pct']:.1f}%",
                f"{int(row['observations']):,} obs • Avg #{row['avg_position']:.1f}",
                stage_color_list[idx % len(stage_color_list)],
            )

    st.markdown("<div style='height: 0.7rem;'></div>", unsafe_allow_html=True)

    c1, c2 = st.columns([1, 1.25])
    with c1:
        st.plotly_chart(plot_stage_distribution(stage_summary), width="stretch")
    with c2:
        freq_choice = st.radio("Stage Trend Granularity", ["Monthly", "Weekly"], horizontal=True)
        norm_choice = st.checkbox("Normalize Stage Trends to 100% Share", value=True)
        trends_df = get_stage_trends(daily_stages_df, freq="W" if freq_choice == "Weekly" else "M")
        st.plotly_chart(plot_stage_trends(trends_df, normalized=norm_choice), width="stretch")

    st.plotly_chart(plot_stage_rank_and_popularity(stage_summary), width="stretch")

    # Stage metrics summary table
    st.markdown('<div class="section-title">Lifecycle Stage Performance Summary</div>', unsafe_allow_html=True)
    summary_disp = stage_summary.rename(
        columns={
            "lifecycle_stage": "Lifecycle Stage",
            "observations": "Song-Day Observations",
            "share_pct": "Share (%)",
            "unique_songs": "Unique Songs Reaching Stage",
            "avg_position": "Avg Rank",
            "median_position": "Median Rank",
            "avg_popularity": "Avg Popularity",
            "median_popularity": "Median Popularity",
        }
    )
    st.dataframe(
        summary_disp.style.format(
            {"Share (%)": "{:.2f}%", "Avg Rank": "{:.2f}", "Median Rank": "{:.1f}", "Avg Popularity": "{:.2f}", "Median Popularity": "{:.1f}"}
        ),
        width="stretch",
        hide_index=True,
    )

    # Interactive "Songs in Each Stage" explorer
    st.markdown('<div class="section-title">Inspect Songs by Lifecycle Stage</div>', unsafe_allow_html=True)
    col_s1, col_s2 = st.columns([1, 1])
    selected_stage = col_s1.selectbox("Select Lifecycle Stage", options=LIFECYCLE_STAGE_ORDER)
    stage_mode = col_s2.radio(
        "Match Criterion",
        ["Latest Observed Stage (Song's Current/Final State)", "All Songs That Spent Days in This Stage"],
        horizontal=True,
    )

    if stage_mode.startswith("Latest"):
        stage_songs = lifecycle_df[lifecycle_df["latest_lifecycle_stage"] == selected_stage].copy()
        st.caption(f"Showing **{len(stage_songs)}** songs whose latest observed snapshot was **{selected_stage}**.")
        st.dataframe(_format_lifecycle_display(stage_songs), width="stretch", hide_index=True)
    else:
        sub_stage = daily_stages_df[daily_stages_df["lifecycle_stage"] == selected_stage]
        agg_songs = (
            sub_stage.groupby(["song_artist_id", "song", "artist"], as_index=False)
            .agg(
                days_in_stage=("date_parsed", "nunique"),
                avg_rank_in_stage=("position", "mean"),
                best_rank_in_stage=("position", "min"),
                avg_popularity_in_stage=("popularity", "mean"),
            )
            .sort_values(["days_in_stage", "best_rank_in_stage"], ascending=[False, True])
        )
        st.caption(f"Showing **{len(agg_songs)}** unique songs that spent at least 1 day in **{selected_stage}**.")
        st.dataframe(
            agg_songs.drop(columns=["song_artist_id"]).rename(
                columns={
                    "song": "Song",
                    "artist": "Artist",
                    "days_in_stage": f"Days in {selected_stage}",
                    "avg_rank_in_stage": "Avg Rank in Stage",
                    "best_rank_in_stage": "Best Rank in Stage",
                    "avg_popularity_in_stage": "Avg Popularity in Stage",
                }
            ).style.format({"Avg Rank in Stage": "{:.1f}", "Avg Popularity in Stage": "{:.1f}"}),
            width="stretch",
            hide_index=True,
        )


def render_content_comparison_page(
    cleaned_df: pd.DataFrame,
    lifecycle_df: pd.DataFrame,
    phase_outputs,
) -> None:
    """Page 5: Content Comparison (Explicit vs. Non-Explicit & Singles vs. Albums)."""
    render_page_header(
        eyebrow="Phase 2 & 4 Segment Comparisons",
        title="Content Comparison: Explicit Maturity & Release Format",
        subtitle=(
            "Compare chart longevity, peak rank, entry-to-peak speed, and popularity patterns between "
            "explicit vs. non-explicit tracks and singles vs. album tracks."
        ),
    )

    tables = get_content_comparison_tables(cleaned_df, lifecycle_df, phase_outputs)
    exp_tbl = tables["explicit"]
    alb_tbl = tables["album"]

    tab_explicit, tab_album, tab_duration = st.tabs(
        ["Explicit vs. Non-Explicit", "Singles vs. Albums", "Duration & Lifespan Insights"]
    )

    with tab_explicit:
        non_exp_row = exp_tbl[exp_tbl["Content Type"] == "Non-Explicit"].iloc[0]
        exp_row = exp_tbl[exp_tbl["Content Type"] == "Explicit"].iloc[0]

        k1, k2, k3, k4 = st.columns(4)
        with k1:
            render_kpi_card("Non-Explicit Avg Days", f"{non_exp_row['avg_observed_days']:.2f} d", f"{int(non_exp_row['song_count'])} songs • Median {non_exp_row['median_observed_days']:.0f}d", PALETTE["primary"])
        with k2:
            render_kpi_card("Explicit Avg Days", f"{exp_row['avg_observed_days']:.2f} d", f"{int(exp_row['song_count'])} songs • Median {exp_row['median_observed_days']:.0f}d", PALETTE["coral"])
        with k3:
            render_kpi_card("Avg Peak Rank", f"#{non_exp_row['avg_best_rank']:.1f} vs #{exp_row['avg_best_rank']:.1f}", "Non-Explicit vs. Explicit", PALETTE["indigo"])
        with k4:
            render_kpi_card("Avg Popularity", f"{non_exp_row['avg_popularity']:.1f} vs {exp_row['avg_popularity']:.1f}", "Non-Explicit vs. Explicit records", PALETTE["amber"])

        st.markdown("<div style='height: 0.7rem;'></div>", unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1:
            st.plotly_chart(
                plot_group_longevity_box(
                    lifecycle_df,
                    group_col="is_explicit",
                    label_map={False: "Non-Explicit", True: "Explicit"},
                    title="Observed Playlist Days: Explicit vs. Non-Explicit",
                    color_map={"Non-Explicit": PALETTE["primary"], "Explicit": PALETTE["coral"]},
                ),
                width="stretch",
            )
        with c2:
            st.plotly_chart(
                plot_group_popularity_violin(
                    cleaned_df,
                    group_col="is_explicit",
                    label_map={False: "Non-Explicit", True: "Explicit"},
                    title="Popularity Distribution: Explicit vs. Non-Explicit",
                    color_map={"Non-Explicit": PALETTE["primary"], "Explicit": PALETTE["coral"]},
                ),
                width="stretch",
            )

        st.markdown('<div class="section-title">Explicit Content Summary Table</div>', unsafe_allow_html=True)
        exp_disp = exp_tbl[
            [
                "Content Type",
                "song_count",
                "chart_records",
                "avg_observed_days",
                "median_observed_days",
                "avg_best_rank",
                "avg_entry_to_peak_days",
                "avg_position",
                "avg_popularity",
            ]
        ].rename(
            columns={
                "song_count": "Unique Songs",
                "chart_records": "Snapshot Records",
                "avg_observed_days": "Avg Observed Days",
                "median_observed_days": "Median Observed Days",
                "avg_best_rank": "Avg Peak Rank",
                "avg_entry_to_peak_days": "Avg Time to Peak (d)",
                "avg_position": "Avg Chart Rank",
                "avg_popularity": "Avg Popularity",
            }
        )
        st.dataframe(
            exp_disp.style.format(
                {
                    "Avg Observed Days": "{:.2f}",
                    "Median Observed Days": "{:.1f}",
                    "Avg Peak Rank": "{:.2f}",
                    "Avg Time to Peak (d)": "{:.2f}",
                    "Avg Chart Rank": "{:.2f}",
                    "Avg Popularity": "{:.2f}",
                }
            ),
            width="stretch",
            hide_index=True,
        )

    with tab_album:
        single_row = alb_tbl[alb_tbl["Release Format"] == "Single"].iloc[0]
        album_row = alb_tbl[alb_tbl["Release Format"] == "Album"].iloc[0]
        ratio = single_row["avg_observed_days"] / album_row["avg_observed_days"]

        k1, k2, k3, k4 = st.columns(4)
        with k1:
            render_kpi_card("Single Avg Longevity", f"{single_row['avg_observed_days']:.2f} d", f"{int(single_row['song_count'])} songs • Median {single_row['median_observed_days']:.0f}d", PALETTE["accent"])
        with k2:
            render_kpi_card("Album Avg Longevity", f"{album_row['avg_observed_days']:.2f} d", f"{int(album_row['song_count'])} songs • Median {album_row['median_observed_days']:.0f}d", PALETTE["indigo"])
        with k3:
            render_kpi_card("Single-to-Album Ratio", f"{ratio:.2f}x", "Singles stay ~48% longer on average", PALETTE["primary"])
        with k4:
            render_kpi_card("Avg Peak Rank", f"#{single_row['avg_best_rank']:.1f} vs #{album_row['avg_best_rank']:.1f}", "Single vs. Album tracks", PALETTE["sky"])

        st.markdown("<div style='height: 0.7rem;'></div>", unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1:
            st.plotly_chart(
                plot_group_longevity_box(
                    lifecycle_df,
                    group_col="album_type",
                    label_map={"single": "Single", "album": "Album"},
                    title="Observed Playlist Days: Singles vs. Albums",
                    color_map={"Single": PALETTE["accent"], "Album": PALETTE["indigo"]},
                ),
                width="stretch",
            )
        with c2:
            st.plotly_chart(
                plot_group_popularity_violin(
                    cleaned_df,
                    group_col="album_type",
                    label_map={"single": "Single", "album": "Album"},
                    title="Popularity Distribution: Singles vs. Albums",
                    color_map={"Single": PALETTE["accent"], "Album": PALETTE["indigo"]},
                ),
                width="stretch",
            )

        st.markdown('<div class="section-title">Release Format Summary Table</div>', unsafe_allow_html=True)
        alb_disp = alb_tbl[
            [
                "Release Format",
                "song_count",
                "chart_records",
                "avg_observed_days",
                "median_observed_days",
                "avg_best_rank",
                "avg_entry_to_peak_days",
                "avg_position",
                "avg_popularity",
            ]
        ].rename(
            columns={
                "song_count": "Unique Songs",
                "chart_records": "Snapshot Records",
                "avg_observed_days": "Avg Observed Days",
                "median_observed_days": "Median Observed Days",
                "avg_best_rank": "Avg Peak Rank",
                "avg_entry_to_peak_days": "Avg Time to Peak (d)",
                "avg_position": "Avg Chart Rank",
                "avg_popularity": "Avg Popularity",
            }
        )
        st.dataframe(
            alb_disp.style.format(
                {
                    "Avg Observed Days": "{:.2f}",
                    "Median Observed Days": "{:.1f}",
                    "Avg Peak Rank": "{:.2f}",
                    "Avg Time to Peak (d)": "{:.2f}",
                    "Avg Chart Rank": "{:.2f}",
                    "Avg Popularity": "{:.2f}",
                }
            ),
            width="stretch",
            hide_index=True,
        )

    with tab_duration:
        if phase_outputs.duration_eda is not None:
            st.plotly_chart(plot_duration_band_performance(phase_outputs.duration_eda), width="stretch")
            st.dataframe(
                phase_outputs.duration_eda.rename(
                    columns={
                        "duration_band": "Duration Band",
                        "records": "Chart Records",
                        "avg_popularity": "Avg Popularity",
                        "avg_position": "Avg Chart Rank",
                    }
                ).style.format({"Avg Popularity": "{:.2f}", "Avg Chart Rank": "{:.2f}"}),
                width="stretch",
                hide_index=True,
            )
        if phase_outputs.duration_lifespan_correlation is not None:
            st.markdown("**Duration vs. Playlist Lifespan Correlation (Phase 4)**")
            st.dataframe(
                phase_outputs.duration_lifespan_correlation.style.format({"duration_vs_lifespan_correlation": "{:.4f}"}),
                width="stretch",
                hide_index=True,
            )


def render_song_explorer_page(
    daily_stages_df: pd.DataFrame,
    lifecycle_df: pd.DataFrame,
    placeholder_svg: str,
) -> None:
    """Page 6: Interactive Song Explorer."""
    render_page_header(
        eyebrow="Track-Level Deep Dive",
        title="Interactive Song Explorer",
        subtitle=(
            "Search by song or artist, filter by date window, format, explicit content, or lifecycle stage, "
            "and inspect full ranking and popularity trajectories."
        ),
    )

    min_dt = daily_stages_df["date_parsed"].min().date()
    max_dt = daily_stages_df["date_parsed"].max().date()

    with st.expander("Search & Filter Criteria", expanded=True):
        c1, c2, c3 = st.columns([1.2, 1.2, 1.4])
        song_query = c1.text_input("Song Search", placeholder="Filter by song title...")
        artist_query = c2.text_input("Artist Search", placeholder="Filter by artist name...")
        date_window = c3.date_input(
            "Date Range Filter",
            value=(min_dt, max_dt),
            min_value=min_dt,
            max_value=max_dt,
        )

        c4, c5, c6 = st.columns(3)
        album_choice = c4.selectbox("Album Type", ["All", "Single", "Album"])
        explicit_choice = c5.selectbox("Explicit Content", ["All", "Explicit", "Non-Explicit"])
        stage_choice = c6.multiselect(
            "Lifecycle Stage (Appeared in Stage)",
            options=LIFECYCLE_STAGE_ORDER,
            default=LIFECYCLE_STAGE_ORDER,
        )

    # Apply date & stage filters on daily_stages_df first to find matching songs
    hist_filtered = daily_stages_df.copy()
    if isinstance(date_window, tuple) and len(date_window) == 2:
        start_d, end_d = pd.Timestamp(date_window[0]), pd.Timestamp(date_window[1])
        hist_filtered = hist_filtered[
            (hist_filtered["date_parsed"] >= start_d) & (hist_filtered["date_parsed"] <= end_d)
        ]
    if stage_choice:
        hist_filtered = hist_filtered[hist_filtered["lifecycle_stage"].isin(stage_choice)]

    matching_ids = set(hist_filtered["song_artist_id"].unique())
    songs_pool = lifecycle_df[lifecycle_df["song_artist_id"].isin(matching_ids)].copy()

    if song_query.strip():
        sq = song_query.strip().casefold()
        songs_pool = songs_pool[songs_pool["song"].str.casefold().str.contains(sq, regex=False)]
    if artist_query.strip():
        aq = artist_query.strip().casefold()
        songs_pool = songs_pool[songs_pool["artist"].str.casefold().str.contains(aq, regex=False)]
    if album_choice != "All":
        songs_pool = songs_pool[songs_pool["album_type"] == album_choice.casefold()]
    if explicit_choice == "Explicit":
        songs_pool = songs_pool[songs_pool["is_explicit"]]
    elif explicit_choice == "Non-Explicit":
        songs_pool = songs_pool[~songs_pool["is_explicit"]]

    if songs_pool.empty:
        st.warning("No songs match the current filters. Adjust your search or date range.")
        return

    songs_pool = songs_pool.sort_values(["observed_playlist_days", "best_rank"], ascending=[False, True]).reset_index(drop=True)
    songs_pool["display_label"] = (
        songs_pool["song"]
        + " — "
        + songs_pool["artist"]
        + " (Peak #"
        + songs_pool["best_rank"].astype(str)
        + ", "
        + songs_pool["observed_playlist_days"].astype(str)
        + "d)"
    )

    selected_label = st.selectbox(
        f"Select Song to Inspect ({len(songs_pool):,} matching tracks)",
        options=songs_pool["display_label"].tolist(),
    )
    song_row = songs_pool[songs_pool["display_label"] == selected_label].iloc[0]
    selected_id = song_row["song_artist_id"]

    # Full history for selected song within selected date range (all stages for clean trajectory)
    song_history = daily_stages_df[daily_stages_df["song_artist_id"] == selected_id].copy()
    if isinstance(date_window, tuple) and len(date_window) == 2:
        start_d, end_d = pd.Timestamp(date_window[0]), pd.Timestamp(date_window[1])
        song_history = song_history[
            (song_history["date_parsed"] >= start_d) & (song_history["date_parsed"] <= end_d)
        ]
    song_history = song_history.sort_values("date_parsed")

    render_song_profile_card(song_row, placeholder_svg=placeholder_svg)

    # Song-level KPI strip
    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        render_kpi_card("Peak Position", f"#{int(song_row['best_rank'])}", f"On {pd.Timestamp(song_row['best_rank_date']).strftime('%Y-%m-%d')}", PALETTE["indigo"])
    with k2:
        render_kpi_card("Playlist Appearances", f"{int(song_row['observed_playlist_days'])} d", f"Calendar span: {int(song_row['calendar_span_days'])} d", PALETTE["primary"])
    with k3:
        render_kpi_card("Entry / Exit Dates", pd.Timestamp(song_row["entry_date"]).strftime("%Y-%m-%d"), f"Exit: {pd.Timestamp(song_row['exit_date']).strftime('%Y-%m-%d')}", PALETTE["sky"])
    with k4:
        render_kpi_card("Time to Peak", f"{int(song_row['days_between_entry_and_best_rank'])} d", f"Avg Rank: #{song_row['average_rank']:.1f}", PALETTE["accent"])
    with k5:
        render_kpi_card("Retention Stability", f"{song_row['retention_stability_index_pct']:.1f}%", f"Re-entry gaps: {int(song_row['reappearance_gaps_count'])}", PALETTE["amber"])

    st.markdown("<div style='height: 0.7rem;'></div>", unsafe_allow_html=True)

    c_chart1, c_chart2 = st.columns([1.2, 1])
    with c_chart1:
        st.plotly_chart(plot_song_rank_history(song_history, song_row["song"]), width="stretch")
    with c_chart2:
        st.plotly_chart(plot_song_popularity_history(song_history, song_row["song"]), width="stretch")

    st.markdown('<div class="section-title">Snapshot-by-Snapshot Appearance Log</div>', unsafe_allow_html=True)
    log_cols = [
        "date_parsed",
        "position",
        "popularity",
        "lifecycle_stage",
        "rank_change_vs_previous_observation",
        "days_since_entry",
        "data_quality_flag",
    ]
    avail_log = [c for c in log_cols if c in song_history.columns]
    log_disp = song_history[avail_log].sort_values("date_parsed", ascending=False).copy()
    log_disp["date_parsed"] = log_disp["date_parsed"].dt.strftime("%Y-%m-%d")
    log_disp = log_disp.rename(
        columns={
            "date_parsed": "Snapshot Date",
            "position": "Rank",
            "popularity": "Popularity",
            "lifecycle_stage": "Lifecycle Stage",
            "rank_change_vs_previous_observation": "Rank Δ vs Prev",
            "days_since_entry": "Days Since Entry",
            "data_quality_flag": "Data Quality Flag",
        }
    )
    st.dataframe(log_disp, width="stretch", hide_index=True)


def main() -> None:
    """Application entry point."""
    try:
        cleaned_df = load_cleaned_playlist()
        phase_outputs = load_phase_outputs()
    except (DataLoadError, DataValidationError) as exc:
        st.error(f"Dataset Loading Error: {exc}")
        st.info(
            "Make sure `cleaned_valid_playlist.csv` is placed inside the `data/` directory relative to `app.py`. "
            "Refer to `data/README.md` for expected schema and setup instructions."
        )
        st.stop()

    daily_stages_df = get_daily_stages(cleaned_df, phase_outputs)
    lifecycle_df = get_lifecycle_table(cleaned_df, daily_stages_df, phase_outputs)
    daily_churn_df = get_daily_churn(cleaned_df, phase_outputs)
    monthly_rotation_df = get_monthly_rotation(daily_churn_df, phase_outputs)
    recon_info = get_reconstruction_summary(cleaned_df)
    placeholder_svg = load_placeholder_svg()

    with st.sidebar:
        st.markdown(
            """
            <div class="sidebar-brand">
                <div class="sidebar-brand-title">Spain Top 50 Analytics</div>
                <div class="sidebar-brand-sub">Release Lifecycle &amp; Playlist Rotation</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        page = st.radio(
            "Navigation",
            options=[
                "Executive Overview",
                "Song Lifecycle Analysis",
                "Playlist Rotation & Churn",
                "Content Maturity",
                "Content Comparison",
                "Song Explorer",
            ],
            label_visibility="collapsed",
        )

        st.divider()
        st.markdown("**Dataset Health**")
        st.caption(
            f"• **{cleaned_df['date_parsed'].nunique():,}** snapshots ({cleaned_df['date_parsed'].min().strftime('%b %Y')} – {cleaned_df['date_parsed'].max().strftime('%b %Y')})\n"
            f"• **{lifecycle_df['song_artist_id'].nunique():,}** unique song-artist tracks\n"
            f"• **{len(cleaned_df):,}** chart records"
        )
        if recon_info["has_reconstructed"]:
            st.warning(
                f"Includes {recon_info['record_count']} reconstructed records on {', '.join(recon_info['dates'])}."
            )

    if page == "Executive Overview":
        render_executive_overview(cleaned_df, lifecycle_df, daily_churn_df, phase_outputs, recon_info)
    elif page == "Song Lifecycle Analysis":
        render_song_lifecycle_page(lifecycle_df)
    elif page == "Playlist Rotation & Churn":
        render_rotation_churn_page(daily_churn_df, monthly_rotation_df)
    elif page == "Content Maturity":
        render_content_maturity_page(daily_stages_df, lifecycle_df)
    elif page == "Content Comparison":
        render_content_comparison_page(cleaned_df, lifecycle_df, phase_outputs)
    elif page == "Song Explorer":
        render_song_explorer_page(daily_stages_df, lifecycle_df, placeholder_svg)


if __name__ == "__main__":
    main()
