import smtplib
from email.message import EmailMessage

# ⚠️ Replace with govt/demo email credentials
SENDER_EMAIL = "your_email@gmail.com"
SENDER_PASSWORD = "your_app_password"
ADMIN_EMAIL = "gov.authority@gmail.com"

def send_email_alert(subject, body):
    try:
        msg = EmailMessage()
        msg["From"] = SENDER_EMAIL
        msg["To"] = ADMIN_EMAIL
        msg["Subject"] = subject
        msg.set_content(body)

        server = smtplib.SMTP_SSL("smtp.gmail.com", 465)
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        server.send_message(msg)
        server.quit()

        return True
    except Exception as e:
        print("Email alert failed:", e)
        return False
