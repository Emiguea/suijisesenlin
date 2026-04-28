import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, Tuple

class DataProcessor:
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.df = self._load_data()
        self._preprocess()
    
    def _load_data(self) -> pd.DataFrame:
        if self.file_path.endswith('.csv'):
            return pd.read_csv(self.file_path, encoding='utf-8')
        elif self.file_path.endswith(('.xlsx', '.xls')):
            return pd.read_excel(self.file_path)
        else:
            raise ValueError('Unsupported file format')
    
    def _preprocess(self):
        column_mapping = {
            '用户ID': 'user_id',
            'user_id': 'user_id',
            'UserID': 'user_id',
            '行为类型': 'behavior_type',
            'behavior_type': 'behavior_type',
            'BehaviorType': 'behavior_type',
            '商品ID': 'product_id',
            'product_id': 'product_id',
            'ProductID': 'product_id',
            '类目ID': 'category_id',
            'category_id': 'category_id',
            'CategoryID': 'category_id',
            '时间': 'timestamp',
            'timestamp': 'timestamp',
            'Timestamp': 'timestamp',
            '会话ID': 'session_id',
            'session_id': 'session_id',
            'SessionID': 'session_id',
            '设备类型': 'device_type',
            'device_type': 'device_type',
            'DeviceType': 'device_type'
        }
        
        self.df = self.df.rename(columns=column_mapping)
        
        if 'timestamp' in self.df.columns:
            self.df['timestamp'] = pd.to_datetime(self.df['timestamp'], errors='coerce')
        
        if 'behavior_type' in self.df.columns:
            behavior_mapping = {
                'pv': 'view',
                '浏览': 'view',
                '浏览商品': 'view',
                'cart': 'cart',
                '加购': 'cart',
                '加入购物车': 'cart',
                'buy': 'purchase',
                '购买': 'purchase',
                '下单': 'purchase',
                'fav': 'favorite',
                '收藏': 'favorite',
                '点击收藏': 'favorite'
            }
            self.df['behavior_type'] = self.df['behavior_type'].str.lower().replace(behavior_mapping)
        
        self._clean_data()
    
    def _clean_data(self):
        self.df = self.df.drop_duplicates()
        
        if 'behavior_type' in self.df.columns:
            valid_behaviors = ['view', 'cart', 'purchase', 'favorite']
            self.df = self.df[self.df['behavior_type'].isin(valid_behaviors)]
        
        if 'user_id' in self.df.columns:
            self.df = self.df.dropna(subset=['user_id'])
    
    def get_basic_stats(self) -> Dict[str, Any]:
        stats = {
            'total_records': len(self.df),
            'total_users': self.df['user_id'].nunique() if 'user_id' in self.df.columns else 0,
            'total_products': self.df['product_id'].nunique() if 'product_id' in self.df.columns else 0,
            'total_categories': self.df['category_id'].nunique() if 'category_id' in self.df.columns else 0,
            'date_range': None
        }
        
        if 'timestamp' in self.df.columns:
            valid_dates = self.df['timestamp'].dropna()
            if len(valid_dates) > 0:
                stats['date_range'] = {
                    'start': valid_dates.min().isoformat(),
                    'end': valid_dates.max().isoformat()
                }
        
        return stats
    
    def get_behavior_distribution(self) -> Dict[str, int]:
        if 'behavior_type' not in self.df.columns:
            return {}
        
        distribution = self.df['behavior_type'].value_counts().to_dict()
        
        display_mapping = {
            'view': '浏览',
            'cart': '加购',
            'purchase': '购买',
            'favorite': '收藏'
        }
        
        return {display_mapping.get(k, k): v for k, v in distribution.items()}
    
    def get_user_activity_stats(self) -> Dict[str, Any]:
        if 'user_id' not in self.df.columns:
            return {}
        
        user_stats = self.df.groupby('user_id').size()
        
        return {
            'avg_behaviors_per_user': float(user_stats.mean()),
            'median_behaviors_per_user': float(user_stats.median()),
            'max_behaviors_per_user': int(user_stats.max()),
            'min_behaviors_per_user': int(user_stats.min()),
            'active_users_7d': self._get_active_users(days=7),
            'active_users_30d': self._get_active_users(days=30)
        }
    
    def _get_active_users(self, days: int) -> int:
        if 'timestamp' not in self.df.columns:
            return 0
        
        latest_date = self.df['timestamp'].max()
        if pd.isna(latest_date):
            return 0
        
        cutoff_date = latest_date - timedelta(days=days)
        active_users = self.df[
            self.df['timestamp'] >= cutoff_date
        ]['user_id'].nunique()
        
        return int(active_users)
    
    def get_time_series_data(self) -> Dict[str, Any]:
        if 'timestamp' not in self.df.columns:
            return {}
        
        df = self.df.copy()
        df['date'] = df['timestamp'].dt.date
        
        daily_stats = df.groupby('date').agg({
            'user_id': 'nunique',
            'product_id': 'count'
        }).reset_index()
        
        daily_stats.columns = ['date', 'unique_users', 'total_behaviors']
        daily_stats['date'] = daily_stats['date'].astype(str)
        
        return {
            'daily': daily_stats.to_dict('records'),
            'by_behavior': self._get_behavior_by_time()
        }
    
    def _get_behavior_by_time(self) -> Dict[str, Any]:
        if 'behavior_type' not in self.df.columns:
            return {}
        
        df = self.df.copy()
        df['date'] = df['timestamp'].dt.date
        
        behavior_time = df.groupby(['date', 'behavior_type']).size().unstack(fill_value=0)
        behavior_time = behavior_time.reset_index()
        behavior_time['date'] = behavior_time['date'].astype(str)
        
        return behavior_time.to_dict('records')
    
    def prepare_features_for_prediction(self) -> Tuple[Optional[pd.DataFrame], Optional[pd.Series]]:
        if 'user_id' not in self.df.columns or 'behavior_type' not in self.df.columns:
            return None, None
        
        user_features = self._extract_user_features()
        
        if 'purchase' in self.df['behavior_type'].values:
            user_labels = self._extract_purchase_labels()
            merged = user_features.join(user_labels, how='inner')
            
            X = merged.drop('purchased', axis=1)
            y = merged['purchased']
            
            return X, y
        
        return user_features, None
    
    def _extract_user_features(self) -> pd.DataFrame:
        user_group = self.df.groupby('user_id')
        
        features = pd.DataFrame()
        features.index = user_group.groups.keys()
        
        behavior_counts = self.df.groupby(['user_id', 'behavior_type']).size().unstack(fill_value=0)
        
        for behavior in ['view', 'cart', 'purchase', 'favorite']:
            if behavior not in behavior_counts.columns:
                behavior_counts[behavior] = 0
        
        features['total_views'] = behavior_counts['view']
        features['total_cart'] = behavior_counts['cart']
        features['total_favorites'] = behavior_counts['favorite']
        features['total_behaviors'] = features[['total_views', 'total_cart', 'total_favorites']].sum(axis=1)
        
        features['cart_to_view_ratio'] = features['total_cart'] / (features['total_views'] + 1)
        features['favorite_to_view_ratio'] = features['total_favorites'] / (features['total_views'] + 1)
        
        if 'product_id' in self.df.columns:
            product_count = self.df.groupby('user_id')['product_id'].nunique()
            features['unique_products_viewed'] = product_count
        
        if 'category_id' in self.df.columns:
            category_count = self.df.groupby('user_id')['category_id'].nunique()
            features['unique_categories_viewed'] = category_count
        
        if 'timestamp' in self.df.columns:
            first_activity = self.df.groupby('user_id')['timestamp'].min()
            last_activity = self.df.groupby('user_id')['timestamp'].max()
            activity_span = (last_activity - first_activity).dt.total_seconds() / 3600
            features['activity_span_hours'] = activity_span
        
        features = features.fillna(0)
        
        return features
    
    def _extract_purchase_labels(self) -> pd.Series:
        purchase_users = self.df[
            self.df['behavior_type'] == 'purchase'
        ]['user_id'].unique()
        
        all_users = self.df['user_id'].unique()
        
        labels = pd.Series(
            [1 if u in purchase_users else 0 for u in all_users],
            index=all_users,
            name='purchased'
        )
        
        return labels
    
    def prepare_user_features(self) -> Optional[pd.DataFrame]:
        return self._extract_user_features()
    
    def get_user_overview(self) -> Dict[str, Any]:
        if 'user_id' not in self.df.columns:
            return {}
        
        user_features = self._extract_user_features()
        
        overview = {
            'total_users': len(user_features),
            'avg_views': float(user_features['total_views'].mean()),
            'avg_cart': float(user_features['total_cart'].mean()),
            'avg_favorites': float(user_features['total_favorites'].mean()),
            'conversion_rate': self._calculate_conversion_rate(),
            'purchase_distribution': self._get_purchase_distribution()
        }
        
        return overview
    
    def _calculate_conversion_rate(self) -> float:
        if 'purchase' not in self.df['behavior_type'].values:
            return 0.0
        
        users_with_purchase = self.df[
            self.df['behavior_type'] == 'purchase'
        ]['user_id'].nunique()
        
        total_users = self.df['user_id'].nunique()
        
        return users_with_purchase / total_users if total_users > 0 else 0.0
    
    def _get_purchase_distribution(self) -> Dict[str, int]:
        if 'purchase' not in self.df['behavior_type'].values:
            return {}
        
        purchase_counts = self.df[
            self.df['behavior_type'] == 'purchase'
        ].groupby('user_id').size()
        
        bins = [0, 1, 3, 5, 10, float('inf')]
        labels = ['1次', '2-3次', '4-5次', '6-10次', '10次以上']
        
        distribution = pd.cut(purchase_counts, bins=bins, labels=labels, right=False)
        distribution_counts = distribution.value_counts().sort_index().to_dict()
        
        return {str(k): int(v) for k, v in distribution_counts.items()}
    
    def get_raw_data(self, limit: int = 100) -> pd.DataFrame:
        return self.df.head(limit)
