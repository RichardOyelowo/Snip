import os
import secrets

from fastapi import Header, HTTPException


async def verify_header(x_admin_key: str = Header()):
    expected = os.getenv("SECRET_KEY") or ""
    # compare_digest keeps the comparison time independent of where the
    # first mismatching byte is.
    if not secrets.compare_digest(x_admin_key.encode(), expected.encode()):
        raise HTTPException(status_code=403, detail="forbidden")
