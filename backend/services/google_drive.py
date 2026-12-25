"""
Google Drive integration.

Uploads / updates the daily NSE Excel file in a dedicated folder
("NSE STOCK MARKET DATA") on Google Drive using OAuth2 service credentials.
"""

import io
import logging
import os
from typing import List, Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaIoBaseUpload
from sqlalchemy.orm import Session

from services.excel_export import generate_daily_excel
from utils.ist_time import today_ist

logger = logging.getLogger(__name__)

# Google Drive API scopes required
SCOPES = ["https://www.googleapis.com/auth/drive.file"]

EXCEL_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
FOLDER_MIME = "application/vnd.google-apps.folder"


class GoogleDriveService:
    FOLDER_NAME = "NSE STOCK MARKET DATA"

    def __init__(self, credentials_path: str, token_path: str):
        self.credentials_path = credentials_path
        self.token_path = token_path
        self._service = None   # lazy initialisation

    # ------------------------------------------------------------------
    # Auth helpers
    # ------------------------------------------------------------------

    def _get_credentials(self) -> Credentials:
        """
        Load saved OAuth2 token or run the interactive auth flow.
        Refreshes the token automatically when it expires.
        """
        creds: Optional[Credentials] = None

        if os.path.exists(self.token_path):
            creds = Credentials.from_authorized_user_file(self.token_path, SCOPES)

        # Refresh or re-authenticate
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not os.path.exists(self.credentials_path):
                    raise FileNotFoundError(
                        f"Google credentials file not found: {self.credentials_path}. "
                        "Download it from Google Cloud Console → APIs & Services → Credentials."
                    )
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_path, SCOPES
                )
                creds = flow.run_local_server(port=0)

            # Persist the token for future runs
            with open(self.token_path, "w") as token_file:
                token_file.write(creds.to_json())

        return creds

    def _get_service(self):
        """Return a cached Drive service object."""
        if self._service is None:
            creds = self._get_credentials()
            self._service = build("drive", "v3", credentials=creds)
        return self._service

    @property
    def is_connected(self) -> bool:
        """Return True if credentials are available and valid."""
        try:
            self._get_service()
            return True
        except Exception:
            return False

    # ------------------------------------------------------------------
    # Folder management
    # ------------------------------------------------------------------

    def get_or_create_folder(self) -> str:
        """
        Look for a folder named FOLDER_NAME in Drive.
        Creates it if it doesn't exist. Returns the folder_id.
        """
        service = self._get_service()
        query = (
            f"mimeType='{FOLDER_MIME}' "
            f"and name='{self.FOLDER_NAME}' "
            f"and trashed=false"
        )
        results = (
            service.files()
            .list(q=query, fields="files(id, name)")
            .execute()
        )
        files = results.get("files", [])
        if files:
            folder_id = files[0]["id"]
            logger.debug("Found Drive folder '%s' (id=%s)", self.FOLDER_NAME, folder_id)
            return folder_id

        # Create new folder
        metadata = {
            "name": self.FOLDER_NAME,
            "mimeType": FOLDER_MIME,
        }
        folder = service.files().create(body=metadata, fields="id").execute()
        folder_id = folder["id"]
        logger.info("Created Drive folder '%s' (id=%s)", self.FOLDER_NAME, folder_id)
        return folder_id

    # ------------------------------------------------------------------
    # File operations
    # ------------------------------------------------------------------

    def _find_file_in_folder(self, folder_id: str, file_name: str) -> Optional[str]:
        """Return the file_id if a file with file_name exists in folder_id, else None."""
        service = self._get_service()
        query = (
            f"name='{file_name}' "
            f"and '{folder_id}' in parents "
            f"and trashed=false"
        )
        results = (
            service.files()
            .list(q=query, fields="files(id, name)")
            .execute()
        )
        files = results.get("files", [])
        return files[0]["id"] if files else None

    def save_daily_file(self, db: Session, date: Optional[str] = None) -> str:
        """
        Generate the daily Excel and upload/update it on Google Drive.
        File naming: NSE_{date}.xlsx  (e.g. NSE_2025-06-10.xlsx)
        Returns the web-view URL of the file.
        """
        target_date = date or today_ist()
        file_name = f"NSE_{target_date}.xlsx"

        logger.info("Saving daily file '%s' to Drive…", file_name)
        excel_bytes = generate_daily_excel(db, target_date)

        service = self._get_service()
        folder_id = self.get_or_create_folder()
        media = MediaIoBaseUpload(
            io.BytesIO(excel_bytes), mimetype=EXCEL_MIME, resumable=True
        )

        existing_id = self._find_file_in_folder(folder_id, file_name)

        try:
            if existing_id:
                # Update existing file content (keep same file_id / sharing settings)
                file = (
                    service.files()
                    .update(fileId=existing_id, media_body=media, fields="id,webViewLink")
                    .execute()
                )
                logger.info("Updated Drive file '%s' (id=%s)", file_name, existing_id)
            else:
                metadata = {
                    "name": file_name,
                    "parents": [folder_id],
                    "mimeType": EXCEL_MIME,
                }
                file = (
                    service.files()
                    .create(body=metadata, media_body=media, fields="id,webViewLink")
                    .execute()
                )
                logger.info("Created Drive file '%s' (id=%s)", file_name, file["id"])

            return file.get("webViewLink", "")
        except HttpError as exc:
            logger.error("Drive API error saving '%s': %s", file_name, exc)
            raise

    def list_daily_files(self) -> List[dict]:
        """
        List all NSE_*.xlsx files in the NSE STOCK MARKET DATA folder.
        Returns a list of dicts with id, name, createdTime, modifiedTime, webViewLink.
        """
        try:
            service = self._get_service()
            folder_id = self.get_or_create_folder()
            query = (
                f"name contains 'NSE_' "
                f"and '{folder_id}' in parents "
                f"and trashed=false "
                f"and mimeType='{EXCEL_MIME}'"
            )
            results = (
                service.files()
                .list(
                    q=query,
                    fields="files(id,name,createdTime,modifiedTime,webViewLink)",
                    orderBy="name desc",
                )
                .execute()
            )
            return results.get("files", [])
        except Exception as exc:
            logger.error("Drive list_daily_files error: %s", exc)
            return []
