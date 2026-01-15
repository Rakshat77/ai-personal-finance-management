import sqlite3
from datetime import datetime
import pandas as pd
import os

class FinanceDatabase:
    def __init__(self, db_path="finance_agent.db"):
        self.db_path = db_path
        self.init_db()
    
    def init_db(self):
        """Initialize the database with required tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create income table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS income (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                amount REAL NOT NULL,
                source TEXT NOT NULL,
                date TEXT NOT NULL,
                description TEXT
            )
        ''')
        
        # Create expenses table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                date TEXT NOT NULL,
                description TEXT,
                merchant TEXT
            )
        ''')
        
        # Create monthly summaries table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS monthly_summaries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                month_year TEXT NOT NULL UNIQUE,
                total_income REAL,
                total_expenses REAL,
                savings REAL,
                summary TEXT,
                date_created TEXT NOT NULL
            )
        ''')
        
        # Create recommendations table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS recommendations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                category TEXT,
                recommendation TEXT NOT NULL,
                priority INTEGER DEFAULT 1
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def add_income(self, amount, source, date=None, description=""):
        """Add income record"""
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO income (amount, source, date, description)
            VALUES (?, ?, ?, ?)
        ''', (amount, source, date, description))
        
        conn.commit()
        conn.close()
    
    def add_expense(self, amount, category, date=None, description="", merchant=""):
        """Add expense record"""
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO expenses (amount, category, date, description, merchant)
            VALUES (?, ?, ?, ?, ?)
        ''', (amount, category, date, description, merchant))
        
        conn.commit()
        conn.close()
    
    def get_income_data(self, start_date=None, end_date=None):
        """Get income data with optional date filtering"""
        conn = sqlite3.connect(self.db_path)
        
        query = "SELECT * FROM income"
        params = []
        
        if start_date and end_date:
            query += " WHERE date BETWEEN ? AND ?"
            params = [start_date, end_date]
        elif start_date:
            query += " WHERE date >= ?"
            params = [start_date]
        elif end_date:
            query += " WHERE date <= ?"
            params = [end_date]
        
        query += " ORDER BY date DESC"
        
        df = pd.read_sql_query(query, conn, params=params)
        conn.close()
        return df
    
    def get_expense_data(self, start_date=None, end_date=None):
        """Get expense data with optional date filtering"""
        conn = sqlite3.connect(self.db_path)
        
        query = "SELECT * FROM expenses"
        params = []
        
        if start_date and end_date:
            query += " WHERE date BETWEEN ? AND ?"
            params = [start_date, end_date]
        elif start_date:
            query += " WHERE date >= ?"
            params = [start_date]
        elif end_date:
            query += " WHERE date <= ?"
            params = [end_date]
        
        query += " ORDER BY date DESC"
        
        df = pd.read_sql_query(query, conn, params=params)
        conn.close()
        return df
    
    def get_expense_by_category(self, start_date=None, end_date=None):
        """Get expenses grouped by category"""
        conn = sqlite3.connect(self.db_path)
        
        query = """
            SELECT category, SUM(amount) as total_amount, COUNT(*) as transaction_count
            FROM expenses
        """
        params = []
        
        if start_date and end_date:
            query += " WHERE date BETWEEN ? AND ?"
            params = [start_date, end_date]
        elif start_date:
            query += " WHERE date >= ?"
            params = [start_date]
        elif end_date:
            query += " WHERE date <= ?"
            params = [end_date]
        
        query += " GROUP BY category ORDER BY total_amount DESC"
        
        df = pd.read_sql_query(query, conn, params=params)
        conn.close()
        return df
    
    def get_monthly_summary(self, month_year):
        """Get summary for a specific month"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM monthly_summaries 
            WHERE month_year = ?
        ''', (month_year,))
        
        result = cursor.fetchone()
        conn.close()
        return result
    
    def save_monthly_summary(self, month_year, total_income, total_expenses, savings, summary):
        """Save monthly summary"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO monthly_summaries 
            (month_year, total_income, total_expenses, savings, summary, date_created)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (month_year, total_income, total_expenses, savings, summary, 
              datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        
        conn.commit()
        conn.close()
    
    def get_all_monthly_summaries(self):
        """Get all monthly summaries"""
        conn = sqlite3.connect(self.db_path)
        df = pd.read_sql_query("SELECT * FROM monthly_summaries ORDER BY month_year DESC", conn)
        conn.close()
        return df
    
    def add_recommendation(self, category, recommendation, priority=1):
        """Add a financial recommendation"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO recommendations (date, category, recommendation, priority)
            VALUES (?, ?, ?, ?)
        ''', (datetime.now().strftime("%Y-%m-%d"), category, recommendation, priority))
        
        conn.commit()
        conn.close()
    
    def get_recommendations(self, limit=10):
        """Get recent recommendations"""
        conn = sqlite3.connect(self.db_path)
        df = pd.read_sql_query("""
            SELECT * FROM recommendations 
            ORDER BY date DESC, priority DESC 
            LIMIT ?
        """, conn, params=[limit])
        conn.close()
        return df
    
    def get_monthly_income_expense(self, start_date=None, end_date=None):
        """Get monthly income and expense data for visualization"""
        conn = sqlite3.connect(self.db_path)
        
        query = """
            SELECT 
                strftime('%Y-%m', date) as month,
                SUM(CASE WHEN table_type = 'income' THEN amount ELSE 0 END) as total_income,
                SUM(CASE WHEN table_type = 'expense' THEN amount ELSE 0 END) as total_expenses
            FROM (
                SELECT amount, date, 'income' as table_type FROM income
                UNION ALL
                SELECT amount, date, 'expense' as table_type FROM expenses
            ) AS combined
        """
        params = []
        
        if start_date and end_date:
            query += " WHERE date BETWEEN ? AND ?"
            params = [start_date, end_date]
        elif start_date:
            query += " WHERE date >= ?"
            params = [start_date]
        elif end_date:
            query += " WHERE date <= ?"
            params = [end_date]
        
        query += " GROUP BY strftime('%Y-%m', date) ORDER BY month"
        
        df = pd.read_sql_query(query, conn, params=params)
        conn.close()
        return df