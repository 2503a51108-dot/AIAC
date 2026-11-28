from datetime import datetime, date
from typing import Optional
import os

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import create_engine, Column, Integer, String, Date, DateTime, Float, ForeignKey, Text, func
from sqlalchemy.orm import declarative_base, sessionmaker, Session

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./hospital.db")
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

class Patient(Base):
    __tablename__ = "patients"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    age = Column(Integer, nullable=False)
    gender = Column(String(30), default="Not specified")
    phone = Column(String(30), default="")
    email = Column(String(120), default="")
    address = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

class Doctor(Base):
    __tablename__ = "doctors"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    specialization = Column(String(100), nullable=False)
    phone = Column(String(30), default="")
    email = Column(String(120), default="")
    availability = Column(String(120), default="Mon-Fri")

class Appointment(Base):
    __tablename__ = "appointments"
    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("doctors.id"), nullable=False)
    appointment_date = Column(Date, nullable=False)
    appointment_time = Column(String(20), nullable=False)
    reason = Column(Text, default="")
    status = Column(String(30), default="Scheduled")
    created_at = Column(DateTime, default=datetime.utcnow)

class HealthRecord(Base):
    __tablename__ = "health_records"
    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("doctors.id"), nullable=True)
    visit_date = Column(Date, default=date.today)
    notes = Column(Text, nullable=False)
    prescription = Column(Text, default="")

class Medicine(Base):
    __tablename__ = "medicines"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    quantity = Column(Integer, default=0)
    unit_price = Column(Float, default=0)
    expiry_date = Column(Date, nullable=True)

class LabTest(Base):
    __tablename__ = "lab_tests"
    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    test_name = Column(String(120), nullable=False)
    test_date = Column(Date, default=date.today)
    result = Column(Text, default="Pending")
    status = Column(String(30), default="Pending")

class Bill(Base):
    __tablename__ = "bills"
    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    description = Column(String(200), nullable=False)
    amount = Column(Float, nullable=False)
    status = Column(String(30), default="Unpaid")
    bill_date = Column(Date, default=date.today)

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Smart Hospital Management API", version="1.0.0",
              description="Academic prototype API. Not for real clinical use.")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"]
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class PatientIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    age: int = Field(ge=0, le=120)
    gender: str = "Not specified"
    phone: str = ""
    email: str = ""
    address: str = ""

class DoctorIn(BaseModel):
    name: str
    specialization: str
    phone: str = ""
    email: str = ""
    availability: str = "Mon-Fri"

class AppointmentIn(BaseModel):
    patient_id: int
    doctor_id: int
    appointment_date: date
    appointment_time: str
    reason: str = ""

class StatusIn(BaseModel):
    status: str

class RecordIn(BaseModel):
    patient_id: int
    doctor_id: Optional[int] = None
    visit_date: date = Field(default_factory=date.today)
    notes: str
    prescription: str = ""

class MedicineIn(BaseModel):
    name: str
    quantity: int = Field(ge=0)
    unit_price: float = Field(ge=0)
    expiry_date: Optional[date] = None

class LabIn(BaseModel):
    patient_id: int
    test_name: str
    test_date: date = Field(default_factory=date.today)
    result: str = "Pending"
    status: str = "Pending"

class BillIn(BaseModel):
    patient_id: int
    description: str
    amount: float = Field(gt=0)
    status: str = "Unpaid"
    bill_date: date = Field(default_factory=date.today)

class SymptomIn(BaseModel):
    symptoms: str = Field(min_length=3, max_length=1000)

class PriorityIn(BaseModel):
    reason: str = ""
    appointment_date: date

def as_dict(obj):
    data = {c.name: getattr(obj, c.name) for c in obj.__table__.columns}
    return {k: (v.isoformat() if isinstance(v, (date, datetime)) else v) for k, v in data.items()}

@app.get("/")
def home():
    return {"message": "Smart Hospital Management API is running", "docs": "/docs"}

@app.get("/api/dashboard")
def dashboard(db: Session = Depends(get_db)):
    return {
        "patients": db.query(Patient).count(),
        "doctors": db.query(Doctor).count(),
        "appointments": db.query(Appointment).count(),
        "pending_labs": db.query(LabTest).filter(LabTest.status == "Pending").count(),
        "revenue": round(db.query(func.sum(Bill.amount)).filter(Bill.status == "Paid").scalar() or 0, 2),
        "unpaid_bills": db.query(Bill).filter(Bill.status == "Unpaid").count()
    }

@app.get("/api/patients")
def list_patients(db: Session = Depends(get_db)):
    return [as_dict(x) for x in db.query(Patient).order_by(Patient.id.desc()).all()]

@app.post("/api/patients")
def add_patient(data: PatientIn, db: Session = Depends(get_db)):
    obj = Patient(**data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return as_dict(obj)

@app.get("/api/doctors")
def list_doctors(db: Session = Depends(get_db)):
    return [as_dict(x) for x in db.query(Doctor).all()]

@app.post("/api/doctors")
def add_doctor(data: DoctorIn, db: Session = Depends(get_db)):
    obj = Doctor(**data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return as_dict(obj)

@app.get("/api/appointments")
def list_appointments(db: Session = Depends(get_db)):
    rows = db.query(Appointment).order_by(Appointment.appointment_date.desc()).all()
    result = []
    for x in rows:
        p, d = db.get(Patient, x.patient_id), db.get(Doctor, x.doctor_id)
        item = as_dict(x)
        item["patient_name"] = p.name if p else "Unknown"
        item["doctor_name"] = d.name if d else "Unknown"
        result.append(item)
    return result

@app.post("/api/appointments")
def add_appointment(data: AppointmentIn, db: Session = Depends(get_db)):
    if not db.get(Patient, data.patient_id): raise HTTPException(404, "Patient not found")
    if not db.get(Doctor, data.doctor_id): raise HTTPException(404, "Doctor not found")
    obj = Appointment(**data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return as_dict(obj)

@app.patch("/api/appointments/{appointment_id}")
def update_appointment(appointment_id: int, data: StatusIn, db: Session = Depends(get_db)):
    obj = db.get(Appointment, appointment_id)
    if not obj: raise HTTPException(404, "Appointment not found")
    if data.status not in ["Scheduled", "Completed", "Cancelled"]:
        raise HTTPException(400, "Invalid status")
    obj.status = data.status; db.commit(); db.refresh(obj)
    return as_dict(obj)

@app.get("/api/records")
def list_records(db: Session = Depends(get_db)):
    rows = db.query(HealthRecord).order_by(HealthRecord.id.desc()).all()
    return [{**as_dict(x), "patient_name": (db.get(Patient, x.patient_id).name if db.get(Patient, x.patient_id) else "Unknown")} for x in rows]

@app.post("/api/records")
def add_record(data: RecordIn, db: Session = Depends(get_db)):
    if not db.get(Patient, data.patient_id): raise HTTPException(404, "Patient not found")
    obj = HealthRecord(**data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return as_dict(obj)

@app.get("/api/medicines")
def list_medicines(db: Session = Depends(get_db)):
    return [as_dict(x) for x in db.query(Medicine).all()]

@app.post("/api/medicines")
def add_medicine(data: MedicineIn, db: Session = Depends(get_db)):
    obj = Medicine(**data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return as_dict(obj)

@app.get("/api/lab-tests")
def list_labs(db: Session = Depends(get_db)):
    rows = db.query(LabTest).order_by(LabTest.id.desc()).all()
    return [{**as_dict(x), "patient_name": (db.get(Patient, x.patient_id).name if db.get(Patient, x.patient_id) else "Unknown")} for x in rows]

@app.post("/api/lab-tests")
def add_lab(data: LabIn, db: Session = Depends(get_db)):
    if not db.get(Patient, data.patient_id): raise HTTPException(404, "Patient not found")
    obj = LabTest(**data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return as_dict(obj)

@app.get("/api/bills")
def list_bills(db: Session = Depends(get_db)):
    rows = db.query(Bill).order_by(Bill.id.desc()).all()
    return [{**as_dict(x), "patient_name": (db.get(Patient, x.patient_id).name if db.get(Patient, x.patient_id) else "Unknown")} for x in rows]

@app.post("/api/bills")
def add_bill(data: BillIn, db: Session = Depends(get_db)):
    if not db.get(Patient, data.patient_id): raise HTTPException(404, "Patient not found")
    obj = Bill(**data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return as_dict(obj)

@app.post("/api/ai/appointment-priority")
def appointment_priority(data: PriorityIn):
    # Transparent rule-based demo, not a clinical triage system.
    text = data.reason.lower()
    urgent_terms = ["chest pain", "difficulty breathing", "severe bleeding", "unconscious", "stroke"]
    priority = "Urgent - seek immediate professional assessment" if any(t in text for t in urgent_terms) else "Routine - confirm with hospital staff"
    return {"suggested_priority": priority,
            "explanation": "Keyword-based academic demonstration only. It is not validated clinical triage and must not determine care."}

@app.post("/api/ai/symptom-guidance")
def symptom_guidance(data: SymptomIn):
    text = data.symptoms.lower()
    emergency_terms = ["chest pain", "difficulty breathing", "can't breathe", "unconscious", "severe bleeding", "stroke"]
    if any(t in text for t in emergency_terms):
        guidance = "These symptoms may indicate an emergency. Contact local emergency services or go to the nearest emergency department now."
    else:
        guidance = "Symptoms can have many causes. Please arrange an assessment with a qualified healthcare professional, especially if symptoms persist or worsen."
    return {"guidance": guidance,
            "notice": "This tool does not diagnose, recommend medicines, or replace a clinician. For emergencies, seek immediate care."}
