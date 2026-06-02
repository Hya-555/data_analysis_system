/**
 * Export page: generate and download export files.
 */

document.addEventListener('DOMContentLoaded', () => {
    // Select all checkbox
    const selectAll = document.getElementById('selectAllCols');
    const colChecks = document.querySelectorAll('.col-check');
    if (selectAll && colChecks.length > 0) {
        selectAll.addEventListener('change', () => {
            colChecks.forEach(cb => { cb.checked = selectAll.checked; });
        });

        // Uncheck "select all" if any individual column is unchecked
        colChecks.forEach(cb => {
            cb.addEventListener('change', () => {
                const allChecked = Array.from(colChecks).every(c => c.checked);
                selectAll.checked = allChecked;
            });
        });
    }

    // Toggle encoding field for Excel (hidden) vs CSV
    const formatRadios = document.querySelectorAll('input[name="exportFormat"]');
    const encodingDiv = document.getElementById('encodingDiv');
    if (formatRadios && encodingDiv) {
        formatRadios.forEach(radio => {
            radio.addEventListener('change', () => {
                encodingDiv.style.display = radio.value === 'csv' ? '' : 'none';
            });
        });
    }
});

async function generateExport() {
    const btn = document.getElementById('generateExportBtn');
    const errorDiv = document.getElementById('exportError');
    const downloadCard = document.getElementById('downloadCard');

    const formatEl = document.querySelector('input[name="exportFormat"]:checked');
    const fileFormat = formatEl ? formatEl.value : 'csv';
    const encoding = document.getElementById('encodingSelect')?.value || 'utf-8';
    const includeIndex = document.getElementById('includeIndex')?.checked || false;

    const selectedCols = Array.from(
        document.querySelectorAll('.col-check:checked')
    ).map(cb => cb.value);

    // If all columns selected, send null to export all
    const totalCols = document.querySelectorAll('.col-check').length;
    const columns = selectedCols.length === totalCols ? null : selectedCols;

    if (columns && columns.length === 0) {
        errorDiv.textContent = '请至少选择一列';
        errorDiv.classList.remove('d-none');
        return;
    }

    setLoading(btn, '生成中...');
    errorDiv.classList.add('d-none');
    downloadCard.classList.add('d-none');

    try {
        const resp = await fetchJSON('/export/api/generate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                format: fileFormat,
                columns: columns,
                encoding: encoding,
                include_index: includeIndex,
            }),
        });

        if (!resp.success) {
            errorDiv.textContent = resp.error;
            errorDiv.classList.remove('d-none');
            return;
        }

        // Show download card
        document.getElementById('dlFileName').textContent = resp.filename;
        document.getElementById('dlFormat').textContent = resp.format.toUpperCase();
        document.getElementById('dlSize').textContent = resp.size_display;
        document.getElementById('dlLink').href = resp.download_url;
        downloadCard.classList.remove('d-none');

        // Auto-trigger download
        window.open(resp.download_url, '_blank');

    } catch (error) {
        errorDiv.textContent = error.message;
        errorDiv.classList.remove('d-none');
    } finally {
        resetLoading(btn);
    }
}
