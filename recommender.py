import pandas as pd
from datetime import datetime
from typing import List, Dict
from utils import calculate_savings_rate, detect_overspending, calculate_monthly_change

class RecommendationEngine:
    def __init__(self, db, analyzer):
        self.db = db
        self.analyzer = analyzer
    
    def generate_recommendations(self, user_profile: Dict = None) -> List[Dict]:
        """Generate personalized financial recommendations"""
        # Get latest financial data
        latest_expenses = self.db.get_expense_data()
        latest_income = self.db.get_income_data()
        
        recommendations = []
        
        # Analyze current financial situation
        analysis = self.analyzer.analyze_expenses()
        insights = analysis['insights']
        
        # Generate recommendations based on analysis
        recommendations.extend(self._generate_budget_recommendations(analysis))
        recommendations.extend(self._generate_savings_recommendations(analysis))
        recommendations.extend(self._generate_spending_recommendations(latest_expenses))
        recommendations.extend(self._generate_category_specific_recommendations(latest_expenses))
        
        # Prioritize recommendations
        recommendations = self._prioritize_recommendations(recommendations)
        
        # Save recommendations to database
        for rec in recommendations:
            self.db.add_recommendation(
                category=rec.get('category', 'General'),
                recommendation=rec['text'],
                priority=rec['priority']
            )
        
        return recommendations
    
    def _generate_budget_recommendations(self, analysis: Dict) -> List[Dict]:
        """Generate budget-related recommendations"""
        recommendations = []
        insights = analysis['insights']
        
        # Check if expenses are too high relative to income
        expense_insights = insights['expense_insights']
        income_insights = insights['income_insights']
        
        total_expenses = expense_insights['total_expenses']
        total_income = income_insights['total_income']
        
        if total_income > 0:
            expense_ratio = total_expenses / total_income
            
            if expense_ratio > 0.8:  # Expenses are more than 80% of income
                recommendations.append({
                    'text': f"Your expenses (${total_expenses:,.2f}) represent {expense_ratio*100:.1f}% of your income (${total_income:,.2f}). Consider reducing expenses to below 70% of income for better financial health.",
                    'category': 'Budget',
                    'priority': 1
                })
            elif expense_ratio > 0.6:
                recommendations.append({
                    'text': f"Your expenses (${total_expenses:,.2f}) represent {expense_ratio*100:.1f}% of your income (${total_income:,.2f}). Aim to keep expenses below 50-60% of income for optimal financial health.",
                    'category': 'Budget',
                    'priority': 2
                })
        
        return recommendations
    
    def _generate_savings_recommendations(self, analysis: Dict) -> List[Dict]:
        """Generate savings-related recommendations"""
        recommendations = []
        insights = analysis['insights']
        
        total_income = insights['income_insights']['total_income']
        net_flow = insights['net_flow']
        savings_rate = insights['savings_rate']
        
        if net_flow <= 0:
            recommendations.append({
                'text': "You're currently spending more than you earn. Create a budget to ensure expenses are less than income.",
                'category': 'Savings',
                'priority': 1
            })
        elif savings_rate < 10:
            recommendations.append({
                'text': f"Your current savings rate is {savings_rate:.1f}%. Aim to save at least 20% of your income for long-term financial security.",
                'category': 'Savings',
                'priority': 2
            })
        elif 10 <= savings_rate < 20:
            recommendations.append({
                'text': f"Your current savings rate is {savings_rate:.1f}%. Try to increase savings to 20% or more for better financial security.",
                'category': 'Savings',
                'priority': 3
            })
        
        # Emergency fund recommendation
        if total_income > 0:
            recommended_emergency_fund = total_income * 6  # 6 months of expenses
            current_savings = net_flow * 3  # Assuming 3 months worth of savings
            
            if current_savings < recommended_emergency_fund:
                recommendations.append({
                    'text': f"Build an emergency fund of approximately ${recommended_emergency_fund:,.2f} (6 months of expenses). You currently have an estimated ${current_savings:,.2f} in savings.",
                    'category': 'Emergency Fund',
                    'priority': 2
                })
        
        return recommendations
    
    def _generate_spending_recommendations(self, expense_data: pd.DataFrame) -> List[Dict]:
        """Generate spending-related recommendations"""
        recommendations = []
        
        if expense_data.empty:
            return recommendations
        
        # Identify high-value transactions
        high_value_threshold = expense_data['amount'].quantile(0.9)  # Top 10% of transactions
        high_value_transactions = expense_data[expense_data['amount'] > high_value_threshold]
        
        if len(high_value_transactions) > 0:
            avg_amount = expense_data['amount'].mean()
            recommendations.append({
                'text': f"You have {len(high_value_transactions)} high-value transactions (>${high_value_threshold:.2f}). Consider reviewing these for potential savings compared to your average transaction of ${avg_amount:.2f}.",
                'category': 'Spending Review',
                'priority': 2
            })
        
        # Check for daily spending patterns that might indicate unnecessary expenses
        daily_totals = expense_data.groupby(expense_data['date'])['amount'].sum()
        if not daily_totals.empty:
            avg_daily_spending = daily_totals.mean()
            high_daily_days = daily_totals[daily_totals > avg_daily_spending * 1.5]
            
            if len(high_daily_days) > 0:
                recommendations.append({
                    'text': f"You have {len(high_daily_days)} days with spending significantly above your average daily spending of ${avg_daily_spending:.2f}. Review these days to identify potential spending optimizations.",
                    'category': 'Daily Spending',
                    'priority': 3
                })
        
        return recommendations
    
    def _generate_category_specific_recommendations(self, expense_data: pd.DataFrame) -> List[Dict]:
        """Generate category-specific recommendations"""
        recommendations = []
        
        if expense_data.empty:
            return recommendations
        
        # Group expenses by category
        category_totals = expense_data.groupby('category')['amount'].sum().sort_values(ascending=False)
        
        # Analyze each category
        for category, amount in category_totals.items():
            # Compare to recommended spending limits
            total_expenses = expense_data['amount'].sum()
            category_percentage = (amount / total_expenses) * 100 if total_expenses > 0 else 0
            
            # Common category guidelines
            guidelines = {
                'Food & Dining': 10-15,  # 10-15% of expenses
                'Entertainment': 5-10,   # 5-10% of expenses
                'Shopping': 5-10,        # 5-10% of expenses
                'Travel': 5-10,          # 5-10% of expenses
            }
            
            # Check if category spending exceeds guidelines
            if category in guidelines:
                min_limit, max_limit = guidelines[category]
                if category_percentage > max_limit:
                    recommendations.append({
                        'text': f"Your {category} spending (${amount:,.2f}) represents {category_percentage:.1f}% of total expenses, which is above the recommended {max_limit}% limit. Consider reducing spending in this category.",
                        'category': category,
                        'priority': 2
                    })
        
        # Look for potential overspending compared to previous periods
        monthly_comparison = self.analyzer.compare_monthly_spending(
            datetime.now().strftime("%Y-%m")
        )
        
        for category, data in monthly_comparison['category_changes'].items():
            if data['overspending']:
                recommendations.append({
                    'text': f"Overspending detected in {category} category. Current month spending is ${data['current']:.2f} compared to ${data['previous']:.2f} in the previous month (change: {data['change']:.1f}%).",
                    'category': category,
                    'priority': 1
                })
        
        return recommendations
    
    def _prioritize_recommendations(self, recommendations: List[Dict]) -> List[Dict]:
        """Prioritize recommendations based on urgency and impact"""
        # Sort by priority (1 = highest priority)
        sorted_recs = sorted(recommendations, key=lambda x: x['priority'])
        
        # Add urgency indicators
        for i, rec in enumerate(sorted_recs):
            if rec['priority'] == 1:
                rec['urgency'] = 'High'
            elif rec['priority'] == 2:
                rec['urgency'] = 'Medium'
            else:
                rec['urgency'] = 'Low'
        
        return sorted_recs
    
    def get_personalized_recommendations(self, user_profile: Dict = None, goals: List[str] = None) -> List[Dict]:
        """Generate personalized recommendations based on user profile and goals"""
        base_recommendations = self.generate_recommendations()
        
        # Modify recommendations based on user profile and goals
        personalized_recs = []
        
        for rec in base_recommendations:
            # Add personalization based on user profile if provided
            if user_profile:
                # Example: Adjust recommendations based on risk tolerance
                if user_profile.get('risk_tolerance') == 'conservative':
                    if 'savings' in rec['text'].lower() or 'emergency fund' in rec['text'].lower():
                        rec['priority'] = max(1, rec['priority'] - 1)  # Increase priority
            
            # Adjust based on goals
            if goals:
                for goal in goals:
                    if 'retirement' in goal.lower() and 'savings' in rec['category'].lower():
                        rec['priority'] = max(1, rec['priority'] - 1)  # Increase priority
                    elif 'debt' in goal.lower() and 'reduce' in rec['text'].lower():
                        rec['priority'] = max(1, rec['priority'] - 1)  # Increase priority
            
            personalized_recs.append(rec)
        
        return self._prioritize_recommendations(personalized_recs)
    
    def track_recommendation_effectiveness(self) -> Dict:
        """Track how well recommendations are being followed"""
        # Get recent recommendations
        recent_recs = self.db.get_recommendations(limit=20)
        
        # This would require tracking whether users implemented recommendations
        # For now, return a basic report
        return {
            'total_recommendations': len(recent_recs),
            'by_category': recent_recs['category'].value_counts().to_dict() if not recent_recs.empty else {},
            'average_priority': recent_recs['priority'].mean() if not recent_recs.empty else 0
        }