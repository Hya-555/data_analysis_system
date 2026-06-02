/**
 * Machine learning page: K-Means and Linear Regression.
 */

// ===== K-Means =====

document.addEventListener('DOMContentLoaded', () => {
    // K slider
    const kSlider = document.getElementById('kmeansK');
    const kValue = document.getElementById('kmeansKValue');
    if (kSlider && kValue) {
        kSlider.addEventListener('input', () => { kValue.textContent = kSlider.value; });
    }

    // Max K slider
    const maxKSlider = document.getElementById('kmeansMaxK');
    const maxKValue = document.getElementById('kmeansMaxKValue');
    if (maxKSlider && maxKValue) {
        maxKSlider.addEventListener('input', () => { maxKValue.textContent = maxKSlider.value; });
    }

    // Test size slider
    const tsSlider = document.getElementById('lrTestSize');
    if (tsSlider) {
        tsSlider.addEventListener('input', () => {
            const testPct = Math.round(parseFloat(tsSlider.value) * 100);
            document.getElementById('lrTestPct').textContent = testPct;
            document.getElementById('lrTrainPct').textContent = 100 - testPct;
        });
    }
});

async function runKMeans() {
    const btn = document.getElementById('runKMeansBtn');
    const resultDiv = document.getElementById('kmeansResult');
    const errorDiv = document.getElementById('kmeansError');

    const featureSelect = document.getElementById('kmeansFeatureCols');
    const columns = Array.from(featureSelect.selectedOptions).map(o => o.value);

    if (columns.length < 2) {
        errorDiv.textContent = '请至少选择2个特征列';
        errorDiv.classList.remove('d-none');
        return;
    }

    const k = parseInt(document.getElementById('kmeansK').value);
    const maxK = parseInt(document.getElementById('kmeansMaxK').value);

    setLoading(btn, '分析中...');
    errorDiv.classList.add('d-none');
    resultDiv.innerHTML = '';

    try {
        const resp = await fetchJSON('/ml/api/kmeans', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ columns, k, max_k: maxK }),
        });

        if (!resp.success) {
            errorDiv.textContent = resp.error;
            errorDiv.classList.remove('d-none');
            return;
        }

        // Render results
        let html = '';

        // Elbow chart
        html += `<div class="ml-section">
            <h6><i class="bi bi-graph-up"></i> 手肘法分析</h6>
            <div id="elbowChart" style="min-height: 400px;"></div>
            <p class="mt-2"><strong>建议最优K值:</strong>
                <span class="badge bg-success fs-6">${resp.optimal_k_suggestion}</span>
                （当前选择 K=${k}）
            </p>
            <small class="text-muted">Inertia值: ${resp.inertia_values.map(v => v.toFixed(0)).join(', ')}</small>
        </div>`;

        // Cluster chart
        html += `<div class="ml-section">
            <h6><i class="bi bi-diagram-3"></i> 聚类可视化 (PCA降维)
            <small class="text-muted">
                PCA1: ${(resp.pca_variance_ratio[0]*100).toFixed(1)}%,
                PCA2: ${(resp.pca_variance_ratio[1]*100).toFixed(1)}%
            </small></h6>
            <div id="clusterChart" style="min-height: 400px;"></div>
        </div>`;

        // Stats table
        html += `<div class="ml-section">
            <h6><i class="bi bi-table"></i> 聚类统计</h6>
            <div class="table-responsive">
            <table class="table table-sm"><thead><tr>
                <th>聚类</th><th>数量</th><th>占比</th>`;

        // Add feature columns
        const clusterKeys = Object.keys(resp.cluster_stats);
        if (clusterKeys.length > 0) {
            const firstCluster = resp.cluster_stats[clusterKeys[0]];
            Object.keys(firstCluster).filter(k => k.endsWith('_mean')).forEach(k => {
                html += `<th>${k.replace('_mean', '')} (均值)</th>`;
            });
        }

        html += `</tr></thead><tbody>`;

        for (const [name, stats] of Object.entries(resp.cluster_stats)) {
            html += `<tr><td><strong>${name}</strong></td>
                <td>${stats.size}</td>
                <td>${stats.pct}%</td>`;
            Object.entries(stats).filter(([k]) => k.endsWith('_mean')).forEach(([, v]) => {
                html += `<td>${v}</td>`;
            });
            html += `</tr>`;
        }

        html += `</tbody></table></div>
            <small class="text-muted">模型迭代次数: ${resp.n_iter} 次</small>
        </div>`;

        resultDiv.innerHTML = html;

        // Render charts
        Plotly.newPlot('elbowChart', JSON.parse(resp.elbow_chart), {}, { responsive: true });
        Plotly.newPlot('clusterChart', JSON.parse(resp.cluster_chart), {}, { responsive: true });

    } catch (error) {
        errorDiv.textContent = error.message;
        errorDiv.classList.remove('d-none');
    } finally {
        resetLoading(btn);
    }
}

// ===== Linear Regression =====

async function runLinearRegression() {
    const btn = document.getElementById('runLRBtn');
    const resultDiv = document.getElementById('lrResult');
    const errorDiv = document.getElementById('lrError');

    const featureSelect = document.getElementById('lrFeatureCols');
    const featureCols = Array.from(featureSelect.selectedOptions).map(o => o.value);
    const targetCol = document.getElementById('lrTargetCol').value;
    const testSize = parseFloat(document.getElementById('lrTestSize').value);

    if (featureCols.length === 0) {
        errorDiv.textContent = '请至少选择一个特征列';
        errorDiv.classList.remove('d-none');
        return;
    }
    if (!targetCol) {
        errorDiv.textContent = '请选择目标变量';
        errorDiv.classList.remove('d-none');
        return;
    }
    if (featureCols.includes(targetCol)) {
        errorDiv.textContent = '目标变量不能同时作为特征列';
        errorDiv.classList.remove('d-none');
        return;
    }

    setLoading(btn, '训练中...');
    errorDiv.classList.add('d-none');
    resultDiv.innerHTML = '';

    try {
        const resp = await fetchJSON('/ml/api/linear-regression', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ feature_cols: featureCols, target_col: targetCol, test_size: testSize }),
        });

        if (!resp.success) {
            errorDiv.textContent = resp.error;
            errorDiv.classList.remove('d-none');
            return;
        }

        // Render results
        let html = '';

        // Metrics cards
        html += `<div class="row g-2 mb-3">`;
        const metrics = [
            { label: '训练集 R²', value: resp.train_r2, color: 'primary' },
            { label: '测试集 R²', value: resp.test_r2, color: 'success' },
            { label: 'MSE', value: resp.mse, color: 'warning' },
            { label: 'MAE', value: resp.mae, color: 'info' },
            { label: 'RMSE', value: resp.rmse, color: 'danger' },
        ];
        metrics.forEach(m => {
            html += `<div class="col-md">
                <div class="metric-card">
                    <div class="metric-value text-${m.color}">${m.value}</div>
                    <div class="metric-label">${m.label}</div>
                </div>
            </div>`;
        });
        html += `</div>`;

        // Coefficients
        html += `<div class="ml-section">
            <h6><i class="bi bi-list-ul"></i> 回归系数</h6>
            <p class="small">截距: <strong>${resp.intercept}</strong></p>
            <table class="table table-sm"><thead><tr>
                <th>特征</th><th>系数</th><th>影响方向</th>
            </tr></thead><tbody>`;
        resp.coefficients.forEach(c => {
            const direction = c.coefficient > 0 ? '正向 ↑' : '负向 ↓';
            const barClass = c.coefficient > 0 ? '' : 'negative';
            const barWidth = Math.min(Math.abs(c.coefficient) * 100, 100);
            html += `<tr>
                <td>${c.feature}</td>
                <td>${c.coefficient}</td>
                <td>
                    ${direction}
                    <div class="coef-bar ${barClass}" style="width: ${barWidth}%;"></div>
                </td>
            </tr>`;
        });
        html += `</tbody></table></div>`;

        // Charts
        html += `<div class="row">
            <div class="col-md-6">
                <div class="ml-section">
                    <h6>实际值 vs 预测值</h6>
                    <div id="avpChart" style="min-height: 350px;"></div>
                </div>
            </div>
            <div class="col-md-6">
                <div class="ml-section">
                    <h6>残差分布</h6>
                    <div id="residualsChart" style="min-height: 350px;"></div>
                </div>
            </div>
        </div>`;

        html += `<small class="text-muted">训练集: ${resp.train_size} 样本 / 测试集: ${resp.test_size} 样本</small>`;

        resultDiv.innerHTML = html;

        // Render charts
        Plotly.newPlot('avpChart', JSON.parse(resp.actual_vs_predicted_chart), {}, { responsive: true });
        Plotly.newPlot('residualsChart', JSON.parse(resp.residuals_chart), {}, { responsive: true });

    } catch (error) {
        errorDiv.textContent = error.message;
        errorDiv.classList.remove('d-none');
    } finally {
        resetLoading(btn);
    }
}
