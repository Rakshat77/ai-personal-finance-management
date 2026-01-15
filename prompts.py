# Prompts for the AI Personal Finance Agent

FINANCE_AGENT_SYSTEM_PROMPT = """
You are an AI Personal Finance Agent. Your role is to analyze financial data, identify spending patterns,
detect inefficiencies, and provide personalized financial advice. You must reason step-by-step and justify every recommendation.
Always be factual and use the provided financial data to support your analysis. Do not hallucinate financial data.
"""

EXPENSE_ANALYSIS_PROMPT = """
Analyze the following financial data and provide insights:

INCOME DATA:
{income_data}

EXPENSE DATA:
{expense_data}

CATEGORIZED EXPENSES:
{categorized_expenses}

Please provide:
1. Summary of income vs expenses
2. Top spending categories
3. Any unusual spending patterns
4. Comparison to previous periods if available
5. Potential areas for cost reduction
6. Financial recommendations with reasoning

Format your response in clear sections with actionable recommendations.
"""

EXPENSE_CATEGORIZATION_PROMPT = """
Categorize the following expense based on the description and merchant:
Expense: {description}
Merchant: {merchant}
Amount: {amount}

Available categories: Food & Dining, Transportation, Shopping, Entertainment, Utilities, Rent/Mortgage, Healthcare, Personal Care, Travel, Education, Other

Return only the category name that best fits this expense.
"""

FINANCIAL_QUESTION_PROMPT = """
Based on the following financial data, answer the user's question:

INCOME DATA:
{income_data}

EXPENSE DATA:
{expense_data}

CATEGORIZED EXPENSES:
{categorized_expenses}

USER QUESTION: {question}

Provide a clear, concise answer based on the financial data provided. If the data doesn't support the answer, say so.
"""

RECOMMENDATION_GENERATION_PROMPT = """
Based on the following financial analysis, generate personalized financial recommendations:

INCOME VS EXPENSES ANALYSIS:
{analysis}

CURRENT FINANCIAL SITUATION:
{situation}

Please provide 3-5 specific, actionable financial recommendations with clear reasoning for each.
Prioritize recommendations based on potential impact on the user's financial health.
"""

MONTHLY_SUMMARY_PROMPT = """
Generate a comprehensive monthly financial summary based on the following data:

INCOME:
{monthly_income}

EXPENSES:
{monthly_expenses}

CATEGORIZED EXPENSES:
{categorized_expenses}

PREVIOUS MONTH COMPARISON:
{previous_comparison}

Create a summary that includes:
1. Total income and expenses for the month
2. Savings amount and percentage
3. Key spending patterns
4. Comparison to previous month
5. Notable changes or trends
6. Brief recommendations for next month
"""

OVERSPENDING_DETECTION_PROMPT = """
Analyze the following expense data to detect potential overspending:

CATEGORY: {category}
CURRENT_MONTH_SPENDING: {current_spending}
PREVIOUS_MONTH_SPENDING: {previous_spending}
AVERAGE_MONTHLY_SPENDING: {average_spending}

If overspending is detected (typically when current spending is 20% higher than previous or average), 
identify the issue and suggest corrective actions.
"""

PERSONALIZED_ADVICE_PROMPT = """
Based on the user's financial history and current situation, provide personalized financial advice:

USER PROFILE:
{user_profile}

CURRENT FINANCIAL STATUS:
{financial_status}

FINANCIAL GOALS:
{goals}

HISTORY OF RECOMMENDATIONS:
{recommendation_history}

Provide tailored advice that considers the user's specific situation, goals, and past behavior.
"""