from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth import authenticate
from .models import User
from .serializers import RegisterSerializer,OTPVerifySerializer, LoginRequestSerializer, LoginOTPVerifySerializer
from .utils import generate_otp, send_otp_email, send_otp_sms, get_tokens_for_user  # JWT token generation
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .permissions import IsOTPVerified  # 👈 import your custom permission
import time  

# Create your views here.
# users/views.py
# 1. Register + Send OTP
class RegisterAPIView(APIView):
    """
    Handles user registration, OTP generation, and session storage of OTP info.
    """
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()

            # 🔐 Generate 6-digit OTP
            otp = generate_otp()

            # 💾 Save to user model
            user.otp = otp
            user.otp_created_at = timezone.now()
            user.is_active = False  # Deactivate until OTP is verified
            user.save()

            # 📧 Send OTP to Email
            send_otp_email(user.email, otp)

            # 📱 Send OTP to Phone (optional)
            send_otp_sms(user.phone, otp)

            # 💡 SESSION STORE (secure, server-side)
            request.session['register_email'] = user.email
            request.session['otp_sent'] = True
            request.session.set_expiry(120)  # 2 minutes

            return Response({"message": "OTP sent to email and phone."}, status=201)
        
        return Response(serializer.errors, status=400)



class VerifyRegisterAPIView(APIView):
    """
    Verifies OTP from user. Activates account if OTP matches and not expired.
    Stores session data after successful verification.
    """
    def post(self, request):
        serializer = OTPVerifySerializer(data=request.data)
        if serializer.is_valid():
            email = serializer.validated_data['email']
            otp = serializer.validated_data['otp']
            try:
                user = User.objects.get(email=email)
            except User.DoesNotExist:
                return Response({'error': 'User not found'}, status=404)

            # ❌ Check OTP
            if user.otp != otp:
                return Response({'error': 'Invalid OTP'}, status=400)
            # ❌ Check OTP expiry (more secure than trusting session expiry only)
            if timezone.now() - user.otp_created_at > timedelta(minutes=2):
                return Response({'error': 'OTP expired'}, status=400)
            # ✅ Activate user
            user.is_active = True
            user.otp = None
            user.otp_created_at = None
            user.save()

            # ✅ Store session info
            request.session['user_id'] = user.id
            request.session['user_full_name'] = user.full_name
            request.session['user_email'] = user.email
            request.session.set_expiry(600)  # 10 mins

            # ✅ Optional: send confirmation email
            from .utils import send_confirmation_email
            send_confirmation_email(user.email)

            return Response({'message': 'Account verified successfully ✅'})
        
        return Response(serializer.errors, status=400)





class LoginAPIView(APIView):
    def post(self, request):
        serializer = LoginRequestSerializer(data=request.data)
        if serializer.is_valid():
            identifier = serializer.validated_data['identifier']
            password = serializer.validated_data['password']

            try:
                user = (
                    User.objects.get(email=identifier) if '@' in identifier
                    else User.objects.get(phone=identifier)
                )
            except User.DoesNotExist:
                return Response({'error': 'User not found'}, status=404)

            # ✅ Password check
            if not user.check_password(password):
                return Response({'error': 'Incorrect password'}, status=400)

            # ✅ Generate OTP
            otp = generate_otp()
            user.login_otp = otp
            user.login_otp_created_at = timezone.now()
            user.save()

            # ✅ Send OTP
            send_otp_email(user.email, otp)
            if user.phone:
                send_otp_sms(user.phone, otp)

            # ✅ Store identifier in session for verification
            request.session['login_identifier'] = identifier
            request.session.set_expiry(120)

            return Response({'message': 'OTP sent to email and phone'}, status=200)

        return Response(serializer.errors, status=400)




# 2. Verify OTP & Login
class VerifyLoginAPIView(APIView):
    def post(self, request):
        serializer = LoginOTPVerifySerializer(data=request.data)
        if serializer.is_valid():
            identifier = serializer.validated_data['identifier']
            otp = serializer.validated_data['otp']

            try:
                user = (
                    User.objects.get(email=identifier) if '@' in identifier
                    else User.objects.get(phone=identifier)
                )
            except User.DoesNotExist:
                return Response({'error': 'User not found'}, status=404)

            if user.login_otp != otp:
                return Response({'error': 'Invalid OTP'}, status=400)

            # ✅ OTP Expiry Check
            if timezone.now() - user.login_otp_created_at > timedelta(minutes=2):
                return Response({'error': 'OTP expired'}, status=400)

            # ✅ Clear OTP
            user.login_otp = None
            user.login_otp_created_at = None
            user.save()

             # ⏱️ Timing starts here
            start = time.time()
            send_otp_email(user.email, otp)
            print("Email send function returned in", time.time() - start, "seconds")


            # ✅ Set session or JWT token
            request.session['user_id'] = user.id
            request.session['user_email'] = user.email
            request.session.set_expiry(600)  # 10 min

            tokens = get_tokens_for_user(user)

            return Response({
                'message': 'Login successful',
                'token': tokens['access'],
                'refresh': tokens['refresh'],
            })

        return Response(serializer.errors, status=400)



class ResendLoginOTPAPIView(APIView):
    def post(self, request):
        identifier = request.session.get('login_identifier')
        if not identifier:
            return Response({'error': 'No login session found'}, status=400)

        try:
            user = (
                User.objects.get(email=identifier) if '@' in identifier
                else User.objects.get(phone=identifier)
            )
        except User.DoesNotExist:
            return Response({'error': 'User not found'}, status=404)

        # 🔄 Generate new OTP
        otp = generate_otp()
        user.login_otp = otp
        user.login_otp_created_at = timezone.now()
        user.save()

        # ✅ Send OTP again
        send_otp_email(user.email, otp)
        if user.phone:
            send_otp_sms(user.phone, otp)

        # ✅ Reset session expiry
        request.session.set_expiry(120)

        return Response({'message': 'New OTP sent to email and phone'}, status=200)





def user_page_view(request):
    return render(request,"users/page_view.html")



























































# # 1. Login with password → Send OTP
# class LoginAPIView(APIView):
#     def post(self, request):
#         identifier = request.data.get('identifier')
#         password = request.data.get('password')

#         if not identifier or not password:
#             return Response({'error': 'Identifier and password required'}, status=400)

#         try:
#             user = (
#                 User.objects.get(email=identifier) if '@' in identifier
#                 else User.objects.get(phone=identifier)
#             )
#         except User.DoesNotExist:
#             return Response({'error': 'User not found'}, status=404)

#         if not user.check_password(password):
#             return Response({'error': 'Incorrect password'}, status=401)

#         # ✅ Generate OTP
#         otp = generate_otp()
#         user.login_otp = otp
#         user.login_otp_created_at = timezone.now()
#         user.save()

#         # ✅ Store identifier in session for OTP verify
#         request.session['login_identifier'] = identifier
#         request.session.set_expiry(120)

#         # ✅ Send OTP
#         send_otp_email(user.email, otp)
#         if user.phone:
#             send_otp_sms(user.phone, otp)

#         return Response({'message': 'OTP sent to email and phone'})













# # 2. Verify OTP & Login
# class VerifyLoginAPIView(APIView):
#     def post(self, request):
#         serializer = LoginOTPVerifySerializer(data=request.data)
#         if serializer.is_valid():
#             identifier = serializer.validated_data['identifier']
#             otp = serializer.validated_data['otp']

#             try:
#                 user = (
#                     User.objects.get(email=identifier) if '@' in identifier
#                     else User.objects.get(phone=identifier)
#                 )
#             except User.DoesNotExist:
#                 return Response({'error': 'User not found'}, status=404)

#             if user.login_otp != otp:
#                 return Response({'error': 'Invalid OTP'}, status=400)

#             # ✅ OTP Expiry Check
#             if timezone.now() - user.login_otp_created_at > timedelta(minutes=2):
#                 return Response({'error': 'OTP expired'}, status=400)

#             # ✅ Clear OTP
#             user.login_otp = None
#             user.login_otp_created_at = None
#             user.save()

#             # ✅ Set session OR JWT token
#             request.session['user_id'] = user.id
#             request.session['user_email'] = user.email
#             request.session.set_expiry(600)  # 10 min session

#             tokens = get_tokens_for_user(user)

#             return Response({
#                 'message': 'Login successful',
#                 'access': tokens['access'],
#                 'refresh': tokens['refresh'],
#             })

#         return Response(serializer.errors, status=400)




# class ResendLoginOTPAPIView(APIView):
#     def post(self, request):
#         identifier = request.session.get('login_identifier')
#         if not identifier:
#             return Response({'error': 'No login session found'}, status=400)

#         try:
#             user = (
#                 User.objects.get(email=identifier) if '@' in identifier
#                 else User.objects.get(phone=identifier)
#             )
#         except User.DoesNotExist:
#             return Response({'error': 'User not found'}, status=404)

#         # 🔄 Generate new OTP
#         otp = generate_otp()
#         user.login_otp = otp
#         user.login_otp_created_at = timezone.now()
#         user.save()

#         # ✅ Send OTP again
#         send_otp_email(user.email, otp)
#         if user.phone:
#             send_otp_sms(user.phone, otp)

#         # ✅ Reset session expiry
#         request.session.set_expiry(120)

#         return Response({'message': 'New OTP sent to email and phone'}, status=200)
