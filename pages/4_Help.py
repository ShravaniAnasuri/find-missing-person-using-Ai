import streamlit as st

from pages.helper import db_queries, emailer


st.title("Email Facility")

if "login_status" not in st.session_state:
    st.write("You don't have access to this page")
    st.stop()

if not st.session_state["login_status"]:
    st.write("You don't have access to this page")
    st.stop()

status = emailer.get_email_config_status()

st.subheader("Email Configuration")

if status["configured"]:
    st.success("SMTP email is configured.")
    st.write(f"**SMTP Host:** {status['host']}")
    st.write(f"**SMTP Port:** {status['port']}")
    st.write(f"**Sender Email:** {status['user']}")
else:
    st.error("SMTP email is not configured yet.")
    st.write("Missing: " + ", ".join(status["missing"]))
    st.code(
        "SMTP_HOST=smtp.gmail.com\n"
        "SMTP_PORT=587\n"
        "SMTP_USER=your_email@gmail.com\n"
        "SMTP_PASSWORD=your_gmail_app_password\n"
        "NOTIFY_EMAIL=optional_fallback_email@example.com",
        language="text",
    )
    st.info(
        "For Gmail, use a Gmail App Password. A normal Gmail account password "
        "will usually fail."
    )

st.write("---")

st.subheader("Send Test Email")
test_recipient = st.text_input("Recipient Email", key="test_email_recipient")

if st.button("Send Test Email"):
    recipient = test_recipient.strip()
    if not recipient:
        st.warning("Enter a recipient email address.")
    else:
        sent = emailer.send_email(
            recipient,
            "Missing Person System - Test Email",
            "This is a test email from the Missing Person Identification System.",
        )
        if sent:
            st.success(f"Test email sent to {recipient}.")
        else:
            st.error("Email could not be sent. Check SMTP settings and app password.")

st.write("---")

st.subheader("Send Found Case Notification")

cases = list(db_queries.fetch_registered_cases(st.session_state.user, "Found"))

if not cases:
    st.info("No found cases are available for notification.")
else:
    options = {f"{case[1]} - {case[0]}": case[0] for case in cases}
    selected_label = st.selectbox("Found Case", list(options.keys()))

    if st.button("Send Notification Email"):
        case_id = options[selected_label]
        details = db_queries.get_registered_case_detail(case_id)

        if not details:
            st.error("Case details were not found.")
        else:
            sent = emailer.send_match_notification(case_id, details[0])
            if sent:
                recipient = details[0][2] if len(details[0]) > 2 else None
                st.success(f"Notification sent to {recipient or 'fallback recipient'}.")
            else:
                st.error("Notification could not be sent. Check recipient and SMTP settings.")
