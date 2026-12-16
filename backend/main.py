from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
import models, schemas, auth
from database import engine, get_db

models.Base.metadata.create_all(bind=engine)
app = FastAPI(title="Smart Waste Monitoring")

@app.get("/")
def home():
    return {"message": "Waste system running"}

@app.post("/register", response_model=schemas.UserOut)
def register(data: schemas.UserCreate, db: Session = Depends(get_db)):
    if db.query(models.User).filter_by(phone=data.phone).first():
        raise HTTPException(400, "Phone already registered")
    user = models.User(name=data.name, phone=data.phone, ward=data.ward,
                       role=data.role, password_hash=auth.hash_password(data.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@app.post("/login")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(models.User).filter_by(phone=form.username).first()
    if not user or not auth.verify_password(form.password, user.password_hash):
        raise HTTPException(401, "Wrong phone or password")
    return {"access_token": auth.create_token(user.id, user.role),
            "token_type": "bearer", "role": user.role}

@app.get("/me", response_model=schemas.UserOut)
def me(user=Depends(auth.get_current_user)):
    return user

@app.post("/complaints", response_model=schemas.ComplaintOut)
def create_complaint(data: schemas.ComplaintCreate, db: Session = Depends(get_db),
                     user=Depends(auth.require_role("resident"))):
    c = models.Complaint(resident_id=user.id, **data.model_dump())
    db.add(c)
    db.commit()
    db.refresh(c)
    return c

@app.get("/complaints/mine", response_model=list[schemas.ComplaintOut])
def my_complaints(db: Session = Depends(get_db),
                  user=Depends(auth.require_role("resident"))):
    return db.query(models.Complaint).filter_by(resident_id=user.id).all()

@app.get("/complaints", response_model=list[schemas.ComplaintOut])
def all_complaints(db: Session = Depends(get_db),
                   user=Depends(auth.require_role("admin"))):
    return db.query(models.Complaint).all()