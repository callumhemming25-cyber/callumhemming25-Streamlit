import io
import pandas as pd
import gspread
import streamlit as st
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from pypdf import PdfReader

SCOPES = [
    "https://www.googleapis.com/auth/drive.readonly",
    "https://www.googleapis.com/auth/spreadsheets.readonly",
]


def _get_credentials():
    """Builds Google credentials from Streamlit Secrets."""
    return service_account.Credentials.from_service_account_info(
        st.secrets["gcp_service_account"],
        scopes=SCOPES,
    )


@st.cache_data(ttl=600)
def load_google_sheet(sheet_url: str, worksheet_index: int = 0) -> pd.DataFrame:
    """Reads a Google Sheet into a Pandas DataFrame (refreshes every 10 mins)."""
    creds = _get_credentials()
    client = gspread.authorize(creds)
    spreadsheet = client.open_by_url(sheet_url)
    worksheet = spreadsheet.get_worksheet(worksheet_index)
    records = worksheet.get_all_records()
    return pd.DataFrame(records)


@st.cache_data(ttl=600)
def load_pdfs_from_folder(folder_id: str) -> pd.DataFrame:
    """Lists all PDFs in a Drive folder and extracts their text."""
    creds = _get_credentials()
    service = build("drive", "v3", credentials=creds)

    query = f"'{folder_id}' in parents and mimeType='application/pdf' and trashed=false"
    results = service.files().list(
        q=query,
        fields="files(id, name, webViewLink)",
        pageSize=50,
    ).execute()

    rows = []
    for f in results.get("files", []):
        request = service.files().get_media(fileId=f["id"])
        buffer = io.BytesIO()
        downloader = MediaIoBaseDownload(buffer, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()

        buffer.seek(0)
        reader = PdfReader(buffer)
        extracted_text = "\n".join(page.extract_text() or "" for page in reader.pages)

        rows.append({
            "File Name": f["name"],
            "Link": f.get("webViewLink", ""),
            "Text": extracted_text,
        })

    return pd.DataFrame(rows)
