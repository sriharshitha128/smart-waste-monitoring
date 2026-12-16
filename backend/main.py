from datetime import datetime
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
import shutil, os, uuid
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
os.makedirs("uploads", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

def save_photo(file: UploadFile):
    ext = os.path.splitext(file.filename)[1]
    name = f"{uuid.uuid4().hex}{ext}"
    with open(os.path.join("uploads", name), "wb") as f:
        shutil.copyfileobj(file.file, f)
    return name

@app.post("/complaints/{cid}/photo")
def upload_photo(cid: int, file: UploadFile = File(...), db: Session = Depends(get_db),
                 user=Depends(auth.require_role("resident"))):
    c = db.get(models.Complaint, cid)
    if not c or c.resident_id != user.id:
        raise HTTPException(404, "Complaint not found")
    c.photo = save_photo(file)
    db.commit()
    return {"photo": c.photo}

@app.get("/workers", response_model=list[schemas.UserOut])
def list_workers(db: Session = Depends(get_db),
                 user=Depends(auth.require_role("admin"))):
    return db.query(models.User).filter_by(role="worker").all()

@app.put("/complaints/{cid}/assign/{worker_id}")
def assign(cid: int, worker_id: int, db: Session = Depends(get_db),
           user=Depends(auth.require_role("admin"))):
    c = db.get(models.Complaint, cid)
    w = db.get(models.User, worker_id)
    if not c or not w or w.role != "worker":
        raise HTTPException(404, "Complaint or worker not found")
    c.assigned_worker = worker_id
    c.status = "Assigned"
    db.commit()
    return {"message": "Assigned", "status": c.status}

@app.get("/complaints/assigned", response_model=list[schemas.ComplaintOut])
def my_assigned(db: Session = Depends(get_db),
                user=Depends(auth.require_role("worker"))):
    return db.query(models.Complaint).filter_by(assigned_worker=user.id).all()

@app.put("/complaints/{cid}/complete")
def complete(cid: int, db: Session = Depends(get_db),
             user=Depends(auth.require_role("worker"))):
    c = db.get(models.Complaint, cid)
    if not c or c.assigned_worker != user.id:
        raise HTTPException(404, "Not your complaint")
    c.status = "Completed"
    c.resolved_at = datetime.utcnow()
    db.commit()
    return {"message": "Completed"}

@app.get("/schedule")
def get_schedule(ward: str, db: Session = Depends(get_db)):
    return db.query(models.Schedule).filter_by(ward=ward).all()

@app.post("/schedule")
def add_schedule(ward: str, day: str, time: str, db: Session = Depends(get_db),
                 user=Depends(auth.require_role("admin"))):
    s = models.Schedule(ward=ward, day=day, time=time)
    db.add(s)
    db.commit()
    return {"message": "Added"}