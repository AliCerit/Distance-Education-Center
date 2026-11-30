from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Örnek: mysql+pymysql://root:123456@localhost:3306/uzaktan_egitim
DATABASE_URL = "mysql+pymysql://root:1234@localhost:3306/uzaktan_egitim"

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True  # Kopan MySQL bağlantılarını otomatik yeniler
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()