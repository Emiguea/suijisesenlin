const API_BASE = '/api';

let elbowChart, silhouetteChart, segmentDistributionChart, segmentRadarChart, segmentComparisonChart;

document.addEventListener('DOMContentLoaded', () => {
    initCharts();
    initEventListeners();
});

function initCharts() {
    const elbowDom = document.getElementById('elbowChart');
    const silhouetteDom = document.getElementById('silhouetteChart');
    const distDom = document.getElementById('segmentDistributionChart');
    const radarDom = document.getElementById('segmentRadarChart');
    const compDom = document.getElementById('segmentComparisonChart');

    if (elbowDom) {
        elbowChart = echarts.init(elbowDom);
    }
    if (silhouetteDom) {
        silhouetteChart = echarts.init(silhouetteDom);
    }
    if (distDom) {
        segmentDistributionChart = echarts.init(distDom);
    }
    if (radarDom) {
        segmentRadarChart = echarts.init(radarDom);
    }
    if (compDom) {
        segmentComparisonChart = echarts.init(compDom);
    }

    window.addEventListener('resize', () => {
        elbowChart?.resize();
        silhouetteChart?.resize();
        segmentDistributionChart?.resize();
        segmentRadarChart?.resize();
        segmentComparisonChart?.resize();
    });
}

function initEventListeners() {
    const analyzeBtn = document.getElementById('analyzeSegmentsBtn');
    const findOptimalBtn = document.getElementById('findOptimalBtn');

    if (analyzeBtn) {
        analyzeBtn.addEventListener('click', analyzeSegments);
    }

    if (findOptimalBtn) {
        findOptimalBtn.addEventListener('click', findOptimalClusters);
    }
}

function findOptimalClusters() {
    const btn = document.getElementById('findOptimalBtn');
    const originalText = btn.textContent;

    btn.disabled = true;
    btn.textContent = '分析中...';

    axios.post(`${API_BASE}/segmentation/analyze`, { n_clusters: 4 })
        .then(response => {
            if (response.data.success) {
                displayOptimalAnalysis(response.data.segments);
            }
        })
        .catch(error => {
            console.error('Optimal cluster analysis failed:', error);
            displayDemoOptimalAnalysis();
        })
        .finally(() => {
            btn.disabled = false;
            btn.textContent = originalText;
        });
}

function displayDemoOptimalAnalysis() {
    const optimalSection = document.getElementById('optimalSection');
    if (!optimalSection) return;

    optimalSection.style.display = 'block';

    showDemoWarningBanner(optimalSection, '最优聚类数分析');

    const clusterRange = [2, 3, 4, 5, 6, 7, 8, 9, 10];
    const inertias = [800, 500, 350, 250, 180, 140, 110, 90, 75];
    const silhouetteScores = [0.45, 0.58, 0.72, 0.65, 0.55, 0.50, 0.45, 0.42, 0.40];

    const elbowOption = {
        tooltip: {
            trigger: 'axis'
        },
        grid: {
            left: '3%',
            right: '4%',
            bottom: '3%',
            containLabel: true
        },
        xAxis: {
            type: 'category',
            data: clusterRange,
            name: '聚类数量'
        },
        yAxis: {
            type: 'value',
            name: '惯性值'
        },
        series: [{
            data: inertias,
            type: 'line',
            smooth: true,
            symbol: 'circle',
            symbolSize: 8,
            lineStyle: {
                color: '#3498db',
                width: 3
            },
            itemStyle: {
                color: '#3498db'
            },
            areaStyle: {
                color: 'rgba(52, 152, 219, 0.1)'
            }
        }]
    };

    if (elbowChart) {
        elbowChart.setOption(elbowOption);
    }

    const silhouetteOption = {
        tooltip: {
            trigger: 'axis'
        },
        grid: {
            left: '3%',
            right: '4%',
            bottom: '3%',
            containLabel: true
        },
        xAxis: {
            type: 'category',
            data: clusterRange,
            name: '聚类数量'
        },
        yAxis: {
            type: 'value',
            name: '轮廓系数'
        },
        series: [{
            data: silhouetteScores,
            type: 'line',
            smooth: true,
            symbol: 'circle',
            symbolSize: 8,
            lineStyle: {
                color: '#2ecc71',
                width: 3
            },
            itemStyle: {
                color: '#2ecc71'
            },
            areaStyle: {
                color: 'rgba(46, 204, 113, 0.1)'
            },
            markPoint: {
                data: [
                    { type: 'max', name: '最大值' }
                ]
            }
        }]
    };

    if (silhouetteChart) {
        silhouetteChart.setOption(silhouetteOption);
    }

    const recommendedEl = document.getElementById('recommendedClusters');
    if (recommendedEl) {
        recommendedEl.textContent = '4';
    }
}

function analyzeSegments() {
    const clusterCount = parseInt(document.getElementById('clusterCount').value);
    const btn = document.getElementById('analyzeSegmentsBtn');
    const originalText = btn.textContent;

    btn.disabled = true;
    btn.textContent = '分析中...';

    axios.post(`${API_BASE}/segmentation/analyze`, { n_clusters: clusterCount })
        .then(response => {
            if (response.data.success) {
                displaySegmentationResults(response.data.segments, false);
            }
        })
        .catch(error => {
            console.error('Segmentation analysis failed:', error);
            displayDemoSegmentation(clusterCount);
        })
        .finally(() => {
            btn.disabled = false;
            btn.textContent = originalText;
        });
}

function displayOptimalAnalysis(segments) {
    const optimalSection = document.getElementById('optimalSection');
    if (!optimalSection) return;

    optimalSection.style.display = 'block';

    removeDemoWarningBanner(optimalSection);
}

function displayDemoSegmentation(clusterCount) {
    const demoSegments = generateDemoSegments(clusterCount);
    displaySegmentationResults(demoSegments, true);
}

function generateDemoSegments(clusterCount) {
    const segmentNames = ['高价值用户', '活跃用户', '潜在用户', '流失风险用户', '新用户', '休眠用户'];
    const colors = ['#e74c3c', '#2ecc71', '#3498db', '#9b59b6', '#f39c12', '#1abc9c'];

    const totalUsers = 1000;
    const clusters = {};
    const segmentDistribution = [];

    for (let i = 0; i < clusterCount; i++) {
        const percentage = 100 / clusterCount + (Math.random() * 10 - 5);
        const size = Math.round(totalUsers * percentage / 100);

        clusters[i] = {
            size: size,
            percentage: percentage,
            mean_values: {
                total_views: Math.random() * 50 + 10,
                total_cart: Math.random() * 15 + 2,
                total_favorites: Math.random() * 10 + 1
            }
        };

        segmentDistribution.push({
            segment: segmentNames[i],
            count: size,
            percentage: percentage
        });
    }

    return {
        total_users: totalUsers,
        n_clusters: clusterCount,
        silhouette_score: 0.65 + Math.random() * 0.2,
        clusters: clusters,
        segment_distribution: segmentDistribution,
        feature_importance: generateDemoFeatureImportance(clusterCount, segmentNames)
    };
}

function generateDemoFeatureImportance(clusterCount, segmentNames) {
    const featureImportance = {};

    for (let i = 0; i < clusterCount; i++) {
        featureImportance[segmentNames[i]] = [
            { feature: '浏览次数', value: Math.random() * 50 + 10 },
            { feature: '加购次数', value: Math.random() * 15 + 2 },
            { feature: '收藏次数', value: Math.random() * 10 + 1 },
            { feature: '加购浏览比', value: Math.random() },
            { feature: '收藏浏览比', value: Math.random() }
        ];
    }

    return featureImportance;
}

function displaySegmentationResults(segments, isDemo) {
    const overview = document.getElementById('segmentOverview');
    const detail = document.getElementById('segmentsDetail');
    const strategies = document.getElementById('segmentStrategies');

    if (isDemo) {
        showDemoWarningBanner(overview, '用户分群分析');
    } else {
        removeDemoWarningBanner(overview);
    }

    if (overview) {
        overview.style.display = 'block';
        document.getElementById('totalSegmentUsers').textContent = segments.total_users || '-';
        document.getElementById('totalSegments').textContent = segments.n_clusters || '-';
        document.getElementById('silhouetteScore').textContent = segments.silhouette_score 
            ? segments.silhouette_score.toFixed(3) 
            : '-';
    }

    renderSegmentDistributionChart(segments.segment_distribution);
    renderSegmentRadarChart(segments.clusters);
    renderSegmentComparisonChart(segments.clusters);

    if (detail && segments.clusters) {
        detail.style.display = 'block';
        renderSegmentsDetail(segments.clusters, segments.feature_importance);
    }

    if (strategies) {
        strategies.style.display = 'block';
        renderStrategies(segments.n_clusters || 4);
    }
}

function renderSegmentDistributionChart(distribution) {
    if (!segmentDistributionChart || !distribution) return;

    const colors = ['#e74c3c', '#2ecc71', '#3498db', '#9b59b6', '#f39c12', '#1abc9c'];

    const option = {
        tooltip: {
            trigger: 'item',
            formatter: '{a} <br/>{b}: {c} ({d}%)'
        },
        legend: {
            orient: 'vertical',
            left: 'left'
        },
        series: [{
            name: '用户群体',
            type: 'pie',
            radius: ['40%', '70%'],
            center: ['60%', '50%'],
            avoidLabelOverlap: false,
            itemStyle: {
                borderRadius: 10,
                borderColor: '#fff',
                borderWidth: 2
            },
            label: {
                show: true,
                formatter: '{b}: {c}'
            },
            emphasis: {
                label: {
                    show: true,
                    fontSize: 16,
                    fontWeight: 'bold'
                }
            },
            data: distribution.map((item, index) => ({
                value: item.count,
                name: item.segment,
                itemStyle: { color: colors[index % colors.length] }
            }))
        }]
    };

    segmentDistributionChart.setOption(option);
}

function renderSegmentRadarChart(clusters) {
    if (!segmentRadarChart || !clusters) return;

    const colors = ['#e74c3c', '#2ecc71', '#3498db', '#9b59b6', '#f39c12', '#1abc9c'];
    const segmentNames = ['高价值用户', '活跃用户', '潜在用户', '流失风险用户', '新用户', '休眠用户'];

    const indicators = [
        { name: '浏览次数', max: 100 },
        { name: '加购次数', max: 30 },
        { name: '收藏次数', max: 20 },
        { name: '加购浏览比', max: 1 },
        { name: '收藏浏览比', max: 1 }
    ];

    const series = [];

    Object.keys(clusters).forEach((key, index) => {
        const cluster = clusters[key];
        const values = [
            cluster.mean_values?.total_views || 0,
            cluster.mean_values?.total_cart || 0,
            cluster.mean_values?.total_favorites || 0,
            cluster.mean_values?.cart_to_view_ratio || 0,
            cluster.mean_values?.favorite_to_view_ratio || 0
        ];

        series.push({
            value: values,
            name: segmentNames[index] || `群体 ${parseInt(key) + 1}`,
            lineStyle: {
                color: colors[index % colors.length]
            },
            areaStyle: {
                color: colors[index % colors.length],
                opacity: 0.2
            }
        });
    });

    const option = {
        tooltip: {
            trigger: 'item'
        },
        legend: {
            data: series.map(s => s.name)
        },
        radar: {
            indicator: indicators,
            radius: '60%'
        },
        series: [{
            name: '用户群体特征',
            type: 'radar',
            data: series
        }]
    };

    segmentRadarChart.setOption(option);
}

function renderSegmentComparisonChart(clusters) {
    if (!segmentComparisonChart || !clusters) return;

    const colors = ['#e74c3c', '#2ecc71', '#3498db', '#9b59b6', '#f39c12', '#1abc9c'];
    const segmentNames = ['高价值用户', '活跃用户', '潜在用户', '流失风险用户', '新用户', '休眠用户'];

    const legendData = [];
    const series = [];
    const xAxisData = ['浏览次数', '加购次数', '收藏次数'];

    Object.keys(clusters).forEach((key, index) => {
        const cluster = clusters[key];
        const name = segmentNames[index] || `群体 ${parseInt(key) + 1}`;
        legendData.push(name);

        series.push({
            name: name,
            type: 'bar',
            data: [
                cluster.mean_values?.total_views || 0,
                cluster.mean_values?.total_cart || 0,
                cluster.mean_values?.total_favorites || 0
            ],
            itemStyle: {
                color: colors[index % colors.length]
            }
        });
    });

    const option = {
        tooltip: {
            trigger: 'axis',
            axisPointer: {
                type: 'shadow'
            }
        },
        legend: {
            data: legendData
        },
        grid: {
            left: '3%',
            right: '4%',
            bottom: '3%',
            containLabel: true
        },
        xAxis: {
            type: 'category',
            data: xAxisData
        },
        yAxis: {
            type: 'value'
        },
        series: series
    };

    segmentComparisonChart.setOption(option);
}

function renderSegmentsDetail(clusters, featureImportance) {
    const grid = document.getElementById('segmentsGrid');
    if (!grid) return;

    const segmentNames = ['高价值用户', '活跃用户', '潜在用户', '流失风险用户', '新用户', '休眠用户'];
    const colors = ['#e74c3c', '#2ecc71', '#3498db', '#9b59b6', '#f39c12', '#1abc9c'];

    grid.innerHTML = '';

    Object.keys(clusters).forEach((key, index) => {
        const cluster = clusters[key];
        const name = segmentNames[index] || `群体 ${parseInt(key) + 1}`;

        const card = document.createElement('div');
        card.className = 'segment-card';

        const features = Object.entries(cluster.mean_values || {})
            .filter(([k, v]) => v !== undefined)
            .slice(0, 5);

        card.innerHTML = `
            <div class="segment-card-header">
                <span class="segment-name">${name}</span>
                <span class="segment-size" style="background: ${colors[index % colors.length]}">
                    ${cluster.size} 人 (${cluster.percentage?.toFixed(1)}%)
                </span>
            </div>
            <div class="segment-features">
                ${features.map(([feature, value]) => `
                    <div class="segment-feature-item">
                        <span class="segment-feature-name">${getFeatureDisplayName(feature)}</span>
                        <span class="segment-feature-value">${typeof value === 'number' ? value.toFixed(2) : value}</span>
                    </div>
                `).join('')}
            </div>
        `;

        grid.appendChild(card);
    });
}

function renderStrategies(clusterCount) {
    const grid = document.getElementById('strategiesGrid');
    if (!grid) return;

    const strategies = [
        {
            name: '高价值用户',
            strategy: '提供 VIP 专属服务，优先体验新产品，建立忠诚度计划。定期推送个性化推荐，开展专属营销活动。'
        },
        {
            name: '活跃用户',
            strategy: '保持高频率互动，通过优惠券、积分奖励等方式促进转化。分析浏览偏好，精准推荐商品。'
        },
        {
            name: '潜在用户',
            strategy: '降低首次购买门槛，提供新用户优惠。加强商品详情页展示，优化购买流程，减少转化障碍。'
        },
        {
            name: '流失风险用户',
            strategy: '进行召回营销，发送个性化邮件和短信推送。分析流失原因，针对性地改善用户体验。'
        }
    ];

    grid.innerHTML = '';

    strategies.slice(0, clusterCount).forEach(strategy => {
        const card = document.createElement('div');
        card.className = 'strategy-card';
        card.innerHTML = `
            <h4>${strategy.name}</h4>
            <p>${strategy.strategy}</p>
        `;
        grid.appendChild(card);
    });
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

function showDemoWarningBanner(container, featureName) {
    if (!container) return;

    removeDemoWarningBanner(container);

    const banner = document.createElement('div');
    banner.className = 'demo-warning-banner';
    banner.dataset.type = 'demo-banner';
    banner.innerHTML = `
        <div class="demo-warning-content">
            <span class="demo-warning-icon">⚠️</span>
            <span class="demo-warning-text">
                <strong>演示模式</strong> - 当前展示的是硬编码的示例数据，并非基于您上传的真实数据。
                ${featureName ? `（${featureName}）` : ''}
            </span>
            <span class="demo-warning-hint">
                请先上传用户行为数据文件，然后再进行分析。
            </span>
        </div>
    `;

    container.insertBefore(banner, container.firstChild);

    const charts = container.querySelectorAll('.chart');
    charts.forEach(chart => {
        chart.style.opacity = '0.85';
        chart.style.filter = 'sepia(10%)';
    });
}

function removeDemoWarningBanner(container) {
    if (!container) return;

    const existingBanner = container.querySelector('[data-type="demo-banner"]');
    if (existingBanner) {
        existingBanner.remove();
    }

    const charts = container.querySelectorAll('.chart');
    charts.forEach(chart => {
        chart.style.opacity = '1';
        chart.style.filter = 'none';
    });
}
