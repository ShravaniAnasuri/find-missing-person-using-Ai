import os
import uuid
import json
import tempfile

import streamlit as st

from pages.helper import db_queries
from pages.helper import match_algo
from pages.helper.data_models import PublicSubmissions
from pages.helper.runtime_paths import image_path

# Ensure the app's own SQLite database and tables exist before any form submission
# queries run in this separate deployment entrypoint.
db_queries.create_db()
from pages.helper.utils import (
    image_obj_to_numpy,
    extract_face_mesh_landmarks,
    extract_unique_faces_from_video,
    parse_key_value_text,
)

MOBILE_FORM_FIELD_MAP = {
    "name": "sub_name",
    "your name": "sub_name",
    "mobile": "mobile_number",
    "mobile number": "mobile_number",
    "email": "email",
    "location": "address",
    "address": "address",
    "birth marks": "birth_marks",
    "birthmarks": "birth_marks",
    "identifying features": "birth_marks",
}

MOBILE_REQUIRED_FIELDS = [
    ("Name", "sub_name"),
    ("Mobile Number", "mobile_number"),
    ("Location", "address"),
]

st.set_page_config("Public Submission", initial_sidebar_state="collapsed")
st.markdown("""
<style>
#MainMenu, footer, [data-testid="stHeader"], [data-testid="stToolbar"],
[data-testid="stDecoration"] { display: none; }
</style>
""", unsafe_allow_html=True)

st.title("Report a Sighting")

upload_mode = st.radio(
    "Upload type",
    options=["Image", "Video"],
    horizontal=True,
)

image_col, form_col = st.columns(2)
save_flag = 0
extracted_faces = []  # list of (landmarks, frame_rgb) for video mode
face_mesh = None  # single face for image mode
face_detected = False
unique_id = None
uploaded_file_path = None

# ── Image upload ──────────────────────────────────────────────────────────────
if upload_mode == "Image":
    with image_col:
        image_obj = st.file_uploader(
            "Upload photo", type=["jpg", "jpeg", "png"], key="user_submission_img"
        )
        if image_obj:
            unique_id = str(uuid.uuid4())

            with st.spinner("Processing..."):
                uploaded_file_path = image_path(unique_id)
                with open(uploaded_file_path, "wb") as f:
                    f.write(image_obj.read())

                image_obj.seek(0)
                st.image(image_obj, width=200)
                image_obj.seek(0)
                image_numpy = image_obj_to_numpy(image_obj)
                face_mesh = extract_face_mesh_landmarks(image_numpy)

                if face_mesh is None:
                    if uploaded_file_path and os.path.exists(uploaded_file_path):
                        os.remove(uploaded_file_path)
                else:
                    face_detected = True
                    st.success("✅ Face detected.")

    if image_obj and face_detected:
        with form_col:
            detail_file = st.file_uploader(
                "Upload details file to auto-fill (optional)",
                type=["txt"],
                key="mobile_details_file_image",
            )
            if detail_file is not None:
                text = detail_file.getvalue().decode("utf-8", errors="replace")
                parsed_values, warnings = parse_key_value_text(
                    text,
                    MOBILE_FORM_FIELD_MAP,
                    required_fields=MOBILE_REQUIRED_FIELDS,
                )
                for field_name, field_value in parsed_values.items():
                    st.session_state[field_name] = field_value
                if warnings:
                    for warning in warnings:
                        st.warning(warning)

            with st.form(key="image_submission_form"):
                sub_name = st.text_input(
                    "Your Name *",
                    value=st.session_state.get("sub_name", ""),
                    key="sub_name",
                )
                mobile_number = st.text_input(
                    "Your Mobile Number * (10 digits)",
                    value=st.session_state.get("mobile_number", ""),
                    key="mobile_number",
                )
                email = st.text_input(
                    "Your Email",
                    value=st.session_state.get("email", ""),
                    key="email",
                )
                address = st.text_input(
                    "Location where person was seen *",
                    value=st.session_state.get("address", ""),
                    key="address",
                )
                birth_marks = st.text_input(
                    "Birth Marks / Identifying Features",
                    value=st.session_state.get("birth_marks", ""),
                    key="birth_marks",
                )

                submit_bt = st.form_submit_button("Submit")

            if submit_bt:
                errors = []
                if not sub_name.strip():
                    errors.append("❌ Your Name is required.")
                if not mobile_number.strip():
                    errors.append("❌ Mobile Number is required.")
                elif (
                    not mobile_number.strip().isdigit()
                    or len(mobile_number.strip()) != 10
                ):
                    errors.append("❌ Mobile Number must be exactly 10 digits.")
                if not address.strip():
                    errors.append("❌ Location is required.")

                if errors:
                    for err in errors:
                        st.error(err)
                else:
                    details = PublicSubmissions(
                        submitted_by=sub_name.strip(),
                        location=address.strip(),
                        email=email.strip() or None,
                        face_mesh=json.dumps(face_mesh),
                        id=unique_id,
                        mobile=mobile_number.strip(),
                        birth_marks=birth_marks.strip() or None,
                        status="NF",
                    )
                    db_queries.new_public_case(details)

                    match_info = match_algo.find_best_registered_match(face_mesh) 
                    if match_info and match_info["registered_case_status"] == "F":
                        db_queries.mark_public_case_duplicate(
                        unique_id,
                        "Person already marked as found earlier.",
                        match_info["registered_case_status"],
                        )
                        st.warning(
                            "⚠️ This person is already marked as found earlier. Your report has been saved for audit."
                        )
                        st.info(
                            f"[Debug] Matched Registered Case: {match_info.get('registered_case_id')} | "
                            f"Status: {match_info.get('registered_case_status')} | "
                            f"Distance: {match_info.get('distance'):.4f}"
                        )
                    else:
                        st.success("✅ Submission received. Thank you!")

# ── Video upload ──────────────────────────────────────────────────────────────
else:
    with image_col:
        video_obj = st.file_uploader(
            "Upload video", type=["mp4", "mov", "avi"], key="user_submission_video"
        )
        if video_obj:
            with st.spinner("Extracting faces from video..."):
                # Save to temp file so OpenCV can read it
                suffix = "." + video_obj.name.rsplit(".", 1)[-1]
                with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                    tmp.write(video_obj.read())
                    tmp_path = tmp.name

                extracted_faces = extract_unique_faces_from_video(tmp_path)
                os.unlink(tmp_path)

                if not extracted_faces:
                    st.error(
                        "❌ No faces detected in the video.\n\n"
                        "**Tips:** ensure the video shows a clear front-facing view "
                        "of the person's face in good lighting."
                    )
                else:
                    st.success(f"✅ Found {len(extracted_faces)} unique face(s).")
                    st.caption("Detected faces:")
                    thumb_cols = st.columns(min(len(extracted_faces), 4))
                    for idx, (_, frame_rgb) in enumerate(extracted_faces):
                        thumb_cols[idx % 4].image(frame_rgb, width=100)

    if extracted_faces:
        with form_col:
            detail_file = st.file_uploader(
                "Upload details file to auto-fill (optional)",
                type=["txt"],
                key="mobile_details_file_video",
            )
            if detail_file is not None:
                text = detail_file.getvalue().decode("utf-8", errors="replace")
                parsed_values, warnings = parse_key_value_text(
                    text,
                    MOBILE_FORM_FIELD_MAP,
                    required_fields=MOBILE_REQUIRED_FIELDS,
                )
                for field_name, field_value in parsed_values.items():
                    st.session_state[field_name] = field_value
                if warnings:
                    for warning in warnings:
                        st.warning(warning)

            with st.form(key="video_submission_form"):
                sub_name = st.text_input(
                    "Your Name *",
                    value=st.session_state.get("sub_name", ""),
                    key="sub_name",
                )
                mobile_number = st.text_input(
                    "Your Mobile Number * (10 digits)",
                    value=st.session_state.get("mobile_number", ""),
                    key="mobile_number",
                )
                email = st.text_input(
                    "Your Email",
                    value=st.session_state.get("email", ""),
                    key="email",
                )
                address = st.text_input(
                    "Location where person was seen *",
                    value=st.session_state.get("address", ""),
                    key="address",
                )
                birth_marks = st.text_input(
                    "Birth Marks / Identifying Features",
                    value=st.session_state.get("birth_marks", ""),
                    key="birth_marks",
                )

                submit_bt = st.form_submit_button(f"Submit {len(extracted_faces)} face(s)")

            if submit_bt:
                errors = []
                if not sub_name.strip():
                    errors.append("❌ Your Name is required.")
                if not mobile_number.strip():
                    errors.append("❌ Mobile Number is required.")
                elif (
                    not mobile_number.strip().isdigit()
                    or len(mobile_number.strip()) != 10
                ):
                    errors.append("❌ Mobile Number must be exactly 10 digits.")
                if not address.strip():
                    errors.append("❌ Location is required.")

                if errors:
                    for err in errors:
                        st.error(err)
                else:
                    count = 0
                    duplicate_count = 0
                    for landmarks, _ in extracted_faces:
                        sub_id = str(uuid.uuid4())
                        details = PublicSubmissions(
                            submitted_by=sub_name.strip(),
                            location=address.strip(),
                            email=email.strip() or None,
                            face_mesh=json.dumps(landmarks),
                            id=sub_id,
                            mobile=mobile_number.strip(),
                            birth_marks=birth_marks.strip() or None,
                            status="NF",
                        )
                        db_queries.new_public_case(details)

                        match_info = match_algo.find_best_registered_match(landmarks)
                        if match_info and match_info["registered_case_status"] == "F":
                            # Use the loop's generated UUID variable to avoid detached-instance access
                            db_queries.mark_public_case_duplicate(
                                sub_id,
                                "Person already marked as found earlier.",
                                match_info["registered_case_status"],
                            )
                        # Debug info per face in video submissions
                        if match_info:
                            try:
                                st.info(
                                    f"[Debug] Matched Registered Case: {match_info.get('registered_case_id')} | "
                                    f"Status: {match_info.get('registered_case_status')} | "
                                    f"Distance: {match_info.get('distance'):.4f}"
                                )
                            except Exception:
                                st.info(f"[Debug] Matched Registered Case: {match_info}")
                            duplicate_count += 1
                        count += 1

                    if duplicate_count > 0:
                        st.warning(
                            f"⚠️ {duplicate_count} of the submitted face(s) match a person already marked as found. Your report has been saved for audit."
                        )
                    else:
                        st.success(f"✅ {count} submission(s) received. Thank you!")
