from rest_framework import serializers
from .models import Customer, Loan

class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ['first_name', 'last_name', 'phone_number', 'monthly_salary']

class LoanSerializer(serializers.ModelSerializer):
    customer_id = serializers.IntegerField(write_only=True)
    
    class Meta:
        model = Loan
        fields = ['loan_id', 'customer_id', 'loan_amount', 'interest_rate', 'tenure', 'monthly_installment', 'start_date', 'end_date', 'status']
        read_only_fields = ['loan_id', 'monthly_installment', 'interest_rate', 'start_date', 'end_date', 'status']
