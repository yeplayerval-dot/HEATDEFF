from app import db
from datetime import datetime

class OptionsSearch(db.Model):
    """Model to store search history"""
    id = db.Column(db.Integer, primary_key=True)
    ticker = db.Column(db.String(10), nullable=False)
    timestamp = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    data_found = db.Column(db.Boolean, default=False)
    
    def __repr__(self):
        return f'<OptionsSearch {self.ticker} at {self.timestamp}>'

class OptionsData(db.Model):
    """Model to store scraped options data"""
    id = db.Column(db.Integer, primary_key=True)
    ticker = db.Column(db.String(10), nullable=False)
    data_type = db.Column(db.String(50), nullable=False)  # volume, open_interest, delta, gamma
    strike_price = db.Column(db.Float)
    expiration_date = db.Column(db.Date)
    value = db.Column(db.Float)
    timestamp = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<OptionsData {self.ticker} {self.data_type}: {self.value}>'
