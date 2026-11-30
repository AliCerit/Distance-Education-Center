from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy.sql.expression import func

from database import get_db
from models import User, UserRole, Course, QuestionPool, Enrollment
from schemas import (
    QuestionPoolCreate,
    QuestionPoolUpdate,
    QuestionPoolTeacherOut,
    QuestionPoolStudentOut,
    PracticeCheckRequest,
)
from auth import get_current_user, require_roles, check_course_owner_or_director

router = APIRouter(prefix="/api", tags=["Soru Havuzu ve Alıştırma"])


@router.post(
    "/courses/{course_id}/pool",
    response_model=QuestionPoolTeacherOut,
    status_code=status.HTTP_201_CREATED,
)
def add_pool_question(
    course_id: int,
    payload: QuestionPoolCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.teacher, UserRole.director)),
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Ders bulunamadı.")
    check_course_owner_or_director(course, current_user)

    q = QuestionPool(course_id=course_id, **payload.model_dump())
    db.add(q)
    db.commit()
    db.refresh(q)
    return q


@router.get("/courses/{course_id}/pool", response_model=list[QuestionPoolTeacherOut])
def list_pool_questions(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.teacher, UserRole.director)),
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Ders bulunamadı.")
    check_course_owner_or_director(course, current_user)

    return db.query(QuestionPool).filter(QuestionPool.course_id == course_id).all()


@router.put("/pool/{question_id}", response_model=QuestionPoolTeacherOut)
def update_pool_question(
    question_id: int,
    payload: QuestionPoolUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.teacher, UserRole.director)),
):
    q = db.query(QuestionPool).filter(QuestionPool.id == question_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Soru bulunamadı.")
    check_course_owner_or_director(q.course, current_user)

    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(q, key, value)

    db.commit()
    db.refresh(q)
    return q


@router.delete("/pool/{question_id}")
def delete_pool_question(
    question_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.teacher, UserRole.director)),
):
    q = db.query(QuestionPool).filter(QuestionPool.id == question_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Soru bulunamadı.")
    check_course_owner_or_director(q.course, current_user)

    db.delete(q)
    db.commit()
    return {"message": "Soru havuzdan silindi."}


# --- ÖĞRENCİ RASTGELE ALIŞTIRMA (3 - 5 SORU) ---
@router.get("/courses/{course_id}/practice", response_model=list[QuestionPoolStudentOut])
def get_random_practice_questions(
    course_id: int,
    count: int = Query(default=5, ge=3, le=5, description="Gelecek rastgele soru sayısı (3-5)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    course = db.query(Course).filter(Course.id == course_id, Course.is_active == True).first()
    if not course:
        raise HTTPException(status_code=404, detail="Aktif ders bulunamadı.")

    if current_user.role == UserRole.student:
        enrolled = (
            db.query(Enrollment)
            .filter(Enrollment.student_id == current_user.id, Enrollment.course_id == course_id)
            .first()
        )
        if not enrolled:
            raise HTTPException(status_code=403, detail="Alıştırma çözmek için derse kayıtlı olmalısınız.")

    questions = (
        db.query(QuestionPool)
        .filter(QuestionPool.course_id == course_id)
        .order_by(func.rand())
        .limit(count)
        .all()
    )
    if not questions:
        raise HTTPException(status_code=404, detail="Bu dersin soru havuzunda henüz soru yok.")
    return questions


@router.post("/courses/{course_id}/practice/check")
def check_practice_answers(
    course_id: int,
    payload: PracticeCheckRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q_ids = [a.question_id for a in payload.answers]
    questions = (
        db.query(QuestionPool)
        .filter(QuestionPool.course_id == course_id, QuestionPool.id.in_(q_ids))
        .all()
    )
    q_map = {q.id: q for q in questions}

    results = []
    correct_count = 0
    for ans in payload.answers:
        q = q_map.get(ans.question_id)
        if not q:
            continue
        is_correct = q.correct_opt.upper() == ans.selected.upper()
        if is_correct:
            correct_count += 1
        results.append({
            "question_id": q.id,
            "selected": ans.selected,
            "correct_opt": q.correct_opt,
            "is_correct": is_correct,
        })

    return {
        "total": len(results),
        "correct_count": correct_count,
        "wrong_count": len(results) - correct_count,
        "details": results,
    }