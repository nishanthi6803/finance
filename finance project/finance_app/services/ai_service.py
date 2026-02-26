import pandas as pd
import joblib
import os
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.ensemble import IsolationForest
import numpy as np
from datetime import datetime, timedelta
from django.conf import settings

# Sample training data for categorization
TRAINING_DATA = [
    ("Starbucks Coffee", "Food"),
    ("Mc Donalds Burger", "Food"),
    ("Uber Ride", "Travel"),
    ("Delta Airlines Ticket", "Travel"),
    ("Amazon Shopping", "Shopping"),
    ("Walmart Store", "Shopping"),
    ("Electricity Bill Payment", "Bills"),
    ("Netflix Subscription", "Entertainment"),
    ("Gym Membership", "Health"),
    ("Pharmacy Medicine", "Health"),
    ("Verizon Wireless", "Bills"),
    ("Shell Gas Station", "Travel"),
    ("Steam Game Store", "Entertainment"),
]

MODEL_DIR = os.path.join(settings.BASE_DIR, 'finance_app', 'ml_models')

class AIService:
    @staticmethod
    def train_categorizer():
        descriptions, categories = zip(*TRAINING_DATA)
        vectorizer = TfidfVectorizer()
        X = vectorizer.fit_transform(descriptions)
        model = MultinomialNB()
        model.fit(X, categories)
        
        # Save models
        if not os.path.exists(MODEL_DIR):
            os.makedirs(MODEL_DIR)
        
        import joblib
        joblib.dump(vectorizer, os.path.join(MODEL_DIR, 'vectorizer.pkl'))
        joblib.dump(model, os.path.join(MODEL_DIR, 'categorizer.pkl'))

    @staticmethod
    def predict_category(description):
        try:
            import joblib
            vectorizer = joblib.load(os.path.join(MODEL_DIR, 'vectorizer.pkl'))
            model = joblib.load(os.path.join(MODEL_DIR, 'categorizer.pkl'))
            X = vectorizer.transform([description])
            return model.predict(X)[0]
        except:
            return "Others"

    @staticmethod
    def detect_anomalies(transactions_df):
        if len(transactions_df) < 5:
            return []
        
        model = IsolationForest(contamination=0.1, random_state=42)
        transactions_df['anomaly'] = model.fit_predict(transactions_df[['amount']])
        anomalies = transactions_df[transactions_df['anomaly'] == -1]
        return anomalies.to_dict('records')

    @staticmethod
    def generate_insights(user, transactions_df, user_profile):
        insights = []
        if transactions_df.empty:
            return insights

        total_expense = transactions_df[transactions_df['transaction_type'] == 'Expense']['amount'].sum()
        total_income = transactions_df[transactions_df['transaction_type'] == 'Income']['amount'].sum()
        
        if total_income > 0:
            savings_rate = ((total_income - total_expense) / total_income) * 100
            if savings_rate < 20:
                insights.append(f"Your savings rate is {savings_rate:.1f}%, which is below the recommended 20%.")
            else:
                insights.append(f"Great job! Your savings rate is {savings_rate:.1f}%.")

        # Category-wise insights
        category_spending = transactions_df[transactions_df['transaction_type'] == 'Expense'].groupby('category')['amount'].sum()
        for category, amount in category_spending.items():
            if amount > (total_income * 0.3):
                insights.append(f"You are spending {amount} on {category}, which is more than 30% of your total income.")

        return insights

    @staticmethod
    def predict_next_month_spending(transactions_df):
        # Simplified prediction using linear trend
        if len(transactions_df) < 2:
            return 0
        
        monthly_totals = transactions_df.resample('M', on='date')['amount'].sum()
        if len(monthly_totals) < 2:
            return monthly_totals.iloc[-1] if not monthly_totals.empty else 0
            
        # Very basic linear extrapolation
        y = monthly_totals.values
        x = np.arange(len(y)).reshape(-1, 1)
        
        from sklearn.linear_model import LinearRegression
        model = LinearRegression()
        model.fit(x, y)
        next_month_idx = np.array([[len(y)]])
        prediction = model.predict(next_month_idx)
        
        return max(0, prediction[0])
