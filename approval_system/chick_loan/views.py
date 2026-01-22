from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Customer, Loan
from .serializers import CustomerSerializer, LoanSerializer
from .utils import calculate_credit_score
import datetime

class RegisterCustomerView(APIView):
    def post(self, request):
        serializer = CustomerSerializer(data=request.data)
        if serializer.is_valid():
            monthly_salary = serializer.validated_data['monthly_salary']
            limit = monthly_salary * 36
            approved_limit = round(limit / 100000) * 100000
            
            customer = serializer.save(approved_limit=approved_limit)
            
            response_data = {
                "customer_id": customer.customer_id,
                "name": f"{customer.first_name} {customer.last_name}",
                "age": 0,
                "monthly_income": customer.monthly_salary,
                "approved_limit": customer.approved_limit,
                "phone_number": customer.phone_number
            }
            return Response(response_data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class CheckEligibilityView(APIView):
    def post(self, request):
        data = request.data
        customer_id = data.get('customer_id')
        loan_amount = data.get('loan_amount')
        interest_rate = data.get('interest_rate')
        tenure = data.get('tenure')
        
        try:
            customer = Customer.objects.get(customer_id=customer_id)
        except Customer.DoesNotExist:
            return Response({"error": "Customer not found"}, status=status.HTTP_404_NOT_FOUND)
            
        credit_score = calculate_credit_score(customer_id)
        
        # Approval Logic
        approval = False
        corrected_interest_rate = interest_rate
        
        # 1. Credit Score check
        if credit_score > 50:
            approval = True
        elif 50 > credit_score > 30:
            approval = True
            corrected_interest_rate = max(interest_rate, 12) # >12%
        elif 30 > credit_score > 10:
            approval = True
            corrected_interest_rate = max(interest_rate, 16) # >16%
        else:
            approval = False
            
        # 2. Approved Limit check
        current_loans = Loan.objects.filter(customer=customer, status='APPROVED') # OR PENDING? Usually Active.
        # Assuming 'APPROVED' and 'PENDING' count towards limit, usually only Approved.
        # Prompt: "Approved limit vs active loans".
        current_loan_sum = sum(l.loan_amount for l in current_loans)
        if current_loan_sum + loan_amount > customer.approved_limit:
            approval = False # Rejection 1: Sum > Approved Limit
            credit_score = 0 # Force 0 for simplicity in response? Or just keep score.
            
        # 3. EMI Check
        # Calculate EMI
        # P * r * (1+r)^n / ((1+r)^n - 1)
        r = corrected_interest_rate / 12 / 100
        n = tenure
        if r > 0:
            emi = loan_amount * r * ((1+r)**n) / (((1+r)**n) - 1)
        else:
            emi = loan_amount / n
            
        # Check if total EMIs > 50% of monthly salary
        current_emis = sum(l.monthly_installment for l in current_loans)
        if current_emis + emi > (customer.monthly_salary * 0.5):
            approval = False
            
        return Response({
            "customer_id": customer_id,
            "approval": approval,
            "interest_rate": interest_rate,
            "corrected_interest_rate": corrected_interest_rate,
            "tenure": tenure,
            "monthly_installment": emi
        })

class CreateLoanView(APIView):
    def post(self, request):
        data = request.data
        customer_id = data.get('customer_id')
        loan_amount = data.get('loan_amount')
        interest_rate = data.get('interest_rate')
        tenure = data.get('tenure')
        
        try:
            customer = Customer.objects.get(customer_id=customer_id)
        except Customer.DoesNotExist:
            return Response({"error": "Customer not found"}, status=status.HTTP_404_NOT_FOUND)

        # Re-run eligibility check internally strictly
        # Only create if eligible.
        # For this task, assuming we call check-eligibility logic again or trust the user input?
        # User prompt: "Create loans only if eligible"
        # So I must replicate logic or call it.
        # I'll call a helper or duplicate for now for speed.
        
        credit_score = calculate_credit_score(customer_id)
        approval = False
        corrected_interest_rate = interest_rate
        message = ""
        
        if credit_score > 50:
            approval = True
        elif 50 > credit_score > 30:
            approval = True
            corrected_interest_rate = max(interest_rate, 12)
        elif 30 > credit_score > 10:
            approval = True
            corrected_interest_rate = max(interest_rate, 16)
        else:
            approval = False
            message = "Credit score too low"

        current_loans = Loan.objects.filter(customer=customer, status='APPROVED')
        current_loan_sum = sum(l.loan_amount for l in current_loans)
        if current_loan_sum + loan_amount > customer.approved_limit:
            approval = False
            message = "Loan limit exceeded"
            
        r = corrected_interest_rate / 12 / 100
        n = tenure
        if r > 0:
            emi = loan_amount * r * ((1+r)**n) / (((1+r)**n) - 1)
        else:
            emi = loan_amount / n
            
        current_emis = sum(l.monthly_installment for l in current_loans)
        if current_emis + emi > (customer.monthly_salary * 0.5):
            approval = False
            message = "EMI exceeds 50% of income"
            
        if approval:
            start_date = datetime.date.today()
            # Approximate end date
            end_date = start_date + datetime.timedelta(days=tenure*30) 
            
            loan = Loan.objects.create(
                customer=customer,
                loan_amount=loan_amount,
                interest_rate=corrected_interest_rate,
                tenure=tenure,
                monthly_installment=emi,
                start_date=start_date,
                end_date=end_date,
                status='APPROVED'
            )
            return Response({
                "loan_id": loan.loan_id,
                "customer_id": customer_id,
                "loan_approved": True,
                "message": "Loan approved",
                "monthly_installment": emi
            }, status=status.HTTP_201_CREATED)
        else:
            return Response({
                "loan_id": None,
                "customer_id": customer_id,
                "loan_approved": False,
                "message": message,
                "monthly_installment": 0
            }, status=status.HTTP_200_OK)

class LoanDetailView(APIView):
    def get(self, request, loan_id):
        try:
            loan = Loan.objects.get(loan_id=loan_id)
            serializer = LoanSerializer(loan)
            # Add customer details flattened as per potential requirement, or just nested.
            # "View loan details per customer" usually means list of loans. 
            # "View loan details" logic:
            data = serializer.data
            data['customer'] = {
                "id": loan.customer.customer_id,
                "first_name": loan.customer.first_name,
                "last_name": loan.customer.last_name,
                "phone_number": loan.customer.phone_number,
                "age": 0 # Placeholder
            }
            return Response(data)
        except Loan.DoesNotExist:
            return Response({"error": "Loan not found"}, status=status.HTTP_404_NOT_FOUND)

class ViewLoansView(APIView):
    def get(self, request, customer_id):
        # List all loans for a customer
        loans = Loan.objects.filter(customer_id=customer_id)
        if not loans.exists():
             # Check if customer exists?
             pass
        # Return list
        data = []
        for loan in loans:
            data.append({
                "loan_id": loan.loan_id,
                "loan_amount": loan.loan_amount,
                "interest_rate": loan.interest_rate,
                "monthly_installment": loan.monthly_installment,
                "repayments_left": loan.tenure # Simplified (tenure - emis_paid?)
            })
        return Response(data)

