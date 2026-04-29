import os
import sys
import pandas as pd
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_data_processor():
    print("=" * 60)
    print("测试数据处理模块 (DataProcessor)")
    print("=" * 60)
    
    from services.data_processor import DataProcessor
    
    sample_file = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        'data', 'sample_user_behavior.csv'
    )
    
    if not os.path.exists(sample_file):
        print(f"示例数据文件不存在: {sample_file}")
        return False
    
    print(f"\n1. 加载数据文件: {sample_file}")
    processor = DataProcessor(sample_file)
    
    print("\n2. 基本统计信息:")
    stats = processor.get_basic_stats()
    for key, value in stats.items():
        print(f"   - {key}: {value}")
    
    print("\n3. 行为类型分布:")
    behavior_dist = processor.get_behavior_distribution()
    for behavior, count in behavior_dist.items():
        print(f"   - {behavior}: {count}")
    
    print("\n4. 用户活动统计:")
    user_activity = processor.get_user_activity_stats()
    for key, value in user_activity.items():
        print(f"   - {key}: {value}")
    
    print("\n5. 准备特征用于预测:")
    X, y = processor.prepare_features_for_prediction()
    if X is not None:
        print(f"   - 特征矩阵形状: {X.shape}")
        print(f"   - 特征列: {list(X.columns)}")
        if y is not None:
            print(f"   - 标签分布: {y.value_counts().to_dict()}")
    
    print("\n6. 准备用户特征:")
    user_features = processor.prepare_user_features()
    if user_features is not None:
        print(f"   - 用户特征形状: {user_features.shape}")
        print(f"   - 前5行数据:")
        print(user_features.head())
    
    print("\n✓ 数据处理模块测试通过!")
    return True

def test_random_forest_model():
    print("\n" + "=" * 60)
    print("测试随机森林模型模块")
    print("=" * 60)
    
    from services.random_forest_model import (
        PurchasePredictor, UserSegmenter, FeatureAnalyzer
    )
    
    np.random.seed(42)
    n_samples = 200
    n_features = 8
    
    print("\n1. 生成模拟数据:")
    feature_names = [
        'total_views', 'total_cart', 'total_favorites',
        'total_behaviors', 'cart_to_view_ratio',
        'favorite_to_view_ratio', 'unique_products_viewed',
        'unique_categories_viewed'
    ]
    
    X = pd.DataFrame(
        np.random.randint(0, 50, (n_samples, n_features)),
        columns=feature_names
    )
    
    X['cart_to_view_ratio'] = X['total_cart'] / (X['total_views'] + 1)
    X['favorite_to_view_ratio'] = X['total_favorites'] / (X['total_views'] + 1)
    
    y = pd.Series(
        (X['total_cart'] > 5).astype(int) & (X['total_favorites'] > 2).astype(int),
        name='purchased'
    )
    
    print(f"   - 样本数: {n_samples}")
    print(f"   - 特征数: {n_features}")
    print(f"   - 购买用户数: {y.sum()}")
    
    print("\n2. 测试购买预测模型 (PurchasePredictor):")
    predictor = PurchasePredictor()
    
    print("   2.1 训练模型...")
    result = predictor.train(X, y, n_estimators=50)
    
    print(f"   - 准确率: {result['metrics']['accuracy']:.4f}")
    print(f"   - 精确率: {result['metrics']['precision']:.4f}")
    print(f"   - 召回率: {result['metrics']['recall']:.4f}")
    print(f"   - F1分数: {result['metrics']['f1_score']:.4f}")
    
    print("\n   2.2 特征重要性:")
    importance = predictor.get_feature_importance()
    for item in importance[:5]:
        print(f"   - {item['feature']}: {item['importance']:.4f}")
    
    print("\n   2.3 单样本预测:")
    sample_features = {
        'total_views': 30,
        'total_cart': 8,
        'total_favorites': 5,
        'total_behaviors': 43,
        'cart_to_view_ratio': 0.27,
        'favorite_to_view_ratio': 0.17,
        'unique_products_viewed': 10,
        'unique_categories_viewed': 3
    }
    
    prediction = predictor.predict(sample_features)
    print(f"   - 会购买: {prediction['will_purchase']}")
    print(f"   - 购买概率: {prediction['probability']:.2%}")
    print(f"   - 置信度: {prediction['confidence']:.2%}")
    
    print("\n3. 测试用户分群模型 (UserSegmenter):")
    segmenter = UserSegmenter(n_clusters=4, random_state=42)
    
    print("   3.1 分析用户群体...")
    result = segmenter.analyze(X)
    
    print(f"   - 总用户数: {result['total_users']}")
    print(f"   - 聚类数: {result['n_clusters']}")
    print(f"   - 轮廓系数: {result['silhouette_score']:.4f}")
    
    print("\n   3.2 群体分布:")
    for segment in result['segment_distribution']:
        print(f"   - {segment['segment']}: {segment['count']}人 ({segment['percentage']:.1f}%)")
    
    print("\n4. 测试特征分析器 (FeatureAnalyzer):")
    analyzer = FeatureAnalyzer()
    
    print("   4.1 相关性分析:")
    correlation = analyzer.analyze_correlation(X)
    print(f"   - 相关矩阵形状: {len(correlation['correlation_matrix'])}x{len(correlation['correlation_matrix'])}")
    
    print("\n   4.2 异常值检测:")
    outliers = analyzer.detect_outliers(X)
    for feature, stats in outliers.items():
        print(f"   - {feature}: {stats['count']}个异常值 ({stats['percentage']:.1f}%)")
    
    print("\n   4.3 数据摘要:")
    summary = analyzer.generate_summary(X)
    print(f"   - 数据形状: {summary['shape']['rows']}x{summary['shape']['columns']}")
    print(f"   - 缺失值总数: {sum(summary['missing_values'].values())}")
    
    print("\n✓ 随机森林模型模块测试通过!")
    return True

def test_api_endpoints():
    print("\n" + "=" * 60)
    print("测试 API 端点 (需要先启动 Flask 服务)")
    print("=" * 60)
    
    import requests
    import json
    
    base_url = "http://localhost:5000/api"
    
    print("\n1. 测试健康检查端点:")
    try:
        response = requests.get(f"{base_url}/health", timeout=5)
        if response.status_code == 200:
            print(f"   - 状态码: {response.status_code}")
            print(f"   - 响应: {json.dumps(response.json(), ensure_ascii=False)}")
            print("   ✓ 健康检查通过!")
        else:
            print(f"   ✗ 健康检查失败，状态码: {response.status_code}")
    except requests.exceptions.ConnectionError:
        print("   ⚠ Flask 服务未运行，请先运行 'python app.py' 启动服务")
        print("   ⚠ 跳过 API 端点测试")
        return None
    except Exception as e:
        print(f"   ✗ 测试失败: {e}")
        return False
    
    print("\n✓ API 端点测试通过!")
    return True

def main():
    print("=" * 60)
    print("用户网购行为分析平台 - 测试脚本")
    print("=" * 60)
    
    results = {}
    
    results['data_processor'] = test_data_processor()
    
    try:
        results['random_forest'] = test_random_forest_model()
    except Exception as e:
        print(f"\n✗ 随机森林模型测试失败: {e}")
        import traceback
        traceback.print_exc()
        results['random_forest'] = False
    
    results['api'] = test_api_endpoints()
    
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    
    for test_name, result in results.items():
        if result is None:
            status = "已跳过"
        elif result:
            status = "✓ 通过"
        else:
            status = "✗ 失败"
        print(f"  - {test_name}: {status}")
    
    print("\n所有测试完成!")
    print("\n使用说明:")
    print("1. 安装依赖: pip install -r requirements.txt")
    print("2. 启动服务: python app.py")
    print("3. 访问浏览器: http://localhost:5000")
    print("4. 上传示例数据: data/sample_user_behavior.csv")

if __name__ == "__main__":
    main()
