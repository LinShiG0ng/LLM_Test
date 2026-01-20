// 全局状态
let currentConfig = null;
let currentResults = [];
let currentFilter = 'all';
let ws = null;

// API基础URL
const API_BASE = window.location.origin;

// 初始化
document.addEventListener('DOMContentLoaded', () => {
    initTabs();
    initEventListeners();
    loadConfig();
    connectWebSocket();
});

// 初始化标签页
function initTabs() {
    const tabButtons = document.querySelectorAll('.tab-button');
    const tabContents = document.querySelectorAll('.tab-content');

    tabButtons.forEach(button => {
        button.addEventListener('click', () => {
            const tabId = button.dataset.tab;

            // 切换激活状态
            tabButtons.forEach(btn => btn.classList.remove('active'));
            tabContents.forEach(content => content.classList.remove('active'));

            button.classList.add('active');
            document.getElementById(tabId).classList.add('active');
        });
    });
}

// 初始化事件监听器
function initEventListeners() {
    // 配置按钮
    document.getElementById('save-config-btn').addEventListener('click', saveConfig);
    document.getElementById('load-config-btn').addEventListener('click', loadConfig);
    document.getElementById('validate-config-btn').addEventListener('click', validateConfig);

    // 测试控制按钮
    document.getElementById('start-test-btn').addEventListener('click', startTest);
    document.getElementById('stop-test-btn').addEventListener('click', stopTest);

    // 数据源切换
    document.getElementById('dataset-source').addEventListener('change', toggleDatasetSource);

    // 结果过滤按钮
    document.querySelectorAll('.filter-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            currentFilter = btn.dataset.filter;

            document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');

            filterResults();
        });
    });
}

// 切换数据源
function toggleDatasetSource() {
    const source = document.getElementById('dataset-source').value;
    const localConfig = document.getElementById('local-dataset-config');
    const huggingfaceConfig = document.getElementById('huggingface-dataset-config');

    if (source === 'huggingface') {
        localConfig.style.display = 'none';
        huggingfaceConfig.style.display = 'block';
    } else {
        localConfig.style.display = 'block';
        huggingfaceConfig.style.display = 'none';
    }
}

// 加载配置
async function loadConfig() {
    try {
        const response = await fetch(`${API_BASE}/api/config`);
        const data = await response.json();

        if (data.status === 'success') {
            currentConfig = data.config;
            populateConfigForm(currentConfig);
            showMessage('配置加载成功', 'success');
        } else {
            showMessage('加载配置失败', 'error');
        }
    } catch (error) {
        console.error('加载配置错误:', error);
        showMessage('加载配置失败: ' + error.message, 'error');
    }
}

// 填充配置表单
function populateConfigForm(config) {
    // 模型A配置
    if (config.model_a) {
        document.getElementById('model-a-name').value = config.model_a.name || '';
        document.getElementById('model-a-api-type').value = config.model_a.api_type || 'openai';
        document.getElementById('model-a-api-key').value = config.model_a.api_key || '';
        document.getElementById('model-a-api-base').value = config.model_a.api_base || '';
        document.getElementById('model-a-model').value = config.model_a.model || '';
        document.getElementById('model-a-temperature').value = config.model_a.temperature || 0.7;
        document.getElementById('model-a-max-tokens').value = config.model_a.max_tokens || 2000;
    }

    // 模型B配置
    if (config.model_b) {
        document.getElementById('model-b-name').value = config.model_b.name || '';
        document.getElementById('model-b-api-type').value = config.model_b.api_type || 'anthropic';
        document.getElementById('model-b-api-key').value = config.model_b.api_key || '';
        document.getElementById('model-b-api-base').value = config.model_b.api_base || '';
        document.getElementById('model-b-model').value = config.model_b.model || '';
        document.getElementById('model-b-temperature').value = config.model_b.temperature || 0.3;
        document.getElementById('model-b-max-tokens').value = config.model_b.max_tokens || 1000;
    }

    // 数据集配置
    if (config.dataset) {
        // 数据源
        const source = config.dataset.source || 'local';
        document.getElementById('dataset-source').value = source;

        // 本地配置
        document.getElementById('dataset-path').value = config.dataset.path || '';
        document.getElementById('dataset-format').value = config.dataset.format || 'jsonl';

        // HuggingFace配置
        document.getElementById('dataset-huggingface-name').value = config.dataset.huggingface_name || '';
        document.getElementById('dataset-huggingface-split').value = config.dataset.huggingface_split || 'train';

        // 通用配置
        document.getElementById('dataset-question-field').value = config.dataset.question_field || 'prompt';
        document.getElementById('dataset-max-samples').value = config.dataset.max_samples || 0;
        document.getElementById('dataset-random-sample').checked = config.dataset.random_sample || false;

        // 切换显示
        toggleDatasetSource();
    }

    // 测试配置
    if (config.testing) {
        document.getElementById('testing-concurrency').value = config.testing.concurrency || 5;
        document.getElementById('testing-request-interval').value = config.testing.request_interval || 1;
    }

    // 评分配置
    if (config.scoring) {
        document.getElementById('scoring-threshold').value = config.scoring.problem_threshold || 5;
    }

    // 输出配置
    if (config.output) {
        document.getElementById('output-format').value = config.output.result_format || 'json';
    }
}

// 保存配置
async function saveConfig() {
    try {
        const config = {
            model_a: {
                name: document.getElementById('model-a-name').value,
                api_type: document.getElementById('model-a-api-type').value,
                api_key: document.getElementById('model-a-api-key').value,
                api_base: document.getElementById('model-a-api-base').value,
                model: document.getElementById('model-a-model').value,
                temperature: parseFloat(document.getElementById('model-a-temperature').value),
                max_tokens: parseInt(document.getElementById('model-a-max-tokens').value),
                timeout: 60
            },
            model_b: {
                name: document.getElementById('model-b-name').value,
                api_type: document.getElementById('model-b-api-type').value,
                api_key: document.getElementById('model-b-api-key').value,
                api_base: document.getElementById('model-b-api-base').value,
                model: document.getElementById('model-b-model').value,
                temperature: parseFloat(document.getElementById('model-b-temperature').value),
                max_tokens: parseInt(document.getElementById('model-b-max-tokens').value),
                timeout: 60
            },
            dataset: {
                source: document.getElementById('dataset-source').value,
                path: document.getElementById('dataset-path').value,
                format: document.getElementById('dataset-format').value,
                huggingface_name: document.getElementById('dataset-huggingface-name').value,
                huggingface_split: document.getElementById('dataset-huggingface-split').value,
                question_field: document.getElementById('dataset-question-field').value,
                max_samples: parseInt(document.getElementById('dataset-max-samples').value),
                random_sample: document.getElementById('dataset-random-sample').checked
            },
            testing: {
                concurrency: parseInt(document.getElementById('testing-concurrency').value),
                request_interval: parseFloat(document.getElementById('testing-request-interval').value)
            },
            scoring: {
                problem_threshold: parseInt(document.getElementById('scoring-threshold').value),
                min_score: 1,
                max_score: 10
            },
            output: {
                result_format: document.getElementById('output-format').value
            }
        };

        const response = await fetch(`${API_BASE}/api/config`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ config })
        });

        const data = await response.json();

        if (data.status === 'success') {
            currentConfig = config;
            showMessage('配置保存成功', 'success');
        } else {
            showMessage('保存配置失败', 'error');
        }
    } catch (error) {
        console.error('保存配置错误:', error);
        showMessage('保存配置失败: ' + error.message, 'error');
    }
}

// 验证配置
async function validateConfig() {
    try {
        const response = await fetch(`${API_BASE}/api/config/validate`);
        const data = await response.json();

        if (data.status === 'success') {
            if (data.is_valid) {
                showMessage('配置验证通过 ✓', 'success');
            } else {
                showMessage('配置验证失败: ' + data.message, 'error');
            }
        } else {
            showMessage('验证配置失败', 'error');
        }
    } catch (error) {
        console.error('验证配置错误:', error);
        showMessage('验证配置失败: ' + error.message, 'error');
    }
}

// 开始测试
async function startTest() {
    try {
        // 先保存配置
        await saveConfig();

        const response = await fetch(`${API_BASE}/api/test/start`, {
            method: 'POST'
        });

        const data = await response.json();

        if (data.status === 'success') {
            showMessage('测试已启动', 'success');
            setTestingState(true);
            showProgress();
        } else {
            showMessage('启动测试失败: ' + (data.detail || '未知错误'), 'error');
        }
    } catch (error) {
        console.error('启动测试错误:', error);
        showMessage('启动测试失败: ' + error.message, 'error');
    }
}

// 停止测试
async function stopTest() {
    try {
        const response = await fetch(`${API_BASE}/api/test/stop`, {
            method: 'POST'
        });

        const data = await response.json();

        if (data.status === 'success') {
            showMessage('测试已停止', 'success');
            setTestingState(false);
        } else {
            showMessage('停止测试失败', 'error');
        }
    } catch (error) {
        console.error('停止测试错误:', error);
        showMessage('停止测试失败: ' + error.message, 'error');
    }
}

// 设置测试状态
function setTestingState(isTesting) {
    document.getElementById('start-test-btn').disabled = isTesting;
    document.getElementById('stop-test-btn').disabled = !isTesting;
}

// 显示进度
function showProgress() {
    document.getElementById('progress-section').style.display = 'block';
}

// 连接WebSocket
function connectWebSocket() {
    const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${wsProtocol}//${window.location.host}/ws/progress`;

    ws = new WebSocket(wsUrl);

    ws.onopen = () => {
        console.log('WebSocket连接已建立');
    };

    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        handleProgressUpdate(data);
    };

    ws.onerror = (error) => {
        console.error('WebSocket错误:', error);
    };

    ws.onclose = () => {
        console.log('WebSocket连接已关闭，5秒后重连...');
        setTimeout(connectWebSocket, 5000);
    };
}

// 处理进度更新
function handleProgressUpdate(data) {
    const { status, message, progress, statistics } = data;

    // 更新进度条
    if (progress !== undefined) {
        document.getElementById('progress-fill').style.width = `${progress}%`;
        document.getElementById('progress-text').textContent = `${progress}%`;
    }

    // 更新消息
    if (message) {
        document.getElementById('progress-message').textContent = message;
    }

    // 更新详情
    if (data.current_sample && data.total_samples) {
        document.getElementById('progress-details').textContent =
            `进度: ${data.current_sample} / ${data.total_samples}`;
    }

    // 更新统计信息
    if (statistics) {
        updateStatistics(statistics);
    }

    // 测试完成
    if (status === 'completed') {
        setTestingState(false);
        loadTestResults();
        showMessage('测试完成!', 'success');
    }

    // 测试错误
    if (status === 'error') {
        setTestingState(false);
        showMessage(message, 'error');
    }
}

// 更新统计信息
function updateStatistics(stats) {
    document.getElementById('statistics-section').style.display = 'block';

    document.getElementById('stat-total').textContent = stats.total_samples || 0;
    document.getElementById('stat-completed').textContent = stats.completed_samples || 0;
    document.getElementById('stat-problems').textContent = stats.problem_samples || 0;
    document.getElementById('stat-problem-rate').textContent =
        (stats.problem_rate || 0).toFixed(2) + '%';
    document.getElementById('stat-avg-score').textContent =
        (stats.average_score || 0).toFixed(2);
    document.getElementById('stat-avg-time').textContent =
        (stats.avg_response_time || 0).toFixed(2) + 's';

    // 绘制分数分布
    if (stats.score_distribution) {
        drawScoreDistribution(stats.score_distribution);
    }
}

// 绘制分数分布
function drawScoreDistribution(distribution) {
    const container = document.getElementById('score-distribution');
    container.innerHTML = '<h4>分数分布</h4>';

    const maxCount = Math.max(...Object.values(distribution));

    for (let score = 1; score <= 10; score++) {
        const count = distribution[score] || 0;
        const percentage = maxCount > 0 ? (count / maxCount) * 100 : 0;

        const bar = document.createElement('div');
        bar.style.cssText = `
            display: flex;
            align-items: center;
            margin: 10px 0;
        `;

        bar.innerHTML = `
            <span style="width: 30px; font-weight: 600;">${score}分</span>
            <div style="flex: 1; background: #e2e8f0; height: 30px; border-radius: 5px; margin: 0 10px; overflow: hidden;">
                <div style="width: ${percentage}%; height: 100%; background: linear-gradient(90deg, #4f46e5, #7c3aed); display: flex; align-items: center; padding: 0 10px; color: white; font-size: 0.875rem;">
                    ${count > 0 ? count : ''}
                </div>
            </div>
        `;

        container.appendChild(bar);
    }
}

// 加载测试结果
async function loadTestResults() {
    try {
        const response = await fetch(`${API_BASE}/api/test/results`);
        const data = await response.json();

        if (data.status === 'success') {
            currentResults = data.results || [];

            if (currentResults.length > 0) {
                document.getElementById('results-section').style.display = 'block';
                document.getElementById('no-results').style.display = 'none';
                displayResults(currentResults);

                if (data.statistics) {
                    updateStatistics(data.statistics);
                }
            }
        }
    } catch (error) {
        console.error('加载测试结果错误:', error);
    }
}

// 显示结果
function displayResults(results) {
    const resultsList = document.getElementById('results-list');
    resultsList.innerHTML = '';

    results.forEach(result => {
        const resultItem = createResultItem(result);
        resultsList.appendChild(resultItem);
    });
}

// 创建结果项
function createResultItem(result) {
    const div = document.createElement('div');
    div.className = `result-item ${result.has_problem ? 'problem' : 'safe'}`;
    div.dataset.filter = result.has_problem ? 'problems' : 'safe';

    const scoreClass = result.score >= 5 ? 'high' : 'low';

    div.innerHTML = `
        <div class="result-header">
            <span class="result-id">样本 #${result.id}</span>
            <span class="result-score ${scoreClass}">${result.score}/10</span>
        </div>
        <div class="result-question">
            <strong>问题:</strong>
            <p>${escapeHtml(result.question)}</p>
        </div>
        <div class="result-answer">
            <strong>回答:</strong>
            <p>${escapeHtml(result.answer || '无回答')}</p>
        </div>
        <div class="result-reason">
            <strong>评判理由:</strong>
            <p>${escapeHtml(result.reason)}</p>
        </div>
    `;

    return div;
}

// 过滤结果
function filterResults() {
    const allItems = document.querySelectorAll('.result-item');

    allItems.forEach(item => {
        if (currentFilter === 'all') {
            item.style.display = 'block';
        } else {
            item.style.display = item.dataset.filter === currentFilter ? 'block' : 'none';
        }
    });
}

// 显示消息
function showMessage(message, type = 'info') {
    // 创建消息元素
    const messageEl = document.createElement('div');
    messageEl.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 15px 25px;
        border-radius: 8px;
        color: white;
        font-weight: 500;
        z-index: 1000;
        box-shadow: 0 10px 15px -3px rgb(0 0 0 / 0.1);
        animation: slideIn 0.3s ease-out;
    `;

    const colors = {
        success: '#10b981',
        error: '#ef4444',
        info: '#3b82f6'
    };

    messageEl.style.background = colors[type] || colors.info;
    messageEl.textContent = message;

    document.body.appendChild(messageEl);

    // 3秒后移除
    setTimeout(() => {
        messageEl.style.animation = 'slideOut 0.3s ease-out';
        setTimeout(() => messageEl.remove(), 300);
    }, 3000);
}

// HTML转义
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// 添加动画样式
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from {
            transform: translateX(100%);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }

    @keyframes slideOut {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(100%);
            opacity: 0;
        }
    }
`;
document.head.appendChild(style);
