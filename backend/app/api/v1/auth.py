from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from datetime import datetime
from app.database import get_db
from app.models.user import User
from app.models.audit import AuditLog
from app.core.security import verify_password, create_access_token, create_refresh_token, decode_token, hash_password
from app.schemas.user import LoginRequest, TokenResponse, UserOut, RefreshTokenRequest, PasswordChangeRequest
from app.core.deps import get_current_active_user
import uuid

router = APIRouter()


@router.post("/login", response_model=TokenResponse)
async def login(
    request: Request,
    body: LoginRequest,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()

    if not user or not verify_password(body.password, user.hashed_password):
        # Log failed attempt
        log = AuditLog(
            action="LOGIN_FAILED",
            resource_type="auth",
            details={"email": body.email},
            ip_address=request.client.host,
            status="failure",
            error_message="Invalid credentials",
        )
        db.add(log)
        await db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account deactivated")

    # MFA check
    if user.mfa_enabled and body.mfa_code:
        import pyotp
        totp = pyotp.TOTP(user.mfa_secret)
        if not totp.verify(body.mfa_code):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid MFA code")

    # Update last login
    await db.execute(update(User).where(User.id == user.id).values(last_login=datetime.utcnow()))

    # Audit log
    log = AuditLog(
        user_id=user.id,
        action="LOGIN",
        resource_type="auth",
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent"),
        status="success",
    )
    db.add(log)
    await db.commit()

    token_data = {"sub": str(user.id), "email": user.email, "role": user.role.name if user.role else None}
    return TokenResponse(
        access_token=create_access_token(token_data),
        refresh_token=create_refresh_token(token_data),
        user=UserOut.model_validate(user),
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    body: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db),
):
    payload = decode_token(body.refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    result = await db.execute(select(User).where(User.id == uuid.UUID(payload["sub"])))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")

    token_data = {"sub": str(user.id), "email": user.email, "role": user.role.name if user.role else None}
    return TokenResponse(
        access_token=create_access_token(token_data),
        refresh_token=create_refresh_token(token_data),
        user=UserOut.model_validate(user),
    )


@router.post("/logout")
async def logout(current_user: User = Depends(get_current_active_user), db: AsyncSession = Depends(get_db)):
    log = AuditLog(user_id=current_user.id, action="LOGOUT", resource_type="auth", status="success")
    db.add(log)
    await db.commit()
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserOut)
async def get_me(current_user: User = Depends(get_current_active_user)):
    return current_user


@router.post("/change-password")
async def change_password(
    body: PasswordChangeRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    if not verify_password(body.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    await db.execute(
        update(User).where(User.id == current_user.id).values(hashed_password=hash_password(body.new_password))
    )
    await db.commit()
    return {"message": "Password changed successfully"}
