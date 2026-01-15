import os
from datetime import datetime, timedelta
import pandas as pd
import re
from typing import Dict, List, Tuple

def load_env_vars():
    """Load environment variables from .env file"""
    from dotenv import load_dotenv
    load_dotenv()

def validate_amount(amount):
    """Validate that amount is a positive number"""
    try:
        amount = float(amount)
        if amount <= 0:
            return False, "Amount must be positive"
        return True, amount
    except ValueError:
        return False, "Amount must be a valid number"

def categorize_expense(description: str, merchant: str = "") -> str:
    """Simple rule-based expense categorization"""
    description_lower = (description + " " + merchant).lower()
    
    # Define category keywords
    categories = {
        "Food & Dining": [
            "restaurant", "cafe", "food", "grocery", "market", "supermarket", 
            "groceries", "dining", "meal", "pizza", "burger", "coffee", "starbucks"
        ],
        "Transportation": [
            "gas", "fuel", "uber", "lyft", "taxi", "bus", "train", "metro", 
            "parking", "car", "vehicle", "gas station", "transit"
        ],
        "Shopping": [
            "amazon", "walmart", "target", "shopping", "store", "retail", 
            "clothing", "apparel", "shoes", "department", "mall"
        ],
        "Entertainment": [
            "movie", "cinema", "theater", "concert", "event", "game", "gaming", 
            "streaming", "netflix", "spotify", "hulu", "disney", "ticket"
        ],
        "Utilities": [
            "electricity", "water", "gas", "utility", "internet", "phone", 
            "wifi", "cable", "verizon", "att", "t-mobile"
        ],
        "Rent/Mortgage": [
            "rent", "mortgage", "housing", "apartment", "landlord", "property"
        ],
        "Healthcare": [
            "hospital", "doctor", "pharmacy", "medicine", "health", "medical", 
            "clinic", "prescription", "walgreens", "cvs"
        ],
        "Personal Care": [
            "hair", "salon", "beauty", "spa", "cosmetics", "skincare", 
            "gym", "fitness", "workout", "nail", "barber"
        ],
        "Travel": [
            "airline", "flight", "hotel", "airbnb", "uber", "lyft", "taxi", 
            "travel", "vacation", "resort", "booking", "expedia"
        ],
        "Education": [
            "school", "university", "college", "book", "textbook", "course", 
            "education", "learning", "tution", "tuition"
        ]
    }
    
    # Check each category for keywords
    for category, keywords in categories.items():
        for keyword in keywords:
            if keyword in description_lower:
                return category
    
    # Default category if no match found
    return "Other"

def format_currency(amount: float) -> str:
    """Format amount as currency string"""
    return f"${amount:,.2f}"

def get_current_month_year() -> str:
    """Get current month and year in YYYY-MM format"""
    return datetime.now().strftime("%Y-%m")

def get_date_range_for_month(month_year: str) -> Tuple[str, str]:
    """Get start and end date for a given month in YYYY-MM format"""
    year, month = map(int, month_year.split("-"))
    
    # Start date is first day of the month
    start_date = f"{year}-{month:02d}-01"
    
    # End date is last day of the month
    if month == 12:
        end_date = f"{year}-12-31"
    else:
        # Find the first day of next month and subtract one day
        next_month = datetime(year, month + 1, 1) - timedelta(days=1)
        end_date = next_month.strftime("%Y-%m-%d")
    
    return start_date, end_date

def calculate_savings_rate(income: float, expenses: float) -> float:
    """Calculate savings rate as a percentage"""
    if income == 0:
        return 0.0
    return ((income - expenses) / income) * 100

def detect_overspending(current_amount: float, baseline_amount: float, threshold: float = 0.2) -> bool:
    """Detect if current spending is significantly higher than baseline"""
    if baseline_amount == 0:
        return current_amount > 0
    return (current_amount - baseline_amount) / baseline_amount > threshold

def get_top_categories(expense_df: pd.DataFrame, top_n: int = 5) -> pd.DataFrame:
    """Get top spending categories from expense data"""
    if expense_df.empty:
        return pd.DataFrame(columns=['category', 'total_amount'])
    
    # Group by category and sum amounts
    category_totals = expense_df.groupby('category')['amount'].sum().reset_index()
    category_totals = category_totals.sort_values('amount', ascending=False)
    
    return category_totals.head(top_n)

def calculate_monthly_change(current_month: float, previous_month: float) -> float:
    """Calculate percentage change between months"""
    if previous_month == 0:
        return float('inf') if current_month > 0 else 0.0
    return ((current_month - previous_month) / abs(previous_month)) * 100

def extract_amount_from_text(text: str) -> float:
    """Extract numeric amount from text using regex"""
    # Look for patterns like $123.45, 123.45, $1,234.56, etc.
    pattern = r'\$?([0-9,]+\.?[0-9]*)'
    matches = re.findall(pattern, text)
    
    if matches:
        # Remove commas and convert to float
        amount_str = matches[0].replace(',', '')
        try:
            return float(amount_str)
        except ValueError:
            return 0.0
    
    return 0.0

def safe_float_conversion(value) -> float:
    """Safely convert a value to float, return 0.0 if conversion fails"""
    try:
        return float(value) if value is not None else 0.0
    except (ValueError, TypeError):
        return 0.0

def generate_expense_insights(expense_df: pd.DataFrame) -> Dict:
    """Generate insights from expense data"""
    if expense_df.empty:
        return {
            'total_expenses': 0.0,
            'top_category': 'N/A',
            'top_category_amount': 0.0,
            'transaction_count': 0,
            'avg_transaction': 0.0
        }
    
    total_expenses = expense_df['amount'].sum()
    transaction_count = len(expense_df)
    avg_transaction = expense_df['amount'].mean()
    
    # Get top category
    category_totals = expense_df.groupby('category')['amount'].sum()
    top_category = category_totals.idxmax()
    top_category_amount = category_totals.max()
    
    return {
        'total_expenses': total_expenses,
        'top_category': top_category,
        'top_category_amount': top_category_amount,
        'transaction_count': transaction_count,
        'avg_transaction': avg_transaction
    }

def generate_income_insights(income_df: pd.DataFrame) -> Dict:
    """Generate insights from income data"""
    if income_df.empty:
        return {
            'total_income': 0.0,
            'top_source': 'N/A',
            'top_source_amount': 0.0,
            'transaction_count': 0,
            'avg_income': 0.0
        }
    
    total_income = income_df['amount'].sum()
    transaction_count = len(income_df)
    avg_income = income_df['amount'].mean()
    
    # Get top income source
    source_totals = income_df.groupby('source')['amount'].sum()
    top_source = source_totals.idxmax()
    top_source_amount = source_totals.max()
    
    return {
        'total_income': total_income,
        'top_source': top_source,
        'top_source_amount': top_source_amount,
        'transaction_count': transaction_count,
        'avg_income': avg_income
    }