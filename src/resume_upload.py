
import streamlit as st

MAX_FILE_SIZE = 5 * 1024 * 1024


def upload_resume():

    uploaded_file = st.file_uploader(
        "Upload your Resume (PDF, DOCX, or TXT)",
        type=["pdf", "docx", "txt"]
    )

    if uploaded_file is None:
        return None

   

    allowed_types = ["pdf", "docx", "txt"]
    file_extension = uploaded_file.name.split(".")[-1].lower()

    if file_extension not in allowed_types:
        st.error("Unsupported file format!")
        return None

    if uploaded_file.size == 0:
        st.error("The uploaded file is empty!")
        return None

    if uploaded_file.size > MAX_FILE_SIZE:
        st.error("File is too large! Maximum allowed size is 5 MB.")
        return None

    st.success("Resume uploaded successfully!")

    return uploaded_file
