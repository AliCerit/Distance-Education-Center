# Distance Education Center (UZEM)

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-8.0%2B-4479A1?style=for-the-badge&logo=mysql&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-D71F00?style=for-the-badge&logo=sqlalchemy&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-38B2AC?style=for-the-badge&logo=tailwind-css&logoColor=white)

A full-stack **Distance Education Center (LMS)** web application powered by a **FastAPI + MySQL** REST API and a modern **HTML5 / Tailwind CSS / Vanilla JS** frontend. Designed with Role-Based Access Control (RBAC), weekly course material distribution, randomized question pool practice, and timed auto-graded online exams.

---

## Features

### Role-Based Access Control (RBAC)
* **Director (Super Admin):** Full system visibility and control. Manage all users (create accounts, change roles, activate/deactivate, delete), publish/unpublish or delete any course, assign courses to teachers, and jump directly into any course's content workspace.
* **Teacher:** Create, update, unpublish, or permanently delete courses. Upload weekly lecture notes and file attachments (PDF, slides, documents), perform full CRUD operations on a course-specific question pool, build timed exams (with one-click import from the question pool), and review student exam results with class average metrics.
* **Student:** Browse the active course catalog, enroll in courses, read or download weekly materials, practice with **3–5 randomly selected questions** from each course's question pool with instant feedback, take timed exams with a live countdown timer and auto-submission, and view/print their auto-graded exam history.

### Security & Architecture Highlights
* **Zero Answer Leakage:** Correct answers (`correct_opt`) are strictly stripped from student-facing Pydantic response schemas; all practice checks and exam grading happen exclusively on the backend.
* **Authentication & Ownership:** Password hashing via `bcrypt`, stateless `JWT` Bearer authentication, and strict endpoint-level ownership verification (`check_course_owner_or_director`).
* **Data Integrity:** Cascading deletes (`ON DELETE CASCADE`) keep the database clean when courses or users are removed, and unique constraints prevent duplicate enrollments or multiple attempts on the same exam.
* **Quick Demo Switcher:** Built-in collapsible quick-login widget on the login page (with optional auto-submit) for effortless testing across all roles.

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend** | Python, FastAPI, Uvicorn, Pydantic |
| **Database & ORM** | MySQL 8.0+, SQLAlchemy, PyMySQL |
| **Security** | PyJWT, Bcrypt, OAuth2 Password Bearer, CORS Middleware |
| **Frontend** | HTML5, Vanilla JavaScript (`fetch` API), Tailwind CSS (CDN), Google Material Symbols |

---

## Project Structure

```text
Distance-Education-Center/
├── backend/
│   ├── main.py              # FastAPI entry point, CORS, static uploads & default director seeding
│   ├── database.py          # MySQL connection engine & session management
│   ├── models.py            # SQLAlchemy ORM models (8 relational tables)
│   ├── schemas.py           # Pydantic request/response schemas
│   ├── auth.py              # Bcrypt hashing, JWT creation & RBAC dependencies
│   ├── seed.py              # Sample database seeder for demo & testing
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── users.py         # Auth (register/login) & director user management
│   │   ├── courses.py       # Course CRUD, enrollment & weekly material uploads
│   │   ├── questions.py     # Question pool CRUD & random 3–5 practice endpoints
│   │   └── exams.py         # Exam creation, taking, auto-grading & results
│   └── uploads/             # Stored course material files
└── frontend/
    ├── index.html           # Split-screen Login / Register portal & Quick Demo Login
    ├── api.js               # Centralized Fetch wrapper, JWT storage & route guards
    ├── teacher_panel.html   # Course, material, question pool & exam workspace
    ├── student_panel.html   # Catalog, weekly materials, practice & timed exam UI
    └── director_panel.html  # Global user, role & course administration dashboard
```

---

## Database Schema

Tables are automatically created on startup via SQLAlchemy (`Base.metadata.create_all`):

1. **`users`** — Accounts with `role` (`director`, `teacher`, `student`) and `is_active` status.
2. **`courses`** — Courses owned by a teacher with publish toggle (`is_active`).
3. **`enrollments`** — Unique `(student_id, course_id)` enrollment records.
4. **`materials`** — Weekly ordered lecture notes and uploaded file paths.
5. **`question_pool`** — Multiple-choice practice questions per course.
6. **`exams`** — Timed exam definitions per course.
7. **`exam_questions`** — Exam questions, options, correct answers, and point weights.
8. **`exam_submissions`** — Auto-graded student scores with a unique `(exam_id, student_id)` constraint.

---

## API Endpoints Overview

| Module | Method & Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| **Auth** | `POST /api/auth/register` | Public | Register a new `student` or `teacher` |
| **Auth** | `POST /api/auth/login` | Public | Authenticate and receive a JWT token |
| **Director** | `GET /api/director/users` | Director | List all registered users |
| **Director** | `PATCH /api/director/users/{id}/role` | Director | Change a user's role |
| **Director** | `PATCH /api/director/users/{id}/toggle-active` | Director | Activate or suspend a user account |
| **Director** | `DELETE /api/director/users/{id}` | Director | Permanently delete a user |
| **Courses** | `POST /api/courses` | Teacher / Director | Create a new course |
| **Courses** | `GET /api/courses` | Authenticated | List courses (filtered by role) |
| **Courses** | `PATCH /api/courses/{id}/toggle-active` | Owner / Director | Publish or unpublish a course |
| **Courses** | `DELETE /api/courses/{id}` | Owner / Director | Delete a course and all related data |
| **Courses** | `POST /api/courses/{id}/enroll` | Student | Enroll in an active course |
| **Materials** | `POST /api/courses/{id}/materials` | Owner / Director | Upload weekly text/file material |
| **Materials** | `GET /api/courses/{id}/materials` | Enrolled / Owner / Director | List course materials ordered by week |
| **Pool** | `POST / PUT / DELETE /api/.../pool` | Owner / Director | Full CRUD on course question pool |
| **Practice** | `GET /api/courses/{id}/practice?count=5` | Enrolled Student | Fetch 3–5 random questions (`ORDER BY RAND()`) |
| **Practice** | `POST /api/courses/{id}/practice/check` | Authenticated | Validate practice answers on server |
| **Exams** | `POST /api/courses/{id}/exams` | Owner / Director | Create an exam with questions & points |
| **Exams** | `GET /api/exams/{id}` | Enrolled Student | Fetch exam questions (without answer key) |
| **Exams** | `POST /api/exams/{id}/submit` | Student | Submit answers for instant auto-grading |
| **Results** | `GET /api/students/me/results` | Student | View personal exam history |
| **Results** | `GET /api/exams/{id}/results` | Owner / Director | View all student submissions for an exam |

---

## Getting Started

### Prerequisites
* **Python 3.11+**
* **MySQL Server 8.0+**

### 1. Clone the Repository
```bash
git clone [https://github.com/AliCerit/Distance-Education-Center.git](https://github.com/AliCerit/Distance-Education-Center.git)
cd Distance-Education-Center
```

### 2. Create the MySQL Database
Run the following SQL statement in MySQL Workbench or MySQL CLI:
```sql
CREATE DATABASE uzaktan_egitim CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 3. Install Python Dependencies
```bash
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate

pip install fastapi uvicorn sqlalchemy pymysql cryptography bcrypt pyjwt "pydantic[email]" python-multipart
```

### 4. Configure Database Credentials
Update your MySQL username and password in `backend/database.py`:
```python
DATABASE_URL = "mysql+pymysql://root:YOUR_PASSWORD@localhost:3306/uzaktan_egitim"
```

### 5. Seed Sample Data (Optional)
Populate the database with sample teachers, students, courses, weekly materials, question pools, exams, and submissions:
```bash
cd backend
python seed.py
```

### 6. Run the Application

**Start the Backend API:**
```bash
cd backend
python -m uvicorn main:app --reload
```
* API Base URL: `http://127.0.0.1:8000`
* Interactive Swagger Docs: `http://127.0.0.1:8000/docs`
* ReDoc Documentation: `http://127.0.0.1:8000/redoc`

**Start the Frontend Server (in a separate terminal):**
```bash
cd frontend
python -m http.server 5500
```
* Open in browser: `http://127.0.0.1:5500/index.html`

---

## Demo Accounts

When `seed.py` is executed (or on initial startup for the default director), the following credentials are available:

| Role | Email | Password | Notes |
| :--- | :--- | :--- | :--- |
| **Director** | `mudur@okul.com` | `mudur123` | Default seeded admin with full access |
| **Teacher** | `ahmet@okul.com` | `123456` | Database & Algorithms courses, graded exam results |
| **Teacher** | `selin@okul.com` | `123456` | REST API course & draft course |
| **Teacher** | `murat@okul.com` | `123456` | Suspended (`is_active=False`) account for auth testing |
| **Student** | `caner@okul.com` | `123456` | Enrolled in 2 courses; has an open REST API exam ready to take |
| **Student** | `zeynep@okul.com` | `123456` | Enrolled in 3 courses with completed exam history |

---

## License

This project is open-source and available under the [MIT License](LICENSE).
