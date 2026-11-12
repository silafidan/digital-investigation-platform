from datetime import datetime

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class User(Base): #Base burada SQLAlchemy database modeli olarak algılayacak.
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    #Burada Mappped  SQLAlchemy'ye bu attribute bir database kolonu ile eşleşecek diyor
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    #mapped_column -> kolonun database tarafındakş özelliklerini söylüyor
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False, default="investigator")
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False #kolon boş bırakılmaz
    )