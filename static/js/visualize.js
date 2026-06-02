/**
 * Visualization page: chart type selection and Plotly rendering.
 */

let chartHistory = [];
let currentChartJson = null;

document.addEventListener('DOMContentLoaded', () => {
    // Populate dropdowns with column data from the template
    if (typeof allColumns !== 'undefined') {
        populateDropdowns(allColumns);
    }

    // Bins slider
    const binsRange = document.getElementById('binsRange');
    const binsValue = document.getElementById('binsValue');
    if (binsRange && binsValue) {
        binsRange.addEventListener('input', () => {
            binsValue.textContent = binsRange.value;
        });
    }

    // Clear chart type cards
    document.querySelectorAll('.chart-type-card').forEach(card => {
        card.addEventListener('click', function() {
            document.querySelectorAll('.chart-type-card').forEach(c => c.classList.remove('active'));
            this.classList.add('active');
            const chartType = this.dataset.type;
            document.getElementById('chartType').value = chartType;
            updateConfigPanel(chartType);
        });
    });

    // Initial config
    updateConfigPanel('bar');
});

function populateDropdowns(columns) {
    const allSelects = ['xColSelect', 'yColSelect'];
    const numericOnlySelects = ['yColSelect'];

    allSelects.forEach(selectId => {
        const select = document.getElementById(selectId);
        if (!select) return;

        const numericOnly = numericOnlySelects.includes(selectId);
        let options = '<option value="">-- 请选择 --</option>';

        columns
            .filter(c => !numericOnly || c.is_numeric)
            .forEach(c => {
                options += `<option value="${c.name}">${c.name} (${c.dtype})</option>`;
            });

        select.innerHTML = options;
    });

    // Group column select (box plot) - all columns, no filtering
    const groupSelect = document.getElementById('groupColSelect');
    if (groupSelect) {
        let options = '<option value="">-- 无分组 --</option>';
        columns.forEach(c => {
            options += `<option value="${c.name}">${c.name}</option>`;
        });
        groupSelect.innerHTML = options;
    }
}

function selectChartType(type) {
    document.getElementById('chartType').value = type;
    document.querySelectorAll('.chart-type-card').forEach(card => {
        card.classList.toggle('active', card.dataset.type === type);
    });
    updateConfigPanel(type);
}

function updateConfigPanel(chartType) {
    const xColDiv = document.getElementById('xColDiv');
    const xColLabel = document.getElementById('xColLabel');
    const yColDiv = document.getElementById('yColDiv');
    const yColLabel = document.getElementById('yColLabel');
    const binsDiv = document.getElementById('binsDiv');
    const groupColDiv = document.getElementById('groupColDiv');

    // Hide all optional sections
    [xColDiv, yColDiv, binsDiv, groupColDiv].forEach(div => {
        if (div) div.classList.add('d-none');
    });

    switch (chartType) {
        case 'bar':
            xColDiv.classList.remove('d-none');
            xColLabel.textContent = 'X轴（类别）';
            yColDiv.classList.remove('d-none');
            yColLabel.textContent = 'Y轴（数值）';
            break;
        case 'line':
            xColDiv.classList.remove('d-none');
            xColLabel.textContent = 'X轴（序列）';
            yColDiv.classList.remove('d-none');
            yColLabel.textContent = 'Y轴（数值）';
            break;
        case 'scatter':
            xColDiv.classList.remove('d-none');
            xColLabel.textContent = 'X轴';
            yColDiv.classList.remove('d-none');
            yColLabel.textContent = 'Y轴';
            break;
        case 'pie':
            xColDiv.classList.remove('d-none');
            xColLabel.textContent = '标签列';
            yColDiv.classList.remove('d-none');
            yColLabel.textContent = '数值列';
            break;
        case 'histogram':
            xColDiv.classList.remove('d-none');
            xColLabel.textContent = '选择列';
            binsDiv.classList.remove('d-none');
            break;
        case 'box':
            xColDiv.classList.remove('d-none');
            xColLabel.textContent = '选择列';
            groupColDiv.classList.remove('d-none');
            break;
    }
}

async function generateChart() {
    const btn = document.getElementById('generateBtn');
    const chartType = document.getElementById('chartType').value;
    const xCol = document.getElementById('xColSelect')?.value || '';
    const yCol = document.getElementById('yColSelect')?.value || '';
    const title = document.getElementById('chartTitle')?.value || '';

    // Basic validation
    if (['bar', 'line', 'scatter', 'pie', 'histogram', 'box'].includes(chartType) && !xCol) {
        showError('chartError', '请选择列');
        return;
    }
    if (['bar', 'line', 'scatter', 'pie'].includes(chartType) && !yCol) {
        showError('chartError', '请选择数值列');
        return;
    }

    setLoading(btn, '生成中...');
    hideError('chartError');

    const options = {};
    if (chartType === 'histogram') {
        options.bins = parseInt(document.getElementById('binsRange').value);
    }
    if (chartType === 'box') {
        options.group_col = document.getElementById('groupColSelect')?.value || null;
    }

    try {
        const resp = await fetchJSON('/visualize/api/generate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                chart_type: chartType,
                x_col: xCol,
                y_col: yCol,
                title: title,
                options: options,
            }),
        });

        if (!resp.success) {
            showError('chartError', resp.error);
            return;
        }

        currentChartJson = resp.chart_json;
        const chartData = JSON.parse(resp.chart_json);

        Plotly.newPlot('plotlyChart', chartData.data, chartData.layout, {
            responsive: true,
            displayModeBar: true,
            modeBarButtonsToRemove: ['lasso2d', 'select2d'],
        });

        document.getElementById('chartDisplayTitle').textContent = resp.title || '图表';
        document.getElementById('downloadPngBtn').classList.remove('d-none');

        // Add to history
        chartHistory.unshift({
            id: Date.now(),
            type: chartType,
            title: resp.title,
            chart_json: resp.chart_json,
        });
        if (chartHistory.length > 10) chartHistory.pop();
        renderChartHistory();

    } catch (error) {
        showError('chartError', error.message);
    } finally {
        resetLoading(btn);
    }
}

function renderChartHistory() {
    const container = document.getElementById('chartHistoryList');
    if (!container) return;

    if (chartHistory.length === 0) {
        container.innerHTML = '<p class="text-muted small text-center mb-0">尚未生成图表</p>';
        return;
    }

    container.innerHTML = chartHistory.map((item, i) => `
        <div class="chart-history-item p-2 border-bottom" style="cursor: pointer;"
             onclick="restoreChart(${i})">
            <small class="fw-bold">${item.title || item.type}</small>
            <span class="badge bg-secondary ms-1">${item.type}</span>
        </div>
    `).join('');
}

function restoreChart(index) {
    const item = chartHistory[index];
    if (!item) return;

    const chartData = JSON.parse(item.chart_json);
    Plotly.newPlot('plotlyChart', chartData.data, chartData.layout, {
        responsive: true,
        displayModeBar: true,
    });
    document.getElementById('chartDisplayTitle').textContent = item.title || '图表';
    currentChartJson = item.chart_json;
    document.getElementById('downloadPngBtn').classList.remove('d-none');
}

function downloadChart() {
    Plotly.downloadImage('plotlyChart', {
        format: 'png',
        width: 1200,
        height: 800,
        filename: 'chart',
    });
}
