const API_BASE = '/api';

let probabilityChart, contributionChart;

document.addEventListener('DOMContentLoaded', () => {
    initCharts();
    initEventListeners();
});

function initCharts() {
    const probDom = document.getElementById('probabilityChart');
    const contribDom = document.getElementById('contributionChart');

    if (probDom) {
        probabilityChart = echarts.init(probDom);
    }
    if (contribDom) {
        contributionChart = echarts.init(contribDom);
    }

    window.addEventListener('resize', () => {
        probabilityChart?.resize();
        contributionChart?.resize();
    });
}

function initEventListeners() {
    const predictionForm = document.getElementById('predictionForm');
    if (predictionForm) {
        predictionForm.addEventListener('submit', handlePrediction);
    }

    const batchUploadArea = document.getElementById('batchUploadArea');
    const batchUploadBtn = document.getElementById('batchUploadBtn');
    const batchFileInput = document.getElementById('batchFileInput');

    if (batchUploadArea) {
        batchUploadArea.addEventListener('dragover', (e) => {
            e.preventDefault();
            batchUploadArea.classList.add('drag-over');
        });

        batchUploadArea.addEventListener('dragleave', (e) => {
            e.preventDefault();
            batchUploadArea.classList.remove('drag-over');
        });

        batchUploadArea.addEventListener('drop', (e) => {
            e.preventDefault();
            batchUploadArea.classList.remove('drag-over');
            const files = e.dataTransfer.files;
            if (files.length > 0) {
                handleBatchUpload(files[0]);
            }
        });
    }

    if (batchUploadBtn) {
        batchUploadBtn.addEventListener('click', () => {
            batchFileInput.click();
        });
    }

    if (batchFileInput) {
        batchFileInput.addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                handleBatchUpload(e.target.files[0]);
            }
        });
    }
}

function handlePrediction(e) {
    e.preventDefault();

    const formData = new FormData(e.target);
    const features = {};

    formData.forEach((value, key) => {
        features[key] = parseFloat(value) || 0;
    });

    features['total_behaviors'] = (features['total_views'] || 0) + (features['total_cart'] || 0) + (features['total_favorites'] || 0);
    features['cart_to_view_ratio'] = features['total_views'] > 0 ? features['total_cart'] / features['total_views'] : 0;
    features['favorite_to_view_ratio'] = features['total_views'] > 0 ? features['total_favorites'] / features['total_views'] : 0;

    axios.post(`${API_BASE}/model/predict`, { features })
        .then(response => {
            if (response.data.success) {
                displayPredictionResult(response.data.prediction, features);
            }
        })
        .catch(error => {
            console.error('Prediction failed:', error);
            const errorMsg = error.response?.data?.error || '预测失败，请先训练模型';
            alert(errorMsg);
            
            if (errorMsg.includes('模型')) {
                displayDemoPrediction(features);
            }
        });
}

function displayPredictionResult(prediction, features) {
    const resultSection = document.getElementById('predictionResult');
    const predictionValue = document.getElementById('predictionValue');
    const probabilityValue = document.getElementById('probabilityValue');
    const probabilityBar = document.getElementById('probabilityBar');
    const confidenceValue = document.getElementById('confidenceValue');

    if (!resultSection) return;

    resultSection.style.display = 'block';

    predictionValue.textContent = prediction.will_purchase ? '会购买' : '不会购买';
    predictionValue.className = 'prediction-value ' + (prediction.will_purchase ? 'yes' : 'no');

    const prob = prediction.probability * 100;
    probabilityValue.textContent = prob.toFixed(2) + '%';
    
    setTimeout(() => {
        probabilityBar.style.width = prob + '%';
    }, 100);

    confidenceValue.textContent = (prediction.confidence * 100).toFixed(2) + '%';

    renderProbabilityChart(prediction);
    renderContributionChart(features);
}

function displayDemoPrediction(features) {
    const totalViews = features['total_views'] || 0;
    const totalCart = features['total_cart'] || 0;
    const totalFavorites = features['total_favorites'] || 0;

    let demoProbability = 0.3;
    if (totalCart > 0) {
        demoProbability += 0.3;
    }
    if (totalFavorites > 0) {
        demoProbability += 0.2;
    }
    if (totalViews > 20) {
        demoProbability += 0.1;
    }

    const demoPrediction = {
        will_purchase: demoProbability > 0.5,
        probability: Math.min(0.95, Math.max(0.05, demoProbability)),
        confidence: 0.85
    };

    alert('演示模式：使用模拟数据进行预测');
    displayPredictionResult(demoPrediction, features);
}

function renderProbabilityChart(prediction) {
    if (!probabilityChart) return;

    const prob = prediction.probability;

    const option = {
        tooltip: {
            trigger: 'item'
        },
        series: [{
            name: '购买概率',
            type: 'gauge',
            startAngle: 180,
            endAngle: 0,
            min: 0,
            max: 100,
            splitNumber: 10,
            itemStyle: {
                color: {
                    type: 'linear',
                    x: 0, y: 0, x2: 1, y2: 0,
                    colorStops: [
                        { offset: 0, color: '#2ecc71' },
                        { offset: 0.5, color: '#f39c12' },
                        { offset: 1, color: '#e74c3c' }
                    ]
                }
            },
            progress: {
                show: true,
                width: 18
            },
            pointer: {
                show: true,
                length: '60%',
                width: 8
            },
            axisLine: {
                lineStyle: {
                    width: 18,
                    color: [
                        [0.3, '#e74c3c'],
                        [0.7, '#f39c12'],
                        [1, '#2ecc71']
                    ]
                }
            },
            axisTick: {
                show: false
            },
            splitLine: {
                show: false
            },
            axisLabel: {
                show: true,
                distance: 25,
                color: '#999',
                fontSize: 12
            },
            title: {
                show: false
            },
            detail: {
                valueAnimation: true,
                fontSize: 24,
                offsetCenter: [0, '70%'],
                formatter: '{value}%',
                color: prediction.will_purchase ? '#2ecc71' : '#e74c3c'
            },
            data: [{
                value: (prob * 100).toFixed(1),
                name: '购买概率'
            }]
        }]
    };

    probabilityChart.setOption(option);
}

function renderContributionChart(features) {
    if (!contributionChart) return;

    const featureValues = [];
    const featureNames = [];

    const nameMap = {
        'total_views': '浏览次数',
        'total_cart': '加购次数',
        'total_favorites': '收藏次数',
        'unique_products_viewed': '浏览商品数',
        'unique_categories_viewed': '浏览类目数',
        'activity_span_hours': '活跃时长'
    };

    const importantFeatures = [
        'total_cart',
        'total_favorites',
        'total_views',
        'unique_products_viewed',
        'unique_categories_viewed'
    ];

    importantFeatures.forEach(key => {
        if (features[key] !== undefined) {
            featureNames.push(nameMap[key] || key);
            featureValues.push(features[key]);
        }
    });

    const colors = featureValues.map(v => {
        if (v > 5) return '#2ecc71';
        if (v > 0) return '#f39c12';
        return '#e74c3c';
    });

    const option = {
        tooltip: {
            trigger: 'axis',
            axisPointer: {
                type: 'shadow'
            }
        },
        grid: {
            left: '3%',
            right: '4%',
            bottom: '3%',
            containLabel: true
        },
        xAxis: {
            type: 'category',
            data: featureNames,
            axisLabel: {
                rotate: 30
            }
        },
        yAxis: {
            type: 'value'
        },
        series: [{
            name: '特征值',
            type: 'bar',
            data: featureValues.map((value, index) => ({
                value: value,
                itemStyle: {
                    color: colors[index]
                }
            })),
            label: {
                show: true,
                position: 'top'
            }
        }]
    };

    contributionChart.setOption(option);
}

function handleBatchUpload(file) {
    const allowedTypes = [
        'text/csv',
        'application/vnd.ms-excel',
        'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    ];
    const allowedExtensions = ['.csv', '.xlsx', '.xls'];
    const fileExtension = '.' + file.name.split('.').pop().toLowerCase();

    if (!allowedTypes.includes(file.type) && !allowedExtensions.includes(fileExtension)) {
        alert('不支持的文件格式，请上传 CSV 或 Excel 文件');
        return;
    }

    alert('批量预测功能需要已训练的模型。请先在"特征分析"页面训练模型。');
}
