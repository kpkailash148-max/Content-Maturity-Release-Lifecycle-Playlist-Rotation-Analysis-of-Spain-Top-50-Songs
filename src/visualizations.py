"""Interactive Plotly chart builders for all six dashboard pages."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from src.data_processing import LIFECYCLE_STAGE_ORDER
from src.styles import PALETTE, STAGE_COLORS


def _apply_layout(
    fig: go.Figure,
    title: str,
    height: int = 390,
    xaxis_title: str | None = None,
    yaxis_title: str | None = None,
    showlegend: bool = True,
    hovermode: str = "closest",
) -> go.Figure:
    """Apply consistent typography, margins, gridlines, and hover styles."""
    fig.update_layout(
        template="plotly_white",
        title={"text": title, "font": {"size": 15, "color": PALETTE["slate_900"]}, "x": 0.01},
        height=height,
        margin=dict(l=18, r=18, t=50, b=24),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#FFFFFF",
        font={"family": "Inter, -apple-system, BlinkMacSystemFont, sans-serif", "color": PALETTE["slate_700"], "size": 12},
        showlegend=showlegend,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1.0,
            bgcolor="rgba(255,255,255,0.8)",
        ),
        hovermode=hovermode,
    )
    fig.update_xaxes(
        title_text=xaxis_title,
        showgrid=True,
        gridcolor="#F1F5F9",
        linecolor="#CBD5E1",
        zeroline=False,
    )
    fig.update_yaxes(
        title_text=yaxis_title,
        showgrid=True,
        gridcolor="#F1F5F9",
        linecolor="#CBD5E1",
        zeroline=False,
    )
    return fig


def plot_top_songs_bar(
    lifecycle_df: pd.DataFrame,
    metric_col: str = "observed_playlist_days",
    title: str = "Top 15 Songs by Observed Playlist Longevity",
    top_n: int = 15,
) -> go.Figure:
    """Horizontal bar chart of top-performing songs."""
    top_df = lifecycle_df.nlargest(top_n, metric_col).copy()
    top_df["label"] = top_df["song"] + " — " + top_df["artist"]
    top_df = top_df.sort_values(metric_col, ascending=True)

    fig = px.bar(
        top_df,
        x=metric_col,
        y="label",
        orientation="h",
        color="best_rank",
        color_continuous_scale="Teal_r",
        hover_data={
            "song": True,
            "artist": True,
            "observed_playlist_days": True,
            "calendar_span_days": True,
            "best_rank": True,
            "average_popularity": ":.1f",
            "label": False,
        },
    )
    fig.update_coloraxes(colorbar_title="Best Rank", reversescale=False)
    return _apply_layout(
        fig,
        title=title,
        height=max(360, top_n * 27),
        xaxis_title="Observed Playlist Days" if metric_col == "observed_playlist_days" else metric_col,
        yaxis_title="",
        showlegend=False,
    )


def plot_top_artists_bar(top_artists_df: pd.DataFrame) -> go.Figure:
    """Horizontal bar chart of most frequently appearing artists."""
    df = top_artists_df.sort_values("total_appearances", ascending=True).copy()
    fig = px.bar(
        df,
        x="total_appearances",
        y="artist",
        orientation="h",
        color="unique_songs",
        color_continuous_scale="Viridis",
        hover_data={
            "total_appearances": True,
            "unique_songs": True,
            "best_rank": True,
            "avg_rank": ":.1f",
            "avg_song_longevity": ":.1f",
        },
    )
    fig.update_coloraxes(colorbar_title="Unique Songs")
    return _apply_layout(
        fig,
        title="Most Frequently Appearing Artists (Total Chart Appearances)",
        height=max(360, len(df) * 27),
        xaxis_title="Total Snapshot Appearances",
        yaxis_title="",
        showlegend=False,
    )


def plot_daily_popularity_trend(cleaned_df: pd.DataFrame) -> go.Figure:
    """Daily mean popularity over time with a transparent marker on 2025-03-01."""
    daily = (
        cleaned_df.groupby("date_parsed", as_index=False)
        .agg(
            avg_popularity=("popularity", "mean"),
            explicit_share_pct=("is_explicit", lambda s: s.mean() * 100.0),
            is_reconstructed=("is_reconstructed", "any"),
        )
        .sort_values("date_parsed")
    )
    daily["rolling_pop"] = daily["avg_popularity"].rolling(14, min_periods=1).mean()

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=daily["date_parsed"],
            y=daily["avg_popularity"],
            mode="lines",
            name="Daily Mean Popularity",
            line=dict(color="rgba(15, 118, 110, 0.30)", width=1.4),
            hovertemplate="Date: %{x|%Y-%m-%d}<br>Daily Mean: %{y:.2f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=daily["date_parsed"],
            y=daily["rolling_pop"],
            mode="lines",
            name="14-Day Rolling Mean",
            line=dict(color=PALETTE["primary"], width=2.5),
            hovertemplate="Date: %{x|%Y-%m-%d}<br>14-Day Avg: %{y:.2f}<extra></extra>",
        )
    )
    recon = daily[daily["is_reconstructed"]]
    if not recon.empty:
        fig.add_trace(
            go.Scatter(
                x=recon["date_parsed"],
                y=recon["avg_popularity"],
                mode="markers",
                name="Reconstructed Snapshot (2025-03-01)",
                marker=dict(color=PALETTE["amber"], size=10, symbol="diamond", line=dict(color="#78350F", width=1)),
                hovertemplate="Date: %{x|%Y-%m-%d} (Reconstructed)<br>Mean Popularity: %{y:.2f}<extra></extra>",
            )
        )
    return _apply_layout(
        fig,
        title="Average Playlist Popularity Score Over Time",
        height=370,
        xaxis_title="Snapshot Date",
        yaxis_title="Average Popularity (0–100)",
        hovermode="x unified",
    )


def plot_lifecycle_timeline(lifecycle_subset: pd.DataFrame, max_songs: int = 25) -> go.Figure:
    """Timeline / Gantt span from entry_date to exit_date colored by latest lifecycle stage."""
    df = lifecycle_subset.head(max_songs).copy()
    df["label"] = df["song"] + " — " + df["artist"]
    df = df.iloc[::-1].reset_index(drop=True)

    fig = go.Figure()
    for stage in LIFECYCLE_STAGE_ORDER:
        sub = df[df["latest_lifecycle_stage"] == stage]
        if sub.empty:
            continue
        color = STAGE_COLORS.get(stage, PALETTE["primary"])
        for _, row in sub.iterrows():
            fig.add_trace(
                go.Scatter(
                    x=[row["entry_date"], row["exit_date"]],
                    y=[row["label"], row["label"]],
                    mode="lines+markers",
                    name=stage,
                    legendgroup=stage,
                    showlegend=False,
                    line=dict(color=color, width=6),
                    marker=dict(size=7, color=color),
                    hovertemplate=(
                        f"<b>{row['song']}</b> — {row['artist']}<br>"
                        f"Entry: {pd.Timestamp(row['entry_date']).strftime('%Y-%m-%d')}<br>"
                        f"Exit: {pd.Timestamp(row['exit_date']).strftime('%Y-%m-%d')}<br>"
                        f"Observed Days: {int(row['observed_playlist_days'])} / Span: {int(row['calendar_span_days'])}d<br>"
                        f"Best Rank: #{int(row['best_rank'])} | Stage: {stage}<extra></extra>"
                    ),
                )
            )
    # Legend entries once per present stage
    for stage in LIFECYCLE_STAGE_ORDER:
        if (df["latest_lifecycle_stage"] == stage).any():
            fig.add_trace(
                go.Scatter(
                    x=[None],
                    y=[None],
                    mode="lines",
                    name=stage,
                    line=dict(color=STAGE_COLORS.get(stage, PALETTE["primary"]), width=6),
                )
            )
    return _apply_layout(
        fig,
        title=f"Song Lifecycle Timeline (Entry to Exit Calendar Span — Top {len(df)} Shown)",
        height=max(400, len(df) * 24 + 80),
        xaxis_title="Calendar Date",
        yaxis_title="",
    )


def plot_distribution_histogram(
    df: pd.DataFrame,
    col: str,
    title: str,
    xaxis_title: str,
    color: str = "#0F766E",
    nbins: int = 35,
) -> go.Figure:
    """Histogram with mean and median vertical reference lines."""
    fig = px.histogram(df, x=col, nbins=nbins, marginal="box", color_discrete_sequence=[color])
    mean_val = float(df[col].mean()) if len(df) else 0.0
    median_val = float(df[col].median()) if len(df) else 0.0
    fig.add_vline(
        x=mean_val,
        line_dash="dash",
        line_color=PALETTE["indigo"],
        annotation_text=f"Mean: {mean_val:.1f}",
        annotation_position="top right",
    )
    fig.add_vline(
        x=median_val,
        line_dash="dot",
        line_color=PALETTE["amber"],
        annotation_text=f"Median: {median_val:.1f}",
        annotation_position="top left",
    )
    return _apply_layout(fig, title=title, height=360, xaxis_title=xaxis_title, yaxis_title="Number of Songs", showlegend=False)


def plot_best_peak_positions(lifecycle_df: pd.DataFrame, top_n: int = 15) -> go.Figure:
    """Bar chart of songs achieving #1 (or top peak ranks) ordered by longevity and average rank."""
    top_peak = lifecycle_df.sort_values(
        ["best_rank", "observed_playlist_days", "average_rank"],
        ascending=[True, False, True],
    ).head(top_n).copy()
    top_peak["label"] = top_peak["song"] + " — " + top_peak["artist"]
    top_peak = top_peak.iloc[::-1]

    fig = px.bar(
        top_peak,
        x="observed_playlist_days",
        y="label",
        orientation="h",
        color="average_rank",
        color_continuous_scale="Emerald_r" if hasattr(px.colors.sequential, "Emerald_r") else "Teal_r",
        text=top_peak["best_rank"].apply(lambda r: f"Peak #{int(r)}"),
        hover_data={
            "best_rank": True,
            "observed_playlist_days": True,
            "average_rank": ":.1f",
            "days_between_entry_and_best_rank": True,
            "label": False,
        },
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_coloraxes(colorbar_title="Avg Rank")
    return _apply_layout(
        fig,
        title=f"Best Peak Positions (Top {len(top_peak)} Songs by Peak Rank & Longevity)",
        height=max(380, len(top_peak) * 26),
        xaxis_title="Observed Playlist Days",
        yaxis_title="",
        showlegend=False,
    )


def plot_daily_churn_trend(daily_churn_df: pd.DataFrame, rolling_window: int = 7) -> go.Figure:
    """Daily churn rate with configurable rolling average."""
    df = daily_churn_df.sort_values("date").copy()
    df["rolling_churn"] = df["churn_rate_pct"].rolling(rolling_window, min_periods=1).mean()

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=df["date"],
            y=df["churn_rate_pct"],
            name="Daily Churn Rate (%)",
            marker_color="rgba(148, 163, 184, 0.45)",
            hovertemplate="Date: %{x|%Y-%m-%d}<br>Churn: %{y:.1f}%<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=df["date"],
            y=df["rolling_churn"],
            mode="lines",
            name=f"{rolling_window}-Day Rolling Average",
            line=dict(color=PALETTE["coral"], width=2.4),
            hovertemplate=f"Date: %{{x|%Y-%m-%d}}<br>{rolling_window}D Avg: %{{y:.2f}}%<extra></extra>",
        )
    )
    return _apply_layout(
        fig,
        title=f"Daily Playlist Churn Rate & {rolling_window}-Day Rolling Trend",
        height=390,
        xaxis_title="Date (Consecutive Snapshot Comparisons)",
        yaxis_title="Churn Rate (%)",
        hovermode="x unified",
    )


def plot_entries_exits_and_stability(daily_churn_df: pd.DataFrame, rolling_window: int = 7) -> go.Figure:
    """Dual-panel chart showing daily entries/exits and retained songs stability."""
    df = daily_churn_df.sort_values("date").copy()
    df["entries_roll"] = df["entries"].rolling(rolling_window, min_periods=1).mean()
    df["retained_roll"] = df["retained_songs"].rolling(rolling_window, min_periods=1).mean()

    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.12,
        subplot_titles=(
            f"Daily Entries & Exits ({rolling_window}-Day Rolling Average)",
            "Retained Songs per Snapshot (Out of 50)",
        ),
    )
    fig.add_trace(
        go.Scatter(
            x=df["date"],
            y=df["entries_roll"],
            mode="lines",
            name="Rolling Entries / Exits",
            line=dict(color=PALETTE["accent"], width=2.2),
            fill="tozeroy",
            fillcolor="rgba(16, 185, 129, 0.14)",
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=df["date"],
            y=df["retained_songs"],
            mode="lines",
            name="Daily Retained Songs",
            line=dict(color="rgba(79, 70, 229, 0.30)", width=1.2),
        ),
        row=2,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=df["date"],
            y=df["retained_roll"],
            mode="lines",
            name=f"{rolling_window}D Rolling Retained",
            line=dict(color=PALETTE["indigo"], width=2.4),
        ),
        row=2,
        col=1,
    )
    fig.update_yaxes(title_text="Songs / Day", row=1, col=1)
    fig.update_yaxes(title_text="Retained Songs", range=[0, 52], row=2, col=1)
    return _apply_layout(fig, title="Playlist Turnover & Stability Over Time", height=520, hovermode="x unified")


def plot_monthly_rotation(monthly_df: pd.DataFrame) -> go.Figure:
    """Monthly bar + line chart showing average churn rate and average daily entries/exits."""
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=monthly_df["month"],
            y=monthly_df["avg_churn_rate_pct"],
            name="Avg Churn Rate (%)",
            marker_color=PALETTE["primary"],
            hovertemplate="Month: %{x}<br>Avg Churn: %{y:.2f}%<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=monthly_df["month"],
            y=monthly_df["avg_entries"],
            name="Avg Daily Entries / Exits",
            mode="lines+markers",
            line=dict(color=PALETTE["amber"], width=2.4),
            marker=dict(size=7),
            hovertemplate="Month: %{x}<br>Avg Daily Turnover: %{y:.2f} songs<extra></extra>",
        ),
        secondary_y=True,
    )
    fig.update_yaxes(title_text="Average Churn Rate (%)", secondary_y=False)
    fig.update_yaxes(title_text="Average Daily Entries / Exits", secondary_y=True)
    return _apply_layout(fig, title="Monthly Playlist Rotation & Churn Rate", height=390, xaxis_title="Month", hovermode="x unified")


def plot_stage_distribution(stage_summary_df: pd.DataFrame) -> go.Figure:
    """Horizontal bar chart of lifecycle stage observations and percentage share."""
    df = stage_summary_df.copy()
    df["label"] = df["lifecycle_stage"].astype(str)
    colors = [STAGE_COLORS.get(s, PALETTE["primary"]) for s in df["label"]]

    fig = go.Figure(
        go.Bar(
            x=df["observations"],
            y=df["label"],
            orientation="h",
            marker_color=colors,
            text=[f"{int(o):,} ({s:.1f}%)" for o, s in zip(df["observations"], df["share_pct"])],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{y}<br>Observations: %{x:,}<br>Share: %{text}<extra></extra>",
        )
    )
    fig.update_yaxes(autorange="reversed")
    return _apply_layout(
        fig,
        title="Song-Day Observations by Lifecycle Stage",
        height=350,
        xaxis_title="Song-Day Observations",
        yaxis_title="",
        showlegend=False,
    )


def plot_stage_trends(stage_trends_df: pd.DataFrame, normalized: bool = True) -> go.Figure:
    """Stacked area chart of lifecycle stage evolution over time."""
    y_col = "share_pct" if normalized else "observations"
    fig = px.area(
        stage_trends_df,
        x="period",
        y=y_col,
        color="lifecycle_stage",
        category_orders={"lifecycle_stage": LIFECYCLE_STAGE_ORDER},
        color_discrete_map=STAGE_COLORS,
    )
    return _apply_layout(
        fig,
        title="Lifecycle Stage Composition Over Time" + (" (% Share)" if normalized else " (Count)"),
        height=390,
        xaxis_title="Period",
        yaxis_title="Share of Observations (%)" if normalized else "Song-Day Observations",
        hovermode="x unified",
    )


def plot_stage_rank_and_popularity(stage_summary_df: pd.DataFrame) -> go.Figure:
    """Grouped bar subplots comparing average rank and average popularity across stages."""
    df = stage_summary_df.copy()
    stages = df["lifecycle_stage"].astype(str).tolist()
    colors = [STAGE_COLORS.get(s, PALETTE["primary"]) for s in stages]

    fig = make_subplots(
        rows=1,
        cols=2,
        subplot_titles=("Average Chart Position (Lower is Better)", "Average Popularity Score (0–100)"),
    )
    fig.add_trace(
        go.Bar(
            x=stages,
            y=df["avg_position"],
            marker_color=colors,
            text=[f"#{v:.1f}" for v in df["avg_position"]],
            textposition="outside",
            showlegend=False,
            hovertemplate="%{x}<br>Avg Position: #%{y:.2f}<extra></extra>",
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Bar(
            x=stages,
            y=df["avg_popularity"],
            marker_color=colors,
            text=[f"{v:.1f}" for v in df["avg_popularity"]],
            textposition="outside",
            showlegend=False,
            hovertemplate="%{x}<br>Avg Popularity: %{y:.2f}<extra></extra>",
        ),
        row=1,
        col=2,
    )
    fig.update_yaxes(title_text="Average Position", autorange="reversed", row=1, col=1)
    fig.update_yaxes(title_text="Average Popularity", range=[0, 100], row=1, col=2)
    return _apply_layout(fig, title="Average Ranking & Popularity by Lifecycle Stage", height=390)


def plot_group_longevity_box(
    lifecycle_df: pd.DataFrame,
    group_col: str,
    label_map: dict[Any, str],
    title: str,
    color_map: dict[str, str],
) -> go.Figure:
    """Box + jitter plot comparing observed playlist days across groups."""
    df = lifecycle_df.copy()
    df["Group"] = df[group_col].map(label_map).fillna(df[group_col].astype(str))
    fig = px.box(
        df,
        x="Group",
        y="observed_playlist_days",
        color="Group",
        points="outliers",
        color_discrete_map=color_map,
        hover_data=["song", "artist", "best_rank"],
    )
    return _apply_layout(
        fig,
        title=title,
        height=380,
        xaxis_title="",
        yaxis_title="Observed Playlist Days",
        showlegend=False,
    )


def plot_group_popularity_violin(
    cleaned_df: pd.DataFrame,
    group_col: str,
    label_map: dict[Any, str],
    title: str,
    color_map: dict[str, str],
) -> go.Figure:
    """Violin + box summary of popularity scores across content groups."""
    df = cleaned_df.copy()
    df["Group"] = df[group_col].map(label_map).fillna(df[group_col].astype(str))
    fig = px.violin(
        df,
        x="Group",
        y="popularity",
        color="Group",
        box=True,
        points=False,
        color_discrete_map=color_map,
    )
    return _apply_layout(
        fig,
        title=title,
        height=380,
        xaxis_title="",
        yaxis_title="Popularity Score",
        showlegend=False,
    )


def plot_duration_band_performance(duration_eda_df: pd.DataFrame) -> go.Figure:
    """Bar + line chart of popularity and average chart rank across song duration bands."""
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=duration_eda_df["duration_band"],
            y=duration_eda_df["records"],
            name="Chart Records",
            marker_color="rgba(15, 118, 110, 0.25)",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=duration_eda_df["duration_band"],
            y=duration_eda_df["avg_popularity"],
            name="Avg Popularity",
            mode="lines+markers",
            line=dict(color=PALETTE["indigo"], width=2.5),
            marker=dict(size=8),
        ),
        secondary_y=True,
    )
    fig.update_yaxes(title_text="Snapshot Records", secondary_y=False)
    fig.update_yaxes(title_text="Average Popularity", secondary_y=True)
    return _apply_layout(fig, title="Track Duration Bands: Volume & Popularity", height=360, xaxis_title="Duration Band")


def plot_song_rank_history(song_history_df: pd.DataFrame, song_title: str) -> go.Figure:
    """Inverted chart ranking history colored by lifecycle stage with reconstruction callout."""
    df = song_history_df.sort_values("date_parsed").copy()
    fig = go.Figure()

    # Connecting trajectory line
    fig.add_trace(
        go.Scatter(
            x=df["date_parsed"],
            y=df["position"],
            mode="lines",
            name="Rank Trajectory",
            line=dict(color="#94A3B8", width=1.8),
            hoverinfo="skip",
        )
    )

    for stage in LIFECYCLE_STAGE_ORDER:
        sub = df[df["lifecycle_stage"] == stage]
        if sub.empty:
            continue
        fig.add_trace(
            go.Scatter(
                x=sub["date_parsed"],
                y=sub["position"],
                mode="markers",
                name=stage,
                marker=dict(
                    color=STAGE_COLORS.get(stage, PALETTE["primary"]),
                    size=8,
                    line=dict(color="#FFFFFF", width=0.8),
                ),
                customdata=np.stack([sub["popularity"], sub["data_quality_flag"]], axis=-1),
                hovertemplate=(
                    "Date: %{x|%Y-%m-%d}<br>"
                    "Rank: #%{y}<br>"
                    f"Stage: {stage}<br>"
                    "Popularity: %{customdata[0]:.0f}<br>"
                    "Quality: %{customdata[1]}<extra></extra>"
                ),
            )
        )

    recon = df[df["is_reconstructed"]]
    if not recon.empty:
        fig.add_trace(
            go.Scatter(
                x=recon["date_parsed"],
                y=recon["position"],
                mode="markers",
                name="Reconstructed (2025-03-01)",
                marker=dict(color="rgba(0,0,0,0)", size=14, symbol="diamond", line=dict(color=PALETTE["amber"], width=2.5)),
                hovertemplate="Date: %{x|%Y-%m-%d} (Reconstructed)<br>Assigned Rank: #%{y}<extra></extra>",
            )
        )

    fig.update_yaxes(title_text="Chart Position (#1 at Top)", autorange="reversed", range=[51, 0])
    return _apply_layout(
        fig,
        title=f"Chart Ranking History — {song_title}",
        height=390,
        xaxis_title="Snapshot Date",
        hovermode="closest",
    )


def plot_song_popularity_history(song_history_df: pd.DataFrame, song_title: str) -> go.Figure:
    """Area/line chart of a selected song's Spotify popularity score over time."""
    df = song_history_df.sort_values("date_parsed").copy()
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df["date_parsed"],
            y=df["popularity"],
            mode="lines+markers",
            name="Popularity",
            line=dict(color=PALETTE["primary"], width=2.4),
            fill="tozeroy",
            fillcolor="rgba(15, 118, 110, 0.12)",
            marker=dict(size=5),
            hovertemplate="Date: %{x|%Y-%m-%d}<br>Popularity: %{y:.0f}<extra></extra>",
        )
    )
    return _apply_layout(
        fig,
        title=f"Popularity Trajectory — {song_title}",
        height=340,
        xaxis_title="Snapshot Date",
        yaxis_title="Popularity Score (0–100)",
        showlegend=False,
        hovermode="x unified",
    )
