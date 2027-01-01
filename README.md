# Football Analytics Portfolio

A multi-page Streamlit app for JSON-based player and opposition scouting reports, a recruitment shortlist, and live scout reports from Google Sheets and Google Drive. Player and opposition pages render committed reports from `02-player-profiles/data/` and `01-opposition-analysis/data/`. The recruitment shortlist remains on its existing sample data while its JSON format is developed.

## Run locally

Install [uv](https://docs.astral.sh/uv/) if needed, then run:

```sh
uv sync
uv run streamlit run streamlit_app.py
```

## Connect Google Sheets and Drive

1. Create a Google Cloud service account and enable both the **Google Drive API** and **Google Sheets API**. The app uses read-only Drive and Sheets scopes.
2. Share the Google Sheet and the Drive folder containing the PDF reports with the service account's `client_email` as a Viewer. If the folder is in a shared drive, the service account must also have access there.
3. In Streamlit, open **Settings → Secrets**. For local development, the same TOML can be saved as `.streamlit/secrets.toml` (do not commit that file). Configure:

```toml
GOOGLE_SHEET_URL = "https://docs.google.com/spreadsheets/d/YOUR_SHEET_ID/edit"
DRIVE_PDF_FOLDER_ID = "YOUR_DRIVE_FOLDER_ID"
GOOGLE_SHEET_WORKSHEET_INDEX = 0

[gcp_service_account]
type = "service_account"
project_id = "your-project-id"
private_key_id = "..."
private_key = "-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----\n"
client_email = "your-service-account@your-project.iam.gserviceaccount.com"
client_id = "..."
auth_uri = "https://accounts.google.com/o/oauth2/auth"
token_uri = "https://oauth2.googleapis.com/token"
auth_provider_x509_cert_url = "https://www.googleapis.com/oauth2/v1/certs"
client_x509_cert_url = "..."
```

Use the complete service-account JSON values from Google Cloud; never put the private key in source control. The sheet URL and folder ID are separate settings—the folder ID is the portion after `/folders/` in its Drive URL. `GOOGLE_SHEET_WORKSHEET_INDEX` is zero-based, so `0` loads the first worksheet. The Google Sheet and PDF list/text are cached for ten minutes. PDFs are listed across all Drive API result pages; extraction errors are displayed per file so other reports still load.

The Google Sheet preview is separate from the JSON report pages. Add player reports with `"report_type": "player"` to `02-player-profiles/data/` and opposition reports with `"report_type": "opposition"` to `01-opposition-analysis/data/`; each page only loads reports matching its type. The Google Sheet can use any column layout for preview.

Player JSON reports can include `profile`, grouped `ratings`, `match_flow`, `tactical_role`, and `observations` to populate the Overview, Ratings, and Scout Observations views. Match flow and tactical role are shown as cards in Overview. Missing optional fields are shown as empty sections rather than replaced with sample report data.

The read-only Opposition Analysis portal combines reports by `meta.opposition` and offers filters for report type and included matches. New opposition reports can organize content under `screen1` (threats, strengths, weaknesses, recommendations), `screen2` (phases, set plays, evidenced moments), and `screen3` (line-up, player notes, substitutions). Existing `sections`-based opposition JSON remains readable and is mapped into the portal where possible; missing line-ups and moments are shown as unrecorded.
