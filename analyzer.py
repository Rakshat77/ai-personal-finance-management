import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
import numpy as np
from utils import calculate_monthly_change, detect_overspending, get_top_categories, generate_expense_insights, generate_income_insights

class ExpenseAnalyzer:
    def __init__(self, db):
        self.db = db
    
    def analyze_expenses(self, start_date=None, end_date=None):
        """Comprehensive expense analysis"""
        expense_data = self.db.get_expense_data(start_date, end_date)
        income_data = self.db.get_income_data(start_date, end_date)
        
        if expense_data.empty:
            return {
                'summary': 'No expense data available for the selected period.',
                'categorized_expenses': pd.DataFrame(),
                'trends': {},
                'insights': {}
            }
        
        # Generate categorized expenses
        categorized_expenses = self.db.get_expense_by_category(start_date, end_date)
        
        # Calculate insights
        expense_insights = generate_expense_insights(expense_data)
        income_insights = generate_income_insights(income_data)
        
        # Calculate total income vs expenses
        total_income = income_insights['total_income']
        total_expenses = expense_insights['total_expenses']
        net_flow = total_income - total_expenses
        savings_rate = (net_flow / total_income * 100) if total_income > 0 else 0
        
        # Identify top categories
        top_categories = get_top_categories(expense_data, 5)
        
        # Detect anomalies (unusual spending)
        anomalies = self.detect_anomalies(expense_data)
        
        # Analyze trends
        trends = self.analyze_trends(expense_data)
        
        summary = f"""
        Expense Analysis Summary:
        - Total Expenses: ${total_expenses:,.2f}
        - Total Income: ${total_income:,.2f}
        - Net Flow: ${net_flow:,.2f}
        - Savings Rate: {savings_rate:.2f}%
        - Top Spending Category: {expense_insights['top_category']} (${expense_insights['top_category_amount']:,.2f})
        - Total Transactions: {expense_insights['transaction_count']}
        """
        
        return {
            'summary': summary,
            'categorized_expenses': categorized_expenses,
            'expense_data': expense_data,
            'income_data': income_data,
            'trends': trends,
            'anomalies': anomalies,
            'insights': {
                'expense_insights': expense_insights,
                'income_insights': income_insights,
                'top_categories': top_categories.to_dict('records'),
                'net_flow': net_flow,
                'savings_rate': savings_rate
            }
        }
    
    def detect_anomalies(self, expense_data: pd.DataFrame) -> List[Dict]:
        """Detect unusual spending patterns"""
        anomalies = []
        
        if expense_data.empty:
            return anomalies
        
        # Calculate average and standard deviation for each category
        category_stats = expense_data.groupby('category')['amount'].agg(['mean', 'std']).reset_index()
        
        for _, transaction in expense_data.iterrows():
            category = transaction['category']
            
            # Get stats for this category
            category_stat = category_stats[category_stats['category'] == category]
            
            if not category_stat.empty:
                mean_amount = category_stat['mean'].iloc[0]
                std_amount = category_stat['std'].iloc[0]
                
                # If standard deviation is 0, use a fixed threshold
                threshold = mean_amount * 0.5 if std_amount == 0 else mean_amount + (2 * std_amount)
                
                if transaction['amount'] > threshold:
                    anomalies.append({
                        'transaction_id': transaction.get('id', 'N/A'),
                        'date': transaction['date'],
                        'category': category,
                        'amount': transaction['amount'],
                        'description': transaction.get('description', ''),
                        'reason': f"Unusually high expense for {category} category (mean: ${mean_amount:.2f})"
                    })
        
        return anomalies
    
    def analyze_trends(self, expense_data: pd.DataFrame) -> Dict:
        """Analyze spending trends over time"""
        if expense_data.empty:
            return {}
        
        # Group expenses by month
        expense_data['date'] = pd.to_datetime(expense_data['date'])
        monthly_expenses = expense_data.groupby(expense_data['date'].dt.to_period('M'))['amount'].sum()
        
        if len(monthly_expenses) < 2:
            return {
                'monthly_trend': 'Insufficient data for trend analysis',
                'growth_rate': 0,
                'next_month_prediction': 0
            }
        
        # Calculate trend
        values = monthly_expenses.values
        if len(values) >= 2:
            growth_rate = calculate_monthly_change(values[-1], values[-2])
            
            # Simple prediction for next month (average of last 3 months if available)
            if len(values) >= 3:
                prediction = np.mean(values[-3:])
            else:
                prediction = values[-1]
        else:
            growth_rate = 0
            prediction = values[-1] if len(values) > 0 else 0
        
        return {
            'monthly_trend': f"{'Increasing' if growth_rate > 0 else 'Decreasing' if growth_rate < 0 else 'Stable'}",
            'growth_rate': growth_rate,
            'next_month_prediction': prediction,
            'monthly_expenses': monthly_expenses.to_dict()
        }
    
    def compare_monthly_spending(self, current_month: str, previous_month: str = None) -> Dict:
        """Compare spending between months"""
        if previous_month is None:
            # Calculate previous month automatically
            current_date = datetime.strptime(f"{current_month}-01", "%Y-%m-%d")
            prev_date = current_date - timedelta(days=1)
            previous_month = prev_date.strftime("%Y-%m")
        
        # Get date ranges for both months
        curr_start, curr_end = self.get_date_range_for_month(current_month)
        prev_start, prev_end = self.get_date_range_for_month(previous_month)
        
        # Get data for both months
        curr_expenses = self.db.get_expense_data(curr_start, curr_end)
        prev_expenses = self.db.get_expense_data(prev_start, prev_end)
        
        curr_income = self.db.get_income_data(curr_start, curr_end)
        prev_income = self.db.get_income_data(prev_start, prev_end)
        
        # Calculate totals
        curr_total_expenses = curr_expenses['amount'].sum() if not curr_expenses.empty else 0
        prev_total_expenses = prev_expenses['amount'].sum() if not prev_expenses.empty else 0
        curr_total_income = curr_income['amount'].sum() if not curr_income.empty else 0
        prev_total_income = prev_income['amount'].sum() if not prev_income.empty else 0
        
        # Calculate changes
        expense_change = calculate_monthly_change(curr_total_expenses, prev_total_expenses)
        income_change = calculate_monthly_change(curr_total_income, prev_total_income)
        
        # Compare by category
        curr_by_category = curr_expenses.groupby('category')['amount'].sum() if not curr_expenses.empty else pd.Series()
        prev_by_category = prev_expenses.groupby('category')['amount'].sum() if not prev_expenses.empty else pd.Series()
        
        category_changes = {}
        all_categories = set(curr_by_category.index) | set(prev_by_category.index)
        
        for category in all_categories:
            curr_amount = curr_by_category.get(category, 0)
            prev_amount = prev_by_category.get(category, 0)
            change = calculate_monthly_change(curr_amount, prev_amount)
            
            category_changes[category] = {
                'current': curr_amount,
                'previous': prev_amount,
                'change': change,
                'overspending': detect_overspending(curr_amount, prev_amount)
            }
        
        return {
            'current_month': {
                'total_expenses': curr_total_expenses,
                'total_income': curr_total_income,
                'savings': curr_total_income - curr_total_expenses
            },
            'previous_month': {
                'total_expenses': prev_total_expenses,
                'total_income': prev_total_income,
                'savings': prev_total_income - prev_total_expenses
            },
            'comparisons': {
                'expense_change': expense_change,
                'income_change': income_change,
                'savings_change': (curr_total_income - curr_total_expenses) - (prev_total_income - prev_total_expenses)
            },
            'category_changes': category_changes
        }
    
    def get_date_range_for_month(self, month_year: str) -> Tuple[str, str]:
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
    
    def identify_spending_patterns(self, expense_data: pd.DataFrame) -> Dict:
        """Identify spending patterns and behaviors"""
        if expense_data.empty:
            return {}
        
        patterns = {}
        
        # Daily spending patterns
        expense_data['date'] = pd.to_datetime(expense_data['date'])
        expense_data['day_of_week'] = expense_data['date'].dt.day_name()
        daily_patterns = expense_data.groupby('day_of_week')['amount'].sum().reindex([
            'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'
        ])
        
        # Weekly spending pattern
        patterns['daily_spending'] = daily_patterns.to_dict()
        
        # Category distribution
        category_distribution = expense_data.groupby('category')['amount'].sum()
        patterns['category_distribution'] = category_distribution.to_dict()
        
        # Merchant patterns (top merchants)
        if 'merchant' in expense_data.columns:
            top_merchants = expense_data.groupby('merchant')['amount'].sum().nlargest(5)
            patterns['top_merchants'] = top_merchants.to_dict()
        
        # Time-based patterns (monthly)
        monthly_spending = expense_data.groupby(expense_data['date'].dt.to_period('M'))['amount'].sum()
        patterns['monthly_spending'] = monthly_spending.to_dict()
        
        return patterns