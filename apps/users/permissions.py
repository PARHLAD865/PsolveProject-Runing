
#users/permissions.py
from rest_framework.permissions import BasePermission

class IsOTPVerified(BasePermission):
    """
    Allows access only to users who are logged in and have verified their login OTP.
    """

    def has_permission(self, request, view):
        user = request.user
        return (
            user.is_authenticated and
            user.login_otp is None and
            user.login_otp_created_at is None
        )
