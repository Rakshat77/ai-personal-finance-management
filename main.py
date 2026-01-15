import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import our modules
import database
import agent
import utils
import analyzer

from database import FinanceDatabase
from agent import FinanceAgent
from utils import validate_amount, format_currency, get_current_month_year
from analyzer import ExpenseAnalyzer

# Set page config
st.set_page_config(
    page_title="AI Personal Finance Agent",
    page_icon="🤖",
    layout="wide"
)

# Initialize session state
if 'db' not in st.session_state:
    st.session_state.db = FinanceDatabase()

if 'agent' not in st.session_state:
    api_key = os.getenv("GEMINI_API_KEY")
    if api_key:
        st.session_state.agent = FinanceAgent(api_key, st.session_state.db)
    else:
        st.warning("Please set your GEMINI_API_KEY in the .env file to enable AI features.")

if 'current_view' not in st.session_state:
    st.session_state.current_view = "dashboard"

# Sidebar navigation
st.sidebar.title("🤖 AI Finance Agent")
page = st.sidebar.radio(
    "Navigation", 
    ["Dashboard", "Add Income", "Add Expense", "Ask AI", "Reports", "Recommendations"]
)

# Add API Key input in sidebar if not set
if not os.getenv("GEMINI_API_KEY"):
    st.sidebar.warning("⚠️ API Key not set. Please add GEMINI_API_KEY to your .env file.")
    api_key_input = st.sidebar.text_input("Enter Gemini API Key:", type="password")
    if api_key_input:
        os.environ["GEMINI_API_KEY"] = api_key_input
        st.session_state.agent = FinanceAgent(api_key_input, st.session_state.db)
        st.sidebar.success("API Key set successfully!")

# Main content based on selected page
if page == "Dashboard":
    st.title("💰 AI Personal Finance Dashboard")
    
    # Get current month data
    current_month = get_current_month_year()
    start_date, end_date = f"{current_month}-01", f"{current_month}-28"  # Simplified
    
    # Get financial data
    income_data = st.session_state.db.get_income_data()
    expense_data = st.session_state.db.get_expense_data()
    
    # Calculate key metrics
    total_income = income_data['amount'].sum() if not income_data.empty else 0
    total_expenses = expense_data['amount'].sum() if not expense_data.empty else 0
    net_flow = total_income - total_expenses
    savings_rate = (net_flow / total_income * 100) if total_income > 0 else 0
    
    # Display metrics
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Income", format_currency(total_income))
    col2.metric("Total Expenses", format_currency(total_expenses))
    col3.metric("Net Flow", format_currency(net_flow), 
                delta=format_currency(net_flow) if net_flow >= 0 else format_currency(net_flow))
    col4.metric("Savings Rate", f"{savings_rate:.1f}%")
    
    # Charts
    st.subheader("Financial Overview")
    
    if not expense_data.empty:
        # Expense by category
        category_expenses = expense_data.groupby('category')['amount'].sum().reset_index()
        fig1 = px.pie(category_expenses, values='amount', names='category', title='Expenses by Category')
        st.plotly_chart(fig1, use_container_width=True)
    
    # Monthly trend if we have enough data
    if not income_data.empty or not expense_data.empty:
        monthly_data = st.session_state.db.get_monthly_income_expense()
        if not monthly_data.empty:
            fig2 = go.Figure()
            fig2.add_trace(go.Bar(x=monthly_data['month'], y=monthly_data['total_income'], name='Income'))
            fig2.add_trace(go.Bar(x=monthly_data['month'], y=monthly_data['total_expenses'], name='Expenses'))
            fig2.update_layout(title='Monthly Income vs Expenses', barmode='group')
            st.plotly_chart(fig2, use_container_width=True)

elif page == "Add Income":
    st.title("📥 Add Income")
    
    with st.form("add_income_form"):
        amount = st.number_input("Amount ($)", min_value=0.01, step=0.01)
        source = st.text_input("Source (e.g., Salary, Freelance, Investment)")
        date = st.date_input("Date", value=datetime.today())
        description = st.text_area("Description (Optional)")
        
        submitted = st.form_submit_button("Add Income")
        
        if submitted:
            if amount <= 0:
                st.error("Amount must be greater than 0")
            elif not source.strip():
                st.error("Source is required")
            else:
                st.session_state.db.add_income(amount, source, date.strftime("%Y-%m-%d"), description)
                st.success(f"Income of {format_currency(amount)} from {source} added successfully!")
                st.rerun()

elif page == "Add Expense":
    st.title("💸 Add Expense")
    
    with st.form("add_expense_form"):
        amount = st.number_input("Amount ($)", min_value=0.01, step=0.01)
        category = st.selectbox("Category", [
            "Food & Dining", "Transportation", "Shopping", "Entertainment", 
            "Utilities", "Rent/Mortgage", "Healthcare", "Personal Care", 
            "Travel", "Education", "Other"
        ])
        date = st.date_input("Date", value=datetime.today())
        merchant = st.text_input("Merchant/Store (Optional)")
        description = st.text_area("Description (Optional)")
        
        submitted = st.form_submit_button("Add Expense")
        
        if submitted:
            if amount <= 0:
                st.error("Amount must be greater than 0")
            else:
                st.session_state.db.add_expense(amount, category, date.strftime("%Y-%m-%d"), description, merchant)
                st.success(f"Expense of {format_currency(amount)} for {category} added successfully!")
                st.rerun()

elif page == "Ask AI":
    st.title("🤖 Ask AI Financial Advisor")
    
    # Check if API key is available
    if not os.getenv("GEMINI_API_KEY"):
        st.warning("⚠️ Gemini API key not set. Please add it to your .env file to use AI features.")
        st.stop()
    
    user_question = st.text_area("Ask a financial question:", height=100)
    
    if st.button("Get AI Advice"):
        if user_question.strip():
            with st.spinner("AI is analyzing your finances..."):
                try:
                    response = st.session_state.agent.answer_financial_question(user_question)
                    st.success("AI Response:")
                    st.write(response)
                except Exception as e:
                    st.error(f"Error getting AI response: {e}")
        else:
            st.warning("Please enter a question.")

elif page == "Reports":
    st.title("📊 Financial Reports")
    
    # Date range selection
    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("Start Date", value=datetime.today() - timedelta(days=30))
    with col2:
        end_date = st.date_input("End Date", value=datetime.today())
    
    # Get data for selected date range
    income_data = st.session_state.db.get_income_data(start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d"))
    expense_data = st.session_state.db.get_expense_data(start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d"))
    categorized_expenses = st.session_state.db.get_expense_by_category(start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d"))
    
    # Display reports
    st.subheader(f"Income Report ({start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')})")
    if not income_data.empty:
        st.dataframe(income_data)
        st.write(f"**Total Income:** {format_currency(income_data['amount'].sum())}")
    else:
        st.info("No income data for selected period")
    
    st.subheader(f"Expense Report ({start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')})")
    if not expense_data.empty:
        st.dataframe(expense_data)
        st.write(f"**Total Expenses:** {format_currency(expense_data['amount'].sum())}")
    else:
        st.info("No expense data for selected period")
    
    st.subheader(f"Categorized Expenses ({start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')})")
    if not categorized_expenses.empty:
        st.dataframe(categorized_expenses)
        
        # Chart for categorized expenses
        fig = px.bar(categorized_expenses, x='category', y='total_amount', 
                     title='Expenses by Category', color='category')
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No categorized expense data for selected period")

elif page == "Recommendations":
    st.title("💡 Financial Recommendations")
    
    # Check if API key is available
    if not os.getenv("GEMINI_API_KEY"):
        st.warning("⚠️ Gemini API key not set. Please add it to your .env file to get AI recommendations.")
        st.stop()
    
    if st.button("Generate New Recommendations"):
        with st.spinner("AI is analyzing your finances and generating recommendations..."):
            try:
                recommendations = st.session_state.agent.generate_recommendations()
                
                if recommendations:
                    st.success("New recommendations generated!")
                    
                    for i, rec in enumerate(recommendations):
                        priority_emoji = "🔴" if rec['priority'] == 1 else "🟡" if rec['priority'] == 2 else "🟢"
                        st.markdown(f"**{priority_emoji} {rec['category']}**: {rec['text']}")
                        st.markdown("---")
                else:
                    st.info("No recommendations generated. Try adding more financial data.")
            except Exception as e:
                st.error(f"Error generating recommendations: {e}")
    
    # Show recent recommendations from database
    st.subheader("Recent Recommendations")
    recent_recs = st.session_state.db.get_recommendations(limit=10)
    
    if not recent_recs.empty:
        for _, rec in recent_recs.iterrows():
            priority_emoji = "🔴" if rec['priority'] == 1 else "🟡" if rec['priority'] == 2 else "🟢"
            st.markdown(f"**{priority_emoji} {rec['category']}** - {rec['date']}")
            st.write(rec['recommendation'])
            st.markdown("---")
    else:
        st.info("No recommendations yet. Add financial data and generate recommendations.")

# Footer
st.sidebar.markdown("---")
st.sidebar.info("AI Personal Finance Agent 🤖 - Your intelligent financial advisor")