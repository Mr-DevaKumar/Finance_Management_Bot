import os
from pathlib import Path

# Get absolute path to the project root
BASE_DIR = Path(__file__).parent.absolute()

# Create data directory if it doesn't exist
DATA_DIR = BASE_DIR / 'data'
os.makedirs(DATA_DIR, exist_ok=True)

# Database configuration
DB_PATH = str(DATA_DIR / 'user_data.db')  # String path for SQLite
DB_TABLE = 'transactions'

# Default categories
CATEGORIES = {
    'GROCERY': ['SAFEWAY', 'WHOLE FOODS', 'TRADER JOE', 'KROGER'],
    'DINING': ['STARBUCKS', 'MCDONALDS', 'RESTAURANT', 'CAFE', 'COFFEE'],
    'SHOPPING': ['AMAZON', 'TARGET', 'WALMART', 'EBAY', 'IKEA'],
    'ENTERTAINMENT': ['NETFLIX', 'SPOTIFY', 'MOVIE', 'CINEMA', 'CONCERT'],
    'TRANSPORT': ['SHELL', 'EXXON', 'CHEVRON', 'UBER', 'LYFT'],
    'UTILITIES': ['WATER', 'ELECTRIC', 'GAS', 'INTERNET', 'PHONE'],
    'INCOME': ['SALARY', 'PAYCHECK', 'DEPOSIT', 'TRANSFER'],
    'HEALTH': ['CVS', 'WALGREENS', 'HOSPITAL', 'DOCTOR'],
    'OTHER': ['ATM', 'FEE', 'CHARGE']
}

# Dashboard colors
COLOR_SCHEME = {
    'background': '#f8f9fa',
    'text': '#343a40',
    'positive': '#28a745',
    'negative': '#dc3545',
    'neutral': '#6c757d'
}