"""
Settings router – app configuration, Fyers OAuth, and Google Drive management.
"""

import logging
import os
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from config import settings
from database import get_db
from models import AppSettings
from schemas import (
    DriveStatus,
    FyersAuthURL,
    MessageResponse,
    SettingsOut,
    SettingsUpdate,
)

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Settings & Auth"])


# ---------------------------------------------------------------------------
# DB-backed settings helpers
# ---------------------------------------------------------------------------

def _get_setting(db: Session, key: str, default: str = "") -> str:
    record = db.query(AppSettings).filter(AppSettings.key == key).first()
    return record.value if record and record.value is not None else default


def _set_setting(db: Session, key: str, value: str) -> None:
    record = db.query(AppSettings).filter(AppSettings.key == key).first()
    if record:
        record.value = value
    else:
        db.add(AppSettings(key=key, value=value))
    db.commit()


def _bool_setting(db: Session, key: str, env_default: bool) -> bool:
    raw = _get_setting(db, key, str(env_default))
    return raw.lower() in ("true", "1", "yes")


def _float_setting(db: Session, key: str, env_default: float) -> float:
    raw = _get_setting(db, key, str(env_default))
    try:
        return float(raw)
    except ValueError:
        return env_default


# ---------------------------------------------------------------------------
# Endpoints: settings
# ---------------------------------------------------------------------------

@router.get("/api/settings", response_model=SettingsOut)
def get_settings(db: Session = Depends(get_db)):
    """Return current application settings."""
    fyers_connected = bool(
        _get_setting(db, "fyers_access_token") or settings.FYERS_ACCESS_TOKEN
    )
    telegram_configured = bool(settings.TELEGRAM_BOT_TOKEN and settings.TELEGRAM_CHAT_ID)

    drive_connected = False
    try:
        from services.google_drive import GoogleDriveService
        svc = GoogleDriveService(
            credentials_path=settings.GOOGLE_CREDENTIALS_PATH,
            token_path=settings.GOOGLE_TOKEN_PATH,
        )
        drive_connected = svc.is_connected
    except Exception:
        pass

    return SettingsOut(
        enable_buy_notifications=_bool_setting(
            db, "enable_buy_notifications", settings.ENABLE_BUY_NOTIFICATIONS
        ),
        enable_sell_notifications=_bool_setting(
            db, "enable_sell_notifications", settings.ENABLE_SELL_NOTIFICATIONS
        ),
        volume_multiplier=_float_setting(
            db, "volume_multiplier", settings.VOLUME_CONFIRMATION_MULTIPLIER
        ),
        notification_threshold=_float_setting(
            db, "notification_threshold", settings.NOTIFICATION_THRESHOLD_PERCENT
        ),
        fyers_connected=fyers_connected,
        drive_connected=drive_connected,
        telegram_configured=telegram_configured,
    )


@router.put("/api/settings", response_model=SettingsOut)
def update_settings(payload: SettingsUpdate, db: Session = Depends(get_db)):
    """Update one or more application settings."""
    if payload.enable_buy_notifications is not None:
        _set_setting(db, "enable_buy_notifications", str(payload.enable_buy_notifications))
        settings.ENABLE_BUY_NOTIFICATIONS = payload.enable_buy_notifications

    if payload.enable_sell_notifications is not None:
        _set_setting(db, "enable_sell_notifications", str(payload.enable_sell_notifications))
        settings.ENABLE_SELL_NOTIFICATIONS = payload.enable_sell_notifications

    if payload.volume_multiplier is not None:
        _set_setting(db, "volume_multiplier", str(payload.volume_multiplier))
        settings.VOLUME_CONFIRMATION_MULTIPLIER = payload.volume_multiplier

    if payload.notification_threshold is not None:
        _set_setting(db, "notification_threshold", str(payload.notification_threshold))
        settings.NOTIFICATION_THRESHOLD_PERCENT = payload.notification_threshold

    return get_settings(db)


# ---------------------------------------------------------------------------
# Endpoints: Fyers OAuth
# ---------------------------------------------------------------------------

@router.get("/api/auth/fyers/url", response_model=FyersAuthURL)
def get_fyers_auth_url():
    """Generate and return the Fyers OAuth2 authorisation URL."""
    if not settings.FYERS_CLIENT_ID or not settings.FYERS_SECRET_KEY:
        raise HTTPException(
            status_code=400,
            detail=(
                "FYERS_CLIENT_ID and FYERS_SECRET_KEY must be set in .env "
                "before generating an auth URL."
            ),
        )
    try:
        from services.market_data import FyersDataService
        auth_url = FyersDataService.generate_auth_url(
            client_id=settings.FYERS_CLIENT_ID,
            redirect_uri=settings.FYERS_REDIRECT_URI,
            secret_key=settings.FYERS_SECRET_KEY,
        )
        return FyersAuthURL(
            auth_url=auth_url,
            message="Open this URL in your browser to authorise Fyers access.",
        )
    except Exception as exc:
        logger.error("Error generating Fyers auth URL: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/api/auth/fyers/callback")
def fyers_oauth_callback(
    auth_code: str = Query(..., alias="auth_code"),
    state: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """
    Fyers OAuth2 callback. Exchanges auth_code for access_token and stores it.
    Redirects to the frontend after success.
    """
    if not settings.FYERS_CLIENT_ID or not settings.FYERS_SECRET_KEY:
        raise HTTPException(
            status_code=400,
            detail="Fyers credentials not configured.",
        )
    try:
        from services.market_data import FyersDataService
        access_token = FyersDataService.exchange_auth_code(
            client_id=settings.FYERS_CLIENT_ID,
            secret_key=settings.FYERS_SECRET_KEY,
            redirect_uri=settings.FYERS_REDIRECT_URI,
            auth_code=auth_code,
        )
    except Exception as exc:
        logger.error("Fyers token exchange error: %s", exc)
        raise HTTPException(status_code=400, detail=f"Token exchange failed: {exc}")

    # Persist token in DB and in-memory settings
    _set_setting(db, "fyers_access_token", access_token)
    settings.FYERS_ACCESS_TOKEN = access_token

    # Optionally update .env file so the token survives a restart
    _update_env_token(access_token)

    logger.info("Fyers access token stored successfully.")
    # Return a simple success page (frontend may poll /api/settings for confirmation)
    return {"message": "Fyers authenticated successfully.", "access_token_stored": True}


def _update_env_token(token: str) -> None:
    """Write FYERS_ACCESS_TOKEN back to the .env file (best-effort)."""
    env_path = ".env"
    try:
        if os.path.exists(env_path):
            with open(env_path, "r") as f:
                lines = f.readlines()
            with open(env_path, "w") as f:
                updated = False
                for line in lines:
                    if line.startswith("FYERS_ACCESS_TOKEN"):
                        f.write(f"FYERS_ACCESS_TOKEN={token}\n")
                        updated = True
                    else:
                        f.write(line)
                if not updated:
                    f.write(f"\nFYERS_ACCESS_TOKEN={token}\n")
        else:
            with open(env_path, "a") as f:
                f.write(f"\nFYERS_ACCESS_TOKEN={token}\n")
    except Exception as exc:
        logger.warning("Could not update .env with new Fyers token: %s", exc)


# ---------------------------------------------------------------------------
# Endpoints: Google Drive
# ---------------------------------------------------------------------------

@router.get("/api/drive/status", response_model=DriveStatus)
def get_drive_status():
    """Return Google Drive connection status."""
    if not os.path.exists(settings.GOOGLE_CREDENTIALS_PATH):
        return DriveStatus(
            connected=False,
            message=(
                "credentials.json not found. Download OAuth2 credentials from "
                "Google Cloud Console and place at the configured path."
            ),
        )
    try:
        from services.google_drive import GoogleDriveService
        svc = GoogleDriveService(
            credentials_path=settings.GOOGLE_CREDENTIALS_PATH,
            token_path=settings.GOOGLE_TOKEN_PATH,
        )
        if svc.is_connected:
            folder_id = svc.get_or_create_folder()
            return DriveStatus(
                connected=True,
                folder_id=folder_id,
                folder_name=GoogleDriveService.FOLDER_NAME,
                message="Connected to Google Drive.",
            )
        return DriveStatus(connected=False, message="Drive credentials present but token invalid.")
    except Exception as exc:
        return DriveStatus(connected=False, message=str(exc))


@router.post("/api/drive/connect", response_model=MessageResponse)
def connect_drive():
    """
    Initiate the Google Drive OAuth2 flow.
    This will open a browser window for the user to authorise access.
    Only works when running locally (not in a headless server environment).
    """
    if not os.path.exists(settings.GOOGLE_CREDENTIALS_PATH):
        raise HTTPException(
            status_code=400,
            detail=(
                f"credentials.json not found at '{settings.GOOGLE_CREDENTIALS_PATH}'. "
                "Download it from Google Cloud Console → APIs & Services → Credentials."
            ),
        )
    try:
        from services.google_drive import GoogleDriveService
        svc = GoogleDriveService(
            credentials_path=settings.GOOGLE_CREDENTIALS_PATH,
            token_path=settings.GOOGLE_TOKEN_PATH,
        )
        # Trigger auth (will open browser if no token exists)
        svc._get_credentials()
        return MessageResponse(message="Google Drive connected successfully.", success=True)
    except Exception as exc:
        logger.error("Drive connect error: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))
