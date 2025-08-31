# loans/models.py
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
from django.conf import settings  # ✅ Use this


User = get_user_model()
class LoanCustomer(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)
    address = models.TextField()
    city = models.CharField(max_length=100)
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_balance = models.DecimalField(max_digits=12, decimal_places=2, default=0)  # ADD THIS FIELD

    BALANCE_CHOICES = [
        ('get', 'You Will Get'),
        ('give', 'You Will Give'),
        ('clear', 'Clear'),
    ]

    balance_status = models.CharField(
        max_length=10,
        choices=BALANCE_CHOICES,
        default='clear'
    )
    
    class Meta:
        unique_together = ('user','phone')  #
    def __str__(self):
        return f"{self.name} - {self.phone} ({self.city})"


 
class Transaction(models.Model):
    customer = models.ForeignKey(
        LoanCustomer, on_delete=models.CASCADE, related_name='transactions'
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    is_given = models.BooleanField()  # True = Tumne diya, False = Tumhe mila
    date = models.DateTimeField(auto_now_add=True)
    balance_after = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    # Optional interest-related fields
    interest_rate = models.FloatField(null=True, blank=True)
    duration_months = models.IntegerField(null=True, blank=True)
    duration_years = models.PositiveIntegerField(default=0)
    interest_type = models.CharField(
        max_length=10,
        choices=[('simple', 'Simple'), ('compound', 'Compound')],
        null=True,
        blank=True
    )

    apply_type = models.CharField(
        max_length=10,
        choices=[('monthly', 'Monthly'), ('yearly', 'Yearly')],
        null=True, blank=True
    )


    monthly_emi = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    total_payable = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    def __str__(self):
        return f"{'You Gave' if self.is_given else 'You Got'} - ₹{self.amount} on {self.date.strftime('%Y-%m-%d')}"


















# class Transaction(models.Model):
#     STATUS_CHOICES = (
#         ('pending', 'Pending'),
#         ('paid', 'Paid'),
#         ('late', 'Late'),
#     )

#     loan_customer = models.ForeignKey(LoanCustomer, on_delete=models.CASCADE)
#     amount = models.DecimalField(max_digits=10, decimal_places=2)  # Principal
#     interest_rate = models.DecimalField(max_digits=5, decimal_places=2)  # %
#     loan_duration = models.IntegerField()  # in months
#     emi_amount = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
#     payment_date = models.DateField()
#     due_date = models.DateField(blank=True, null=True)
#     penalty = models.DecimalField(max_digits=10, decimal_places=2, default=0)
#     balance = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
#     status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')

#     def save(self, *args, **kwargs):
#         # Calculate EMI using simple interest
#         interest = (self.amount * self.interest_rate * self.loan_duration) / (100 * 12)
#         self.emi_amount = round((self.amount + interest) / self.loan_duration, 2)

#         # Default due date is 30 days after payment date
#         if not self.due_date:
#             self.due_date = self.payment_date + timedelta(days=30)

#         # Penalty logic
#         if timezone.now().date() > self.due_date:
#             self.penalty = 100  # Flat penalty if late
#             self.status = 'late'
#         else:
#             self.penalty = 0
#             self.status = 'paid'

#         # Total balance to pay
#         total = (self.emi_amount * self.loan_duration) + self.penalty
#         self.balance = total

#         # Update LoanCustomer balance
#         self.loan_customer.balance = total
#         self.loan_customer.save()

#         super().save(*args, **kwargs)

#     def __str__(self):
#         return f"{self.loan_customer.name} - {self.status}"
