import os
import numpy as np
import pandas as pd
from typing import Dict, Any, Optional, List, Tuple
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report, roc_auc_score,
    silhouette_score
)
import joblib
from datetime import datetime

class PurchasePredictor:
    def __init__(self, model_path: Optional[str] = None):
        self.model = None
        self.scaler = None
        self.feature_names = None
        self.model_path = model_path or os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            'models', 'trained_models', 'purchase_predictor.pkl'
        )
        self.scaler_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            'models', 'trained_models', 'scaler.pkl'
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
    
    def train(
        self, 
        X: pd.DataFrame, 
        y: pd.Series,
        test_size: float = 0.2,
        random_state: int = 42,
        n_estimators: int = 100,
        max_depth: Optional[int] = None,
        min_samples_split: int = 2,
        min_samples_leaf: int = 1
    ) -> Dict[str, Any]:
        
        self.feature_names = X.columns.tolist()
        
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=random_state, stratify=y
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
        y_pred_proba = self.model.predict_proba(X_test_scaled)[:, 1]
        
        metrics = {
            'accuracy': float(accuracy_score(y_test, y_pred)),
            'precision': float(precision_score(y_test, y_pred, zero_division=0)),
            'recall': float(recall_score(y_test, y_pred, zero_division=0)),
            'f1_score': float(f1_score(y_test, y_pred, zero_division=0)),
        }
        
        if len(np.unique(y)) == 2:
            try:
                metrics['roc_auc'] = float(roc_auc_score(y_test, y_pred_proba))
            except:
                metrics['roc_auc'] = 0.5
        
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
    
    def predict(self, features: Dict[str, Any]) -> Dict[str, Any]:
        if not self.is_trained():
            raise ValueError('Model not trained yet')
        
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
        probability = self.model.predict_proba(X)
        
        return {
            'will_purchase': bool(prediction[0] == 1),
            'probability': float(probability[0][1]),
            'confidence': float(max(probability[0]))
        }
    
    def predict_batch(self, X: pd.DataFrame) -> pd.DataFrame:
        if not self.is_trained():
            raise ValueError('Model not trained yet')
        
        if self.feature_names:
            X = X[self.feature_names]
        
        if self.scaler:
            X_scaled = self.scaler.transform(X)
        else:
            X_scaled = X
        
        predictions = self.model.predict(X_scaled)
        probabilities = self.model.predict_proba(X_scaled)
        
        results = X.copy()
        results['predicted_purchase'] = predictions
        results['purchase_probability'] = probabilities[:, 1]
        
        return results

class UserSegmenter:
    def __init__(self, n_clusters: int = 4, random_state: int = 42):
        self.n_clusters = n_clusters
        self.random_state = random_state
        self.model = None
        self.scaler = None
        self.feature_names = None
        self.cluster_labels = None
        self.cluster_centers = None
        self.segment_names = {
            0: '高价值用户',
            1: '活跃用户',
            2: '潜在用户',
            3: '流失风险用户'
        }
    
    def analyze(self, user_features: pd.DataFrame) -> Dict[str, Any]:
        self.feature_names = user_features.columns.tolist()
        
        self.scaler = StandardScaler()
        X_scaled = self.scaler.fit_transform(user_features)
        
        self.model = KMeans(
            n_clusters=self.n_clusters,
            random_state=self.random_state,
            n_init=10
        )
        
        self.cluster_labels = self.model.fit_predict(X_scaled)
        self.cluster_centers = self.model.cluster_centers_
        
        silhouette_avg = silhouette_score(X_scaled, self.cluster_labels)
        
        user_features_with_cluster = user_features.copy()
        user_features_with_cluster['cluster'] = self.cluster_labels
        
        cluster_stats = self._calculate_cluster_stats(user_features_with_cluster)
        
        self._name_clusters(cluster_stats)
        
        return {
            'total_users': len(user_features),
            'n_clusters': self.n_clusters,
            'silhouette_score': float(silhouette_avg),
            'clusters': cluster_stats,
            'feature_importance': self._get_segment_features(),
            'segment_distribution': self._get_segment_distribution(user_features_with_cluster)
        }
    
    def _calculate_cluster_stats(
        self, 
        user_features_with_cluster: pd.DataFrame
    ) -> Dict[int, Dict[str, Any]]:
        cluster_stats = {}
        
        for cluster in range(self.n_clusters):
            cluster_data = user_features_with_cluster[
                user_features_with_cluster['cluster'] == cluster
            ].drop('cluster', axis=1)
            
            stats = {
                'size': len(cluster_data),
                'percentage': len(cluster_data) / len(user_features_with_cluster) * 100,
                'mean_values': cluster_data.mean().to_dict(),
                'median_values': cluster_data.median().to_dict(),
                'std_values': cluster_data.std().to_dict()
            }
            
            cluster_stats[cluster] = stats
        
        return cluster_stats
    
    def _name_clusters(self, cluster_stats: Dict[int, Dict[str, Any]]):
        if 'total_views' in self.feature_names:
            sorted_clusters = sorted(
                cluster_stats.items(),
                key=lambda x: (
                    x[1]['mean_values'].get('total_cart', 0),
                    x[1]['mean_values'].get('total_favorites', 0),
                    x[1]['mean_values'].get('total_views', 0)
                ),
                reverse=True
            )
            
            name_order = ['高价值用户', '活跃用户', '潜在用户', '流失风险用户']
            for i, (cluster_id, _) in enumerate(sorted_clusters):
                self.segment_names[cluster_id] = name_order[i % len(name_order)]
    
    def _get_segment_features(self) -> Dict[str, List[Dict[str, Any]]]:
        if self.cluster_centers is None or self.scaler is None:
            return {}
        
        centers_original = self.scaler.inverse_transform(self.cluster_centers)
        
        segment_features = {}
        
        for cluster in range(self.n_clusters):
            center_values = centers_original[cluster]
            
            features = [
                {'feature': name, 'value': float(value)}
                for name, value in zip(self.feature_names, center_values)
            ]
            
            features.sort(key=lambda x: abs(x['value']), reverse=True)
            
            segment_features[self.segment_names.get(cluster, f'Segment {cluster}')] = features
        
        return segment_features
    
    def _get_segment_distribution(
        self, 
        user_features_with_cluster: pd.DataFrame
    ) -> List[Dict[str, Any]]:
        distribution = []
        
        for cluster in range(self.n_clusters):
            count = (user_features_with_cluster['cluster'] == cluster).sum()
            percentage = count / len(user_features_with_cluster) * 100
            
            distribution.append({
                'segment': self.segment_names.get(cluster, f'Segment {cluster}'),
                'count': int(count),
                'percentage': float(percentage)
            })
        
        return distribution
    
    def get_optimal_clusters(
        self, 
        user_features: pd.DataFrame,
        max_clusters: int = 10
    ) -> Dict[str, Any]:
        self.scaler = StandardScaler()
        X_scaled = self.scaler.fit_transform(user_features)
        
        inertias = []
        silhouette_scores = []
        cluster_range = range(2, max_clusters + 1)
        
        for n in cluster_range:
            kmeans = KMeans(n_clusters=n, random_state=self.random_state, n_init=10)
            labels = kmeans.fit_predict(X_scaled)
            
            inertias.append(kmeans.inertia_)
            silhouette_scores.append(silhouette_score(X_scaled, labels))
        
        return {
            'cluster_range': list(cluster_range),
            'inertias': inertias,
            'silhouette_scores': silhouette_scores,
            'recommended_clusters': int(cluster_range[np.argmax(silhouette_scores)])
        }

class FeatureAnalyzer:
    def __init__(self):
        self.scaler = None
    
    def analyze_correlation(
        self, 
        df: pd.DataFrame,
        target_column: Optional[str] = None
    ) -> Dict[str, Any]:
        numeric_df = df.select_dtypes(include=[np.number])
        
        correlation_matrix = numeric_df.corr()
        
        if target_column and target_column in correlation_matrix.columns:
            target_correlation = correlation_matrix[target_column].sort_values(
                ascending=False, key=abs
            ).drop(target_column)
            
            return {
                'correlation_with_target': target_correlation.to_dict(),
                'correlation_matrix': correlation_matrix.to_dict()
            }
        
        return {
            'correlation_matrix': correlation_matrix.to_dict()
        }
    
    def detect_outliers(
        self, 
        df: pd.DataFrame,
        method: str = 'iqr'
    ) -> Dict[str, Any]:
        numeric_df = df.select_dtypes(include=[np.number])
        
        outliers = {}
        
        for column in numeric_df.columns:
            if method == 'iqr':
                Q1 = numeric_df[column].quantile(0.25)
                Q3 = numeric_df[column].quantile(0.75)
                IQR = Q3 - Q1
                
                lower_bound = Q1 - 1.5 * IQR
                upper_bound = Q3 + 1.5 * IQR
                
                outlier_mask = (numeric_df[column] < lower_bound) | (numeric_df[column] > upper_bound)
                outlier_count = outlier_mask.sum()
                
                outliers[column] = {
                    'count': int(outlier_count),
                    'percentage': float(outlier_count / len(numeric_df) * 100),
                    'lower_bound': float(lower_bound),
                    'upper_bound': float(upper_bound)
                }
        
        return outliers
    
    def generate_summary(
        self, 
        df: pd.DataFrame
    ) -> Dict[str, Any]:
        summary = {
            'shape': {
                'rows': int(df.shape[0]),
                'columns': int(df.shape[1])
            },
            'missing_values': df.isnull().sum().to_dict(),
            'missing_percentage': (df.isnull().sum() / len(df) * 100).to_dict(),
            'data_types': df.dtypes.astype(str).to_dict(),
            'unique_values': df.nunique().to_dict()
        }
        
        numeric_df = df.select_dtypes(include=[np.number])
        if not numeric_df.empty:
            summary['numeric_stats'] = numeric_df.describe().to_dict()
        
        return summary
