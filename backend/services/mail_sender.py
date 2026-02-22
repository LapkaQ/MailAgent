import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from core.config import settings


def send_email(to_email: str, subject: str, html_content: str):
    """Fizycznie wysyła maila używając serwerów Gmaila."""

    # Tworzenie struktury maila
    msg = MIMEMultipart()
    msg["From"] = settings.GMAIL_USER
    msg["To"] = to_email
    msg["Subject"] = subject

    # Podpinamy treść (w formacie HTML, żeby <br> działało jako entery)
    msg.attach(MIMEText(html_content, "html"))

    try:
        # Gmail wymaga portu 465 dla protokołu SSL
        SMTP_HOST = "smtp.gmail.com"
        SMTP_PORT = 465

        print(f"⏳ Łączenie z serwerem Gmail ({SMTP_HOST})...")

        # Nawiązujemy bezpieczne połączenie
        with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT) as server:
            # Logowanie za pomocą danych z pliku .env
            server.login(settings.GMAIL_USER, settings.GMAIL_PASSWORD)

            # Właściwa wysyłka
            server.sendmail(settings.GMAIL_USER, to_email, msg.as_string())

        print(f"✅ SUKCES: Mail został pomyślnie wysłany do {to_email}!")

    except smtplib.SMTPAuthenticationError:
        print(
            "❌ BŁĄD LOGOWANIA: Sprawdź czy hasło aplikacji i email w .env są poprawne."
        )
    except Exception as e:
        print(f"❌ BŁĄD WYSYŁKI: Wystąpił niespodziewany problem: {e}")
