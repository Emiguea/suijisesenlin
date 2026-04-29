import os
import json
import pandas as pd
from datetime import datetime
from flask import Blueprint, request, jsonify, current_app
from werkzeug.utils import secure_filename
from models import (
    BehaviorLog, UserProfile,
    AbandonedCart, RecoveryStrategy, RecoveryFeedback, TrainingSample
)
from app import db
from services.data_processor import DataProcessor
from services.random_forest_model import PurchasePredictor, UserSegmenter
from services.cart_recovery import (
    AbandonmentReasonClassifier, RecoveryStrategyEngine,
    FeedbackLoopManager, CartRecoveryOrchestrator,
    ABANDONMENT_REASONS, REASON_MAPPING
)

api_bp = Blueprint('api', __name__)

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']

@api_bp.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok', 'message': 'API is running'})

@api_bp.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        try:
            processor = DataProcessor(filepath)
            stats = processor.get_basic_stats()
            
            return jsonify({
                'success': True,
                'message': 'File uploaded successfully',
                'filename': filename,
                'stats': stats
            })
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    return jsonify({'error': 'File type not allowed'}), 400

@api_bp.route('/data/stats', methods=['GET'])
def get_data_stats():
    try:
        filepath = request.args.get('filepath')
        if not filepath:
            latest = get_latest_uploaded_file()
            if not latest:
                return jsonify({'error': 'No data available'}), 400
            filepath = latest
        
        processor = DataProcessor(filepath)
        stats = {
            'basic': processor.get_basic_stats(),
            'behavior_distribution': processor.get_behavior_distribution(),
            'user_activity': processor.get_user_activity_stats(),
            'time_series': processor.get_time_series_data()
        }
        
        return jsonify({'success': True, 'data': stats})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/model/train', methods=['POST'])
def train_model():
    try:
        data = request.json
        filepath = data.get('filepath')
        
        if not filepath:
            latest = get_latest_uploaded_file()
            if not latest:
                return jsonify({'error': 'No data available'}), 400
            filepath = latest
        
        processor = DataProcessor(filepath)
        X, y = processor.prepare_features_for_prediction()
        
        if X is None or y is None:
            return jsonify({'error': 'Invalid data format'}), 400
        
        predictor = PurchasePredictor()
        result = predictor.train(X, y)
        
        return jsonify({
            'success': True,
            'message': 'Model trained successfully',
            'result': result
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/model/feature-importance', methods=['GET'])
def get_feature_importance():
    try:
        predictor = PurchasePredictor()
        if not predictor.is_trained():
            return jsonify({'error': 'Model not trained yet'}), 400
        
        importance = predictor.get_feature_importance()
        
        return jsonify({
            'success': True,
            'feature_importance': importance
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/model/predict', methods=['POST'])
def predict_purchase():
    try:
        data = request.json
        features = data.get('features')
        
        if not features:
            return jsonify({'error': 'Features are required'}), 400
        
        predictor = PurchasePredictor()
        if not predictor.is_trained():
            return jsonify({'error': 'Model not trained yet'}), 400
        
        prediction = predictor.predict(features)
        
        return jsonify({
            'success': True,
            'prediction': prediction
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/segmentation/analyze', methods=['POST'])
def analyze_segments():
    try:
        data = request.json
        filepath = data.get('filepath')
        n_clusters = data.get('n_clusters', 4)
        
        if not filepath:
            latest = get_latest_uploaded_file()
            if not latest:
                return jsonify({'error': 'No data available'}), 400
            filepath = latest
        
        processor = DataProcessor(filepath)
        user_features = processor.prepare_user_features()
        
        if user_features is None:
            return jsonify({'error': 'Invalid data format'}), 400
        
        segmenter = UserSegmenter(n_clusters=n_clusters)
        result = segmenter.analyze(user_features)
        
        return jsonify({
            'success': True,
            'segments': result
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/logs', methods=['GET'])
def get_behavior_logs():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        
        pagination = BehaviorLog.query.order_by(
            BehaviorLog.timestamp.desc()
        ).paginate(page=page, per_page=per_page, error_out=False)
        
        logs = [{
            'id': log.id,
            'user_id': log.user_id,
            'behavior_type': log.behavior_type,
            'product_id': log.product_id,
            'category_id': log.category_id,
            'timestamp': log.timestamp.isoformat() if log.timestamp else None
        } for log in pagination.items]
        
        return jsonify({
            'success': True,
            'logs': logs,
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/logs', methods=['POST'])
def add_behavior_log():
    try:
        data = request.json
        
        log = BehaviorLog(
            user_id=data.get('user_id'),
            behavior_type=data.get('behavior_type'),
            product_id=data.get('product_id'),
            category_id=data.get('category_id')
        )
        
        db.session.add(log)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Log added successfully',
            'log_id': log.id
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@api_bp.route('/users/<user_id>/profile', methods=['GET'])
def get_user_profile(user_id):
    try:
        profile = UserProfile.query.filter_by(user_id=user_id).first()
        
        if not profile:
            return jsonify({'error': 'User profile not found'}), 404
        
        return jsonify({
            'success': True,
            'profile': {
                'user_id': profile.user_id,
                'total_views': profile.total_views,
                'total_cart': profile.total_cart,
                'total_purchases': profile.total_purchases,
                'total_favorites': profile.total_favorites,
                'avg_session_duration': str(profile.avg_session_duration) if profile.avg_session_duration else None,
                'purchase_rate': profile.purchase_rate,
                'user_segment': profile.user_segment,
                'last_active': profile.last_active.isoformat() if profile.last_active else None
            }
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/users/overview', methods=['GET'])
def get_users_overview():
    try:
        filepath = request.args.get('filepath')
        if not filepath:
            latest = get_latest_uploaded_file()
            if not latest:
                return jsonify({'error': 'No data available'}), 400
            filepath = latest
        
        processor = DataProcessor(filepath)
        overview = processor.get_user_overview()
        
        return jsonify({
            'success': True,
            'overview': overview
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def get_latest_uploaded_file():
    upload_dir = current_app.config['UPLOAD_FOLDER']
    if not os.path.exists(upload_dir):
        return None
    
    files = [f for f in os.listdir(upload_dir) if allowed_file(f)]
    if not files:
        return None
    
    latest_file = max(files, key=lambda x: os.path.getmtime(os.path.join(upload_dir, x)))
    return os.path.join(upload_dir, latest_file)

orchestrator = CartRecoveryOrchestrator()

@api_bp.route('/cart-recovery/analyze', methods=['POST'])
def analyze_abandoned_cart():
    try:
        data = request.json
        
        user_id = data.get('user_id')
        if not user_id:
            return jsonify({'error': 'user_id is required'}), 400
        
        cart_data = data.get('cart_data', {})
        user_profile = data.get('user_profile')
        product_data = data.get('product_data')
        
        if not user_profile:
            profile = UserProfile.query.filter_by(user_id=user_id).first()
            if profile:
                user_profile = profile.to_dict()
        
        result = orchestrator.process_abandoned_cart(
            user_id=user_id,
            cart_data=cart_data,
            user_profile=user_profile,
            product_data=product_data
        )
        
        return jsonify({
            'success': True,
            'data': result
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/cart-recovery/classify', methods=['POST'])
def classify_abandonment_reason():
    try:
        data = request.json
        
        user_features = data.get('features', {})
        if not user_features:
            return jsonify({'error': 'features are required'}), 400
        
        classifier = AbandonmentReasonClassifier()
        result = classifier.predict(user_features)
        
        return jsonify({
            'success': True,
            'classification': result,
            'available_reasons': ABANDONMENT_REASONS
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/cart-recovery/strategy', methods=['POST'])
def generate_recovery_strategy():
    try:
        data = request.json
        
        user_id = data.get('user_id')
        if not user_id:
            return jsonify({'error': 'user_id is required'}), 400
        
        abandoned_cart = data.get('abandoned_cart', {})
        abandonment_reason = data.get('abandonment_reason', 'decision_difficult')
        user_profile = data.get('user_profile')
        product_data = data.get('product_data')
        
        strategy_engine = RecoveryStrategyEngine()
        strategy = strategy_engine.generate_strategy(
            user_id=user_id,
            abandoned_cart=abandoned_cart,
            abandonment_reason=abandonment_reason,
            user_profile=user_profile,
            product_data=product_data
        )
        
        return jsonify({
            'success': True,
            'strategy': strategy
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/cart-recovery/abandoned-carts', methods=['GET'])
def get_abandoned_carts():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        is_recovered = request.args.get('is_recovered', None)
        reason = request.args.get('reason', None)
        
        query = AbandonedCart.query
        
        if is_recovered is not None:
            query = query.filter_by(is_recovered=(is_recovered.lower() == 'true'))
        
        if reason:
            query = query.filter_by(abandonment_reason=reason)
        
        pagination = query.order_by(
            AbandonedCart.abandoned_at.desc()
        ).paginate(page=page, per_page=per_page, error_out=False)
        
        carts = [cart.to_dict() for cart in pagination.items]
        
        return jsonify({
            'success': True,
            'abandoned_carts': carts,
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/cart-recovery/abandoned-carts', methods=['POST'])
def create_abandoned_cart():
    try:
        data = request.json
        
        cart = AbandonedCart(
            user_id=data.get('user_id'),
            session_id=data.get('session_id'),
            product_ids=json.dumps(data.get('product_ids', [])) if data.get('product_ids') else None,
            cart_value=data.get('cart_value', 0),
            abandonment_reason=data.get('abandonment_reason'),
            reason_confidence=data.get('reason_confidence')
        )
        
        db.session.add(cart)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Abandoned cart record created',
            'cart_id': cart.id
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@api_bp.route('/cart-recovery/strategies', methods=['GET'])
def get_recovery_strategies():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        strategy_type = request.args.get('type', None)
        is_successful = request.args.get('is_successful', None)
        
        query = RecoveryStrategy.query
        
        if strategy_type:
            query = query.filter_by(strategy_type=strategy_type)
        
        if is_successful is not None:
            query = query.filter_by(is_successful=(is_successful.lower() == 'true'))
        
        pagination = query.order_by(
            RecoveryStrategy.triggered_at.desc()
        ).paginate(page=page, per_page=per_page, error_out=False)
        
        strategies = [s.to_dict() for s in pagination.items]
        
        return jsonify({
            'success': True,
            'strategies': strategies,
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/cart-recovery/strategies', methods=['POST'])
def create_recovery_strategy():
    try:
        data = request.json
        
        strategy = RecoveryStrategy(
            abandoned_cart_id=data.get('abandoned_cart_id'),
            user_id=data.get('user_id'),
            strategy_type=data.get('strategy_type'),
            strategy_details=json.dumps(data.get('strategy_details', {})) if data.get('strategy_details') else None
        )
        
        db.session.add(strategy)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Recovery strategy created',
            'strategy_id': strategy.id
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@api_bp.route('/cart-recovery/strategies/<int:strategy_id>/execute', methods=['POST'])
def execute_strategy(strategy_id):
    try:
        strategy = RecoveryStrategy.query.get(strategy_id)
        
        if not strategy:
            return jsonify({'error': 'Strategy not found'}), 404
        
        strategy.is_executed = True
        strategy.executed_at = datetime.utcnow()
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Strategy executed',
            'strategy': strategy.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@api_bp.route('/cart-recovery/feedback', methods=['POST'])
def submit_feedback():
    try:
        data = request.json
        
        user_id = data.get('user_id')
        abandoned_cart_id = data.get('abandoned_cart_id')
        strategy_id = data.get('strategy_id')
        actual_reason = data.get('actual_reason')
        predicted_reason = data.get('predicted_reason')
        user_features = data.get('user_features', {})
        is_successful = data.get('is_successful', False)
        
        feedback = RecoveryFeedback(
            user_id=user_id,
            abandoned_cart_id=abandoned_cart_id,
            strategy_id=strategy_id,
            actual_reason=actual_reason,
            user_feedback=data.get('user_feedback')
        )
        
        db.session.add(feedback)
        
        if strategy_id:
            strategy = RecoveryStrategy.query.get(strategy_id)
            if strategy:
                strategy.is_successful = is_successful
                if is_successful:
                    strategy.success_at = datetime.utcnow()
        
        if abandoned_cart_id and is_successful:
            cart = AbandonedCart.query.get(abandoned_cart_id)
            if cart:
                cart.is_recovered = True
                cart.recovered_at = datetime.utcnow()
        
        db.session.commit()
        
        if actual_reason and predicted_reason:
            orchestrator.feedback_manager.record_feedback(
                user_id=user_id,
                abandoned_cart_id=abandoned_cart_id or 0,
                strategy_id=strategy_id or 0,
                actual_reason=actual_reason,
                predicted_reason=predicted_reason,
                user_features=user_features,
                is_successful=is_successful
            )
        
        return jsonify({
            'success': True,
            'message': 'Feedback recorded',
            'feedback_id': feedback.id
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@api_bp.route('/cart-recovery/model/train', methods=['POST'])
def train_abandonment_model():
    try:
        data = request.json
        
        features_list = data.get('features', [])
        labels_list = data.get('labels', [])
        
        if not features_list or not labels_list:
            samples = TrainingSample.query.filter_by(is_used_for_training=False).all()
            
            if not samples:
                return jsonify({'error': 'No training data available. Please provide features and labels.'}), 400
            
            features_list = []
            labels_list = []
            for sample in samples:
                features_list.append(json.loads(sample.features))
                labels_list.append(REASON_MAPPING.get(sample.actual_reason, 2))
                sample.is_used_for_training = True
            
            db.session.commit()
        
        if len(features_list) != len(labels_list):
            return jsonify({'error': 'Features and labels count mismatch'}), 400
        
        classifier = AbandonmentReasonClassifier()
        
        X = pd.DataFrame(features_list)
        y = pd.Series(labels_list)
        
        result = classifier.train(X, y)
        
        training_record = ModelTraining(
            model_name='abandonment_classifier',
            model_version='1.0',
            accuracy=result['metrics'].get('accuracy'),
            precision=result['metrics'].get('precision_macro'),
            recall=result['metrics'].get('recall_macro'),
            f1_score=result['metrics'].get('f1_macro'),
            training_samples=result['training_samples'],
            features_used=json.dumps(list(X.columns))
        )
        
        db.session.add(training_record)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Model trained successfully',
            'result': result
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@api_bp.route('/cart-recovery/model/feature-importance', methods=['GET'])
def get_abandonment_feature_importance():
    try:
        classifier = AbandonmentReasonClassifier()
        
        if not classifier.is_trained():
            return jsonify({
                'success': False,
                'message': 'Model not trained yet',
                'feature_importance': []
            })
        
        importance = classifier.get_feature_importance()
        
        return jsonify({
            'success': True,
            'feature_importance': importance
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/cart-recovery/model/retrain-from-feedback', methods=['POST'])
def retrain_from_feedback():
    try:
        if not orchestrator.feedback_manager.should_retrain():
            stats = orchestrator.feedback_manager.get_feedback_stats()
            return jsonify({
                'success': False,
                'message': f'Need at least {orchestrator.feedback_manager.min_samples_for_retrain} samples for retraining',
                'current_samples': stats.get('total_feedback', 0),
                'required_samples': orchestrator.feedback_manager.min_samples_for_retrain
            })
        
        result = orchestrator.feedback_manager.retrain_model()
        
        return jsonify({
            'success': result.get('success', False),
            'message': result.get('message', ''),
            'training_result': result.get('training_result'),
            'samples_used': result.get('samples_used', 0)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/cart-recovery/analytics', methods=['GET'])
def get_recovery_analytics():
    try:
        total_abandoned = AbandonedCart.query.count()
        recovered = AbandonedCart.query.filter_by(is_recovered=True).count()
        
        reason_stats = db.session.query(
            AbandonedCart.abandonment_reason,
            db.func.count(AbandonedCart.id).label('count'),
            db.func.avg(AbandonedCart.reason_confidence).label('avg_confidence')
        ).group_by(AbandonedCart.abandonment_reason).all()
        
        strategy_stats = db.session.query(
            RecoveryStrategy.strategy_type,
            db.func.count(RecoveryStrategy.id).label('total'),
            db.func.sum(db.case((RecoveryStrategy.is_successful == True, 1), else_=0)).label('successful')
        ).group_by(RecoveryStrategy.strategy_type).all()
        
        reason_distribution = []
        for reason, count, avg_conf in reason_stats:
            if reason:
                reason_distribution.append({
                    'reason': reason,
                    'reason_name': ABANDONMENT_REASONS.get(reason, reason),
                    'count': count,
                    'percentage': count / total_abandoned * 100 if total_abandoned > 0 else 0,
                    'avg_confidence': float(avg_conf) if avg_conf else 0
                })
        
        strategy_effectiveness = []
        for strategy_type, total, successful in strategy_stats:
            strategy_effectiveness.append({
                'strategy_type': strategy_type,
                'total': total,
                'successful': successful or 0,
                'success_rate': (successful or 0) / total * 100 if total > 0 else 0
            })
        
        feedback_stats = orchestrator.feedback_manager.get_feedback_stats()
        
        return jsonify({
            'success': True,
            'analytics': {
                'overview': {
                    'total_abandoned': total_abandoned,
                    'recovered': recovered,
                    'recovery_rate': recovered / total_abandoned * 100 if total_abandoned > 0 else 0
                },
                'reason_distribution': reason_distribution,
                'strategy_effectiveness': strategy_effectiveness,
                'feedback_stats': feedback_stats,
                'available_reasons': ABANDONMENT_REASONS
            }
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500
