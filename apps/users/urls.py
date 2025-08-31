# user/urls.py
# apps/users/urls.py
from django.urls import path
from django.views.generic import TemplateView
from .views import RegisterAPIView, VerifyRegisterAPIView,  LoginAPIView ,VerifyLoginAPIView, user_page_view

urlpatterns = [
    # ✅ This line serves your HTML form
    path('', TemplateView.as_view(template_name='users/register.html'), name='register-page'),
    path('login/', TemplateView.as_view(template_name='users/login.html'), name='login-page'),
    # ✅ These handle the API via JavaScript fetch()
    path('api/register/', RegisterAPIView.as_view(), name='register-api'),
    path('api/verify-register/', VerifyRegisterAPIView.as_view(), name='verify-register-api'),
    path('api/login/',  LoginAPIView.as_view(), name="login-api"),
    path('api/verify-login/', VerifyLoginAPIView.as_view()),
    path('userpage/',user_page_view, name='userpage'),
    
]





































# from django.urls import path
# from .views import (
#     RegisterAPIView,
#     VerifyRegisterAPIView,
#     # LoginAPIView,
#     # VerifyLoginAPIView,
#     # UserDashboardAPIView
# )

# urlpatterns = [
#     path('', RegisterAPIView.as_view(), name='api-register'),
#     path('api/verify-register/', VerifyRegisterAPIView.as_view(), name='api-verify-register'),
#     # path('api/login/', LoginAPIView.as_view(), name='api-login'),
#     # path('api/verify-login/', VerifyLoginAPIView.as_view(), name='api-verify-login'),
#     # path('api/dashboard/', UserDashboardAPIView.as_view(), name='api-dashboard'),  # Optional protected view
# ]


# from django.views.generic import TemplateView

# urlpatterns = [
#     path('', TemplateView.as_view(template_name="register.html"),  name='register_page'),
#     path('register/', RegisterAPIView.as_view()),
#     path('api/verify-register/', VerifyRegisterAPIView.as_view()),
# ]


