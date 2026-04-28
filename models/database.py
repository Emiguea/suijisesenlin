from datetime import datetime
from app import db

class BehaviorLog(db.Model):
    __tablename__ = 'behavior_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(50), nullable=False, index=True)
    behavior_type = db.Column(db.String(20), nullable=False)
    product_id = db.Column(db.String(50))
    category_id = db.Column(db.String(50))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    session_id = db.Column(db.String(100))
    page_duration = db.Column(db.Integer)
    device_type = db.Column(db.String(20))
    
    __table_args__ = (
        db.Index('idx_user_behavior', 'user_id', 'behavior_type'),
        db.Index('idx_timestamp', 'timestamp'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'behavior_type': self.behavior_type,
            'product_id': self.product_id,
            'category_id': self.category_id,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'session_id': self.session_id,
            'page_duration': self.page_duration,
            'device_type': self.device_type
        }

class UserProfile(db.Model):
    __tablename__ = 'user_profiles'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(50), unique=True, nullable=False, index=True)
    total_views = db.Column(db.Integer, default=0)
    total_cart = db.Column(db.Integer, default=0)
    total_purchases = db.Column(db.Integer, default=0)
    total_favorites = db.Column(db.Integer, default=0)
    avg_session_duration = db.Column(db.Float)
    purchase_rate = db.Column(db.Float)
    user_segment = db.Column(db.String(50))
    last_active = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'user_id': self.user_id,
            'total_views': self.total_views,
            'total_cart': self.total_cart,
            'total_purchases': self.total_purchases,
            'total_favorites': self.total_favorites,
            'avg_session_duration': self.avg_session_duration,
            'purchase_rate': self.purchase_rate,
            'user_segment': self.user_segment,
            'last_active': self.last_active.isoformat() if self.last_active else None
        }

class ModelTraining(db.Model):
    __tablename__ = 'model_trainings'
    
    id = db.Column(db.Integer, primary_key=True)
    model_name = db.Column(db.String(100), nullable=False)
    model_version = db.Column(db.String(20))
    training_date = db.Column(db.DateTime, default=datetime.utcnow)
    accuracy = db.Column(db.Float)
    precision = db.Column(db.Float)
    recall = db.Column(db.Float)
    f1_score = db.Column(db.Float)
    training_samples = db.Column(db.Integer)
    features_used = db.Column(db.Text)
    model_path = db.Column(db.String(255))
    
    def to_dict(self):
        return {
            'id': self.id,
            'model_name': self.model_name,
            'model_version': self.model_version,
            'training_date': self.training_date.isoformat() if self.training_date else None,
            'accuracy': self.accuracy,
            'precision': self.precision,
            'recall': self.recall,
            'f1_score': self.f1_score,
            'training_samples': self.training_samples
        }
