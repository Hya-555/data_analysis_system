/**
 * Data cleaning page: missing values and outlier handling.
 */

// Store latest outlier detection result
let lastOutlierResult = null;

// ===== Missing Values =====

// Show/hide custom fill value input
document.addEventListener('DOMContentLoaded', () => {
    const methodRadios = document.querySelectorAll('.missing-method');
    const customDiv = document.getElementById('customValueDiv');
    if (methodRadios && customDiv) {
        methodRadios.forEach(radio => {
            radio.addEventListener('change', () => {
                customDiv.classList.toggle('d-none', radio.value !== 'custom');
            });
        });
    }

    // IQR/Z-Score parameter toggle
    const iqrRadio = document.getElementById('om_iqr');
    const zscoreRadio = document.getElementById('om_zscore');
    const iqrParams = document.getElementById('iqrParams');
    const zscoreParams = document.getElementById('zscoreParams');
    if (iqrRadio && zscoreRadio) {
        iqrRadio.addEventListener('change', () => {
            iqrParams.classList.remove('d-none');
            zscoreParams.classList.add('d-none');
        });
        zscoreRadio.addEventListener('change', () => {
            zscoreParams.classList.remove('d-none');
            iqrParams.classList.add('d-none');
        });
    }
});

function selectAllMissing() {
    document.querySelectorAll('.missing-col-check:not([disabled])').forEach(cb => cb.checked = true);
}

function deselectAllMissing() {
    document.querySelectorAll('.missing-col-check').forEach(cb => cb.checked = false);
}

async function applyMissing() {
    const btn = document.getElementById('applyMissingBtn');
    const resultDiv = document.getElementById('missingResult');
    const columns = Array.from(
        document.querySelectorAll('.missing-col-check:checked')
    ).map(cb => cb.value);

    if (columns.length === 0) {
        showError('missingResult', '请选择要处理的列');
        return;
    }

    const methodEl = document.querySelector('input[name="missingMethod"]:checked');
    const method = methodEl ? methodEl.value : 'drop';
    const fillValue = document.getElementById('customFillValue')?.value || '';

    setLoading(btn, '处理中...');
    hideError('missingResult');
    resultDiv.innerHTML = '';

    try {
        const resp = await fetchJSON('/cleaning/api/missing', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ columns, method, fill_value: fillValue }),
        });

        if (!resp.success) {
            showError('missingResult', resp.error);
            return;
        }

        // Show result
        const stats = resp.stats;
        let html = `<div class="alert alert-success">处理完成！</div>`;
        html += `<table class="table table-sm"><thead><tr>
            <th>操作</th><th>处理前</th><th>处理后</th>
        </tr></thead><tbody>`;
        for (const col of stats.columns) {
            html += `<tr><td>${col}</td>
                <td>${stats.before[col]} 个缺失</td>
                <td>${stats.after[col]} 个缺失</td></tr>`;
        }
        if (stats.rows_removed > 0) {
            html += `<tr class="table-warning"><td colspan="3">
                共删除 <strong>${stats.rows_removed}</strong> 行数据</td></tr>`;
        }
        html += `</tbody></table>`;
        resultDiv.innerHTML = html;

        // Refresh sidebar
        refreshSidebar(resp.null_summary);
        // Refresh history
        refreshHistory();

    } catch (error) {
        showError('missingResult', error.message);
    } finally {
        resetLoading(btn);
    }
}

// ===== Outliers =====

async function detectOutliers() {
    const btn = document.getElementById('detectOutliersBtn');
    const resultDiv = document.getElementById('outlierResult');
    const handleSection = document.getElementById('outlierHandleSection');
    const column = document.getElementById('outlierColumn').value;

    if (!column) {
        showError('outlierResult', '请选择要检测的列');
        return;
    }

    const methodEl = document.querySelector('input[name="outlierMethod"]:checked');
    const method = methodEl ? methodEl.value : 'iqr';
    const body = { column, method };

    if (method === 'zscore') {
        body.threshold = parseFloat(document.getElementById('zscoreThreshold').value);
    } else {
        body.multiplier = parseFloat(document.getElementById('iqrMultiplier').value);
    }

    setLoading(btn, '检测中...');
    hideError('outlierResult');
    resultDiv.innerHTML = '';
    handleSection.classList.add('d-none');

    try {
        const resp = await fetchJSON('/cleaning/api/outliers/detect', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        });

        if (!resp.success) {
            showError('outlierResult', resp.error);
            return;
        }

        const d = resp.data;
        lastOutlierResult = d;

        let html = `<div class="result-box">`;
        html += `<h6>检测结果</h6>`;
        html += `<p><strong>检测方法:</strong> ${d.method}</p>`;
        if (d.method === 'IQR') {
            html += `<p>Q1: ${d.q1} | Q3: ${d.q3} | IQR: ${d.iqr}</p>`;
            html += `<p>下界: ${d.lower_bound} | 上界: ${d.upper_bound}</p>`;
        } else {
            html += `<p>均值: ${d.mean} | 标准差: ${d.std}</p>`;
            html += `<p>阈值: ${d.threshold} 个标准差</p>`;
        }
        html += `<p><strong>异常值数量:</strong> ${d.outlier_count} 个 (${d.outlier_pct}%)</p>`;

        if (d.outlier_values.length > 0) {
            html += `<p class="small text-muted">异常值示例: ${d.outlier_values.slice(0, 10).join(', ')}</p>`;
        }
        html += `</div>`;
        resultDiv.innerHTML = html;

        if (d.outlier_count > 0) {
            handleSection.classList.remove('d-none');
        }

    } catch (error) {
        showError('outlierResult', error.message);
    } finally {
        resetLoading(btn);
    }
}

async function handleOutliers() {
    if (!lastOutlierResult || lastOutlierResult.outlier_count === 0) {
        showError('outlierResult', '没有可处理的异常值');
        return;
    }

    const actionEl = document.querySelector('input[name="outlierAction"]:checked');
    const action = actionEl ? actionEl.value : 'remove';

    try {
        const resp = await fetchJSON('/cleaning/api/outliers/handle', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                column: lastOutlierResult.column,
                indices: lastOutlierResult.outlier_indices,
                action: action,
            }),
        });

        if (!resp.success) {
            showError('outlierResult', resp.error);
            return;
        }

        const stats = resp.stats;
        const resultDiv = document.getElementById('outlierResult');
        resultDiv.innerHTML += `<div class="alert alert-success mt-2">
            处理完成！${stats.action}，处理了 ${stats.modified || stats.removed} 项。
            行数: ${stats.rows_before} → ${stats.rows_after}
        </div>`;

        document.getElementById('outlierHandleSection').classList.add('d-none');
        lastOutlierResult = null;

        // Refresh sidebar
        refreshSidebar(resp.null_summary);
        refreshHistory();

    } catch (error) {
        showError('outlierResult', error.message);
    }
}

// ===== Helpers =====

function refreshSidebar(nullSummary) {
    const list = document.getElementById('columnInfoList');
    if (!list || !nullSummary) return;

    list.innerHTML = nullSummary.map(item => `
        <div class="p-2 border-bottom column-info-item">
            <div class="d-flex justify-content-between align-items-center">
                <small class="fw-bold text-truncate" style="max-width: 60%;"
                      title="${item.column}">${item.column}</small>
                ${item.null_count > 0
                    ? `<span class="badge bg-warning text-dark">${item.null_count}</span>`
                    : '<span class="badge bg-success">0</span>'}
            </div>
            <small class="text-muted">${item.dtype}</small>
            ${item.null_pct > 0
                ? `<div class="progress mt-1" style="height: 3px;">
                    <div class="progress-bar bg-warning" style="width: ${item.null_pct}%;"></div>
                   </div>`
                : ''}
        </div>
    `).join('');
}

async function refreshHistory() {
    // Reload page to refresh history (simplest approach)
    // For production, could fetch history via API
    location.reload();
}
