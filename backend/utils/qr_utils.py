"""
utils/qr_utils.py - Session QR Code Generation & Validation
=============================================================
Generates time-limited QR tokens for attendance sessions.
QR code is optional – it assists (but does not replace) face + geo checks.
"""

import qrcode
import uuid
import json
import base64
from io import BytesIO
from datetime import datetime, timedelta


# Default QR validity window (minutes)
QR_VALIDITY_MINUTES = 60


def generate_qr_token(session_id: int, validity_minutes: int = QR_VALIDITY_MINUTES) -> dict:
    """
    Create a signed QR token for a session.

    Returns:
        {
          "token"      : str   – unique token string (stored in DB)
          "expires_at" : str   – ISO datetime of expiry
          "qr_image"   : str   – base64 PNG of the QR code image
        }
    """
    token = str(uuid.uuid4())
    expires_at = datetime.utcnow() + timedelta(minutes=validity_minutes)
    expires_str = expires_at.strftime('%Y-%m-%d %H:%M:%S')

    # Payload embedded in QR
    payload = json.dumps({
        "session_id": session_id,
        "token":      token,
        "expires_at": expires_str
    })

    # Generate QR image
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4
    )
    qr.add_data(payload)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0f172a", back_color="white")

    buf = BytesIO()
    img.save(buf, format='PNG')
    b64 = base64.b64encode(buf.getvalue()).decode()

    return {
        "token":      token,
        "expires_at": expires_str,
        "qr_image":   f"data:image/png;base64,{b64}"
    }


def validate_qr_token(scanned_payload: str, db_token: str, db_expires_at: str) -> dict:
    """
    Validate a QR code scanned by the student.

    Args:
        scanned_payload : raw string scanned from QR (JSON)
        db_token        : token stored in the sessions table
        db_expires_at   : expiry datetime string stored in DB

    Returns:
        { "valid": bool, "reason": str }
    """
    try:
        data = json.loads(scanned_payload)
        scanned_token = data.get("token", "")
    except (json.JSONDecodeError, AttributeError):
        return {"valid": False, "reason": "Invalid QR payload format"}

    if scanned_token != db_token:
        return {"valid": False, "reason": "QR token mismatch"}

    # Check expiry
    expiry = datetime.strptime(db_expires_at, '%Y-%m-%d %H:%M:%S')
    if datetime.utcnow() > expiry:
        return {"valid": False, "reason": "QR code has expired"}

    return {"valid": True, "reason": "QR validated successfully"}
