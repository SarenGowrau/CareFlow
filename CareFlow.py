import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime
import hashlib


st.set_page_config(
    page_title="Smart Hospital System",
    page_icon="🏥",
    layout="wide"
)

st.title("🏥 CareFLow Hospital Management System")
st.caption("Emergency-aware • Accessible • Doctor-optimized")


# ------------------ DB CONNECTION ------------------
if "conn" not in st.session_state:
    st.session_state.conn = sqlite3.connect("hospital.db", check_same_thread=False)
    st.session_state.c = st.session_state.conn.cursor()
    st.session_state.c.execute("PRAGMA journal_mode=WAL;")

conn = st.session_state.conn
c = st.session_state.c
conn.commit()


# ------------------ TABLES ------------------
c.execute("""
CREATE TABLE IF NOT EXISTS doctors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    department TEXT,
    phone TEXT,
    password_hash TEXT
)
""")

c.execute("""
CREATE TABLE IF NOT EXISTS patients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    age INTEGER,
    phone TEXT
)
""")

c.execute("""
CREATE TABLE IF NOT EXISTS appointments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER,
    doctor_id INTEGER,
    department TEXT,
    date TEXT,
    time TEXT,
    emergency INTEGER,
    status TEXT,
    FOREIGN KEY (patient_id) REFERENCES patients(id),
    FOREIGN KEY (doctor_id) REFERENCES doctors(id)
)
""")


conn.commit()

# ------------------ HELPERS ------------------
def doctor_available(doctor_id, date, time):
    c.execute("""
        SELECT 1 FROM appointments
        WHERE doctor_id=? AND date=? AND time=?
    """, (doctor_id, date, time))
    return c.fetchone() is None

def auto_assign_doctor(department, date, time):
    c.execute("""
        SELECT id FROM doctors
        WHERE department=?
        ORDER BY id
    """, (department,))
    doctors = c.fetchall()


    for (doc_id,) in doctors:
        if doctor_available(doc_id, date, time):
            return doc_id

    return None

def calculate_risk_score(age, visit_count, emergency):
    score = 0

    if emergency:
        score += 50

    if age >= 60:
        score += 30
    elif age >= 40:
        score += 15

    if visit_count >= 3:
        score += 10

    if score >= 50:
        level = "🔴 High Risk"
    elif score >= 20:
        level = "🟡 Medium Risk"
    else:
        level = "🟢 Low Risk"

    return score, level


# ------------------ UI ------------------

st.sidebar.title("CodeFlayers Hospital🏥")
st.sidebar.caption("Smart Hospital System")

menu = st.sidebar.radio(
    "Navigate",
    [
        "📊 Dashboard",
        "➕ Add Doctor",
        "➕ Add Patient",
        "📅 Book Appointment",
        "📋 Appointments Table",
        "🚨 Emergency Queue",
        "🩺 Doctor Login",
        "📜 Patient History",
        "⬇️ Export Reports"
    ], index=0
)

# ------------------ DASHBOARD ------------------
if "Dashboard" in menu:
    st.header("📊 Hospital Overview Dashboard")
    st.caption("Live operational insights")
    st.divider()

    # Metrics
    c.execute("SELECT COUNT(*) FROM doctors")
    total_doctors = c.fetchone()[0]

    c.execute("SELECT COUNT(*) FROM patients")
    total_patients = c.fetchone()[0]

    c.execute("SELECT COUNT(*) FROM appointments")
    total_appointments = c.fetchone()[0]

    c.execute("SELECT COUNT(*) FROM appointments WHERE emergency=1")
    emergency_cases = c.fetchone()[0]

    today = datetime.now().strftime("%Y-%m-%d")
    c.execute("SELECT COUNT(*) FROM appointments WHERE date=?", (today,))
    today_appointments = c.fetchone()[0]

    col1, col2, col3 = st.columns(3)
    col4, col5 = st.columns(2)

    col1.metric("👨‍⚕️ Doctors", total_doctors)
    col2.metric("🧑‍🤝‍🧑 Patients", total_patients)
    col3.metric("📅 Appointments", total_appointments)

    col4.metric("🚨 Emergency Cases", emergency_cases)
    col5.metric("📆 Today", today_appointments)

    st.divider()

    # Emergency Preview
    st.subheader("🚨 Recent Emergency Cases")

    c.execute("""
        SELECT p.name, d.name, a.department, a.date, a.time
        FROM appointments a
        JOIN patients p ON a.patient_id = p.id
        JOIN doctors d ON a.doctor_id = d.id
        WHERE a.emergency=1
        ORDER BY a.date DESC, a.time DESC
        LIMIT 5
    """)
    rows = c.fetchall()

    if rows:
        for r in rows:
            st.error(f"{r[0]} → Dr. {r[1]} ({r[2]}) | {r[3]} {r[4]}")
    else:
        st.success("No active emergency cases")


# ------------------ ADD DOCTOR ------------------
if "Add Doctor" in menu:
    with st.container():
        st.header("👨‍⚕️ Add New Doctor")
        st.caption("Register doctors with department and contact details")
        st.divider()

    col1, col2 = st.columns(2)

    with col1:
        name = st.text_input("Doctor Name")

    with col2:
        dept = st.text_input("Department")

    phone = st.text_input("Phone")

    password = st.text_input("Set Password", type="password")

    st.divider()
    if st.button("➕ Add Doctor", use_container_width=False, disabled=not (name and dept and phone and password)):


        name = name.strip().title()
        dept = dept.strip().title()

        if not name or not dept or not phone:
            st.error("All fields are required")
        else:
            c.execute(
                "SELECT 1 FROM doctors WHERE name=? AND department=? AND phone=?",
                (name, dept, phone)
            )

            if c.fetchone():
                st.error("Doctor already exists")
            else:
                password_hash = hashlib.sha256(password.encode()).hexdigest()

                c.execute(
                "INSERT INTO doctors (name, department, phone, password_hash) VALUES (?, ?, ?, ?)",
                (name, dept, phone, password_hash)
                )

                conn.commit()
                st.success("Doctor added successfully")

# ------------------ ADD PATIENT ------------------
elif "Add Patient" in menu:
    with st.container():
        st.header("🧑‍🤝‍🧑 Add New Patient")
        st.caption("Create patient records for appointments and history")
        st.divider()

    col1, col2 = st.columns(2)

    with col1:
        name = st.text_input("Patient Name")
        age = st.number_input("Age", min_value=0, max_value=120)

    with col2:
        phone = st.text_input("Phone")

    st.divider()
    if st.button("➕ Add Patient", use_container_width=False, disabled=not (name and age and phone)):
        if not name or not phone:
            st.error("All fields are required")
        else:
            patient = name.strip().title()

            c.execute(
                "SELECT 1 FROM patients WHERE name=? AND phone=?",
                (patient, phone)
            )

            if c.fetchone():
                st.error("Patient already exists")
            else:
                c.execute(
                    "INSERT INTO patients (name, age, phone) VALUES (?, ?, ?)",
                    (patient, age, phone)
                )
                conn.commit()
                st.success("Patient added successfully")

 # ------------------ BOOK APPOINTMENT ------------------
elif "Book Appointment" in menu:
    with st.container():
        st.header("📅 Book Appointment")
        st.caption("Auto-assign doctors and manage emergency cases")
        st.divider()


    patient = st.text_input("Patient Name")

    c.execute("SELECT DISTINCT department FROM doctors")
    depts = [d[0] for d in c.fetchall()]

    if not depts:
        st.warning("No doctors available. Please add doctors first.")
        st.stop()

    col1, col2 = st.columns(2)

    with col1:
        dept = st.selectbox("Department", depts)

    with col2:
        date = st.date_input("Date").strftime("%Y-%m-%d")
    time = st.time_input("Time").strftime("%H:%M")

    emergency = st.checkbox("🚨 Emergency Case")

    st.divider()
    if st.button("📅 Book Appointment", use_container_width=False, disabled=not (patient and dept and date and time)):

        if not patient.strip():
            st.error("Patient name is required")
            st.stop()

        patient_name = patient.strip().title()

        c.execute("SELECT id FROM patients WHERE name=?", (patient_name,))
        row = c.fetchone()

        if not row:
            st.error("Patient not registered")
            st.stop()
        patient_id = row[0]


        c.execute("""
            SELECT 1 FROM appointments
            WHERE patient_id=? AND date=? AND time=?
            """, (patient_id, date, time))

        if c.fetchone():
            st.error("Patient already has an appointment at this time")
            st.stop()

        doctor_id = auto_assign_doctor(dept, date, time)

        if not doctor_id:
            st.error("❌ No doctor available")
            st.stop()

        c.execute("""
        INSERT INTO appointments
        (patient_id, doctor_id, department, date, time, emergency, status)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            patient_id,
            doctor_id,
            dept,
            date,
            time,
            int(emergency),
            "Emergency" if emergency else "Booked"
        ))
        conn.commit()

        c.execute("SELECT name FROM doctors WHERE id=?", (doctor_id,))
        doc_name = c.fetchone()[0]

        st.success(f"✅ Appointment booked with Dr. {doc_name} at {time}")



# ------------------ APPOINTMENTS TABLE ------------------
elif "Appointments Table" in menu:
    with st.container():
        st.header("📋 All Appointments")
        st.caption("Live overview of hospital scheduling")
        st.divider()

    c.execute("""
        SELECT 
            a.id,
            p.name AS patient,
            d.name AS doctor,
            a.department,
            a.date,
            a.time,
            a.emergency,
            a.status
        FROM appointments a
        JOIN patients p ON a.patient_id = p.id
        JOIN doctors d ON a.doctor_id = d.id
        ORDER BY a.emergency DESC, a.date, a.time, a.id
    """)

    rows = c.fetchall()

    if rows:
        df = pd.DataFrame([
            {
                "ID": r[0],
                "Patient": r[1],
                "Doctor": r[2],
                "Department": r[3],
                "Date": r[4],
                "Time": r[5],
                "Emergency": "🚨 YES" if r[6] else "NO",
                "Status": r[7]
            }
            for r in rows
        ])

        st.dataframe(df, hide_index=True, use_container_width=True)
    else:
        st.info("No appointments found")

# ------------------ EMERGENCY QUEUE ------------------
elif "Emergency Queue" in menu:
    with st.container():
        st.header("🚨 Emergency Priority Queue")
        st.caption("Critical cases sorted by urgency and time")
        st.divider()

    c.execute("""
    SELECT 
        p.id,
        p.name,
        p.age,
        d.name,
        a.department,
        a.date,
        a.time
    FROM appointments a
    JOIN patients p ON a.patient_id = p.id
    JOIN doctors d ON a.doctor_id = d.id
    WHERE a.emergency=1
    ORDER BY a.date, a.time
""")


    rows = c.fetchall()

    if rows:
        for r in rows:
            patient_id, patient_name, age, doctor_name, dept, date, time = r

            # count previous visits
            c.execute(
            "SELECT COUNT(*) FROM appointments WHERE patient_id=?",
            (patient_id,)
            )
            visit_count = c.fetchone()[0]

            score, level = calculate_risk_score(age, visit_count, True)

            st.error(
            f"🚨 {patient_name} (Age {age}) → Dr. {doctor_name} ({dept}) | "
            f"{date} {time} | Risk: {level} ({score})"
            )

    else:
        st.success("No emergency cases")

# ------------------ DOCTOR LOGIN ------------------
elif "Doctor Login" in menu:
    with st.container():
        st.header("👨‍⚕️ Doctor Portal")
        st.caption("View and manage assigned appointments")
        st.divider()


    doctor_name_input = st.text_input("Doctor Name")
    doctor_password = st.text_input("Password", type="password")

    st.divider()
    if st.button("🔐 Login", use_container_width=False, disabled=not (doctor_name_input and doctor_password)):
        doctor_name = doctor_name_input.strip().title()

        password_hash = hashlib.sha256(doctor_password.encode()).hexdigest()

        c.execute(
                "SELECT id, name FROM doctors WHERE name=? AND password_hash=?",
                (doctor_name, password_hash)
                )                  

        doc = c.fetchone()

        if not doc:
            st.error("Doctor not found")
            st.stop()

        doctor_id, doctor_name = doc
        st.success(f"Welcome Dr. {doctor_name}")
        st.session_state["doctor_id"] = doctor_id

    if "doctor_id" in st.session_state:
        c.execute("""
            SELECT 
                a.id,
                p.name,
                a.date,
                a.time,
                a.emergency,
                a.status
            FROM appointments a
            JOIN patients p ON a.patient_id = p.id
            WHERE a.doctor_id=?
            ORDER BY a.emergency DESC, a.date, a.time
        """, (st.session_state["doctor_id"],))
        apps = c.fetchall()
        st.divider()
        if st.button("🚪 Logout", use_container_width=False):
            del st.session_state["doctor_id"]
            st.rerun()

        if apps:
            for a in apps:
                a_id, patient, date, time, emergency, status = a
                flag = "🚨" if emergency else ""
                st.write(f"{flag} {patient} | {date} {time} | Status: {status}")
                st.divider()
                if st.button("✅ Mark Completed", use_container_width=False, key=f"done_{a_id}"):
                    c.execute(
                        "UPDATE appointments SET status='Completed' WHERE id=?",
                        (a_id,)
                    )
                    conn.commit()
                    st.success("Marked completed")
        else:
            st.info("No appointments")

# ------------------ PATIENT HISTORY ------------------
elif "Patient History" in menu:
    with st.container():
        st.header("🗂 Patient Visit History")
        st.caption("Complete appointment and treatment timeline")
        st.divider()

    patient_input = st.text_input("Patient Name")
    st.divider()
    if st.button("📜 View History", use_container_width=True):
        patient = patient_input.strip().title()

        if not patient:
            st.warning("Please enter patient name")
            st.stop()

        c.execute("SELECT id FROM patients WHERE name=?", (patient,))
        row = c.fetchone()

        if not row:
            st.info("No patient found")
            st.stop()

        patient_id = row[0]

        c.execute("""
            SELECT 
                d.name,
                a.date,
                a.time,
                a.emergency,
                a.status
            FROM appointments a
            JOIN doctors d ON a.doctor_id = d.id
            WHERE a.patient_id=?
        """, (patient_id,))
        data = c.fetchall()

        if data:
            for d in data:
                st.write(
                    f"Doctor: {d[0]} | {d[1]} {d[2]} | "
                    f"Emergency: {'YES' if d[3] else 'NO'} | Status: {d[4]}"
                )
        else:
            st.info("No visit history found")



# ------------------ EXPORT REPORTS ------------------
elif "Export Reports" in menu:
    with st.container():
        st.header("⬇️ Export Reports")
        st.caption("Download hospital data for analysis and records")
        st.divider()

    c.execute("""
    SELECT 
        a.id,
        p.name,
        d.name,
        a.department,
        a.date,
        a.time,
        a.emergency,
        a.status
    FROM appointments a
    JOIN patients p ON a.patient_id = p.id
    JOIN doctors d ON a.doctor_id = d.id
""")
    rows = c.fetchall()


    if rows:
        
        df = pd.DataFrame(
            rows,
            columns=["ID", "Patient", "Doctor", "Department", "Date", "Time", "Emergency", "Status"]
        )
        df["Emergency"] = df["Emergency"].map({1: "YES", 0: "NO"})

        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇️ Download Appointments CSV",
            csv,
            "appointments_report.csv",
            "text/csv"
        )
    else:
        st.info("No data to export")