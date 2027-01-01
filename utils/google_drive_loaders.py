"""Read-only helpers for loading scouting data from Google Sheets and Drive."""

import io
from collections.abc import Mapping
from typing import Any

import gspread
import pandas as pd
import streamlit as st
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from pypdf import PdfReader

SCOPES = [
    "https://www.googleapis.com/auth/drive.readonly",
    "https://www.googleapis.com/auth/spreadsheets.readonly",
]
PDF_COLUMNS = ["File Name", "Link", "Text", "Error"]


def google_secrets_configured() -> bool:
    """Return whether the service-account secrets needed for Google access exist."""
    credentials: Any = st.secrets.get("gcp_service_account", {})
    return (
        isinstance(credentials, Mapping)
        and bool(credentials.get("client_email"))
        and bool(credentials.get("private_key"))
    )


def _get_credentials():
    """Build Google credentials from Streamlit secrets."""
    if not google_secrets_configured():
        raise ValueError("Missing or incomplete [gcp_service_account] Streamlit secrets.")
    return service_account.Credentials.from_service_account_info(
        dict(st.secrets["gcp_service_account"]),
        scopes=SCOPES,
    )


@st.cache_data(ttl=600)
def load_google_sheet(sheet_url: str, worksheet_index: int = 0) -> pd.DataFrame:
    """Read a Google worksheet into a DataFrame; refresh the cached data every 10 minutes."""
    if not isinstance(sheet_url, str) or not sheet_url.strip():
        raise ValueError("A Google Sheet URL is required.")
    sheet_url = sheet_url.strip()
    if isinstance(worksheet_index, bool) or not isinstance(worksheet_index, int) or worksheet_index < 0:
        raise ValueError("worksheet_index must be zero or greater.")

    client = gspread.authorize(_get_credentials())
    spreadsheet = client.open_by_url(sheet_url)
    worksheet = spreadsheet.get_worksheet(worksheet_index)
    if worksheet is None:
        raise ValueError(f"Worksheet index {worksheet_index} does not exist in this spreadsheet.")
    return pd.DataFrame(worksheet.get_all_records())


@st.cache_data(ttl=600)
def load_pdfs_from_folder(folder_id: str) -> pd.DataFrame:
    """List and extract every PDF in a Drive folder, following all result pages."""
    if not isinstance(folder_id, str):
        raise ValueError("A Google Drive folder ID is required.")
    folder_id = folder_id.strip()
    if not folder_id:
        raise ValueError("A Google Drive folder ID is required.")

    service = build("drive", "v3", credentials=_get_credentials(), cache_discovery=False)
    query = f"'{folder_id}' in parents and mimeType='application/pdf' and trashed=false"
    rows = []
    page_token = None

    while True:
        response = service.files().list(
            q=query,
            fields="nextPageToken,files(id,name,webViewLink)",
            pageSize=1000,
            pageToken=page_token,
            orderBy="name",
            supportsAllDrives=True,
            includeItemsFromAllDrives=True,
        ).execute()
        for file in response.get("files", []):
            row = {
                "File Name": file.get("name", "Untitled PDF"),
                "Link": file.get("webViewLink", ""),
                "Text": "",
                "Error": "",
            }
            try:
                request = service.files().get_media(fileId=file["id"])
                buffer = io.BytesIO()
                downloader = MediaIoBaseDownload(buffer, request)
                done = False
                while not done:
                    _, done = downloader.next_chunk()
                buffer.seek(0)
                reader = PdfReader(buffer)
                row["Text"] = "\n".join(page.extract_text() or "" for page in reader.pages)
            except Exception as exc:
                row["Error"] = f"{type(exc).__name__}: {exc}"
            rows.append(row)

        page_token = response.get("nextPageToken")
        if not page_token:
            break

    return pd.DataFrame(rows, columns=PDF_COLUMNS)
