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

st.set_page_config(page_title="ConsultBae Audio Submission", page_icon="🎙️", layout="centered")

st.markdown("""
    <style>
    .main-header {
        font-size: 34px;
        font-weight: 800;
        color: #1a1a2e;
        margin-bottom: 0px;
    }
    .sub-header {
        color: #6b7280;
        font-size: 16px;
        margin-bottom: 28px;
    }
    .section-label {
        font-size: 15px;
        font-weight: 700;
        color: #1a1a2e;
        margin-top: 18px;
        margin-bottom: 8px;
    }
    div.stButton > button {
        background-color: #4f46e5;
        color: white;
        border-radius: 8px;
        padding: 8px 24px;
        font-weight: 600;
        border: none;
    }
    div.stButton > button:hover {
        background-color: #4338ca;
        color: white;
    }
    </style>
""", unsafe_allow_html=True)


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


st.markdown('<div class="main-header">🎙️ ConsultBae Audio Submission</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Enter your details and record or upload your audio clip</div>', unsafe_allow_html=True)

col1, col2 = st.columns(2)
with col1:
    name = st.text_input("Full Name", placeholder="e.g. Naina Sharma")
with col2:
    phone = st.text_input("Phone Number", placeholder="10-digit number")

st.markdown('<div class="section-label">🎤 Option 1: Record audio directly</div>', unsafe_allow_html=True)
recorded_audio = mic_recorder(
    start_prompt="⏺️ Start Recording",
    stop_prompt="⏹️ Stop Recording",
    key="recorder"
)

st.markdown('<div class="section-label">📁 Option 2: Or upload an audio file</div>', unsafe_allow_html=True)
uploaded_file = st.file_uploader("Upload an audio file", type=["wav", "mp3", "m4a", "ogg"], label_visibility="collapsed")

audio_bytes = None
if recorded_audio is not None:
    audio_bytes = recorded_audio["bytes"]
    st.audio(audio_bytes)
elif uploaded_file is not None:
    audio_bytes = uploaded_file.read()
    st.audio(audio_bytes)

st.write("")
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
        st.success(f"✅ Thanks {name}, your submission was received and saved!")

        st.markdown('<div class="section-label">📊 Extracted Audio Properties</div>', unsafe_allow_html=True)
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Duration", f"{props['duration_sec']}s")
        m2.metric("Sample Rate", f"{props['sample_rate_khz']} kHz")
        m3.metric("Bitrate", f"{props['bitrate_kbps']} kbps")
        m4.metric("Loudness", f"{props['loudness_db']} dB" if props['loudness_db'] is not None else "N/A")