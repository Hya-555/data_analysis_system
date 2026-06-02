/**
 * Main shared utilities for the data analysis system.
 */

// Auto-dismiss flash messages after 5 seconds
document.addEventListener('DOMContentLoaded', () => {
    const alerts = document.querySelectorAll('.alert-dismissible');
    alerts.forEach(alert => {
        setTimeout(() => {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });
});

/**
 * Format file size for display.
 */
function formatFileSize(bytes) {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(2) + ' MB';
}

/**
 * Show an error message in a target element.
 */
function showError(elementId, message) {
    const el = document.getElementById(elementId);
    if (el) {
        el.textContent = message;
        el.classList.remove('d-none');
    }
}

/**
 * Hide an error element.
 */
function hideError(elementId) {
    const el = document.getElementById(elementId);
    if (el) {
        el.classList.add('d-none');
    }
}

/**
 * Set a button to loading state.
 */
function setLoading(btn, text = '处理中...') {
    btn.disabled = true;
    btn.dataset.originalHtml = btn.innerHTML;
    btn.innerHTML = `<span class="spinner-border spinner-border-sm"></span> ${text}`;
}

/**
 * Reset a button from loading state.
 */
function resetLoading(btn) {
    btn.disabled = false;
    if (btn.dataset.originalHtml) {
        btn.innerHTML = btn.dataset.originalHtml;
    }
}

/**
 * Safely parse JSON from fetch response.
 */
async function fetchJSON(url, options = {}) {
    try {
        const response = await fetch(url, options);
        const data = await response.json();
        if (!response.ok && data.error) {
            throw new Error(data.error);
        }
        return data;
    } catch (error) {
        if (error.message && !error.message.includes('Failed to fetch')) {
            throw error;
        }
        throw new Error('网络请求失败，请检查连接');
    }
}
