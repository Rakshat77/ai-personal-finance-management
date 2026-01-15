import google.generativeai as genai
from database import FinanceDatabase
from analyzer import ExpenseAnalyzer
from recommender import RecommendationEngine
from prompts import (
    FINANCE_AGENT_SYSTEM_PROMPT, 
    EXPENSE_ANALYSIS_PROMPT,
    EXPENSE_CATEGORIZATION_PROMPT,
    FINANCIAL_QUESTION_PROMPT,
    RECOMMENDATION_GENERATION_PROMPT,
    MONTHLY_SUMMARY_PROMPT,
    OVERSPENDING_DETECTION_PROMPT,
    PERSONALIZED_ADVICE_PROMPT
)
from utils import categorize_expense
import pandas as pd
from datetime import datetime
import json

class FinanceAgent:
    def __init__(self, api_key: str, db: FinanceDatabase):
        # Configure the Gemini API
        genai.configure(api_key=api_key)
        
        # Initialize models
        self.model = genai.GenerativeModel(
            model_name="gemini-pro",
            system_instruction=FINANCE_AGENT_SYSTEM_PROMPT
        )
        
        # Initialize components
        self.db = db
        self.analyzer = ExpenseAnalyzer(db)
        self.recommender = RecommendationEngine(db, self.analyzer)
    
    def collect_data(self):
        """Collect and organize financial data"""
        income_data = self.db.get_income_data()
        expense_data = self.db.get_expense_data()
        categorized_expenses = self.db.get_expense_by_category()
        
        return {
            'income': income_data,
            'expenses': expense_data,
            'categorized_expenses': categorized_expenses
        }
    
    def analyze_finances(self):
        """Analyze financial data using the analyzer"""
        analysis = self.analyzer.analyze_expenses()
        return analysis
    
    def categorize_expense_with_ai(self, description: str, merchant: str = "", amount: float = 0.0):
        """Use AI to categorize an expense"""
        prompt = EXPENSE_CATEGORIZATION_PROMPT.format(
            description=description,
            merchant=merchant,
            amount=amount
        )
        
        try:
            response = self.model.generate_content(prompt)
            category = response.text.strip()
            
            # Validate the category
            valid_categories = [
                "Food & Dining", "Transportation", "Shopping", "Entertainment", 
                "Utilities", "Rent/Mortgage", "Healthcare", "Personal Care", 
                "Travel", "Education", "Other"
            ]
            
            # If AI returns an invalid category, fall back to rule-based categorization
            if category not in valid_categories:
                category = categorize_expense(description, merchant)
            
            return category
        except Exception as e:
            print(f"Error with AI categorization: {e}")
            # Fallback to rule-based categorization
            return categorize_expense(description, merchant)
    
    def reason_and_advise(self, user_question: str = None):
        """Generate financial advice based on analysis"""
        # Collect data
        data = self.collect_data()
        
        # Perform analysis
        analysis = self.analyze_finances()
        
        if user_question:
            # Answer specific question
            prompt = FINANCIAL_QUESTION_PROMPT.format(
                income_data=data['income'].to_json() if not data['income'].empty else "No income data",
                expense_data=data['expenses'].to_json() if not data['expenses'].empty else "No expense data",
                categorized_expenses=data['categorized_expenses'].to_json() if not data['categorized_expenses'].empty else "No categorized expense data",
                question=user_question
            )
        else:
            # Generate general analysis and recommendations
            prompt = EXPENSE_ANALYSIS_PROMPT.format(
                income_data=data['income'].to_json() if not data['income'].empty else "No income data",
                expense_data=data['expenses'].to_json() if not data['expenses'].empty else "No expense data",
                categorized_expenses=data['categorized_expenses'].to_json() if not data['categorized_expenses'].empty else "No categorized expense data"
            )
        
        try:
            response = self.model.generate_content(prompt)
            return response.text
        except Exception as e:
            return f"Error generating advice: {e}"
    
    def generate_recommendations(self, user_profile: dict = None):
        """Generate personalized financial recommendations"""
        recommendations = self.recommender.generate_recommendations(user_profile)
        return recommendations
    
    def generate_monthly_summary(self, month_year: str = None):
        """Generate a monthly financial summary"""
        if month_year is None:
            month_year = datetime.now().strftime("%Y-%m")
        
        # Get date range for the month
        start_date, end_date = self._get_date_range_for_month(month_year)
        
        # Get data for the month
        income_data = self.db.get_income_data(start_date, end_date)
        expense_data = self.db.get_expense_data(start_date, end_date)
        categorized_expenses = self.db.get_expense_by_category(start_date, end_date)
        
        # Get previous month for comparison
        current_date = datetime.strptime(f"{month_year}-01", "%Y-%m-%d")
        prev_date = current_date - pd.DateOffset(months=1)
        prev_month = prev_date.strftime("%Y-%m")
        prev_start, prev_end = self._get_date_range_for_month(prev_month)
        
        prev_income_data = self.db.get_income_data(prev_start, prev_end)
        prev_expense_data = self.db.get_expense_data(prev_start, prev_end)
        
        # Prepare comparison data
        current_income_total = income_data['amount'].sum() if not income_data.empty else 0
        current_expense_total = expense_data['amount'].sum() if not expense_data.empty else 0
        prev_income_total = prev_income_data['amount'].sum() if not prev_income_data.empty else 0
        prev_expense_total = prev_expense_data['amount'].sum() if not prev_expense_data.empty else 0
        
        comparison_text = f"""
        Previous Month ({prev_month}):
        - Income: ${prev_income_total:,.2f}
        - Expenses: ${prev_expense_total:,.2f}
        - Change in Income: {((current_income_total - prev_income_total) / abs(prev_income_total) * 100) if prev_income_total != 0 else 0:.1f}%
        - Change in Expenses: {((current_expense_total - prev_expense_total) / abs(prev_expense_total) * 100) if prev_expense_total != 0 else 0:.1f}%
        """
        
        prompt = MONTHLY_SUMMARY_PROMPT.format(
            monthly_income=income_data.to_json() if not income_data.empty else "No income data",
            monthly_expenses=expense_data.to_json() if not expense_data.empty else "No expense data",
            categorized_expenses=categorized_expenses.to_json() if not categorized_expenses.empty else "No categorized expense data",
            previous_comparison=comparison_text
        )
        
        try:
            response = self.model.generate_content(prompt)
            
            # Save the summary to database
            savings = current_income_total - current_expense_total
            self.db.save_monthly_summary(
                month_year=month_year,
                total_income=current_income_total,
                total_expenses=current_expense_total,
                savings=savings,
                summary=response.text
            )
            
            return response.text
        except Exception as e:
            return f"Error generating monthly summary: {e}"
    
    def detect_overspending(self):
        """Detect overspending in various categories"""
        # Get current month data
        current_month = datetime.now().strftime("%Y-%m")
        start_date, end_date = self._get_date_range_for_month(current_month)
        
        # Get previous month data
        current_date = datetime.strptime(f"{current_month}-01", "%Y-%m-%d")
        prev_date = current_date - pd.DateOffset(months=1)
        prev_month = prev_date.strftime("%Y-%m")
        prev_start, prev_end = self._get_date_range_for_month(prev_month)
        
        # Get expense data
        current_expenses = self.db.get_expense_by_category(start_date, end_date)
        previous_expenses = self.db.get_expense_by_category(prev_start, prev_end)
        
        overspending_alerts = []
        
        # Compare each category
        for _, curr_row in current_expenses.iterrows():
            category = curr_row['category']
            current_spending = curr_row['total_amount']
            
            # Find corresponding previous spending
            prev_row = previous_expenses[previous_expenses['category'] == category]
            previous_spending = prev_row['total_amount'].iloc[0] if not prev_row.empty else 0
            
            # Calculate average spending (if we have historical data)
            all_expenses = self.db.get_expense_by_category()
            category_avg = all_expenses[all_expenses['category'] == category]['total_amount'].mean()
            
            # Check for overspending
            prompt = OVERSPENDING_DETECTION_PROMPT.format(
                category=category,
                current_spending=current_spending,
                previous_spending=previous_spending,
                average_spending=category_avg
            )
            
            try:
                response = self.model.generate_content(prompt)
                
                # If the AI detects overspending, add to alerts
                if "overspending" in response.text.lower() or "higher" in response.text.lower():
                    overspending_alerts.append({
                        'category': category,
                        'current_spending': current_spending,
                        'previous_spending': previous_spending,
                        'alert': response.text
                    })
            except Exception as e:
                print(f"Error detecting overspending for {category}: {e}")
        
        return overspending_alerts
    
    def answer_financial_question(self, question: str):
        """Answer a natural language financial question"""
        return self.reason_and_advise(question)
    
    def learn_from_feedback(self, recommendation_id: int, user_feedback: str):
        """Learn from user feedback on recommendations"""
        # This would typically update a model or store feedback for future analysis
        # For now, we'll just log the feedback
        print(f"Feedback received for recommendation {recommendation_id}: {user_feedback}")
        
        # In a more advanced implementation, this could adjust recommendation priorities
        # or update personalization models
    
    def _get_date_range_for_month(self, month_year: str) -> tuple:
        """Get start and end date for a given month in YYYY-MM format"""
        year, month = map(int, month_year.split("-"))
        
        # Start date is first day of the month
        start_date = f"{year}-{month:02d}-01"
        
        # End date is last day of the month
        if month == 12:
            end_date = f"{year}-12-31"
        else:
            # Find the first day of next month and subtract one day
            next_month = datetime(year, month + 1, 1) - pd.DateOffset(days=1)
            end_date = next_month.strftime("%Y-%m-%d")
        
        return start_date, end_date
    
    def run_complete_analysis(self):
        """Run the complete COLLECT-ANALYZE-REASON-RECOMMEND-LEARN cycle"""
        print("Starting complete financial analysis...")
        
        # COLLECT DATA
        print("1. Collecting financial data...")
        data = self.collect_data()
        
        # ANALYZE
        print("2. Analyzing financial data...")
        analysis = self.analyze_finances()
        
        # REASON
        print("3. Reasoning and generating insights...")
        general_advice = self.reason_and_advise()
        
        # RECOMMEND
        print("4. Generating recommendations...")
        recommendations = self.generate_recommendations()
        
        # Check for overspending
        print("5. Detecting overspending...")
        overspending_alerts = self.detect_overspending()
        
        # Generate monthly summary if it doesn't exist
        current_month = datetime.now().strftime("%Y-%m")
        existing_summary = self.db.get_monthly_summary(current_month)
        if existing_summary is None:
            print("6. Generating monthly summary...")
            monthly_summary = self.generate_monthly_summary()
        else:
            monthly_summary = existing_summary[5]  # Get the summary text from the tuple
        
        print("Analysis complete!")
        
        return {
            'data_summary': data,
            'analysis': analysis,
            'advice': general_advice,
            'recommendations': recommendations,
            'overspending_alerts': overspending_alerts,
            'monthly_summary': monthly_summary
        }