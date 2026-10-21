
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.models.user import User
from app.dependencies import get_db
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.database import settings

from fastapi import HTTPException, status


password_hash = PasswordHash.recommended()  # Parola hash algoritmasını yapılandırmak için


def hash_password(password: str) -> str:
    return password_hash.hash(password)  # Parola hash'e dönüştürülür


def verify_password(password: str, hashed_password: str) -> bool:
    # Girilen parola ile kayıtlı hash eşleşiyor mu kontrol edilir
    return password_hash.verify(password, hashed_password)


def create_access_token(subject: str) -> str:
    # Token'ın geçerlilik süresi hesaplanır
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES
    )

    # Token içerisinde taşınacak bilgiler hazırlanır
    payload = {
        "sub": subject,  # Token'ın hangi kullanıcıya ait olduğunu belirtir
        "exp": expire,  # Token'ın sona ereceği zamanı belirtir
    }

    # Bilgiler gizli anahtarla imzalanarak JWT oluşturulur
    return jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm="HS256",
    )


def decode_access_token(token: str) -> dict:
    # Token'ın imzası ve geçerlilik süresi kontrol edilir
    return jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=["HS256"],
    )

def get_current_user_id(token: str) -> int:
    # Token doğrulanır ve içindeki bilgiler okunur
    try:
        payload = decode_access_token(token)
        user_id = payload.get("sub")

        # Token içinde kullanıcı kimliği yoksa giriş reddedilir
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Geçersiz token."
            )

        return int(user_id)

    except (jwt.InvalidTokenError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Geçersiz veya süresi dolmuş token."
        )
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    user_id = get_current_user_id(token)

    user = db.query(User).filter(User.id == user_id).first()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Kullanıcı bulunamadı.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user
