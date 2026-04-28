import os
import pandas as pd
from flask import Blueprint, request, jsonify, current_app
from werkzeug.utils import secure_filename
from models import BehaviorLog, UserProfile
from app import db
from services.data_processor import DataProcessor
from services.random_forest_model import PurchasePredictor, UserSegmenter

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
