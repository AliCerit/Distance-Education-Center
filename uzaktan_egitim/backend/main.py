import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from database import engine, Base, SessionLocal
from models import User, UserRole
from auth import hash_password
from routers import users, courses, questions, exams


def seed_default_director():
    db = SessionLocal()
    try:
        exists = db.query(User).filter(User.role == UserRole.director).first()
        if not exists:
            director = User(
                full_name="Sistem Müdürü",
                email="mudur@okul.com",
                password_hash=hash_password("mudur123"),
                role=UserRole.director,
            )
            db.add(director)
            db.commit()
            print("Varsayılan müdür oluşturuldu -> mudur@okul.com / mudur123")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    seed_default_director()
    yield


app = FastAPI(title="Uzaktan Eğitim Merkezi API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Yüklenen PDF/ders materyallerini tarayıcıdan erişilebilir yap
os.makedirs("uploads", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# Tüm API router'larını ekle
app.include_router(users.router)
app.include_router(courses.router)
app.include_router(questions.router)
app.include_router(exams.router)


@app.get("/")
def root():
    return {"status": "ok", "message": "Uzaktan Eğitim API çalışıyor."}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)