from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from database import get_db
from models import User, UserRole
from schemas import UserRegister, UserOut, UserRoleUpdate, TokenResponse
from auth import hash_password, verify_password, create_access_token, get_current_user, require_roles

router = APIRouter(prefix="/api", tags=["Kullanıcılar ve Müdür Yönetimi"])


@router.post("/auth/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Bu e-posta adresi zaten kayıtlı.")

    user = User(
        full_name=payload.full_name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role=UserRole(payload.role),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/auth/login", response_model=TokenResponse)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    # Swagger ve HTML form uyumu için email bilgisi form_data.username içinden gelir
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="E-posta veya şifre hatalı.")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Hesabınız yönetici tarafından pasife alınmış.")

    token = create_access_token({"user_id": user.id, "role": user.role.value})
    return TokenResponse(access_token=token, user=user)


@router.get("/users/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


# --- SADECE MÜDÜR YETKİLERİ ---
@router.get("/director/users", response_model=list[UserOut])
def list_all_users(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.director)),
):
    return db.query(User).order_by(User.id.desc()).all()


@router.patch("/director/users/{user_id}/toggle-active", response_model=UserOut)
def toggle_user_active(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.director)),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Kullanıcı bulunamadı.")
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Kendi hesabınızı pasife alamazsınız.")

    user.is_active = not user.is_active
    db.commit()
    db.refresh(user)
    return user


@router.patch("/director/users/{user_id}/role", response_model=UserOut)
def change_user_role(
    user_id: int,
    payload: UserRoleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.director)),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Kullanıcı bulunamadı.")
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Kendi rolünüzü değiştiremezsiniz.")

    user.role = payload.role
    db.commit()
    db.refresh(user)
    return user


@router.delete("/director/users/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.director)),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Kullanıcı bulunamadı.")
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Kendi hesabınızı silemezsiniz.")

    db.delete(user)
    db.commit()
    return {"message": f"{user.full_name} ve ilişkili kayıtları silindi."}