# Dataset Directory (`data/`)

## Primary Cleaned Dataset

Place the cleaned playlist snapshot file at:

```text
data/cleaned_valid_playlist.csv
```

### Dataset Summary (Phases 1–5)

- **Records:** 27,750
- **Snapshots:** 555 observed playlist dates (`2024-05-18` to `2025-11-27`)
- **Songs per Snapshot:** 50 unique ranks (`1`–`50`) and 50 unique song-artist combinations
- **Unique Song-Artist Combinations:** 575 (across 306 unique artists)

### Required Columns

| Column | Type | Description |
| --- | --- | --- |
| `date` | String (`DD-MM-YYYY`) | Chart snapshot date |
| `position` | Integer (`1`–`50`) | Daily chart rank |
| `song` | String | Normalized track title |
| `artist` | String | Normalized artist credit |
| `popularity` | Float (`0`–`100`) | Track popularity score |
| `duration_ms` | Float | Track duration in milliseconds |
| `album_type` | String (`single` / `album`) | Release format |
| `total_tracks` | Float | Number of tracks on the release |
| `is_explicit` | Boolean (`True` / `False`) | Explicit content flag |
| `album_cover_url` | String (URL) | Album artwork URL |

Optional quality audit columns preserved from Phase 1:

- `duration_min`
- `song_artist_id`
- `data_quality_flag`
- `is_reconstructed`

## Data Quality & Reconstruction Notes

1. **1 March 2025 Snapshot Reconstruction (`is_reconstructed = True`)**: The original source file contained overlapping pulls (100 rows; 85 distinct position-song pairs across 51 song-artist combinations). A transparent minimum-cost one-to-one assignment rebuilt a valid 50-song chart using rank proximity to adjacent valid snapshots. All 50 selected and 1 unselected candidate (`Tacos Gucci` by `Anuel AA`) are recorded in `outputs/phase1_march_1_reconstruction_audit.csv`.
2. **Missing Calendar Dates**: 4 calendar dates between `2024-05-18` and `2025-11-27` had no source snapshot and were left missing rather than fabricated.
3. **Deployment Note**: If you exclude `cleaned_valid_playlist.csv` from a public repository for size or licensing reasons, upload it to `data/cleaned_valid_playlist.csv` locally or inject it during deployment before starting `streamlit run app.py`.
