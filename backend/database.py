from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# مسار ملف قاعدة البيانات المحلية
DB_PATH = Path(__file__).resolve().with_name("crm_database.db")
SQLALCHEMY_DATABASE_URL = f"sqlite:///{DB_PATH.as_posix()}"

# إنشاء محرك الاتصال بقاعدة البيانات
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)

# إنشاء الجلسة (Session) للتفاعل مع البيانات
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# الفئة الأساسية لتحديد الجداول (Models)
Base = declarative_base()

# دالة مخصصة لفتح وإغلاق الاتصال بقاعدة البيانات مع كل طلب API
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
