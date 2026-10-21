
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.models.user import User
from app.core.security import (
    verify_password,
    create_access_token,
    get_current_user,
)
from fastapi.security import OAuth2PasswordBearer
from fastapi.security import OAuth2PasswordRequestForm
from app.core.security import (get_current_user_id,verify_password, get_current_user_id)


router = APIRouter(prefix="/auth", tags=["Authentication"])
# İsteklerde Bearer token alınacağını belirtir
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")


# Kullanıcının giriş sırasında göndereceği verileri tanımlar
class LoginRequest(BaseModel):
    email: EmailStr
    password: str


# Başarılı girişte döndürülecek yanıtın yapısını tanımlar
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


@router.post("/login", response_model=TokenResponse)
def login(
    login_data: LoginRequest,
    db: Session = Depends(get_db)
):
    # E-posta adresine göre kullanıcı veritabanında aranır
    user = db.query(User).filter(
        User.email == login_data.email
    ).first()

    # Kullanıcı bulunamazsa giriş reddedilir
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-posta veya parola hatalı."
        )

    # Girilen parola, veritabanındaki hash ile karşılaştırılır
    if not verify_password(login_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-posta veya parola hatalı."
        )

    # Giriş başarılıysa kullanıcı kimliğiyle JWT üretilir
    access_token = create_access_token(subject=str(user.id))

    # Token istemciye döndürülür
    return TokenResponse(access_token=access_token)


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "email": current_user.email,
        "role": current_user.role,
        "created_at": current_user.created_at,
    }

        
@router.post("/token", response_model=TokenResponse)
def login_with_form(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    # OAuth2 formundaki username alanı e-posta olarak kullanılır
    user = db.query(User).filter(
        User.email == form_data.username
    ).first()

    # Kullanıcı bulunamazsa veya parola yanlışsa giriş reddedilir
    if user is None or not verify_password(
        form_data.password,
        user.password_hash,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-posta veya parola hatalı.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Giriş başarılıysa JWT üretilir
    access_token = create_access_token(subject=str(user.id))

    return TokenResponse(access_token=access_token)