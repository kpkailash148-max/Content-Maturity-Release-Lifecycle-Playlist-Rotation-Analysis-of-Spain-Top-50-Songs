# Content Maturity, Release Lifecycle & Playlist Rotation Analysis of Spain Top 50 Songs

An end-to-end music analytics project and interactive **Streamlit** dashboard analyzing historical daily snapshots of the **Spain Top 50** playlist from **May 2024 to November 2025**.

---

## Project Overview

Streaming charts are fast-moving ecosystems where viral singles, full-length album drops, explicit releases, and catalog hits compete for 50 daily positions. This repository packages the complete Phase 1–5 analytical pipeline together with a 6-page interactive Streamlit dashboard designed for A&R, release strategy, and playlist lifecycle analysis.

## Business Problem

Labels, A&R teams, playlist curators, and artist managers need quantitative answers to key release-strategy questions:

- How long do songs typically survive inside Spain's Top 50, and how quickly do they peak?
- How much daily and monthly turnover ("churn") occurs on the playlist?
- Do **singles** sustain longer chart runs than **album tracks**?
- How do **explicit** vs. **non-explicit** tracks differ in longevity, rank, and popularity?
- How do songs progress through maturity stages from debut to decline?

## Objectives

1. **Validate & Audit Chart Data**: Enforce 50-song daily snapshot integrity, remove exact duplicates, preserve missing-date gaps transparently, and audit reconstructed anomaly records (`2025-03-01`).
2. **Model Song Lifecycles**: Track observed playlist days, inclusive calendar span, entry-to-peak time, reappearance gaps, and retention stability per unique song-artist pair.
3. **Quantify Playlist Rotation**: Measure consecutive-day entries, exits, churn rate, and monthly rotation cycles.
4. **Evaluate Content Maturity & Segments**: Compare lifecycle stages (`New Entry`, `Growth Phase`, `Peak Phase`, `Mature Phase`, `Decline Phase`), explicit vs. non-explicit tracks, and singles vs. album releases.
5. **Deliver a Production-Ready Interactive App**: Provide a modular, tested Streamlit application compatible with local execution and Streamlit Community Cloud.

---

## Dataset Description

- **Primary File**: `data/cleaned_valid_playlist.csv`
- **Coverage**: `2024-05-18` to `2025-11-27` (**555** observed snapshot dates; **4** calendar dates had no source snapshot and remain un-fabricated)
- **Volume**: **27,750** validated records (50 unique positions per snapshot)
- **Catalog Scope**: **575** unique song-artist combinations across **306** unique artists
- **Fields**: `date`, `position`, `song`, `artist`, `popularity`, `duration_ms`, `duration_min`, `album_type`, `total_tracks`, `is_explicit`, `album_cover_url`, `song_artist_id`, `data_quality_flag`, `is_reconstructed`

---

## Data-Cleaning Methodology (Phase 1)

Verified metrics from `outputs/phase1_validation_summary.csv`:

| Validation Check | Result | Explanation |
| --- | ---: | --- |
| Original rows | 27,800 | Source file rows |
| Exact duplicate rows removed | 15 | Exact row duplicates removed |
| Rows after exact deduplication | 27,785 | Before anomaly repair |
| Dates in source | 555 | Distinct observed dates |
| Normal valid dates | 554 | 50 rows, 50 ranks, 50 unique songs |
| Reconstructed anomalous dates | 1 | `2025-03-01` rebuilt using adjacent-day rank consistency |
| Final clean records | 27,750 | 50 records per included snapshot |
| Dates failing final validation | 0 | Verified zero rank/song conflicts |
| Missing calendar dates | 4 | No snapshot in source; left missing |
| Missing values in core fields | 0 | After cleaning |

### 1 March 2025 Reconstruction Audit

- The source snapshot on `2025-03-01` contained 100 rows from overlapping pulls (85 distinct position-song pairs across 51 song-artist combinations).
- A one-to-one minimum-cost linear sum assignment (`scipy.optimize.linear_sum_assignment` in `scripts/run_phase1_to_5_pipeline.py`) selected 50 unique songs for ranks 1–50 by minimizing distance to the midpoint rank of the nearest valid preceding and following snapshots (with a small penalty if present on only one side).
- All 50 reconstructed records preserve `is_reconstructed = True` and `data_quality_flag = reconstructed_neighbor_rank_assignment`. All 50 selected rows plus the single unselected candidate (`Tacos Gucci` by `Anuel AA`) are recorded in `outputs/phase1_march_1_reconstruction_audit.csv`.

---

## Analysis Methodology (Phases 2–4)

- **Song Identity**: Normalized `song` + `artist` strings (trimmed, casefolded), since no native track ID is supplied.
- **Observed Days vs. Calendar Span**: `observed_playlist_days` counts actual appearances in valid snapshots rather than assuming uninterrupted presence across missing snapshots or chart re-entries.
- **Phase 3 Lifecycle Stages** (evaluated in priority order per song-day):
  1. `New Entry`: `days_since_entry <= 6`
  2. `Peak Phase`: `position <= 10` (after day 6)
  3. `Growth Phase`: `rank_change_vs_previous_observation < 0`
  4. `Decline Phase`: `rank_change_vs_previous_observation > 0`
  5. `Mature Phase`: Unchanged rank outside Top 10
- **Phase 4 Consecutive-Day Churn**: Evaluated strictly across consecutive calendar days (`date[t] - date[t-1] == 1 day`), yielding 550 daily comparisons without fabricating missing dates.

---

## KPI Definitions (Phase 4)

| KPI | Observed Value | Definition |
| --- | ---: | --- |
| **Average Days on Playlist** | **48.26 days** | Mean valid daily snapshots in which a song appears |
| **Entry-to-Peak Time** | **9.49 days** | Mean calendar days from first appearance to best observed rank |
| **Playlist Churn Rate** | **3.44%** | Average daily exits / 50, across consecutive calendar dates only |
| **Retention Stability Index** | **91.72%** | Mean per-song `observed_playlist_days / calendar_span_days × 100` |
| **Average Daily Entries** | **1.72 songs/day** | Mean new songs entering on consecutive-day comparisons |
| **Average Daily Exits** | **1.72 songs/day** | Mean songs leaving on consecutive-day comparisons |
| **Explicit Lifecycle Score** | **45.94 days** | Mean observed playlist days for explicit tracks (254 songs) |
| **Non-Explicit Lifecycle Score** | **50.10 days** | Mean observed playlist days for non-explicit tracks (321 songs) |
| **Single Average Longevity** | **58.13 days** | Mean observed playlist days for singles (275 songs) |
| **Album Average Longevity** | **39.21 days** | Mean observed playlist days for album tracks (300 songs) |
| **Single-to-Album Longevity Ratio** | **1.48x** | Single average longevity divided by album average longevity |

---

## Dashboard Architecture & Pages

| Page | Core Capabilities |
| --- | --- |
| **1. Executive Overview** | Core Phase 4 KPI cards, dataset context strip, transparent reconstruction banner & audit inspector, top songs, most frequent artists, and popularity trajectory |
| **2. Song Lifecycle Analysis** | Interactive search/filter controls, entry-to-exit timeline, observed-days & entry-to-peak distributions, longevity & peak-rank leaderboards, and CSV export |
| **3. Playlist Rotation & Churn** | Churn formula callout, configurable rolling turnover & stability charts, monthly rotation combo chart, and high-churn date log |
| **4. Content Maturity** | Stage distribution, monthly/weekly composition trends, average rank & popularity by stage, and stage-level track inspector |
| **5. Content Comparison** | Explicit vs. Non-Explicit and Single vs. Album longevity box plots, popularity violin plots, summary tables, and duration-band insights |
| **6. Song Explorer** | Multi-criteria search (song, artist, date range, album type, explicit flag, stage), safe album artwork card with SVG fallback, inverted ranking trajectory, and snapshot log |

---

## Project Structure

```text
spain-top50-analysis/
├── .streamlit/
│   └── config.toml
├── assets/
│   ├── album_placeholder.svg
│   └── screenshots/
├── data/
│   ├── README.md
│   └── cleaned_valid_playlist.csv
├── outputs/
│   ├── phase1_march_1_reconstruction_audit.csv
│   ├── phase1_validation_summary.csv
│   ├── phase2_album_type_eda.csv
│   ├── phase2_daily_trends.csv
│   ├── phase2_duration_eda.csv
│   ├── phase2_eda_overview.json
│   ├── phase2_explicit_eda.csv
│   ├── phase3_song_daily_stages.csv
│   ├── phase3_song_lifecycle.csv
│   ├── phase4_album_lifecycle_comparison.csv
│   ├── phase4_daily_churn.csv
│   ├── phase4_duration_lifespan_correlation.csv
│   ├── phase4_explicit_lifecycle_comparison.csv
│   ├── phase4_kpi_summary.csv
│   ├── phase4_monthly_rotation.csv
│   └── phase5_findings_and_methodology.json
├── scripts/
│   └── run_phase1_to_5_pipeline.py
├── src/
│   ├── __init__.py
│   ├── calculations.py
│   ├── data_loader.py
│   ├── data_processing.py
│   ├── styles.py
│   └── visualizations.py
├── tests/
│   ├── __init__.py
│   └── test_analytics.py
├── .gitignore
├── LICENSE
├── README.md
├── app.py
└── requirements.txt
```

---

## Installation, Testing & Running Locally

```bash
# 1. Clone the repository
git clone https://github.com/your-username/spain-top50-analysis.git
cd spain-top50-analysis

# 2. Create and activate a virtual environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run automated unit & integration tests
python -m unittest discover -s tests -v

# 5. Launch the Streamlit dashboard
python -m streamlit run app.py
```

### Re-running the Phase 1–5 Cleaning & Reconstruction Pipeline

To regenerate `data/cleaned_valid_playlist.csv` and Phase 1 validation/audit outputs from the raw source CSV (requires `scipy` in addition to `requirements.txt`):

```bash
python scripts/run_phase1_to_5_pipeline.py --input path/to/Atlantic_Spain_original.csv
```

---

## Key Findings & Strategic Recommendations

### Key Findings (From Phase 1–5 Outputs)

- **Singles Outlast Album Tracks by 1.48x**: Singles average **58.13** observed days (median **25.0**, avg peak **#20.97**) vs. **39.21** days for album tracks (median **7.0**, avg peak **#22.55**), reflecting rapid album-release chart surges followed by quick drop-offs for non-focus cuts.
- **Non-Explicit Tracks Show Longer Average Lifespan**: Non-explicit songs average **50.10** observed days (321 songs) vs. **45.94** days for explicit songs (254 songs), while explicit records post slightly higher mean popularity (**82.44** vs. **80.16**) and better mean rank (**#24.73** vs. **#26.05**).
- **Low Baseline Churn with Release-Cycle Spikes**: Mean daily churn is **3.44%** (**1.72** entries/exits per consecutive day), ranging from **1.93%** in February 2025 up to **5.33%** in April 2025 and **6.74%** in November 2025.
- **Stage Composition**: Across 27,750 song-day observations, `Decline Phase` accounts for **7,869** (28.36%), `Growth Phase` **6,069** (21.87%), `Mature Phase` **5,889** (21.22%), `Peak Phase` **5,002** (18.03%), and `New Entry` **2,921** (10.53%).
- **Longest-Lived Tracks**: *La Bachata* by Manuel Turizo (**538** days, peak #11), *Columbia* by Quevedo (**463** days, peak #1), *VAGABUNDO* by Sebastian Yatra & Manuel Turizo & Beéle (**385** days, peak #3), *LA FALDA* by Myke Towers (**359** days, peak #1), and *LUNA* by Feid (**357** days, peak #2).
- **Track Duration Has Minimal Lifespan Correlation**: Duration vs. observed playlist days shows near-zero correlation (Pearson `r = 0.015`, Spearman `ρ = 0.091`), though 3–4 minute tracks represent the largest volume (`14,214` records) and highest mean popularity (`81.85`).

### Actionable Recommendations

1. **Prioritize Staggered Single Campaigns for Sustained Chart Presence**: Given the `1.48x` single-to-album longevity gap and median `7`-day album-cut lifespan, focus promotional spend on sequential pre-release singles rather than relying solely on album-week chart momentum.
2. **Monitor Day-7 to Day-10 Acceleration**: Because average entry-to-peak time is **9.49 days**, marketing interventions (radio push, TikTok/short-form hooks, playlist pitching) have their highest leverage within the first 10 days of debut.
3. **Time High-Profile Releases Around Low-Churn Windows**: Monthly churn varies more than 3x (`1.93%` in Feb 2025 vs. `6.74%` in Nov 2025); targeting calmer chart windows reduces competition for Top-50 entry slots.

---

## Dashboard Visuals

Screenshots of the live Streamlit dashboard can be stored in `assets/screenshots/`:

- `assets/screenshots/01_executive_overview.png` — Executive KPIs, top songs/artists, and reconstruction audit drawer
- `assets/screenshots/02_song_lifecycle.png` — Song lifecycle Gantt timeline and longevity/peak distributions
- `assets/screenshots/03_rotation_churn.png` — Daily rolling churn, entries/exits stability, and monthly rotation
- `assets/screenshots/04_content_maturity.png` — Lifecycle stage shares, evolution over time, and rank/popularity by stage
- `assets/screenshots/05_content_comparison.png` — Explicit vs. non-explicit and single vs. album comparisons
- `assets/screenshots/06_song_explorer.png` — Track search, album cover card, and ranking/popularity history

---

## Limitations

- **No Native Track ID**: Songs are identified by normalized `song + artist` strings; remixes or metadata formatting changes are treated as separate entries.
- **Single Reconstructed Date**: `2025-03-01` is a best-supported algorithmic reconstruction rather than ground-truth source ranks.
- **Left/Right Censoring**: Tracks already charting on `2024-05-18` or still active on `2025-11-27` have truncated observed lifespans.
- **Observed vs. Uninterrupted Presence**: 4 calendar dates have no source snapshot, and songs can leave and re-enter the Top 50.

## Future Improvements

- Enrich tracks with Spotify Track URIs and audio features (tempo, danceability, energy, valence) for predictive longevity modeling.
- Add Kaplan–Meier survival curves to model right-censored tracks still active at the end of the observation window.
- Automate daily snapshot ingestion with built-in schema and anomaly checks prior to dashboard refresh.

---

## License

Released under the [MIT License](LICENSE).
