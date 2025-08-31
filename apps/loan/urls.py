# loans/urls.py

from django.urls import path
from django.shortcuts import render
from . import views
from .views import (
    LoanCustomerListCreateAPIView,
    CreateTransaction,
    CustomerDetailWithTransactions,
    CustomerTransactionsView,
    send_sms

)

app_name = 'loan'

urlpatterns = [
    # API Endpoints
    path('api/customers/', LoanCustomerListCreateAPIView.as_view(), name='customer-list-create'),
    path('api/customer/<int:pk>/transaction/', CreateTransaction.as_view(), name='create-transaction'),
    path('api/customers/<int:pk>/', CustomerDetailWithTransactions.as_view(), name='customer-detail-api'),


    # ✅ NEW: detail + balance + recent transactions
    path('api/customers/<int:pk>/details/', CustomerDetailWithTransactions.as_view(), name='customer-detail-with-tx'),
    # (optional) transactions list-create
    path('api/customers/<int:pk>/transactions/', CustomerTransactionsView.as_view(), name='customer-transactions'),
    
    # HTML Pages
    path('customer-detail/', lambda request: render(request, 'loan/customer_detail.html'), name='Account-manage'),
    path('add-customer/', lambda request: render(request, 'loan/add_customer.html'), name='add-customer'),
    # ✅ Correct way to load customer detail page by ID
    path('customer-detail/<int:pk>/', lambda request, pk: render(request, 'loan/customer_details_page.html'), name='customer-detail-page'),
    

    path("send-sms/",send_sms, name="send-sms"),
]
