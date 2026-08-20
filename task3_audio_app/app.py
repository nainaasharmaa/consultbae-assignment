import streamlit as st
import re
import io
import sqlite3
import os
from datetime import datetime
from streamlit_mic_recorder import mic_recorder
from pydub import AudioSegment


DB_PATH = os.path.join("..", "task1_merge", "consultbae.db")
AUDIO_FOLDER = "audio_files"


def extract_audio_properties(audio_bytes):
    audio = AudioSegment.from_file(io.BytesIO(audio_bytes))

    duration_seconds = len(audio) / 1000.0
    sample_rate_hz = audio.frame_rate
    sample_rate_khz = sample_rate_hz / 1000.0
    channels = audio.channels
    bit_depth = audio.sample_width * 8
    bitrate_kbps = (sample_rate_hz * bit_depth * channels) / 1000
    loudness_db = audio.dBFS

    return {
        "duration_sec": round(duration_seconds, 2),
        "sample_rate_khz": round(sample_rate_khz, 2),
        "bitrate_kbps": round(bitrate_kbps, 2),
        "loudness_db": round(loudness_db, 2) if loudness_db != float('-inf') else None
    }


def save_submission(name, phone, audio_bytes, props):
    os.makedirs(AUDIO_FOLDER, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS audio_submissions (
            submission_id INTEGER PRIMARY KEY AUTOINCREMENT,
            person_id INTEGER,
            name TEXT,
            phone TEXT,
            audio_path TEXT,
            duration_sec REAL,
            sample_rate_khz REAL,
            bitrate_kbps REAL,
            loudness_db REAL,
            submitted_at TEXT,
            FOREIGN KEY (person_id) REFERENCES people(person_id)
        )
    """)

    cur.execute("SELECT person_id FROM people WHERE phone = ?", (phone,))
    result = cur.fetchone()

    if result:
        person_id = result[0]
    else:
        cur.execute("""
            INSERT INTO people (name, phone, source1_match, source2_match, source3_match)
            VALUES (?, ?, 0, 0, 0)
        """, (name, phone))
        person_id = cur.lastrowid

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{phone}_{timestamp}.wav"
    filepath = os.path.join(AUDIO_FOLDER, filename)
    with open(filepath, "wb") as f:
        f.write(audio_bytes)

    cur.execute("""
        INSERT INTO audio_submissions
        (person_id, name, phone, audio_path, duration_sec, sample_rate_khz, bitrate_kbps, loudness_db, submitted_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        person_id, name, phone, filepath,
        props["duration_sec"], props["sample_rate_khz"], props["bitrate_kbps"], props["loudness_db"],
        datetime.now().isoformat()
    ))

    conn.commit()
    conn.close()


st.title("ConsultBae — Audio Submission")
st.subheader("Submit your details and audio")

name = st.text_input("Full Name")
phone = st.text_input("Phone Number")

st.write("**Option 1: Record audio directly**")
recorded_audio = mic_recorder(
    start_prompt="Start Recording",
    stop_prompt="Stop Recording",
    key="recorder"
)

st.write("**Option 2: Or upload an audio file**")
uploaded_file = st.file_uploader("Upload an audio file", type=["wav", "mp3", "m4a", "ogg"])

audio_bytes = None
if recorded_audio is not None:
    audio_bytes = recorded_audio["bytes"]
    st.audio(audio_bytes)
elif uploaded_file is not None:
    audio_bytes = uploaded_file.read()
    st.audio(audio_bytes)

submitted = st.button("Submit")

if submitted:
    errors = []

    if not name.strip():
        errors.append("Name is required.")
    elif not re.match(r"^[A-Za-z\s]+$", name.strip()):
        errors.append("Name should contain only alphabets (no numbers or special characters).")

    if not phone.strip():
        errors.append("Phone number is required.")
    elif not re.match(r"^\d{10}$", phone.strip()):
        errors.append("Phone number must be exactly 10 digits.")

    if audio_bytes is None:
        errors.append("Please record or upload an audio file.")

    if errors:
        for e in errors:
            st.error(e)
    else:
        props = extract_audio_properties(audio_bytes)
        save_submission(name.strip(), phone.strip(), audio_bytes, props)
        st.success(f"Thanks {name}, your submission was received and saved!")
        st.write("**Extracted Audio Properties:**")
        st.json(props)