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

class AbandonedCart(db.Model):
    __tablename__ = 'abandoned_carts'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(50), nullable=False, index=True)
    session_id = db.Column(db.String(100))
    product_ids = db.Column(db.Text)
    cart_value = db.Column(db.Float, default=0)
    abandoned_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    abandonment_reason = db.Column(db.String(50))
    reason_confidence = db.Column(db.Float)
    is_recovered = db.Column(db.Boolean, default=False)
    recovered_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        db.Index('idx_user_abandoned', 'user_id', 'abandoned_at'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'session_id': self.session_id,
            'product_ids': self.product_ids,
            'cart_value': self.cart_value,
            'abandoned_at': self.abandoned_at.isoformat() if self.abandoned_at else None,
            'abandonment_reason': self.abandonment_reason,
            'reason_confidence': self.reason_confidence,
            'is_recovered': self.is_recovered,
            'recovered_at': self.recovered_at.isoformat() if self.recovered_at else None
        }

class RecoveryStrategy(db.Model):
    __tablename__ = 'recovery_strategies'
    
    id = db.Column(db.Integer, primary_key=True)
    abandoned_cart_id = db.Column(db.Integer, db.ForeignKey('abandoned_carts.id'), nullable=False)
    user_id = db.Column(db.String(50), nullable=False, index=True)
    strategy_type = db.Column(db.String(50), nullable=False)
    strategy_details = db.Column(db.Text)
    triggered_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_executed = db.Column(db.Boolean, default=False)
    executed_at = db.Column(db.DateTime)
    is_successful = db.Column(db.Boolean)
    success_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        db.Index('idx_user_strategy', 'user_id', 'triggered_at'),
        db.Index('idx_strategy_type', 'strategy_type'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'abandoned_cart_id': self.abandoned_cart_id,
            'user_id': self.user_id,
            'strategy_type': self.strategy_type,
            'strategy_details': self.strategy_details,
            'triggered_at': self.triggered_at.isoformat() if self.triggered_at else None,
            'is_executed': self.is_executed,
            'executed_at': self.executed_at.isoformat() if self.executed_at else None,
            'is_successful': self.is_successful,
            'success_at': self.success_at.isoformat() if self.success_at else None
        }

class RecoveryFeedback(db.Model):
    __tablename__ = 'recovery_feedback'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(50), nullable=False, index=True)
    abandoned_cart_id = db.Column(db.Integer, db.ForeignKey('abandoned_carts.id'))
    strategy_id = db.Column(db.Integer, db.ForeignKey('recovery_strategies.id'))
    actual_reason = db.Column(db.String(50))
    user_feedback = db.Column(db.Text)
    is_used_for_training = db.Column(db.Boolean, default=False)
    feedback_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        db.Index('idx_user_feedback', 'user_id', 'feedback_at'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'abandoned_cart_id': self.abandoned_cart_id,
            'strategy_id': self.strategy_id,
            'actual_reason': self.actual_reason,
            'user_feedback': self.user_feedback,
            'is_used_for_training': self.is_used_for_training,
            'feedback_at': self.feedback_at.isoformat() if self.feedback_at else None
        }

class TrainingSample(db.Model):
    __tablename__ = 'training_samples'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(50), nullable=False)
    features = db.Column(db.Text)
    actual_reason = db.Column(db.String(50))
    predicted_reason = db.Column(db.String(50))
    is_correct = db.Column(db.Boolean)
    source_type = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        db.Index('idx_sample_reason', 'actual_reason'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'features': self.features,
            'actual_reason': self.actual_reason,
            'predicted_reason': self.predicted_reason,
            'is_correct': self.is_correct,
            'source_type': self.source_type,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
