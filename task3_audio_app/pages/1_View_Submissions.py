import streamlit as st
import sqlite3
import os

st.set_page_config(page_title="Submissions", page_icon="🎙️", layout="wide")

DB_PATH = os.path.join("..", "task1_merge", "consultbae.db")

st.markdown("""
    <style>
    .submission-card {
        background-color: #f8f9fb;
        border: 1px solid #e6e6e6;
        border-radius: 12px;
        padding: 20px 24px;
        margin-bottom: 20px;
    }
    .submission-name {
        font-size: 22px;
        font-weight: 700;
        color: #1a1a2e;
        margin-bottom: 2px;
    }
    .submission-meta {
        color: #6b7280;
        font-size: 14px;
        margin-bottom: 14px;
    }
    .metric-box {
        background-color: white;
        border-radius: 8px;
        padding: 10px 14px;
        text-align: center;
        border: 1px solid #ececec;
    }
    .metric-label {
        font-size: 12px;
        color: #6b7280;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .metric-value {
        font-size: 20px;
        font-weight: 600;
        color: #1a1a2e;
    }
    </style>
""", unsafe_allow_html=True)

st.title("🎙️ All Audio Submissions")

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()
cur.execute("""
    SELECT submission_id, name, phone, audio_path, duration_sec,
           sample_rate_khz, bitrate_kbps, loudness_db, submitted_at
    FROM audio_submissions
    ORDER BY submitted_at DESC
""")
rows = cur.fetchall()
conn.close()

if not rows:
    st.info("No submissions yet.")
else:
    st.caption(f"Total submissions: **{len(rows)}**")
    st.write("")

    for row in rows:
        sub_id, name, phone, audio_path, duration, sample_rate, bitrate, loudness, submitted_at = row

        with st.container():
            st.markdown(f"""
                <div class="submission-card">
                    <div class="submission-name">👤 {name}</div>
                    <div class="submission-meta">📞 {phone} &nbsp;•&nbsp; 🕒 {submitted_at}</div>
                </div>
            """, unsafe_allow_html=True)

            if os.path.exists(audio_path):
                with open(audio_path, "rb") as f:
                    st.audio(f.read())
            else:
                st.warning("Audio file not found on disk.")

            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.markdown(f"""<div class="metric-box"><div class="metric-label">Duration</div><div class="metric-value">{duration}s</div></div>""", unsafe_allow_html=True)
            with col2:
                st.markdown(f"""<div class="metric-box"><div class="metric-label">Sample Rate</div><div class="metric-value">{sample_rate} kHz</div></div>""", unsafe_allow_html=True)
            with col3:
                st.markdown(f"""<div class="metric-box"><div class="metric-label">Bitrate</div><div class="metric-value">{bitrate} kbps</div></div>""", unsafe_allow_html=True)
            with col4:
                loud_display = f"{loudness} dB" if loudness is not None else "N/A"
                st.markdown(f"""<div class="metric-box"><div class="metric-label">Loudness</div><div class="metric-value">{loud_display}</div></div>""", unsafe_allow_html=True)

            st.write("")
            st.divider()