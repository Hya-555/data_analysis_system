/**
 * Data preview page: paginated table loading.
 */

let currentPage = 1;
let totalPages = 1;
let perPage = 50;

function initPreview(summaryData) {
    // Set up per-page selector
    const perPageSelect = document.getElementById('perPageSelect');
    if (perPageSelect) {
        perPageSelect.addEventListener('change', () => {
            perPage = parseInt(perPageSelect.value);
            currentPage = 1;
            loadPage(currentPage);
        });
    }

    // Set up pagination buttons
    document.getElementById('prevBtn').addEventListener('click', () => {
        if (currentPage > 1) {
            currentPage--;
            loadPage(currentPage);
        }
    });
    document.getElementById('nextBtn').addEventListener('click', () => {
        if (currentPage < totalPages) {
            currentPage++;
            loadPage(currentPage);
        }
    });

    // Initial load
    loadPage(1);
}

async function loadPage(page) {
    const tableBody = document.getElementById('tableBody');
    const tableHeader = document.getElementById('tableHeader');
    const prevBtn = document.getElementById('prevBtn');
    const nextBtn = document.getElementById('nextBtn');
    const pageNum = document.getElementById('pageNum');
    const pageInfo = document.getElementById('pageInfo');

    tableBody.innerHTML = `<tr><td colspan="100" class="text-center py-4 text-muted">
        <div class="spinner-border spinner-border-sm"></div> 加载中...</td></tr>`;

    try {
        const data = await fetchJSON(
            `/preview/api/data?page=${page}&per_page=${perPage}`
        );

        if (!data.success) {
            tableBody.innerHTML = `<tr><td colspan="100" class="text-center text-danger py-3">
                ${data.error}</td></tr>`;
            return;
        }

        const result = data.data;
        currentPage = result.page;
        totalPages = result.total_pages;

        // Render header
        tableHeader.innerHTML = result.columns
            .map(col => `<th>${escapeHtml(col)}</th>`)
            .join('');

        // Render rows
        if (result.rows.length === 0) {
            tableBody.innerHTML = `<tr><td colspan="${result.columns.length}"
                class="text-center text-muted py-3">暂无数据</td></tr>`;
        } else {
            tableBody.innerHTML = result.rows
                .map(row => {
                    const cells = row.map(cell => {
                        const val = cell === null || cell === undefined ? '<em class="text-muted">NULL</em>' : escapeHtml(String(cell));
                        return `<td>${val}</td>`;
                    }).join('');
                    return `<tr>${cells}</tr>`;
                })
                .join('');
        }

        // Update pagination
        pageNum.textContent = `第 ${currentPage} 页 / 共 ${totalPages} 页`;
        pageInfo.textContent = `共 ${result.total_rows} 条数据`;
        prevBtn.disabled = currentPage <= 1;
        nextBtn.disabled = currentPage >= totalPages;

    } catch (error) {
        tableBody.innerHTML = `<tr><td colspan="100" class="text-center text-danger py-3">
            ${error.message}</td></tr>`;
    }
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
