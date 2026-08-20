import streamlit as st

st.title("ConsultBae — Audio Submission")

st.subheader("Submit your details and audio")

name = st.text_input("Full Name")
phone = st.text_input("Phone Number")

audio_file = st.file_uploader("Upload an audio file", type=["wav", "mp3", "m4a", "ogg"])

if audio_file is not None:
    st.audio(audio_file)   # ye preview dikhayega upload hone ke baad
    st.write(f"File name: {audio_file.name}")

submitted = st.button("Submit")

if submitted:
    if not name or not phone:
        st.error("Please fill in both name and phone number.")
    elif audio_file is None:
        st.error("Please upload an audio file.")
    else:
        st.success(f"Thanks {name}, your submission was received!")