import os
import uuid
import shutil
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session

from database import get_db
from models import User, UserRole, Course, Enrollment, Material
from schemas import CourseCreate, CourseUpdate, CourseOut, MaterialOut
from auth import get_current_user, require_roles, check_course_owner_or_director

router = APIRouter(prefix="/api/courses", tags=["Dersler ve Haftalık Materyaller"])

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("", response_model=CourseOut, status_code=status.HTTP_201_CREATED)
def create_course(
    payload: CourseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.teacher, UserRole.director)),
):
    teacher_id = current_user.id
    if current_user.role == UserRole.director and payload.teacher_id is not None:
        teacher = db.query(User).filter(User.id == payload.teacher_id).first()
        if not teacher or teacher.role not in (UserRole.teacher, UserRole.director):
            raise HTTPException(status_code=400, detail="Geçerli bir öğretmen seçilmedi.")
        teacher_id = teacher.id

    course = Course(
        title=payload.title,
        description=payload.description,
        teacher_id=teacher_id,
    )
    db.add(course)
    db.commit()
    db.refresh(course)
    return course


@router.get("", response_model=list[CourseOut])
def list_courses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role == UserRole.director:
        return db.query(Course).order_by(Course.id.desc()).all()
    if current_user.role == UserRole.teacher:
        # Öğretmen kendi pasif derslerini + sistemdeki aktif dersleri görebilir
        return (
            db.query(Course)
            .filter((Course.teacher_id == current_user.id) | (Course.is_active == True))
            .order_by(Course.id.desc())
            .all()
        )
    # Öğrenci sadece yayındaki dersleri görür
    return db.query(Course).filter(Course.is_active == True).order_by(Course.id.desc()).all()


@router.get("/enrolled/me", response_model=list[CourseOut])
def my_enrolled_courses(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.student)),
):
    return (
        db.query(Course)
        .join(Enrollment, Enrollment.course_id == Course.id)
        .filter(Enrollment.student_id == current_user.id, Course.is_active == True)
        .all()
    )


@router.put("/{course_id}", response_model=CourseOut)
def update_course(
    course_id: int,
    payload: CourseUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.teacher, UserRole.director)),
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Ders bulunamadı.")
    check_course_owner_or_director(course, current_user)

    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(course, key, value)

    db.commit()
    db.refresh(course)
    return course


@router.patch("/{course_id}/toggle-active", response_model=CourseOut)
def toggle_course_active(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.teacher, UserRole.director)),
):
    """Dersi silmeden yayından kaldırır veya tekrar yayına alır."""
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Ders bulunamadı.")
    check_course_owner_or_director(course, current_user)

    course.is_active = not course.is_active
    db.commit()
    db.refresh(course)
    return course


@router.delete("/{course_id}")
def delete_course(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.teacher, UserRole.director)),
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Ders bulunamadı.")
    check_course_owner_or_director(course, current_user)

    db.delete(course)
    db.commit()
    return {"message": f"'{course.title}' dersi ve tüm içerikleri kalıcı olarak silindi."}


@router.post("/{course_id}/enroll")
def enroll_course(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.student)),
):
    course = db.query(Course).filter(Course.id == course_id, Course.is_active == True).first()
    if not course:
        raise HTTPException(status_code=404, detail="Aktif ders bulunamadı.")

    exists = (
        db.query(Enrollment)
        .filter(Enrollment.student_id == current_user.id, Enrollment.course_id == course_id)
        .first()
    )
    if exists:
        raise HTTPException(status_code=400, detail="Bu derse zaten kayıtlısınız.")

    db.add(Enrollment(student_id=current_user.id, course_id=course_id))
    db.commit()
    return {"message": f"'{course.title}' dersine başarıyla kaydoldunuz."}


# --- HAFTALIK MATERYALLER ---
@router.post("/{course_id}/materials", response_model=MaterialOut, status_code=status.HTTP_201_CREATED)
def add_material(
    course_id: int,
    week_number: int = Form(..., ge=1),
    title: str = Form(...),
    content_text: str | None = Form(None),
    file: UploadFile | None = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.teacher, UserRole.director)),
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Ders bulunamadı.")
    check_course_owner_or_director(course, current_user)

    saved_path = None
    if file and file.filename:
        ext = os.path.splitext(file.filename)[1]
        unique_name = f"{uuid.uuid4().hex}{ext}"
        full_path = os.path.join(UPLOAD_DIR, unique_name)
        with open(full_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        saved_path = f"/uploads/{unique_name}"

    material = Material(
        course_id=course_id,
        week_number=week_number,
        title=title,
        content_text=content_text,
        file_path=saved_path,
    )
    db.add(material)
    db.commit()
    db.refresh(material)
    return material


@router.get("/{course_id}/materials", response_model=list[MaterialOut])
def list_materials(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Ders bulunamadı.")

    if current_user.role == UserRole.student:
        if not course.is_active:
            raise HTTPException(status_code=403, detail="Bu ders yayında değil.")
        enrolled = (
            db.query(Enrollment)
            .filter(Enrollment.student_id == current_user.id, Enrollment.course_id == course_id)
            .first()
        )
        if not enrolled:
            raise HTTPException(status_code=403, detail="Materyalleri görmek için önce derse kaydolmalısınız.")

    return (
        db.query(Material)
        .filter(Material.course_id == course_id)
        .order_by(Material.week_number.asc(), Material.id.asc())
        .all()
    )


@router.delete("/materials/{material_id}")
def delete_material(
    material_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.teacher, UserRole.director)),
):
    material = db.query(Material).filter(Material.id == material_id).first()
    if not material:
        raise HTTPException(status_code=404, detail="Materyal bulunamadı.")
    check_course_owner_or_director(material.course, current_user)

    if material.file_path:
        disk_path = material.file_path.lstrip("/")
        if os.path.exists(disk_path):
            os.remove(disk_path)

    db.delete(material)
    db.commit()
    return {"message": "Materyal silindi."}