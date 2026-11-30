from datetime import datetime
from typing import Literal
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from models import UserRole


# --- KULLANICI & AUTH ---
class UserRegister(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6)
    role: Literal["teacher", "student"]  # Dışarıdan müdür kaydı kapalı


class UserOut(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    role: UserRole
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserRoleUpdate(BaseModel):
    role: UserRole


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# --- DERS & MATERYAL ---
class CourseCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=150)
    description: str | None = None
    teacher_id: int | None = None  # Sadece müdür başka öğretmen adına açarken kullanır


class CourseUpdate(BaseModel):
    title: str | None = Field(None, min_length=2, max_length=150)
    description: str | None = None
    is_active: bool | None = None


class CourseOut(BaseModel):
    id: int
    title: str
    description: str | None
    teacher_id: int
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MaterialOut(BaseModel):
    id: int
    course_id: int
    week_number: int
    title: str
    content_text: str | None
    file_path: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- SORU HAVUZU & ALIŞTIRMA ---
OptionLetter = Literal["A", "B", "C", "D"]


class QuestionPoolCreate(BaseModel):
    question_text: str = Field(..., min_length=3)
    opt_a: str
    opt_b: str
    opt_c: str
    opt_d: str
    correct_opt: OptionLetter


class QuestionPoolUpdate(BaseModel):
    question_text: str | None = None
    opt_a: str | None = None
    opt_b: str | None = None
    opt_c: str | None = None
    opt_d: str | None = None
    correct_opt: OptionLetter | None = None


class QuestionPoolTeacherOut(BaseModel):
    """Öğretmen ve müdür için doğru şık dahil görünüm."""
    id: int
    course_id: int
    question_text: str
    opt_a: str
    opt_b: str
    opt_c: str
    opt_d: str
    correct_opt: str

    model_config = ConfigDict(from_attributes=True)


class QuestionPoolStudentOut(BaseModel):
    """Öğrenci alıştırmasında doğru şık gizlenir."""
    id: int
    course_id: int
    question_text: str
    opt_a: str
    opt_b: str
    opt_c: str
    opt_d: str

    model_config = ConfigDict(from_attributes=True)


class AnswerItem(BaseModel):
    question_id: int
    selected: OptionLetter


class PracticeCheckRequest(BaseModel):
    answers: list[AnswerItem]


# --- SINAVLAR ---
class ExamQuestionCreate(BaseModel):
    question_text: str = Field(..., min_length=3)
    opt_a: str
    opt_b: str
    opt_c: str
    opt_d: str
    correct_opt: OptionLetter
    points: int = Field(default=10, ge=1)


class ExamCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=150)
    duration_minutes: int = Field(default=30, ge=5)
    questions: list[ExamQuestionCreate] = Field(..., min_length=1)


class ExamOut(BaseModel):
    id: int
    course_id: int
    title: str
    duration_minutes: int
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ExamQuestionStudentOut(BaseModel):
    id: int
    question_text: str
    opt_a: str
    opt_b: str
    opt_c: str
    opt_d: str
    points: int

    model_config = ConfigDict(from_attributes=True)


class ExamDetailStudentOut(ExamOut):
    questions: list[ExamQuestionStudentOut]


class ExamSubmitRequest(BaseModel):
    answers: list[AnswerItem]


class ExamSubmissionOut(BaseModel):
    id: int
    exam_id: int
    student_id: int
    score: int
    max_score: int
    correct_count: int
    wrong_count: int
    submitted_at: datetime

    model_config = ConfigDict(from_attributes=True)