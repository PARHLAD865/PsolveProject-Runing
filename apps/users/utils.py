# user/utils.py
import threading
import random
import requests
import logging
from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone
from rest_framework_simplejwt.tokens import RefreshToken
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
#from .models import OTPEmailLog

logger = logging.getLogger(__name__)  # ✅ Logging instead of print (better in production)

# ✅ 1. Generate 6-digit OTP
def generate_otp():
    return str(random.randint(100000, 999999))


# ✅ 2. Generate JWT tokens
def get_tokens_for_user(user):
    refresh = RefreshToken.for_user(user)
    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }


# ✅ 3. Send OTP via Email
def send_otp_email(email, otp):
    def send():
        subject = 'Your psolve OTP for Email Verification'
        from_email = settings.DEFAULT_FROM_EMAIL
        recipient_list = [email]

        text_content = (
            f"Your OTP is {otp}. This code is valid for 2 minutes.\n"
            "Please do not share this code with anyone.\n"
            "LoanPilot Support: support@psolve.com"
        )

        html_content = render_to_string('users/otp_email_template.html', {
            'otp': otp,
            'support_email': 'support@psolve.com',
            'website': 'https://www.psolve.com',
        })

        try:
            msg = EmailMultiAlternatives(subject, text_content, from_email, recipient_list)
            msg.attach_alternative(html_content, "text/html")
            msg.send()
            logger.info(f"[EMAIL] OTP sent to {email}")
        except Exception as e:
            logger.error(f"[EMAIL ERROR] Could not send OTP to {email}: {str(e)}")

    # 🔁 Run email sending in background
    threading.Thread(target=send).start()



# def send_otp_email(email, otp):
#     subject = 'Your  psolve OTP for Email Verification'
#     from_email = settings.DEFAULT_FROM_EMAIL
#     recipient_list = [email]
#     text_content = (
#         f"Your OTP is {otp}. This code is valid for 2 minutes.\n"
#         "Please do not share this code with anyone.\n"
#         "LoanPilot Support: support@psolve.com"
#     )

#     html_content = render_to_string('users/otp_email_template.html', {
#         'otp': otp,
#         'support_email': 'support@psolve.com',
#         'website': 'https://www.psolve.com',
#     })
  
#     msg = EmailMultiAlternatives(subject, text_content, from_email,recipient_list)
#     msg.attach_alternative(html_content, "text/html")
#     msg.send()

#     # send_mail(subject, text_content, from_email, recipient_list)
#     # # ✅ Save OTP log
#     # OTPEmailLog.objects.create(email=email, otp=otp, purpose="registration")
#     # print(f"✅ OTP {otp} sent to {email} and logged in DB.")
#     try:
#         send_mail(subject, text_content, from_email, recipient_list)
#         logger.info(f"[EMAIL] OTP sent to {email}")
#     except Exception as e:
#         logger.error(f"[EMAIL ERROR] Could not send OTP to {email}: {str(e)}")



# ✅ 4. Send OTP via SMS using 2Factor
def send_otp_sms(phone, otp):
    api_key = getattr(settings, 'TWO_FACTOR_API_KEY', None)
    if not api_key:
        logger.error("TWO_FACTOR_API_KEY not set in settings")
        return

    try:
        url = f"https://2factor.in/API/V1/{api_key}/SMS/{phone}/{otp}/LoanPilot"
        response = requests.get(url)
        logger.info(f"[SMS] Sent OTP to {phone}: {response.json()}")
    except Exception as e:
        logger.error(f"[SMS ERROR] Failed to send OTP to {phone}: {str(e)}")


# ✅ 5. Optional: 2Factor session-based OTP verification (only if you're using their session-based flow)
def verify_otp_2factor(session_id, otp_entered):
    api_key = getattr(settings, 'TWO_FACTOR_API_KEY', None)
    if not api_key:
        logger.error("TWO_FACTOR_API_KEY not set")
        return False

    try:
        url = f"https://2factor.in/API/V1/{api_key}/SMS/VERIFY/{session_id}/{otp_entered}"
        response = requests.get(url)
        result = response.json()
        logger.info(f"[2FACTOR VERIFY] Response: {result}")
        return result.get('Status') == 'Success'
    except Exception as e:
        logger.error(f"[2FACTOR VERIFY ERROR] {str(e)}")
        return False



# users/utils.py (add this function)

def send_confirmation_email(email):
    subject = '🎉 Registration Successful'
    message = (
        "Hi there,\n\n"
        "Thank you for registering with psolve! 🎉\n\n"
        "We're excited to have you onboard. Your account has been successfully created, "
        "and you can now access all the features available to our users.\n\n"
        "If you ever need help or have any questions, feel free to reach out to our support team.\n\n"
        "💼 psolve Team\n"
        "🔗 Website: https://psolve.com\n"
        "📧 Support: support@psolve.com\n\n"
        "Best regards,\n"
        "Team LoanPilot"
    )
    from_email = settings.DEFAULT_FROM_EMAIL
    recipient_list = [email]

    try:
        send_mail(subject, message, from_email, recipient_list)
        logger.info(f"[EMAIL] Confirmation sent to {email}")
    except Exception as e:
        logger.error(f"[EMAIL ERROR] Could not send confirmation: {str(e)}")
