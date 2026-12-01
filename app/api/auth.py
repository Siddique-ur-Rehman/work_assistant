from fastapi import APIRouter, Depends, HTTPException, Request

from app.api.schemas import LoginIn, SignupIn
from app.auth import security, users
from app.auth.deps import current_user
from app.auth.ratelimit import login_limiter, signup_limiter

router = APIRouter(prefix="/api/v1/auth")


def public(user):
    return {"user_id": user["user_id"], "name": user["name"], "email": user["email"]}


def token_response(user):
    return {
        "access_token": security.create_token(user["user_id"]),
        "token_type": "bearer",
        "user": public(user),
    }


@router.post("/signup", status_code=201)
def signup(body: SignupIn, request: Request):
    ip = request.client.host
    signup_limiter.check(ip)
    signup_limiter.hit(ip)

    password = body.password
    if len(password) < 8 or not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        raise HTTPException(400, "Password needs at least 8 characters, with a letter and a number")

    user_id = users.create_user(
        body.email.lower(), body.name.strip(), security.hash_password(password)
    )
    if not user_id:
        raise HTTPException(409, "An account with this email already exists")
    return token_response(users.get_by_id(user_id))


@router.post("/login")
def login(body: LoginIn, request: Request):
    key = f"{request.client.host}:{body.email.lower()}"
    login_limiter.check(key)

    user = users.get_by_email(body.email.lower())
    # Always verify a hash, even for unknown emails, so timing does not leak which emails exist
    ok = security.verify_password(body.password, user["password_hash"] if user else security.DUMMY_HASH)

    if not (user and ok and user["is_active"]):
        login_limiter.hit(key)
        raise HTTPException(401, "Invalid email or password")   # same message for both cases

    login_limiter.reset(key)
    return token_response(user)


@router.get("/me")
def me(user=Depends(current_user)):
    return public(user)