from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.auth import security, users

bearer = HTTPBearer(auto_error=False)


def current_user(creds: HTTPAuthorizationCredentials = Depends(bearer)):
    unauthorized = HTTPException(
        status_code=401, detail="Not authenticated", headers={"WWW-Authenticate": "Bearer"}
    )
    if creds is None:
        raise unauthorized
    user_id = security.decode_token(creds.credentials)
    if not user_id:
        raise unauthorized
    user = users.get_by_id(user_id)          # account must still exist and be active
    if not user or not user["is_active"]:
        raise unauthorized
    return user


def current_user_id(user=Depends(current_user)):
    return user["user_id"]