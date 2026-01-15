# AI Personal Finance Agent

An intelligent personal finance management system that uses AI to analyze spending patterns, provide financial advice, and help users make better financial decisions.

## Features

- **Income & Expense Tracking**: Log your income sources and expenses with categories
- **AI-Powered Analysis**: Get intelligent insights about your spending patterns
- **Automatic Categorization**: Expenses are automatically categorized using AI
- **Spending Recommendations**: Personalized recommendations to improve your financial health
- **Overspending Detection**: Get alerts when you're spending more than usual in certain categories
- **Natural Language Queries**: Ask questions about your finances in plain English
- **Monthly Summaries**: Detailed reports of your financial activity each month
- **Visual Analytics**: Charts and graphs to visualize your financial trends

## Tech Stack

- **Language**: Python
- **UI**: Streamlit
- **AI/LLM**: Google Gemini API
- **Data Storage**: SQLite
- **Data Processing**: Pandas
- **Visualization**: Plotly

## Setup Instructions

### 1. Clone the Repository
```bash
git clone <repository-url>
cd ai-personal-finance-agent
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Set Up Environment Variables
1. Copy the example environment file:
```bash
cp .env.example .env
```

2. Get a Gemini API key from [Google AI Studio](https://aistudio.google.com/app/apikey)

3. Add your API key to the `.env` file:
```
GEMINI_API_KEY=your_actual_api_key_here
```

### 4. Run the Application
```bash
streamlit run main.py
```

The application will open in your default web browser at `http://localhost:8501`

## How to Use

### Dashboard
- View your overall financial health with key metrics
- See visualizations of your spending by category
- Track income vs expenses over time

### Add Income
- Click "Add Income" in the sidebar
- Enter the amount, source, date, and optional description
- Submit to record your income

### Add Expense
- Click "Add Expense" in the sidebar
- Enter the amount, category, date, and optional merchant/description
- Submit to record your expense

### Ask AI
- Type financial questions in the "Ask AI" section
- Get personalized advice based on your financial data

### Reports
- View detailed reports for custom date ranges
- See categorized expense breakdowns
- Track financial trends over time

### Recommendations
- Get AI-generated financial recommendations
- View priority-ranked advice for improving your finances

## Architecture

The application consists of several key components:

- **Database**: Handles SQLite storage for income, expenses, and recommendations
- **Analyzer**: Performs financial analysis and trend detection
- **Recommender**: Generates personalized financial advice
- **Agent**: Orchestrates the AI analysis and reasoning process
- **Prompts**: Contains structured prompts for the AI model
- **Utils**: Provides helper functions for data processing
- **Main**: Streamlit UI implementation

## Security

- API keys are stored in environment variables and never committed to version control
- The application runs locally on your machine
- All financial data is stored locally in SQLite

## License

This project is open source and available under the MIT License.