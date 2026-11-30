from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from models import User, UserRole, Course, Enrollment, Exam, ExamQuestion, ExamSubmission
from schemas import (
    ExamCreate,
    ExamOut,
    ExamDetailStudentOut,
    ExamSubmitRequest,
    ExamSubmissionOut,
)
from auth import get_current_user, require_roles, check_course_owner_or_director

router = APIRouter(prefix="/api", tags=["Sınavlar ve Sonuçlar"])


@router.post(
    "/courses/{course_id}/exams",
    response_model=ExamOut,
    status_code=status.HTTP_201_CREATED,
)
def create_exam(
    course_id: int,
    payload: ExamCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.teacher, UserRole.director)),
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Ders bulunamadı.")
    check_course_owner_or_director(course, current_user)

    exam = Exam(
        course_id=course_id,
        title=payload.title,
        duration_minutes=payload.duration_minutes,
    )
    db.add(exam)
    db.flush()  # exam.id değerini almak için

    for q in payload.questions:
        db.add(ExamQuestion(exam_id=exam.id, **q.model_dump()))

    db.commit()
    db.refresh(exam)
    return exam


@router.get("/courses/{course_id}/exams", response_model=list[ExamOut])
def list_course_exams(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Exam).filter(Exam.course_id == course_id)
    if current_user.role == UserRole.student:
        query = query.filter(Exam.is_active == True)
    return query.order_by(Exam.id.desc()).all()


@router.patch("/exams/{exam_id}/toggle-active", response_model=ExamOut)
def toggle_exam_active(
    exam_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.teacher, UserRole.director)),
):
    exam = db.query(Exam).filter(Exam.id == exam_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Sınav bulunamadı.")
    check_course_owner_or_director(exam.course, current_user)

    exam.is_active = not exam.is_active
    db.commit()
    db.refresh(exam)
    return exam


@router.delete("/exams/{exam_id}")
def delete_exam(
    exam_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.teacher, UserRole.director)),
):
    exam = db.query(Exam).filter(Exam.id == exam_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Sınav bulunamadı.")
    check_course_owner_or_director(exam.course, current_user)

    db.delete(exam)
    db.commit()
    return {"message": f"'{exam.title}' sınavı silindi."}


@router.get("/exams/{exam_id}", response_model=ExamDetailStudentOut)
def get_exam_for_taking(
    exam_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    exam = db.query(Exam).filter(Exam.id == exam_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Sınav bulunamadı.")

    if current_user.role == UserRole.student:
        if not exam.is_active or not exam.course.is_active:
            raise HTTPException(status_code=403, detail="Bu sınav şu anda aktif değil.")
        enrolled = (
            db.query(Enrollment)
            .filter(Enrollment.student_id == current_user.id, Enrollment.course_id == exam.course_id)
            .first()
        )
        if not enrolled:
            raise HTTPException(status_code=403, detail="Sınava girmek için derse kayıtlı olmalısınız.")

    return exam


@router.post("/exams/{exam_id}/submit", response_model=ExamSubmissionOut)
def submit_exam(
    exam_id: int,
    payload: ExamSubmitRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.student)),
):
    exam = db.query(Exam).filter(Exam.id == exam_id, Exam.is_active == True).first()
    if not exam or not exam.course.is_active:
        raise HTTPException(status_code=404, detail="Aktif sınav bulunamadı.")

    enrolled = (
        db.query(Enrollment)
        .filter(Enrollment.student_id == current_user.id, Enrollment.course_id == exam.course_id)
        .first()
    )
    if not enrolled:
        raise HTTPException(status_code=403, detail="Bu dersin öğrencisi değilsiniz.")

    already_submitted = (
        db.query(ExamSubmission)
        .filter(ExamSubmission.exam_id == exam_id, ExamSubmission.student_id == current_user.id)
        .first()
    )
    if already_submitted:
        raise HTTPException(status_code=400, detail="Bu sınava zaten katıldınız.")

    answer_map = {a.question_id: a.selected.upper() for a in payload.answers}
    score = 0
    max_score = 0
    correct_count = 0

    for q in exam.questions:
        max_score += q.points
        if answer_map.get(q.id) == q.correct_opt.upper():
            score += q.points
            correct_count += 1

    wrong_count = len(exam.questions) - correct_count

    submission = ExamSubmission(
        exam_id=exam_id,
        student_id=current_user.id,
        score=score,
        max_score=max_score,
        correct_count=correct_count,
        wrong_count=wrong_count,
    )
    db.add(submission)
    db.commit()
    db.refresh(submission)
    return submission


@router.get("/students/me/results", response_model=list[ExamSubmissionOut])
def my_exam_results(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.student)),
):
    return (
        db.query(ExamSubmission)
        .filter(ExamSubmission.student_id == current_user.id)
        .order_by(ExamSubmission.submitted_at.desc())
        .all()
    )


@router.get("/exams/{exam_id}/results")
def exam_all_results(
    exam_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.teacher, UserRole.director)),
):
    """Öğretmen kendi sınavının, müdür tüm sınavların öğrenci sonuçlarını görür."""
    exam = db.query(Exam).filter(Exam.id == exam_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Sınav bulunamadı.")
    check_course_owner_or_director(exam.course, current_user)

    rows = (
        db.query(ExamSubmission, User.full_name, User.email)
        .join(User, User.id == ExamSubmission.student_id)
        .filter(ExamSubmission.exam_id == exam_id)
        .order_by(ExamSubmission.score.desc())
        .all()
    )
    return [
        {
            "submission_id": sub.id,
            "student_id": sub.student_id,
            "student_name": full_name,
            "student_email": email,
            "score": sub.score,
            "max_score": sub.max_score,
            "correct_count": sub.correct_count,
            "wrong_count": sub.wrong_count,
            "submitted_at": sub.submitted_at,
        }
        for sub, full_name, email in rows
    ]