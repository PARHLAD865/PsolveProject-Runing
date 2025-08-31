
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.db import models
from django.utils import timezone

# Create your models here.
class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save()
        return user

    def create_superuser(self, email, password, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return self.create_user(email, password, **extra_fields)

class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=255)
    gender = models.CharField(max_length=20, null=True, blank=True)
    address = models.TextField(null=True, blank=True)
    city= models.CharField(max_length=40, null=True, blank=True)
    pincode= models.CharField(max_length=30,null=True, blank=True)
    phone = models.CharField(max_length=15, unique=True, null=True, blank=True)
    declaration_accepted = models.BooleanField(default=False) 

    otp = models.CharField(max_length=6, null=True, blank=True)
    otp_created_at = models.DateTimeField(blank=True, null=True)

     
    login_otp = models.CharField(max_length=6, null=True, blank=True)
    login_otp_created_at = models.DateTimeField(null=True, blank=True)


    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)
   
    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['full_name']

    def __str__(self):
        return self.email












# class OTPEmailLog(models.Model):
#     email = models.EmailField()
#     otp = models.CharField(max_length=6)
#     sent_at = models.DateTimeField(auto_now_add=True)
#     purpose = models.CharField(max_length=50, default="registration")  # or "login"
    
#     def __str__(self):
#         return f"{self.email} - OTP {self.otp} at {self.sent_at}"
