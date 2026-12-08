from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from mysql.connector import Error as MySQLError

from backend.database import get_db_cursor
from backend.agent import process_chat
import re
from datetime import date, datetime, timedelta
import dateparser

# Temporary conversation memory for testing
conversations = {}

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
   allow_origins=[
    "http://localhost:5173",
    "http://localhost:5174",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:5174",
],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(MySQLError)
async def mysql_error_handler(request, exc):
    return JSONResponse(
        status_code=503,
        content={"detail": "Database connection is temporarily unavailable."},
    )

class Patient(BaseModel):
    name: str
    national_id: str

class Appointment(BaseModel):
    patient_id: int
    department: str
    doctor_id: int
    appointment_date: str
    appointment_time: str

class RescheduleAppointment(BaseModel):
    appointment_date: str
    appointment_time: str

class ChatRequest(BaseModel):
    message: str
    conversation_id: str = "test-conversation"


@app.post("/appointments")
def create_appointment(appointment: Appointment):
    check_query = """
    SELECT id FROM appointments
    WHERE doctor_id = %s
    AND appointment_date = %s
    AND appointment_time = %s
"""

    check_values = (
    appointment.doctor_id,
    appointment.appointment_date,
    appointment.appointment_time
)

    query = """
    INSERT INTO appointments
    (patient_id, department, doctor_id, appointment_date, appointment_time)
    VALUES (%s, %s, %s, %s, %s)
"""

    values = (
    appointment.patient_id,
    appointment.department,
    appointment.doctor_id,
    appointment.appointment_date,
    appointment.appointment_time
)
    
    with get_db_cursor(write=True) as cursor:
        cursor.execute(check_query, check_values)

        existing_appointment = cursor.fetchone()

        if existing_appointment:
            return {"message": "Sorry, this doctor is already booked at this time."}

        cursor.execute(query, values)

    return {"message": "Appointment booked successfully"}

@app.get("/")
def home():
    return{"message": "Welcome to the Hospital AI Assistant"}

@app.get("/hello")
def hello():
    return {"message": "Hello from the hospital!"}

@app.get("/departments")
def departments():
    return {
        "departments": [
            "Dermatology",
            "Cardiology",
            "Pediatrics",
            "Neurology"
        ]
    }


@app.get("/doctors")
def get_doctors():
    with get_db_cursor(dictionary=True) as cursor:
        query = "SELECT * FROM doctors"
        cursor.execute(query)
        doctors = cursor.fetchall()
    return {"doctors": doctors}


@app.get("/appointments")
def get_appointments():
    query = """
        SELECT
            appointments.id,
            patients.name AS patient_name,
            doctors.name AS doctor_name,
            doctors.department,
            appointments.appointment_date,
            appointments.appointment_time
        FROM appointments
        JOIN patients
            ON appointments.patient_id = patients.id
        JOIN doctors
            ON appointments.doctor_id = doctors.id
    """

    with get_db_cursor(dictionary=True) as cursor:
        cursor.execute(query)
        appointments = cursor.fetchall()

    for appointment in appointments:
        appointment["appointment_time"] = str(appointment["appointment_time"])

    return {"appointments": appointments}

@app.delete("/appointments/{appointment_id}")
def cancel_appointment(appointment_id: int):
    query = """
        DELETE FROM appointments
        WHERE id = %s
    """

    with get_db_cursor(write=True) as cursor:
        cursor.execute(query, (appointment_id,))

    return {"message": "Appointment cancelled successfully"}


@app.put("/appointments/{appointment_id}")
def reschedule_appointment(
    appointment_id: int,
    new_appointment: RescheduleAppointment
):
    # Check if the appointment exists
    check_appointment = """
        SELECT doctor_id
        FROM appointments
        WHERE id = %s
    """

    # Check if the new time is already booked
    check_time = """
        SELECT id
        FROM appointments
        WHERE doctor_id = %s
        AND appointment_date = %s
        AND appointment_time = %s
        AND id != %s
    """

    # Update the appointment
    update_query = """
        UPDATE appointments
        SET appointment_date = %s,
            appointment_time = %s
        WHERE id = %s
    """

    with get_db_cursor(write=True) as cursor:
        cursor.execute(check_appointment, (appointment_id,))
        appointment = cursor.fetchone()

        if not appointment:
            return {"message": "Appointment not found"}

        doctor_id = appointment[0]
        cursor.execute(
            check_time,
            (
                doctor_id,
                new_appointment.appointment_date,
                new_appointment.appointment_time,
                appointment_id
            )
        )

        existing_appointment = cursor.fetchone()

        if existing_appointment:
            return {"message": "Sorry, this doctor is already booked at this time."}

        cursor.execute(
            update_query,
            (
                new_appointment.appointment_date,
                new_appointment.appointment_time,
                appointment_id
            )
        )

    return {"message": "Appointment rescheduled successfully"}


@app.get("/doctors/{department}")
def get_doctors_by_department(department: str):
    query = """
        SELECT * FROM doctors
        WHERE department = %s
    """

    with get_db_cursor(dictionary=True) as cursor:
        cursor.execute(query, (department,))
        doctors = cursor.fetchall()

    return {"doctors": doctors}

@app.post("/patient")
def patient(patient: Patient):
    query = "INSERT INTO patients (name, national_id) VALUES (%s, %s)"
    values = (patient.name, patient.national_id)

    with get_db_cursor(write=True) as cursor:
        cursor.execute(query, values)

    return {"message": "Patient saved successfully"}



@app.post("/chat")
def chat(request: ChatRequest):
    return process_chat(request.conversation_id, request.message)
