const API_BASE = '/api';

let behaviorChart, trendChart, activityChart, funnelChart;

document.addEventListener('DOMContentLoaded', () => {
    initCharts();
    loadDashboardData();
    loadRecentLogs();
});

function initCharts() {
    const behaviorChartDom = document.getElementById('behaviorChart');
    const trendChartDom = document.getElementById('trendChart');
    const activityChartDom = document.getElementById('activityChart');
    const funnelChartDom = document.getElementById('funnelChart');

    if (behaviorChartDom) {
        behaviorChart = echarts.init(behaviorChartDom);
    }
    if (trendChartDom) {
        trendChart = echarts.init(trendChartDom);
    }
    if (activityChartDom) {
        activityChart = echarts.init(activityChartDom);
    }
    if (funnelChartDom) {
        funnelChart = echarts.init(funnelChartDom);
    }

    window.addEventListener('resize', () => {
        behaviorChart?.resize();
        trendChart?.resize();
        activityChart?.resize();
        funnelChart?.resize();
    });
}

function loadDashboardData() {
    axios.get(`${API_BASE}/data/stats`)
        .then(response => {
            if (response.data.success) {
                removeDemoWarningBanner();
                updateStats(response.data.data);
                renderCharts(response.data.data);
            }
        })
        .catch(error => {
            console.error('Failed to load dashboard data:', error);
            showSampleData();
        });
}

function updateStats(data) {
    const basic = data.basic || {};
    const userActivity = data.user_activity || {};

    document.getElementById('totalRecords').textContent = formatNumber(basic.total_records);
    document.getElementById('activeUsers').textContent = formatNumber(basic.total_users);
    document.getElementById('avgBehaviors').textContent = userActivity.avg_behaviors_per_user 
        ? userActivity.avg_behaviors_per_user.toFixed(1) 
        : '-';
    
    document.getElementById('conversionRate').textContent = '-';
}

function renderCharts(data) {
    const behaviorDist = data.behavior_distribution || {};
    const timeSeries = data.time_series || {};

    renderBehaviorChart(behaviorDist);
    renderTrendChart(timeSeries);
    renderActivityChart(data.user_activity);
    renderFunnelChart(behaviorDist);
}

function renderBehaviorChart(data) {
    if (!behaviorChart) return;

    const labels = Object.keys(data);
    const values = Object.values(data);

    const colors = ['#3498db', '#f39c12', '#2ecc71', '#9b59b6'];

    const option = {
        tooltip: {
            trigger: 'item',
            formatter: '{a} <br/>{b}: {c} ({d}%)'
        },
        legend: {
            orient: 'vertical',
            left: 'left',
            top: 'center'
        },
        series: [{
            name: '行为类型',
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
            data: labels.map((label, index) => ({
                value: values[index],
                name: label,
                itemStyle: { color: colors[index % colors.length] }
            }))
        }]
    };

    behaviorChart.setOption(option);
}

function renderTrendChart(data) {
    if (!trendChart) return;

    const daily = data.daily || [];
    
    const dates = daily.map(d => d.date);
    const users = daily.map(d => d.unique_users);
    const behaviors = daily.map(d => d.total_behaviors);

    const option = {
        tooltip: {
            trigger: 'axis'
        },
        legend: {
            data: ['独立用户', '总行为数']
        },
        grid: {
            left: '3%',
            right: '4%',
            bottom: '3%',
            containLabel: true
        },
        xAxis: {
            type: 'category',
            boundaryGap: false,
            data: dates
        },
        yAxis: {
            type: 'value'
        },
        series: [
            {
                name: '独立用户',
                type: 'line',
                smooth: true,
                data: users,
                lineStyle: {
                    color: '#3498db'
                },
                areaStyle: {
                    color: 'rgba(52, 152, 219, 0.1)'
                }
            },
            {
                name: '总行为数',
                type: 'line',
                smooth: true,
                data: behaviors,
                lineStyle: {
                    color: '#2ecc71'
                },
                areaStyle: {
                    color: 'rgba(46, 204, 113, 0.1)'
                }
            }
        ]
    };

    trendChart.setOption(option);
}

function renderActivityChart(data) {
    if (!activityChart) return;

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
            data: ['平均', '中位数', '最大', '最小']
        },
        yAxis: {
            type: 'value'
        },
        series: [{
            name: '行为数',
            type: 'bar',
            data: [
                data?.avg_behaviors_per_user || 0,
                data?.median_behaviors_per_user || 0,
                data?.max_behaviors_per_user || 0,
                data?.min_behaviors_per_user || 0
            ],
            itemStyle: {
                color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                    { offset: 0, color: '#83bff6' },
                    { offset: 0.5, color: '#188df0' },
                    { offset: 1, color: '#188df0' }
                ])
            },
            emphasis: {
                itemStyle: {
                    color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                        { offset: 0, color: '#2378f7' },
                        { offset: 0.7, color: '#2378f7' },
                        { offset: 1, color: '#83bff6' }
                    ])
                }
            }
        }]
    };

    activityChart.setOption(option);
}

function renderFunnelChart(data) {
    if (!funnelChart) return;

    const behaviorOrder = ['浏览', '加购', '收藏', '购买'];
    const funnelData = behaviorOrder.map(type => ({
        name: type,
        value: data[type] || 0
    })).filter(item => item.value > 0);

    if (funnelData.length === 0) {
        return;
    }

    const option = {
        tooltip: {
            trigger: 'item',
            formatter: '{a} <br/>{b} : {c}'
        },
        series: [{
            name: '行为漏斗',
            type: 'funnel',
            left: '10%',
            width: '80%',
            label: {
                position: 'inside'
            },
            labelLine: {
                length: 10,
                lineStyle: {
                    width: 1,
                    type: 'solid'
                }
            },
            itemStyle: {
                borderColor: '#fff',
                borderWidth: 1
            },
            emphasis: {
                label: {
                    fontSize: 16
                }
            },
            data: funnelData.map((item, index) => ({
                ...item,
                itemStyle: {
                    color: ['#3498db', '#f39c12', '#9b59b6', '#2ecc71'][index]
                }
            }))
        }]
    };

    funnelChart.setOption(option);
}

function loadRecentLogs() {
    axios.get(`${API_BASE}/logs?per_page=10`)
        .then(response => {
            if (response.data.success) {
                renderLogsTable(response.data.logs);
            }
        })
        .catch(error => {
            console.error('Failed to load logs:', error);
        });
}

function renderLogsTable(logs) {
    const tbody = document.getElementById('logsTableBody');
    if (!tbody) return;

    if (!logs || logs.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" style="text-align: center;">暂无数据</td></tr>';
        return;
    }

    const behaviorMapping = {
        'view': '浏览',
        'cart': '加购',
        'purchase': '购买',
        'favorite': '收藏'
    };

    tbody.innerHTML = logs.map(log => `
        <tr>
            <td>${log.user_id || '-'}</td>
            <td>${behaviorMapping[log.behavior_type] || log.behavior_type || '-'}</td>
            <td>${log.product_id || '-'}</td>
            <td>${log.category_id || '-'}</td>
            <td>${log.timestamp ? new Date(log.timestamp).toLocaleString('zh-CN') : '-'}</td>
        </tr>
    `).join('');
}

function showSampleData() {
    showDemoWarningBanner();

    const sampleBehavior = {
        '浏览': 1250,
        '加购': 380,
        '收藏': 220,
        '购买': 150
    };

    const sampleDaily = [
        { date: '2024-01-01', unique_users: 120, total_behaviors: 450 },
        { date: '2024-01-02', unique_users: 180, total_behaviors: 620 },
        { date: '2024-01-03', unique_users: 150, total_behaviors: 510 },
        { date: '2024-01-04', unique_users: 200, total_behaviors: 780 },
        { date: '2024-01-05', unique_users: 175, total_behaviors: 650 },
        { date: '2024-01-06', unique_users: 220, total_behaviors: 820 },
        { date: '2024-01-07', unique_users: 190, total_behaviors: 700 }
    ];

    renderBehaviorChart(sampleBehavior);
    renderTrendChart({ daily: sampleDaily });
    renderActivityChart({
        avg_behaviors_per_user: 8.5,
        median_behaviors_per_user: 6,
        max_behaviors_per_user: 45,
        min_behaviors_per_user: 1
    });
    renderFunnelChart(sampleBehavior);
}

function formatNumber(num) {
    if (num === null || num === undefined) return '-';
    if (typeof num === 'number') {
        return num.toLocaleString('zh-CN');
    }
    return num;
}

function showDemoWarningBanner() {
    const main = document.querySelector('.main');
    if (!main) return;

    removeDemoWarningBanner();

    const banner = document.createElement('div');
    banner.className = 'demo-warning-banner';
    banner.dataset.type = 'demo-banner';
    banner.style.marginBottom = '1.5rem';
    banner.innerHTML = `
        <div class="demo-warning-content">
            <span class="demo-warning-icon">⚠️</span>
            <span class="demo-warning-text">
                <strong>演示模式</strong> - 当前展示的是硬编码的示例数据，并非基于您上传的真实用户行为数据。
            </span>
            <span class="demo-warning-hint">
                请在首页上传用户行为数据文件（CSV 或 Excel 格式），系统将自动进行真实数据分析。
            </span>
        </div>
    `;

    const pageHeader = document.querySelector('.page-header');
    if (pageHeader && pageHeader.nextSibling) {
        main.insertBefore(banner, pageHeader.nextSibling);
    } else {
        main.insertBefore(banner, main.firstChild);
    }

    const charts = document.querySelectorAll('.chart');
    charts.forEach(chart => {
        chart.style.opacity = '0.85';
        chart.style.filter = 'sepia(10%)';
    });
}

function removeDemoWarningBanner() {
    const existingBanner = document.querySelector('[data-type="demo-banner"]');
    if (existingBanner) {
        existingBanner.remove();
    }

    const charts = document.querySelectorAll('.chart');
    charts.forEach(chart => {
        chart.style.opacity = '1';
        chart.style.filter = 'none';
    });
}
