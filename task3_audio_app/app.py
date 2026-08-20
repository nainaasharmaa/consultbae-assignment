import streamlit as st
import re
import io
from streamlit_mic_recorder import mic_recorder
from pydub import AudioSegment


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
        st.success(f"Thanks {name}, your submission was received!")
        st.write("**Extracted Audio Properties:**")
        st.json(props)