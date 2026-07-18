import streamlit as st


st.title("Help")

if "login_status" not in st.session_state:
    st.write("You don't have access to this page")
    st.stop()

if not st.session_state["login_status"]:
    st.write("You don't have access to this page")
    st.stop()

st.subheader("Email Notifications Disabled")
st.info(
    "Outgoing email notifications have been turned off for this application. "
    "Found-case matching still works, but the system will no longer send email "
    "messages automatically or manually."
)

st.write("---")
st.write("For support, review matched cases from the View Submitted Cases page.")
