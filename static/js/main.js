const API_BASE = '/api';

document.addEventListener('DOMContentLoaded', () => {
    initUpload();
    checkHealth();
});

function checkHealth() {
    axios.get(`${API_BASE}/health`)
        .then(response => {
            console.log('API Status:', response.data);
        })
        .catch(error => {
            console.error('API Health check failed:', error);
        });
}

function initUpload() {
    const uploadArea = document.getElementById('uploadArea');
    const uploadBtn = document.getElementById('uploadBtn');
    const fileInput = document.getElementById('fileInput');
    const uploadStatus = document.getElementById('uploadStatus');
    const statusIndicator = document.getElementById('statusIndicator');
    const statusText = document.getElementById('statusText');

    if (!uploadArea) return;

    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('drag-over');
    });

    uploadArea.addEventListener('dragleave', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('drag-over');
    });

    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('drag-over');
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleFileUpload(files[0]);
        }
    });

    uploadBtn.addEventListener('click', () => {
        fileInput.click();
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFileUpload(e.target.files[0]);
        }
    });

    function handleFileUpload(file) {
        const allowedTypes = [
            'text/csv',
            'application/vnd.ms-excel',
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        ];
        const allowedExtensions = ['.csv', '.xlsx', '.xls'];
        const fileExtension = '.' + file.name.split('.').pop().toLowerCase();

        if (!allowedTypes.includes(file.type) && !allowedExtensions.includes(fileExtension)) {
            showError('不支持的文件格式，请上传 CSV 或 Excel 文件');
            return;
        }

        uploadStatus.style.display = 'flex';
        statusIndicator.className = 'status-indicator';
        statusText.textContent = '上传中...';

        const formData = new FormData();
        formData.append('file', file);

        axios.post(`${API_BASE}/upload`, formData, {
            headers: {
                'Content-Type': 'multipart/form-data'
            }
        })
        .then(response => {
            statusIndicator.className = 'status-indicator success';
            statusText.textContent = '上传成功！';
            
            if (response.data.stats) {
                showQuickStats(response.data.stats);
            }
            
            setTimeout(() => {
                uploadStatus.style.display = 'none';
            }, 3000);
        })
        .catch(error => {
            statusIndicator.className = 'status-indicator error';
            statusText.textContent = error.response?.data?.error || '上传失败';
            
            setTimeout(() => {
                uploadStatus.style.display = 'none';
            }, 3000);
        });
    }
}

function showQuickStats(stats) {
    const quickStats = document.getElementById('quickStats');
    if (!quickStats) return;

    quickStats.style.display = 'block';

    document.getElementById('statRecords').textContent = stats.total_records || '-';
    document.getElementById('statUsers').textContent = stats.total_users || '-';
    document.getElementById('statProducts').textContent = stats.total_products || '-';
    document.getElementById('statCategories').textContent = stats.total_categories || '-';
}

function showError(message) {
    alert(message);
}

function formatNumber(num) {
    if (num === null || num === undefined) return '-';
    if (typeof num === 'number') {
        return num.toLocaleString('zh-CN');
    }
    return num;
}

function formatPercentage(num) {
    if (num === null || num === undefined) return '-';
    return (num * 100).toFixed(2) + '%';
}
