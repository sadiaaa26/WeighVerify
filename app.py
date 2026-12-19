
import streamlit as st
import sqlite3
import qrcode
import io

st.set_page_config(page_title="WeighVerify", page_icon="⚖️", layout="wide")

conn = sqlite3.connect("weighverify.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS instruments (
    instrument_id TEXT PRIMARY KEY,
    owner TEXT,
    instrument_type TEXT,
    location TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS inspections (
    inspection_id INTEGER PRIMARY KEY AUTOINCREMENT,
    instrument_id TEXT,
    inspection_date TEXT,
    inspector TEXT,
    result TEXT
)
""")

conn.commit()

st.title("⚖️ WeighVerify")
st.subheader("Digital Weighing Instrument Verification Portal")

menu = st.sidebar.selectbox(
    "Navigation",
    ["Dashboard", "Register Instrument", "Inspection",
     "Certificate", "Verify Certificate"]
)

if menu == "Dashboard":
    st.header("Dashboard")

    cursor.execute("SELECT COUNT(*) FROM instruments")
    total = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM inspections WHERE result='Pass'")
    passed = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM inspections WHERE result='Fail'")
    failed = cursor.fetchone()[0]

    col1, col2, col3 = st.columns(3)
    col1.metric("Registered Instruments", total)
    col2.metric("Passed Inspections", passed)
    col3.metric("Failed Inspections", failed)

    st.subheader("Registered Instruments")
    cursor.execute("SELECT * FROM instruments")
    records = cursor.fetchall()

    if records:
        st.table(records)
    else:
        st.info("No instruments registered yet.")

elif menu == "Register Instrument":
    st.header("Instrument Registration")

    with st.form("registration_form"):
        instrument_id = st.text_input("Instrument ID")
        owner = st.text_input("Owner Name")
        instrument_type = st.selectbox(
            "Instrument Type",
            ["Digital Weighing Scale",
             "Electronic Platform Scale",
             "Mechanical Weighing Scale"]
        )
        location = st.text_input("Location")

        submitted = st.form_submit_button("Register Instrument")

        if submitted:
            if not instrument_id or not owner or not location:
                st.error("Please fill all fields.")
            else:
                try:
                    cursor.execute(
                        "INSERT INTO instruments VALUES (?, ?, ?, ?)",
                        (instrument_id, owner, instrument_type, location)
                    )
                    conn.commit()
                    st.success("Instrument registered successfully!")
                except sqlite3.IntegrityError:
                    st.error("Instrument ID already exists.")

elif menu == "Inspection":
    st.header("Instrument Inspection")

    cursor.execute("SELECT instrument_id FROM instruments")
    instruments = [row[0] for row in cursor.fetchall()]

    if instruments:
        with st.form("inspection_form"):
            selected_id = st.selectbox("Select Instrument", instruments)
            inspection_date = st.date_input("Inspection Date")
            inspector = st.text_input("Inspector Name")
            result = st.selectbox("Inspection Result", ["Pass", "Fail"])

            submitted = st.form_submit_button("Save Inspection")

            if submitted:
                if not inspector:
                    st.error("Enter inspector name.")
                else:
                    cursor.execute(
                        """INSERT INTO inspections
                        (instrument_id, inspection_date, inspector, result)
                        VALUES (?, ?, ?, ?)""",
                        (selected_id, str(inspection_date), inspector, result)
                    )
                    conn.commit()
                    st.success("Inspection record saved!")
    else:
        st.warning("Register an instrument first.")

    st.subheader("Inspection History")
    cursor.execute("SELECT * FROM inspections")
    history = cursor.fetchall()

    if history:
        st.table(history)
    else:
        st.info("No inspection records yet.")

elif menu == "Certificate":
    st.header("Digital Demonstration Certificate")

    cursor.execute("""
        SELECT DISTINCT instrument_id FROM inspections
        WHERE result='Pass'
    """)
    passed_instruments = [row[0] for row in cursor.fetchall()]

    if passed_instruments:
        selected_id = st.selectbox("Select Passed Instrument", passed_instruments)

        if st.button("Generate Certificate"):
            cursor.execute("""
                SELECT owner, instrument_type, location
                FROM instruments WHERE instrument_id=?
            """, (selected_id,))
            details = cursor.fetchone()

            certificate_id = "CERT-" + selected_id

            st.success("Demonstration certificate generated!")
            st.write("### WEIGHVERIFY")
            st.write("Certificate ID:", certificate_id)
            st.write("Instrument ID:", selected_id)
            st.write("Owner:", details[0])
            st.write("Instrument:", details[1])
            st.write("Location:", details[2])
            st.write("Inspection Status: PASS")
            st.warning("Sample demonstration only. Not a legally valid certificate.")

            qr = qrcode.make(certificate_id)
            image_bytes = io.BytesIO()
            qr.save(image_bytes, format="PNG")

            st.image(image_bytes.getvalue(), caption="Certificate QR Code")
    else:
        st.info("A passed inspection is required before generating a certificate.")

elif menu == "Verify Certificate":
    st.header("Verify Certificate")

    certificate_id = st.text_input("Enter Certificate ID")

    if st.button("Verify"):
        instrument_id = certificate_id.replace("CERT-", "", 1)

        cursor.execute("""
            SELECT i.instrument_id, i.owner, i.instrument_type,
                   ins.inspection_date, ins.inspector
            FROM instruments i
            JOIN inspections ins ON i.instrument_id=ins.instrument_id
            WHERE i.instrument_id=? AND ins.result='Pass'
            ORDER BY ins.inspection_id DESC
            LIMIT 1
        """, (instrument_id,))

        record = cursor.fetchone()

        if certificate_id == "CERT-" + instrument_id and record:
            st.success("Certificate record found!")
            st.write("Instrument ID:", record[0])
            st.write("Owner:", record[1])
            st.write("Instrument:", record[2])
            st.write("Inspection Date:", record[3])
            st.write("Inspector:", record[4])
        else:
            st.error("Certificate not found or not valid in this demo database.")

conn.close()
