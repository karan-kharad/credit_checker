from django.core.management.base import BaseCommand
import pandas as pd
from chick_loan.models import Customer, Loan
from datetime import datetime

class Command(BaseCommand):
    help = 'Ingest data from Excel files'

    def add_arguments(self, parser):
        parser.add_argument('--customers', type=str, help='Path to customers excel file')
        parser.add_argument('--loans', type=str, help='Path to loans excel file')

    def handle(self, *args, **options):
        customer_file = options['customers']
        loan_file = options['loans']

        if customer_file:
            self.stdout.write(f"Ingesting customers from {customer_file}")
            df = pd.read_excel(customer_file)
            for _, row in df.iterrows():
                # Assuming excel columns match or map to model fields
                # Adjusted to match the likely format
                Customer.objects.get_or_create(
                    first_name=row['First Name'],
                    last_name=row['Last Name'],
                    phone_number=str(row['Phone Number']),
                    monthly_salary=row['Monthly Salary'],
                    approved_limit=row['Approved Limit'],
                    current_debt=row.get('Current Debt', 0) # Default to 0 if missing
                )
            self.stdout.write("Customer ingestion complete")

        if loan_file:
            self.stdout.write(f"Ingesting loans from {loan_file}")
            df = pd.read_excel(loan_file)
            for _, row in df.iterrows():
                try:
                    customer = Customer.objects.get(customer_id=row['Customer ID'])
                    Loan.objects.create(
                        customer=customer,
                        loan_amount=row['Loan Amount'],
                        tenure=row['Tenure'],
                        interest_rate=row['Interest Rate'],
                        monthly_installment=row['Monthly Installment'],
                        emis_paid_on_time=row['EMIs paid on Time'],
                        start_date=row['Start Date'],
                        end_date=row['End Date'],
                        status='PAID' if row.get('Date of Closure') else 'APPROVED' # Infer status
                    )
                except Customer.DoesNotExist:
                    self.stdout.write(self.style.WARNING(f"Customer {row['Customer ID']} not found"))
            self.stdout.write("Loan ingestion complete")
