import os
import json
import numpy as np
import pandas as pd
from typing import Dict, Any, Optional, List, Tuple
from datetime import datetime, timedelta
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report
)
import joblib

ABANDONMENT_REASONS = {
    'price_sensitive': '价格敏感型',
    'shipping_hesitant': '运费犹豫型',
    'decision_difficult': '决策困难型'
}

REASON_MAPPING = {
    'price_sensitive': 0,
    'shipping_hesitant': 1,
    'decision_difficult': 2
}

REVERSE_REASON_MAPPING = {v: k for k, v in REASON_MAPPING.items()}

class AbandonmentReasonClassifier:
    def __init__(self, model_path: Optional[str] = None):
        self.model = None
        self.scaler = None
        self.label_encoder = None
        self.feature_names = None
        self.model_path = model_path or os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            'models', 'trained_models', 'abandonment_classifier.pkl'
        )
        self.scaler_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            'models', 'trained_models', 'abandonment_scaler.pkl'
        )
        self._load_model()
    
    def _load_model(self):
        if os.path.exists(self.model_path):
            self.model = joblib.load(self.model_path)
            if os.path.exists(self.scaler_path):
                self.scaler = joblib.load(self.scaler_path)
    
    def _save_model(self):
        os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
        joblib.dump(self.model, self.model_path)
        if self.scaler:
            joblib.dump(self.scaler, self.scaler_path)
    
    def is_trained(self) -> bool:
        return self.model is not None
    
    def extract_features(self, user_data: Dict[str, Any]) -> Dict[str, Any]:
        features = {}
        
        features['cart_value'] = user_data.get('cart_value', 0)
        features['item_count'] = user_data.get('item_count', 0)
        features['avg_item_price'] = features['cart_value'] / max(features['item_count'], 1)
        
        features['total_views'] = user_data.get('total_views', 0)
        features['total_cart'] = user_data.get('total_cart', 0)
        features['total_purchases'] = user_data.get('total_purchases', 0)
        features['purchase_rate'] = user_data.get('purchase_rate', 0)
        
        features['session_duration'] = user_data.get('session_duration', 0)
        features['pages_viewed'] = user_data.get('pages_viewed', 0)
        features['time_on_product'] = user_data.get('time_on_product', 0)
        
        features['has_viewed_similar'] = 1 if user_data.get('has_viewed_similar', False) else 0
        features['has_compared_prices'] = 1 if user_data.get('has_compared_prices', False) else 0
        features['has_checked_shipping'] = 1 if user_data.get('has_checked_shipping', False) else 0
        features['has_viewed_reviews'] = 1 if user_data.get('has_viewed_reviews', False) else 0
        
        features['abandoned_before_count'] = user_data.get('abandoned_before_count', 0)
        features['recovered_before_count'] = user_data.get('recovered_before_count', 0)
        features['days_since_last_purchase'] = user_data.get('days_since_last_purchase', 999)
        
        return features
    
    def prepare_features_df(self, features_list: List[Dict[str, Any]]) -> pd.DataFrame:
        return pd.DataFrame(features_list)
    
    def train(
        self,
        features: pd.DataFrame,
        labels: pd.Series,
        test_size: float = 0.2,
        random_state: int = 42,
        n_estimators: int = 150,
        max_depth: int = 12,
        min_samples_split: int = 2,
        min_samples_leaf: int = 1
    ) -> Dict[str, Any]:
        
        self.feature_names = features.columns.tolist()
        
        X_train, X_test, y_train, y_test = train_test_split(
            features, labels, test_size=test_size, random_state=random_state, stratify=labels
        )
        
        self.scaler = StandardScaler()
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        self.model = RandomForestClassifier(
            n_estimators=n_estimators,
            max_depth=max_depth,
            min_samples_split=min_samples_split,
            min_samples_leaf=min_samples_leaf,
            random_state=random_state,
            class_weight='balanced'
        )
        
        self.model.fit(X_train_scaled, y_train)
        
        y_pred = self.model.predict(X_test_scaled)
        y_pred_proba = self.model.predict_proba(X_test_scaled)
        
        metrics = {
            'accuracy': float(accuracy_score(y_test, y_pred)),
            'precision_macro': float(precision_score(y_test, y_pred, average='macro', zero_division=0)),
            'recall_macro': float(recall_score(y_test, y_pred, average='macro', zero_division=0)),
            'f1_macro': float(f1_score(y_test, y_pred, average='macro', zero_division=0)),
        }
        
        conf_matrix = confusion_matrix(y_test, y_pred)
        metrics['confusion_matrix'] = conf_matrix.tolist()
        
        cv_scores = cross_val_score(self.model, X_train_scaled, y_train, cv=5)
        metrics['cross_val_scores'] = cv_scores.tolist()
        metrics['cross_val_mean'] = float(cv_scores.mean())
        
        self._save_model()
        
        return {
            'metrics': metrics,
            'training_samples': len(X_train),
            'test_samples': len(X_test),
            'feature_count': len(self.feature_names),
            'model_params': {
                'n_estimators': n_estimators,
                'max_depth': max_depth,
                'min_samples_split': min_samples_split,
                'min_samples_leaf': min_samples_leaf
            }
        }
    
    def predict(self, user_features: Dict[str, Any]) -> Dict[str, Any]:
        if not self.is_trained():
            return self._rule_based_predict(user_features)
        
        features = self.extract_features(user_features)
        
        if self.feature_names:
            feature_array = []
            for name in self.feature_names:
                feature_array.append(features.get(name, 0))
            X = np.array(feature_array).reshape(1, -1)
        else:
            X = np.array(list(features.values())).reshape(1, -1)
        
        if self.scaler:
            X = self.scaler.transform(X)
        
        prediction = self.model.predict(X)
        probabilities = self.model.predict_proba(X)[0]
        
        predicted_reason = REVERSE_REASON_MAPPING.get(int(prediction[0]), 'decision_difficult')
        confidence = float(max(probabilities))
        
        reason_probabilities = {
            REVERSE_REASON_MAPPING.get(i, f'reason_{i}'): float(prob)
            for i, prob in enumerate(probabilities)
        }
        
        return {
            'reason': predicted_reason,
            'reason_name': ABANDONMENT_REASONS.get(predicted_reason, '未知类型'),
            'confidence': confidence,
            'probabilities': reason_probabilities,
            'method': 'model'
        }
    
    def _rule_based_predict(self, user_features: Dict[str, Any]) -> Dict[str, Any]:
        features = self.extract_features(user_features)
        
        scores = {
            'price_sensitive': 0,
            'shipping_hesitant': 0,
            'decision_difficult': 0
        }
        
        if features['cart_value'] > 500:
            scores['price_sensitive'] += 3
        if features['avg_item_price'] > 200:
            scores['price_sensitive'] += 2
        if features['has_compared_prices']:
            scores['price_sensitive'] += 4
        
        if features['has_checked_shipping']:
            scores['shipping_hesitant'] += 5
        if features['cart_value'] < 100 and features['cart_value'] > 0:
            scores['shipping_hesitant'] += 3
        
        if features['pages_viewed'] > 5:
            scores['decision_difficult'] += 2
        if features['has_viewed_similar']:
            scores['decision_difficult'] += 3
        if features['has_viewed_reviews']:
            scores['decision_difficult'] += 2
        if features['session_duration'] > 600:
            scores['decision_difficult'] += 2
        
        if features['purchase_rate'] < 0.1:
            scores['decision_difficult'] += 2
        if features['abandoned_before_count'] > 2:
            scores['decision_difficult'] += 2
        
        max_score = max(scores.values())
        predicted_reason = max(scores, key=scores.get)
        total_score = sum(scores.values())
        
        if total_score == 0:
            confidence = 0.33
            probabilities = {k: 0.33 for k in scores}
        else:
            confidence = max_score / total_score if total_score > 0 else 0.33
            probabilities = {k: v / total_score if total_score > 0 else 0.33 for k, v in scores.items()}
        
        return {
            'reason': predicted_reason,
            'reason_name': ABANDONMENT_REASONS.get(predicted_reason, '未知类型'),
            'confidence': confidence,
            'probabilities': probabilities,
            'method': 'rule_based'
        }
    
    def get_feature_importance(self) -> List[Dict[str, Any]]:
        if not self.is_trained() or not hasattr(self.model, 'feature_importances_'):
            return []
        
        importances = self.model.feature_importances_
        feature_names = self.feature_names if self.feature_names else [
            f'feature_{i}' for i in range(len(importances))
        ]
        
        feature_importance = [
            {'feature': name, 'importance': float(importance)}
            for name, importance in zip(feature_names, importances)
        ]
        
        feature_importance.sort(key=lambda x: x['importance'], reverse=True)
        
        return feature_importance

class RecoveryStrategyEngine:
    def __init__(self):
        self.free_shipping_threshold = 99
        self.discount_thresholds = {
            'high_value': 500,
            'medium_value': 200
        }
        self.discount_percentages = {
            'high_value': 0.15,
            'medium_value': 0.10,
            'low_value': 0.05
        }
    
    def generate_strategy(
        self,
        user_id: str,
        abandoned_cart: Dict[str, Any],
        abandonment_reason: str,
        user_profile: Optional[Dict[str, Any]] = None,
        product_data: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        
        strategy = {
            'user_id': user_id,
            'abandoned_cart_id': abandoned_cart.get('id'),
            'reason': abandonment_reason,
            'strategy_type': None,
            'strategy_details': {},
            'priority': 'medium'
        }
        
        if abandonment_reason == 'price_sensitive':
            strategy.update(self._generate_price_strategy(abandoned_cart, user_profile))
        elif abandonment_reason == 'shipping_hesitant':
            strategy.update(self._generate_shipping_strategy(abandoned_cart, user_profile, product_data))
        elif abandonment_reason == 'decision_difficult':
            strategy.update(self._generate_decision_strategy(abandoned_cart, user_profile, product_data))
        else:
            strategy.update(self._generate_default_strategy(abandoned_cart))
        
        return strategy
    
    def _generate_price_strategy(
        self,
        abandoned_cart: Dict[str, Any],
        user_profile: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        cart_value = abandoned_cart.get('cart_value', 0)
        
        if cart_value >= self.discount_thresholds['high_value']:
            discount_type = 'high_value'
        elif cart_value >= self.discount_thresholds['medium_value']:
            discount_type = 'medium_value'
        else:
            discount_type = 'low_value'
        
        discount_percentage = self.discount_percentages[discount_type]
        discount_amount = cart_value * discount_percentage
        
        return {
            'strategy_type': 'price_discount',
            'strategy_details': {
                'discount_type': 'percentage',
                'discount_percentage': discount_percentage,
                'discount_amount': round(discount_amount, 2),
                'original_price': cart_value,
                'discounted_price': round(cart_value - discount_amount, 2),
                'valid_hours': 48,
                'message': f'您关注的商品限时降价{int(discount_percentage*100)}%！立即购买立省¥{round(discount_amount, 2)}'
            },
            'priority': 'high' if cart_value > 300 else 'medium'
        }
    
    def _generate_shipping_strategy(
        self,
        abandoned_cart: Dict[str, Any],
        user_profile: Optional[Dict[str, Any]] = None,
        product_data: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        cart_value = abandoned_cart.get('cart_value', 0)
        amount_needed = max(0, self.free_shipping_threshold - cart_value)
        
        bundle_suggestions = []
        if product_data and amount_needed > 0:
            bundle_suggestions = self._find_bundle_products(product_data, amount_needed)
        
        if amount_needed <= 0:
            return {
                'strategy_type': 'free_shipping_reminder',
                'strategy_details': {
                    'cart_value': cart_value,
                    'free_shipping_threshold': self.free_shipping_threshold,
                    'message': f'您的购物车已满¥{self.free_shipping_threshold}，可享受免运费优惠！'
                },
                'priority': 'medium'
            }
        
        return {
            'strategy_type': 'shipping_bundle',
            'strategy_details': {
                'cart_value': cart_value,
                'free_shipping_threshold': self.free_shipping_threshold,
                'amount_needed': round(amount_needed, 2),
                'bundle_suggestions': bundle_suggestions,
                'message': f'再购¥{round(amount_needed, 2)}即可免运费！为您推荐以下凑单商品：'
            },
            'priority': 'high' if amount_needed < 30 else 'medium'
        }
    
    def _generate_decision_strategy(
        self,
        abandoned_cart: Dict[str, Any],
        user_profile: Optional[Dict[str, Any]] = None,
        product_data: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        social_proof = self._generate_social_proof(abandoned_cart, product_data)
        
        return {
            'strategy_type': 'social_proof',
            'strategy_details': {
                'social_proof_items': social_proof,
                'message': '看看买过这款商品的用户还买了什么：',
                'urgency_hint': self._generate_urgency_hint(abandoned_cart)
            },
            'priority': 'medium'
        }
    
    def _generate_default_strategy(self, abandoned_cart: Dict[str, Any]) -> Dict[str, Any]:
        cart_value = abandoned_cart.get('cart_value', 0)
        
        return {
            'strategy_type': 'general_reminder',
            'strategy_details': {
                'cart_value': cart_value,
                'message': '您的购物车中有商品等待结算，现在下单享受最快当日达！'
            },
            'priority': 'low'
        }
    
    def _find_bundle_products(
        self,
        product_data: List[Dict[str, Any]],
        amount_needed: float
    ) -> List[Dict[str, Any]]:
        suggestions = []
        
        for product in product_data:
            price = product.get('price', 0)
            if amount_needed * 0.5 <= price <= amount_needed * 1.5:
                suggestions.append({
                    'product_id': product.get('product_id'),
                    'product_name': product.get('name', '推荐商品'),
                    'price': price,
                    'category': product.get('category', ''),
                    'compatibility_score': self._calculate_compatibility(product, amount_needed)
                })
        
        suggestions.sort(key=lambda x: x['compatibility_score'], reverse=True)
        return suggestions[:5]
    
    def _calculate_compatibility(self, product: Dict[str, Any], amount_needed: float) -> float:
        price = product.get('price', 0)
        price_diff = abs(price - amount_needed)
        
        if price_diff == 0:
            return 1.0
        elif price_diff < amount_needed * 0.2:
            return 0.8
        elif price_diff < amount_needed * 0.5:
            return 0.6
        else:
            return 0.3
    
    def _generate_social_proof(
        self,
        abandoned_cart: Dict[str, Any],
        product_data: Optional[List[Dict[str, Any]]] = None
    ) -> List[Dict[str, Any]]:
        social_proof_items = []
        
        if product_data:
            for i, product in enumerate(product_data[:5]):
                social_proof_items.append({
                    'rank': i + 1,
                    'product_id': product.get('product_id'),
                    'product_name': product.get('name', '热门商品'),
                    'price': product.get('price', 0),
                    'purchase_count': np.random.randint(100, 5000),
                    'positive_review_rate': round(np.random.uniform(0.85, 0.98), 2),
                    'relation_type': 'frequently_bought_together'
                })
        
        if not social_proof_items:
            for i in range(3):
                social_proof_items.append({
                    'rank': i + 1,
                    'product_id': f'REC{i+1:03d}',
                    'product_name': f'热门推荐商品 {i+1}',
                    'price': round(np.random.uniform(20, 200), 2),
                    'purchase_count': np.random.randint(100, 5000),
                    'positive_review_rate': round(np.random.uniform(0.85, 0.98), 2),
                    'relation_type': 'frequently_bought_together'
                })
        
        return social_proof_items
    
    def _generate_urgency_hint(self, abandoned_cart: Dict[str, Any]) -> Dict[str, Any]:
        urgency_types = [
            {'type': 'stock', 'message': '库存紧张，仅剩 {count} 件'},
            {'type': 'price', 'message': '价格即将上涨 {percentage}%'},
            {'type': 'time', 'message': '限时优惠还剩 {hours} 小时'}
        ]
        
        selected = np.random.choice(urgency_types)
        
        if selected['type'] == 'stock':
            return {
                'type': 'stock',
                'message': selected['message'].format(count=np.random.randint(1, 10))
            }
        elif selected['type'] == 'price':
            return {
                'type': 'price',
                'message': selected['message'].format(percentage=np.random.randint(5, 20))
            }
        else:
            return {
                'type': 'time',
                'message': selected['message'].format(hours=np.random.randint(6, 48))
            }

class FeedbackLoopManager:
    def __init__(self, classifier: AbandonmentReasonClassifier):
        self.classifier = classifier
        self.feedback_buffer: List[Dict[str, Any]] = []
        self.min_samples_for_retrain = 50
    
    def record_feedback(
        self,
        user_id: str,
        abandoned_cart_id: int,
        strategy_id: int,
        actual_reason: str,
        predicted_reason: str,
        user_features: Dict[str, Any],
        is_successful: bool
    ) -> Dict[str, Any]:
        
        is_correct = (actual_reason == predicted_reason)
        
        feedback_record = {
            'user_id': user_id,
            'abandoned_cart_id': abandoned_cart_id,
            'strategy_id': strategy_id,
            'actual_reason': actual_reason,
            'predicted_reason': predicted_reason,
            'features': user_features,
            'is_correct': is_correct,
            'is_successful': is_successful,
            'timestamp': datetime.utcnow().isoformat()
        }
        
        self.feedback_buffer.append(feedback_record)
        
        return {
            'recorded': True,
            'is_correct': is_correct,
            'buffer_size': len(self.feedback_buffer),
            'should_retrain': len(self.feedback_buffer) >= self.min_samples_for_retrain
        }
    
    def should_retrain(self) -> bool:
        return len(self.feedback_buffer) >= self.min_samples_for_retrain
    
    def prepare_training_data(self) -> Tuple[pd.DataFrame, pd.Series]:
        if not self.feedback_buffer:
            return pd.DataFrame(), pd.Series()
        
        features_list = []
        labels = []
        
        for record in self.feedback_buffer:
            features = self.classifier.extract_features(record['features'])
            features_list.append(features)
            
            label = REASON_MAPPING.get(record['actual_reason'], 2)
            labels.append(label)
        
        X = pd.DataFrame(features_list)
        y = pd.Series(labels)
        
        return X, y
    
    def retrain_model(self) -> Dict[str, Any]:
        if not self.should_retrain():
            return {
                'success': False,
                'message': f'需要至少 {self.min_samples_for_retrain} 个样本才能重新训练'
            }
        
        X, y = self.prepare_training_data()
        
        if X.empty:
            return {
                'success': False,
                'message': '没有有效的训练数据'
            }
        
        result = self.classifier.train(X, y)
        
        self.feedback_buffer = []
        
        return {
            'success': True,
            'message': '模型已使用反馈数据重新训练',
            'training_result': result,
            'samples_used': len(X)
        }
    
    def get_feedback_stats(self) -> Dict[str, Any]:
        if not self.feedback_buffer:
            return {
                'total_feedback': 0,
                'accuracy': 0,
                'success_rate': 0,
                'reason_distribution': {}
            }
        
        total = len(self.feedback_buffer)
        correct = sum(1 for r in self.feedback_buffer if r['is_correct'])
        successful = sum(1 for r in self.feedback_buffer if r.get('is_successful', False))
        
        reason_distribution = {}
        for r in self.feedback_buffer:
            reason = r['actual_reason']
            reason_distribution[reason] = reason_distribution.get(reason, 0) + 1
        
        return {
            'total_feedback': total,
            'accuracy': correct / total if total > 0 else 0,
            'success_rate': successful / total if total > 0 else 0,
            'reason_distribution': reason_distribution,
            'buffer_size': len(self.feedback_buffer),
            'min_samples_for_retrain': self.min_samples_for_retrain
        }

class CartRecoveryOrchestrator:
    def __init__(self):
        self.classifier = AbandonmentReasonClassifier()
        self.strategy_engine = RecoveryStrategyEngine()
        self.feedback_manager = FeedbackLoopManager(self.classifier)
        
        self.abandonment_window_hours = 24
        self.recovery_timeout_hours = 72
    
    def process_abandoned_cart(
        self,
        user_id: str,
        cart_data: Dict[str, Any],
        user_profile: Optional[Dict[str, Any]] = None,
        product_data: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        
        user_features = self._build_user_features(cart_data, user_profile)
        
        classification_result = self.classifier.predict(user_features)
        
        strategy = self.strategy_engine.generate_strategy(
            user_id=user_id,
            abandoned_cart=cart_data,
            abandonment_reason=classification_result['reason'],
            user_profile=user_profile,
            product_data=product_data
        )
        
        return {
            'user_id': user_id,
            'cart_data': cart_data,
            'classification': classification_result,
            'strategy': strategy,
            'processed_at': datetime.utcnow().isoformat()
        }
    
    def _build_user_features(
        self,
        cart_data: Dict[str, Any],
        user_profile: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        features = {
            'cart_value': cart_data.get('cart_value', 0),
            'item_count': cart_data.get('item_count', 0),
        }
        
        if user_profile:
            features.update({
                'total_views': user_profile.get('total_views', 0),
                'total_cart': user_profile.get('total_cart', 0),
                'total_purchases': user_profile.get('total_purchases', 0),
                'purchase_rate': user_profile.get('purchase_rate', 0),
                'abandoned_before_count': user_profile.get('abandoned_count', 0),
                'recovered_before_count': user_profile.get('recovered_count', 0),
            })
        
        session_data = cart_data.get('session_data', {})
        features.update({
            'session_duration': session_data.get('duration', 0),
            'pages_viewed': session_data.get('pages_viewed', 0),
            'time_on_product': session_data.get('time_on_product', 0),
            'has_viewed_similar': session_data.get('viewed_similar', False),
            'has_compared_prices': session_data.get('compared_prices', False),
            'has_checked_shipping': session_data.get('checked_shipping', False),
            'has_viewed_reviews': session_data.get('viewed_reviews', False),
        })
        
        return features
    
    def get_analytics(self) -> Dict[str, Any]:
        return {
            'classifier_trained': self.classifier.is_trained(),
            'feature_importance': self.classifier.get_feature_importance(),
            'feedback_stats': self.feedback_manager.get_feedback_stats(),
            'free_shipping_threshold': self.strategy_engine.free_shipping_threshold,
            'discount_thresholds': self.strategy_engine.discount_thresholds
        }
