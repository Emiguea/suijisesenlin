const API_BASE = '/api';

let featureImportanceChart, modelMetricsChart, confusionMatrixChart;

document.addEventListener('DOMContentLoaded', () => {
    initCharts();
    checkModelStatus();
    initEventListeners();
});

function initCharts() {
    const featureDom = document.getElementById('featureImportanceChart');
    const metricsDom = document.getElementById('modelMetricsChart');
    const confusionDom = document.getElementById('confusionMatrixChart');

    if (featureDom) {
        featureImportanceChart = echarts.init(featureDom);
    }
    if (metricsDom) {
        modelMetricsChart = echarts.init(metricsDom);
    }
    if (confusionDom) {
        confusionMatrixChart = echarts.init(confusionDom);
    }

    window.addEventListener('resize', () => {
        featureImportanceChart?.resize();
        modelMetricsChart?.resize();
        confusionMatrixChart?.resize();
    });
}

function initEventListeners() {
    const trainBtn = document.getElementById('trainModelBtn');
    if (trainBtn) {
        trainBtn.addEventListener('click', trainModel);
    }
}

function checkModelStatus() {
    axios.get(`${API_BASE}/model/feature-importance`)
        .then(response => {
            if (response.data.success) {
                updateModelStatus(true);
                loadFeatureImportance();
            }
        })
        .catch(error => {
            console.log('Model not trained yet');
            updateModelStatus(false);
        });
}

function updateModelStatus(isTrained) {
    const statusSection = document.getElementById('modelStatus');
    const statusBadge = document.getElementById('modelStatusBadge');

    if (statusSection) {
        statusSection.style.display = 'flex';
    }

    if (statusBadge) {
        statusBadge.textContent = isTrained ? '已训练' : '未训练';
        statusBadge.className = isTrained ? 'status-badge trained' : 'status-badge untrained';
    }
}

function trainModel() {
    const trainBtn = document.getElementById('trainModelBtn');
    const originalText = trainBtn.textContent;

    trainBtn.disabled = true;
    trainBtn.textContent = '训练中...';

    axios.post(`${API_BASE}/model/train`, {})
        .then(response => {
            if (response.data.success) {
                alert('模型训练成功！');
                updateModelStatus(true);
                displayTrainingResults(response.data.result);
                loadFeatureImportance();
            }
        })
        .catch(error => {
            console.error('Training failed:', error);
            alert('训练失败: ' + (error.response?.data?.error || '未知错误'));
        })
        .finally(() => {
            trainBtn.disabled = false;
            trainBtn.textContent = originalText;
        });
}

function displayTrainingResults(result) {
    const metricsSection = document.getElementById('metricsSection');
    if (!metricsSection) return;

    metricsSection.style.display = 'block';

    const metrics = result.metrics || {};

    document.getElementById('metricAccuracy').textContent = formatPercentage(metrics.accuracy);
    document.getElementById('metricPrecision').textContent = formatPercentage(metrics.precision);
    document.getElementById('metricRecall').textContent = formatPercentage(metrics.recall);
    document.getElementById('metricF1').textContent = formatPercentage(metrics.f1_score);
    document.getElementById('metricAUC').textContent = metrics.roc_auc ? formatPercentage(metrics.roc_auc) : '-';
    document.getElementById('metricCV').textContent = metrics.cross_val_mean ? formatPercentage(metrics.cross_val_mean) : '-';

    renderMetricsChart(metrics);

    if (metrics.confusion_matrix) {
        renderConfusionMatrix(metrics.confusion_matrix);
    }
}

function loadFeatureImportance() {
    axios.get(`${API_BASE}/model/feature-importance`)
        .then(response => {
            if (response.data.success) {
                renderFeatureImportance(response.data.feature_importance);
                updateFeatureTable(response.data.feature_importance);
            }
        })
        .catch(error => {
            console.error('Failed to load feature importance:', error);
        });
}

function renderFeatureImportance(data) {
    if (!featureImportanceChart || !data || data.length === 0) return;

    const featureNames = data.map(d => getFeatureDisplayName(d.feature)).reverse();
    const importance = data.map(d => d.importance).reverse();

    const option = {
        tooltip: {
            trigger: 'axis',
            axisPointer: {
                type: 'shadow'
            },
            formatter: '{b}: {c}'
        },
        grid: {
            left: '3%',
            right: '10%',
            bottom: '3%',
            containLabel: true
        },
        xAxis: {
            type: 'value',
            name: '重要性',
            axisLabel: {
                formatter: '{value}'
            }
        },
        yAxis: {
            type: 'category',
            data: featureNames,
            axisLabel: {
                interval: 0
            }
        },
        series: [{
            name: '特征重要性',
            type: 'bar',
            data: importance,
            itemStyle: {
                color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
                    { offset: 0, color: '#83bff6' },
                    { offset: 0.5, color: '#188df0' },
                    { offset: 1, color: '#188df0' }
                ])
            },
            label: {
                show: true,
                position: 'right',
                formatter: '{c}'
            },
            emphasis: {
                itemStyle: {
                    color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
                        { offset: 0, color: '#2378f7' },
                        { offset: 0.7, color: '#2378f7' },
                        { offset: 1, color: '#83bff6' }
                    ])
                }
            }
        }]
    };

    featureImportanceChart.setOption(option);
}

function renderMetricsChart(metrics) {
    if (!modelMetricsChart) return;

    const metricNames = ['准确率', '精确率', '召回率', 'F1值'];
    const metricValues = [
        metrics.accuracy || 0,
        metrics.precision || 0,
        metrics.recall || 0,
        metrics.f1_score || 0
    ];

    const option = {
        tooltip: {
            trigger: 'axis',
            formatter: '{b}: {c}'
        },
        radar: {
            indicator: metricNames.map((name, i) => ({
                name: name,
                max: 1
            }))
        },
        series: [{
            name: '模型指标',
            type: 'radar',
            data: [{
                value: metricValues,
                name: '模型性能',
                areaStyle: {
                    color: 'rgba(52, 152, 219, 0.3)'
                },
                lineStyle: {
                    color: '#3498db'
                },
                itemStyle: {
                    color: '#3498db'
                }
            }]
        }]
    };

    modelMetricsChart.setOption(option);
}

function renderConfusionMatrix(matrix) {
    if (!confusionMatrixChart || !matrix || matrix.length === 0) return;

    const labels = ['未购买', '已购买'];

    const data = [];
    for (let i = 0; i < matrix.length; i++) {
        for (let j = 0; j < matrix[i].length; j++) {
            data.push([j, i, matrix[i][j]]);
        }
    }

    const option = {
        tooltip: {
            position: 'top',
            formatter: function(params) {
                return `真实: ${labels[params.data[1]]}<br/>预测: ${labels[params.data[0]]}<br/>数量: ${params.data[2]}`;
            }
        },
        grid: {
            height: '50%',
            top: '10%'
        },
        xAxis: {
            type: 'category',
            data: labels,
            splitArea: {
                show: true
            },
            name: '预测值'
        },
        yAxis: {
            type: 'category',
            data: labels,
            splitArea: {
                show: true
            },
            name: '真实值'
        },
        visualMap: {
            min: 0,
            max: Math.max(...matrix.flat()),
            calculable: true,
            orient: 'horizontal',
            left: 'center',
            bottom: '15%',
            inRange: {
                color: ['#e0ffff', '#006edd']
            }
        },
        series: [{
            name: '混淆矩阵',
            type: 'heatmap',
            data: data,
            label: {
                show: true,
                fontSize: 16,
                fontWeight: 'bold'
            },
            emphasis: {
                itemStyle: {
                    shadowBlur: 10,
                    shadowColor: 'rgba(0, 0, 0, 0.5)'
                }
            }
        }]
    };

    confusionMatrixChart.setOption(option);
}

function updateFeatureTable(data) {
    const section = document.getElementById('featureDetailSection');
    const tbody = document.getElementById('featureTableBody');

    if (!section || !tbody || !data || data.length === 0) return;

    section.style.display = 'block';

    const featureDescriptions = {
        'total_views': '用户浏览商品的总次数',
        'total_cart': '用户将商品加入购物车的次数',
        'total_favorites': '用户收藏商品的次数',
        'total_behaviors': '用户所有行为的总次数',
        'cart_to_view_ratio': '加购次数与浏览次数的比例',
        'favorite_to_view_ratio': '收藏次数与浏览次数的比例',
        'unique_products_viewed': '用户浏览的不同商品数量',
        'unique_categories_viewed': '用户浏览的不同类目数量',
        'activity_span_hours': '用户首次和最后一次活动的时间间隔（小时）'
    };

    tbody.innerHTML = data.map(item => `
        <tr>
            <td>${getFeatureDisplayName(item.feature)}</td>
            <td>${item.importance.toFixed(4)}</td>
            <td>${featureDescriptions[item.feature] || '-'}</td>
        </tr>
    `).join('');
}

function getFeatureDisplayName(feature) {
    const nameMap = {
        'total_views': '浏览次数',
        'total_cart': '加购次数',
        'total_favorites': '收藏次数',
        'total_behaviors': '总行为数',
        'cart_to_view_ratio': '加购浏览比',
        'favorite_to_view_ratio': '收藏浏览比',
        'unique_products_viewed': '浏览商品数',
        'unique_categories_viewed': '浏览类目数',
        'activity_span_hours': '活跃时长'
    };
    return nameMap[feature] || feature;
}

function formatPercentage(value) {
    if (value === null || value === undefined) return '-';
    return (value * 100).toFixed(2) + '%';
}
