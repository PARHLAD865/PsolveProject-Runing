# loans/views.py
from decimal import Decimal
from rest_framework import status, generics
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from .models import LoanCustomer, Transaction
from .serializers import TransactionSerializer, LoanCustomerSerializer
from django.conf import settings


# ----------------------------
# LoanCustomer List & Create
# ----------------------------
class LoanCustomerListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = LoanCustomerSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        return LoanCustomer.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)




# ----------------------------
# Transaction Create with Interest
# ----------------------------
class CreateTransaction(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        customer = get_object_or_404(LoanCustomer, pk=pk, user=request.user)
        serializer = TransactionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        amount = Decimal(data['amount'])
        interest_rate = Decimal(data.get('interest_rate') or 0)
        months = data.get('duration_months') or 0
        years = data.get('duration_years') or 0
        interest_type = data.get('interest_type')
        apply_type = data.get('apply_type')
        is_given = data['is_given']

        # ===== Calculate total payable =====
        total_months = months + years * 12
        total_payable = amount

        if interest_type == 'simple':
            if apply_type == 'monthly':
                total_payable += (amount * interest_rate * total_months) / 100
            else:  # yearly
                total_payable += (amount * interest_rate * years) / 100
        elif interest_type == 'compound':
            if apply_type == 'monthly':
                total_payable *= (1 + interest_rate / 100) ** total_months
            else:  # yearly
                total_payable *= (1 + interest_rate / 100) ** years

        total_payable = Decimal(total_payable)

        # ===== Update balance_after =====
        last_tx = customer.transactions.order_by('-date').first()
        last_balance = Decimal(last_tx.balance_after) if last_tx else Decimal(0)
        balance_after = last_balance + total_payable if is_given else last_balance - total_payable

        # ===== Save transaction =====
        transaction = Transaction.objects.create(
            customer=customer,
            amount=amount,
            is_given=is_given,
            interest_rate=float(interest_rate),
            duration_months=months,
            duration_years=years,
            interest_type=interest_type,
            apply_type=apply_type,
            total_payable=total_payable,
            balance_after=balance_after
        )

        # Update customer's total amount (optional)
        if is_given:
            customer.amount += total_payable
        else:
            customer.amount -= total_payable
        customer.save()

        return Response({
            "detail": "Transaction saved successfully",
            "transaction": {
                "id": transaction.id,
                "amount": float(transaction.amount),
                "type": "gave" if transaction.is_given else "got",
                "date": transaction.date.strftime("%d-%m-%Y %H:%M"),
                "balance_after": float(transaction.balance_after)
            },
            "total_balance": float(customer.amount)
        }, status=status.HTTP_201_CREATED)


# ----------------------------
# Customer Detail with Transactions
# ----------------------------
class CustomerDetailWithTransactions(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        customer = get_object_or_404(LoanCustomer, pk=pk, user=request.user)

        total_balance = customer.amount
        if total_balance > 0:
            balance_status = 'get'
        elif total_balance < 0:
            balance_status = 'give'
        else:
            balance_status = 'settled'

        transactions_qs = customer.transactions.order_by('-date')[:50]

        return Response({
            "id": customer.id,
            "name": customer.name,
            "phone": customer.phone,
            "city": customer.city,
            "total_balance": float(abs(total_balance)),
            "balance_status": balance_status,
            "transactions": [
                {
                    "id": t.id,
                    "amount": float(t.amount),
                    "type": "gave" if t.is_given else "got",
                    "date": t.date.strftime("%d-%m-%Y %H:%M"),
                    "balance_after": float(t.balance_after) if t.balance_after else None
                } for t in transactions_qs
            ]
        }, status=200)





# ----------------------------
# Customer Transactions List & Create (Optional)
# ----------------------------
class CustomerTransactionsView(generics.ListCreateAPIView):
    serializer_class = TransactionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Transaction.objects.filter(
            customer_id=self.kwargs['pk'],
            customer__user=self.request.user
        )

    def perform_create(self, serializer):
        customer = get_object_or_404(LoanCustomer, pk=self.kwargs['pk'], user=self.request.user)
        serializer.save(customer=customer)





# class SendSMSAPIView(APIView):
#     def post(self, request):
#         try:
#             phone_number = request.data.get("phone")
#             message = request.data.get("message")

#             if not phone_number or not message:
#                 return Response({"error":"Phone number and message are required"}, status=400)
            
#             url=f"https://2factor.in/API?V1{settings.TWO_FACTOR_API_KEY} /SMS{phone_number}/{message}/"

#             response = request.get(url)
#             data=response.json()

#             if data.get("status")=="Success":
#                 return Response({"success" : True,"message":"SMS sent successfully"})
            
#             else:
#                 return Response({"success": False, "message":"Failed to send SMS"},status=500) 

#         except Exception as e :
#             return Response({"error": str(e)}, status=500)


from django.http import JsonResponse
from django.conf import settings
import requests

def send_sms(request):
    try:
        # POST data receive karna
        import json
        body = json.loads(request.body)
        phone = body.get("phone")
        name = body.get("name")
        amount = body.get("amount")

        if not phone or not name or not amount:
            return JsonResponse({"status":"error", "message":"Phone, Name, Amount required"}, status=400)

        api_key = settings.TWO_FACTOR_API_KEY

        url = f"https://2factor.in/API/V1/{api_key}/ADDON_SERVICES/SEND/PSMS"

        payload = {
            "From": "psolve",                  # Approved Sender ID
            "To": phone,
            "TemplateName": "psolve", # Template Name from dashboard
            "#VAR1#": name,                       # Template variable 1
            "#VAR2#": amount                      # Template variable 2
        }

        response = requests.post(url, json=payload)
        data = response.json()
        print("2Factor Response:", data)  # <-- Debugging के लिए
        if data.get("Status") == "Success":
            return JsonResponse({"status":"success", "message":"SMS sent successfully ✅"})
        else:
                return JsonResponse({
                    "status": "error",
                    "message": f"Failed to send SMS ❌ ({data.get('Details')})"  # अब exact error दिखेगा
                })
    except Exception as e:
        return JsonResponse({"status":"error", "message": str(e)}, status=500)






















# # loans/views.py
# from rest_framework import generics, permissions, status
# from .models import LoanCustomer, Transaction
# from .serializers import TransactionSerializer, LoanCustomerSerializer
# from rest_framework.response import Response
# from django.shortcuts import get_object_or_404
# from rest_framework.permissions import IsAuthenticated
# from rest_framework.views import APIView
# from rest_framework.generics import RetrieveAPIView
# from django.db.models import Sum


# class LoanCustomerListCreateAPIView(generics.ListCreateAPIView):
#     serializer_class = LoanCustomerSerializer
#     permission_classes = [permissions.IsAuthenticated]

#     def get_queryset(self):
#         return LoanCustomer.objects.filter(user=self.request.user)

#     def perform_create(self, serializer):
#         serializer.save(user=self.request.user)


# class CreateTransaction(APIView):
#     permission_classes = [permissions.IsAuthenticated]

#     def post(self, request, pk):
#         customer = get_object_or_404(LoanCustomer, pk=pk, user=request.user)
#         data = request.data.copy()

#         serializer = TransactionSerializer(data=data)
#         if serializer.is_valid():
#             transaction = serializer.save(customer=customer)

#             # is_given True => You Gave => balance badhega (You Will Get)
#             if transaction.is_given:
#                 customer.amount += transaction.amount
#             else:
#                 customer.amount -= transaction.amount

#             # (optional) balance_after field maintain
#             transaction.balance_after = customer.amount
#             transaction.save()

#             customer.save()
#             return Response({
#                 "message": "Transaction saved successfully",
#                 "transaction": {
#                     "id": transaction.id,
#                     "amount": float(transaction.amount),
#                     "type": "gave" if transaction.is_given else "got",
#                     "date": transaction.date.strftime("%d-%m-%Y %H:%M"),
#                     "balance_after": float(transaction.balance_after)
#                 },
#                 "total_balance": float(customer.amount)
#             }, status=201)
#         return Response(serializer.errors, status=400)


# class CustomerDetailAPIView(RetrieveAPIView):
#     queryset = LoanCustomer.objects.all()
#     serializer_class = LoanCustomerSerializer
#     permission_classes = [IsAuthenticated]


# class CustomerDetailView(RetrieveAPIView):
#     queryset = LoanCustomer.objects.all()
#     serializer_class = LoanCustomerSerializer
#     permission_classes = [IsAuthenticated]


# from rest_framework.generics import ListCreateAPIView
# class CustomerTransactionsView(ListCreateAPIView):
#     serializer_class = TransactionSerializer
#     permission_classes = [IsAuthenticated]

#     def get_queryset(self):
#         return Transaction.objects.filter(customer_id=self.kwargs['pk'], customer__user=self.request.user)


# class CustomerDetailWithTransactions(APIView):
#     permission_classes = [IsAuthenticated]

#     def get(self, request, pk):
#         try:
#             customer = LoanCustomer.objects.get(pk=pk, user=request.user)

#             total_balance = customer.amount  # Decimal
#             if total_balance > 0:
#                 balance_status = 'get'   # You Will Get
#             elif total_balance < 0:
#                 balance_status = 'give'  # You Will Give
#             else:
#                 balance_status = 'settled'

#             transactions_qs = (
#                 Transaction.objects
#                 .filter(customer=customer)
#                 .order_by('-date')[:50]
#             )

#             return Response({
#                 "id": customer.id,
#                 "name": customer.name,
#                 "phone": customer.phone,
#                 "city": customer.city,
#                 # cast to float/str for safe JSON:
#                 "total_balance": float(abs(total_balance)),
#                 "balance_status": balance_status,
#                 "transactions": [
#                     {
#                         "id": t.id,
#                         "amount": float(t.amount),
#                         "type": "gave" if t.is_given else "got",
#                         "date": t.date.strftime("%d-%m-%Y %H:%M"),
#                         "balance_after": float(t.balance_after) if t.balance_after is not None else None
#                     }
#                     for t in transactions_qs
#                 ]
#             }, status=200)

#         except LoanCustomer.DoesNotExist:
#             return Response({"error": "Customer not found"}, status=404)







# class CustomerTransactionsView(ListCreateAPIView):
#     serializer_class = TransactionSerializer
#     permission_classes = [IsAuthenticated]

#     def get_queryset(self):
#         return Transaction.objects.filter(
#             customer_id=self.kwargs['pk'],
#             customer__user=self.request.user
#         )

#     def perform_create(self, serializer):
#         customer = get_object_or_404(LoanCustomer, pk=self.kwargs['pk'], user=self.request.user)
#         serializer.save(customer=customer)








# # loans/views.py
# from rest_framework import status
# from rest_framework.response import Response
# from rest_framework.decorators import api_view, permission_classes
# from rest_framework.permissions import IsAuthenticated
# from decimal import Decimal
# from .models import LoanCustomer, Transaction
# from .serializers import TransactionSerializer

# @api_view(['POST'])
# @permission_classes([IsAuthenticated])
# def create_transaction(request, customer_id):
#     # ===== Validate customer =====
#     try:
#         customer = LoanCustomer.objects.get(id=customer_id, user=request.user)
#     except LoanCustomer.DoesNotExist:
#         return Response({"detail": "Customer not found."}, status=status.HTTP_404_NOT_FOUND)

#     # ===== Validate serializer =====
#     serializer = TransactionSerializer(data=request.data)
#     if not serializer.is_valid():
#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

#     data = serializer.validated_data
#     amount = Decimal(data['amount'])
#     interest_rate = Decimal(data.get('interest_rate') or 0)
#     months = data.get('duration_months') or 0
#     years = data.get('duration_years') or 0
#     interest_type = data.get('interest_type')
#     apply_type = data.get('apply_type')
#     is_given = data['is_given']

#     # ===== Calculate total payable =====
#     total_months = months + years * 12
#     total_payable = amount

#     if interest_type == 'simple':
#         if apply_type == 'monthly':
#             total_payable += (amount * interest_rate * total_months) / 100
#         else:  # yearly
#             total_payable += (amount * interest_rate * years) / 100
#     elif interest_type == 'compound':
#         if apply_type == 'monthly':
#             total_payable *= (1 + interest_rate / 100) ** total_months
#         else:  # yearly
#             total_payable *= (1 + interest_rate / 100) ** years

#     total_payable = Decimal(total_payable)

#     # ===== Update customer's balance =====
#     last_tx = customer.transactions.order_by('-date').first()
#     last_balance = Decimal(last_tx.balance_after) if last_tx else Decimal(0)
#     balance_after = last_balance + total_payable if is_given else last_balance - total_payable

#     # ===== Save transaction =====
#     Transaction.objects.create(
#         customer=customer,
#         amount=amount,
#         is_given=is_given,
#         interest_rate=float(interest_rate),
#         duration_months=months,
#         duration_years=years,
#         interest_type=interest_type,
#         apply_type=apply_type,
#         total_payable=total_payable,
#         balance_after=balance_after
#     )

#     return Response({"detail": "Transaction saved successfully."}, status=status.HTTP_201_CREATED)





















# # loans/views.py

# from rest_framework import generics, permissions, status
# from .models import LoanCustomer , Transaction
# from .serializers import TransactionSerializer,  LoanCustomerSerializer # LoanCustomerDetailSerializer,
# from rest_framework.response import  Response
# from django.shortcuts import get_object_or_404
# from datetime import datetime
# from rest_framework.permissions import IsAuthenticated
# from rest_framework.views import APIView
# from math import pow
# from decimal import Decimal
# from rest_framework.generics import RetrieveAPIView

# class LoanCustomerListCreateAPIView(generics.ListCreateAPIView):

#     serializer_class = LoanCustomerSerializer
#     permission_classes = [permissions.IsAuthenticated]
    

#     def get_queryset(self):
#         return LoanCustomer.objects.filter(user=self.request.user)

    
#     def perform_create(self, serializer):
#         serializer.save(user=self.request.user)



# class CreateTransaction(APIView):
#     permission_classes = [permissions.IsAuthenticated]

#     def post(self, request, pk):
#         customer = get_object_or_404(LoanCustomer, pk=pk, user=request.user)
#         data = request.data.copy()
#         #data['loan_customer'] = customer.id

#         serializer = TransactionSerializer(data=data)
#         if serializer.is_valid():
#             transaction = serializer.save(customer=customer)

#             # update customer's balance
#             if transaction.is_given:
#                 customer.amount += transaction.amount
#             else:
#                 customer.amount -= transaction.amount
#             customer.save()

#             return Response({'message': 'Transaction saved successfully'}, status=201)
#         return Response(serializer.errors, status=400)



# class CustomerDetailAPIView(RetrieveAPIView):
#     queryset = LoanCustomer.objects.all()
#     serializer_class = LoanCustomerSerializer
#     permission_classes = [IsAuthenticated]

# from rest_framework.permissions import IsAuthenticated
# from rest_framework.generics import RetrieveAPIView, ListCreateAPIView
# from .models import LoanCustomer, Transaction
# from .serializers import LoanCustomerSerializer, TransactionSerializer

# class CustomerDetailView(RetrieveAPIView):
#     queryset = LoanCustomer.objects.all()
#     serializer_class = LoanCustomerSerializer
#     permission_classes = [IsAuthenticated]

# class CustomerTransactionsView(ListCreateAPIView):
#     serializer_class = TransactionSerializer
#     permission_classes = [IsAuthenticated]

#     def get_queryset(self):
#         return Transaction.objects.filter(customer_id=self.kwargs['pk'])




# class CustomerDetailWithTransactions(APIView):
#     permission_classes =[IsAuthenticated]
#     def get(self, request, pk):
#         try:
#             customer = LoanCustomer.objects.get(pk=pk, user=request.user)

#             total_given = Transaction.objects.filter(customer=customer, transaction_type="gave").aaggregate(total=models.Sum("amount"))["total"] or 0
#             total_taken= Transaction.objects.filter(customer=customer, Transaction_type="got").aaggregate(total=models.Sum("amount"))['total'] or 0

#             total_balance = total_given-total_taken

#             balance_status = 'get' if total_balance > 0 else "give"

#             transaction = Transaction.objects.filter(customer=customer).order_by("-created_at")

#             return Response({
#                 "id": customer.id,
#                 'name': customer.name,
#                 "phone": customer.phone,
#                 "city":customer.city,
#                 "total_balance":abs(total_balance),
#                 "balance_status":balance_status,
#                 "transactions":[
#                     {
#                         "id":t.id,
#                         "amount":t.amount,
#                         "transaction_type":t.transaction_type,
#                         "created_at":t.created_at.strftime("%d-%m-%Y"),


#                     }
#                     for t in transaction

#                 ]


#             })
#         except LoanCustomer.DoesNotExist:
#             return Response({"error": "Customer not found"},status=404)
   








    