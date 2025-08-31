from rest_framework import serializers
from .models import LoanCustomer, Transaction

# ----------------------------
# LoanCustomer Serializer  

class LoanCustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = LoanCustomer
        fields = '__all__'
        read_only_fields = ['user']

# ----------------------------
# Transaction Serializer
# ----------------------------
class TransactionSerializer(serializers.ModelSerializer):

    # Optional: show customer name in response
    customer_name = serializers.CharField(source='customer.name', read_only=True)

    class Meta:
        model = Transaction
        fields = [
            'id',
            'customer',        # required: must send customer id
            'customer_name',   # read-only
            'amount',
            'is_given',
            'date',
            'balance_after',
            'interest_rate',
            'duration_months',
            'duration_years',
            'interest_type',
            'apply_type',
            'monthly_emi',
            'total_payable'
        ]
        read_only_fields = ['balance_after', 'monthly_emi', 'total_payable', 'date']

    def validate_interest_type(self, value):
        allowed = ['simple', 'compound']
        if value not in allowed:
            raise serializers.ValidationError(f"Interest type must be one of {allowed}")
        return value

    def create(self, validated_data):
        # Calculate balance_after, total_payable, monthly_emi here if needed
        # Example (simplified):
        customer = validated_data['customer']
        amount = validated_data['amount']
        is_given = validated_data['is_given']

        # Update customer balance
        if is_given:
            customer.total_balance += amount
            customer.balance_status = 'get'
        else:
            customer.total_balance -= amount
            customer.balance_status = 'give'
        customer.save()

        # Create transaction
        transaction = Transaction.objects.create(**validated_data)
        # Optional: calculate balance_after for frontend display
        transaction.balance_after = customer.total_balance
        transaction.save()
        return transaction






















# # loans/serializers.py

# from rest_framework import serializers
# from .models import LoanCustomer, Transaction   #, Transaction

# class LoanCustomerSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = LoanCustomer
#         #fields = ['id', 'name', 'phone', 'city', 'amount','address']
#         fields = '__all__'
#         read_only_fields = ['user']
    
#     def validate(self, attrs):
#         user = self.context['request'].user
#         phone = attrs.get('phone')

#         if LoanCustomer.objects.filter(user=user, phone=phone).exists():
#             raise serializers.ValidationError("A customer with this phone number already exists.")
#         return attrs





# # class TransactionSerializer(serializers.ModelSerializer):
# #     class Meta:
# #         model = Transaction
# #         fields = '__all__'
# #         extra_kwargs = {
# #             'customer': {'read_only': True}   
# #         }


# class TransactionSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = Transaction
#         fields = [
#             'id',
#             'customer',
#             'amount',
#             'is_given',
#             'date',
#             'balance_after',
#             'interest_rate',
#             'duration_months',
#             'duration_years',
#             'interest_type',
#             'apply_type',
#             'monthly_emi',
#             'total_payable'
#         ]
#         read_only_fields = ['balance_after', 'monthly_emi', 'total_payable', 'date']
