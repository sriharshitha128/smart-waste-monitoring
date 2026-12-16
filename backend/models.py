from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from database import Base

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    phone = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, default="resident")  # resident / worker / admin
    ward = Column(String, nullable=False)

class Complaint(Base):
    __tablename__ = "complaints"
    id = Column(Integer, primary_key=True, index=True)
    resident_id = Column(Integer, ForeignKey("users.id"))
    ward = Column(String, nullable=False)
    lat = Column(Float)
    lng = Column(Float)
    description = Column(String, nullable=False)
    photo = Column(String, nullable=True)
    status = Column(String, default="Pending")  # Pending / Assigned / Completed
    assigned_worker = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)

class Schedule(Base):
    __tablename__ = "schedule"
    id = Column(Integer, primary_key=True)
    ward = Column(String, nullable=False)
    day = Column(String, nullable=False)
    time = Column(String, nullable=False)