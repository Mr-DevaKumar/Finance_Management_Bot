import pandas as pd
import sqlite3
from datetime import datetime
import os
from config import DB_PATH, DB_TABLE, CATEGORIES

class FinanceProcessor:
    def __init__(self):
        """Initialize database connection with error handling"""
        try:
            # Create connection with URI format for Windows compatibility
            self.conn = sqlite3.connect(DB_PATH, check_same_thread=False)
            self._initialize_db()
        except sqlite3.Error as e:
            raise Exception(f"Database connection failed: {e}")

    def _initialize_db(self):
        """Create database table if it doesn't exist"""
        create_table_sql = f"""
        CREATE TABLE IF NOT EXISTS {DB_TABLE} (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date DATE,
            description TEXT,
            amount REAL,
            category TEXT,
            account TEXT,
            notes TEXT
        )
        """
        try:
            self.conn.execute(create_table_sql)
            self.conn.commit()
        except sqlite3.Error as e:
            raise Exception(f"Database initialization failed: {e}")

    def load_csv(self, filepath, account_name='Main Account'):
        """Load and standardize transactions from CSV file"""
        try:
            df = pd.read_csv(filepath)
            
            # Standardize column names
            df.columns = [col.lower().strip() for col in df.columns]
            
            # Handle different date column names
            date_col = next((col for col in ['date', 'transaction date', 'posting date'] 
                           if col in df.columns), None)
            if date_col:
                df['date'] = pd.to_datetime(df[date_col])
            
            # Handle description/detail columns
            desc_col = next((col for col in ['description', 'details', 'memo'] 
                           if col in df.columns), None)
            if desc_col:
                df['description'] = df[desc_col]
            
            # Handle amount calculation
            if 'amount' not in df.columns:
                if 'debit' in df.columns and 'credit' in df.columns:
                    df['amount'] = df['credit'].fillna(0) - df['debit'].fillna(0)
                elif 'debit' in df.columns:
                    df['amount'] = -df['debit']
                elif 'credit' in df.columns:
                    df['amount'] = df['credit']
            
            # Add metadata columns
            df['account'] = account_name
            df['category'] = 'UNCATEGORIZED'
            
            return df.dropna(subset=['date', 'amount'])
            
        except Exception as e:
            raise Exception(f"CSV processing failed: {e}")

    def categorize_transactions(self, df):
        """Apply categorization rules to transactions"""
        try:
            for category, keywords in CATEGORIES.items():
                for keyword in keywords:
                    mask = df['description'].str.contains(keyword, case=False, na=False)
                    df.loc[mask, 'category'] = category
            return df
        except Exception as e:
            raise Exception(f"Categorization failed: {e}")

    def save_to_db(self, df):
        """Save processed transactions to database"""
        try:
            df.to_sql(DB_TABLE, self.conn, if_exists='append', index=False)
            self.conn.commit()
        except Exception as e:
            raise Exception(f"Database save failed: {e}")

    def get_transactions(self, start_date=None, end_date=None):
        """Retrieve transactions from database with date filtering"""
        try:
            query = f"SELECT * FROM {DB_TABLE}"
            params = []
            
            if start_date or end_date:
                conditions = []
                if start_date:
                    conditions.append("date >= ?")
                    params.append(start_date)
                if end_date:
                    conditions.append("date <= ?")
                    params.append(end_date)
                query += " WHERE " + " AND ".join(conditions)
            
            query += " ORDER BY date DESC"
            
            df = pd.read_sql(query, self.conn, params=params if params else None)
            if not df.empty and 'date' in df.columns:
                df['date'] = pd.to_datetime(df['date'])
            return df
        except Exception as e:
            raise Exception(f"Database query failed: {e}")

    def get_summary_data(self):
        """Generate summary statistics for dashboard"""
        try:
            df = self.get_transactions()
            if df.empty:
                return {}
                
            current_year = datetime.now().year
            current_month = datetime.now().month
            
            # Monthly spending by category
            df['month'] = df['date'].dt.to_period('M')
            monthly_data = df.groupby(['month', 'category'])['amount'].sum().unstack().fillna(0)
            
            # Current month summary
            current_month_data = df[df['date'].dt.to_period('M') == f'{current_year}-{current_month:02}']
            income = current_month_data[current_month_data['amount'] > 0]['amount'].sum()
            expenses = current_month_data[current_month_data['amount'] < 0]['amount'].sum() * -1
            net = income - expenses
            
            # Category breakdown
            category_data = current_month_data[current_month_data['amount'] < 0].groupby('category')['amount'].sum().sort_values()
            category_data = (category_data * -1).to_dict()
            
            return {
                'monthly_data': monthly_data,
                'current_month': {
                    'income': income,
                    'expenses': expenses,
                    'net': net,
                    'categories': category_data
                }
            }
        except Exception as e:
            raise Exception(f"Summary calculation failed: {e}")