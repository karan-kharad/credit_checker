from .models import Loan, Customer
from django.db.models import Sum

def calculate_credit_score(customer_id):
    """
    Calculates credit score based on historical loan data.
    Score ranges from 0 to 100.
    """
    # This is a simplified placeholder logic.
    # Real logic would involve complex queries.
    
    # 1. Past loan repayment behavior
    # 2. Number and volume of loans
    # 3. Current year loan activity
    # 4. Approved limit vs active loans
    
    customer = Customer.objects.get(customer_id=customer_id)
    loans = Loan.objects.filter(customer=customer)
    
    if not loans.exists():
        return 50 # Default score if no history
    
    total_loans = loans.count()
    paid_loans = loans.filter(status='PAID').count()
    
    # Simple formula
    score = 50
    if total_loans > 0:
        repayment_rate = (paid_loans / total_loans) * 100
        if repayment_rate == 100:
            score += 20
        elif repayment_rate > 50:
            score += 10
            
    # Volume
    total_volume = loans.aggregate(Sum('loan_amount'))['loan_amount__sum'] or 0
    if total_volume > customer.approved_limit:
        score -= 10
    else:
        score += 10
        
    # Cap at 100, floor at 0
    return max(0, min(100, score))
