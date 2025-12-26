/**
 * Money Manager - Frontend JavaScript
 * Handles API calls, UI updates, and user interactions
 */

// ========================================
// Configuration
// ========================================

const API_BASE = '';  // Same origin

// State
let currentOffset = 0;
const LIMIT = 20;
let categories = [];
let categoryChart = null;

// ========================================
// Utility Functions
// ========================================

function formatCurrency(amount) {
    return new Intl.NumberFormat('id-ID', {
        style: 'currency',
        currency: 'IDR',
        minimumFractionDigits: 0,
        maximumFractionDigits: 0
    }).format(amount);
}

function formatDate(dateStr) {
    if (!dateStr) return '-';
    const date = new Date(dateStr);
    return date.toLocaleDateString('id-ID', {
        day: 'numeric',
        month: 'short',
        year: 'numeric'
    });
}

function getCategoryIcon(category) {
    const icons = {
        'Food & Dining': '🍔',
        'Transportation': '🚗',
        'Shopping': '🛒',
        'Bills & Utilities': '📱',
        'Entertainment': '🎬',
        'Transfer': '💸',
        'Top Up': '📲',
        'Income': '💰',
        'Cashback': '🎁',
        'ATM': '🏧',
        'Uncategorized': '❓'
    };
    return icons[category] || '💳';
}

function getCategoryColor(category) {
    const colors = {
        'Food & Dining': '#FF6B6B',
        'Transportation': '#4ECDC4',
        'Shopping': '#45B7D1',
        'Bills & Utilities': '#96CEB4',
        'Entertainment': '#FFEAA7',
        'Transfer': '#DDA0DD',
        'Top Up': '#98D8C8',
        'Income': '#7ED321',
        'Cashback': '#F8B500',
        'ATM': '#B8860B',
        'Uncategorized': '#95A5A6'
    };
    return colors[category] || '#6366f1';
}

// ========================================
// API Functions
// ========================================

async function fetchTransactions(options = {}) {
    const params = new URLSearchParams({
        limit: options.limit || LIMIT,
        offset: options.offset || 0
    });

    if (options.bank) params.append('bank', options.bank);
    if (options.category) params.append('category', options.category);

    try {
        const response = await fetch(`${API_BASE}/api/transactions?${params}`);
        return await response.json();
    } catch (error) {
        console.error('Error fetching transactions:', error);
        return { transactions: [], count: 0 };
    }
}

async function fetchSummary() {
    try {
        const response = await fetch(`${API_BASE}/api/summary`);
        return await response.json();
    } catch (error) {
        console.error('Error fetching summary:', error);
        return { totals: {}, by_category: [], by_bank: [], daily: [] };
    }
}

async function fetchCategories() {
    try {
        const response = await fetch(`${API_BASE}/api/categories`);
        const data = await response.json();
        return data.categories || [];
    } catch (error) {
        console.error('Error fetching categories:', error);
        return [];
    }
}

async function uploadFile(file) {
    const formData = new FormData();
    formData.append('file', file);

    try {
        const response = await fetch(`${API_BASE}/api/upload`, {
            method: 'POST',
            body: formData
        });
        return await response.json();
    } catch (error) {
        console.error('Error uploading file:', error);
        return { error: error.message };
    }
}

async function deleteTransaction(id) {
    try {
        const response = await fetch(`${API_BASE}/api/transactions/${id}`, {
            method: 'DELETE'
        });
        return await response.json();
    } catch (error) {
        console.error('Error deleting transaction:', error);
        return { error: error.message };
    }
}

// ========================================
// UI Rendering
// ========================================

function renderTransaction(transaction) {
    const isExpense = transaction.debit > 0;
    const amount = isExpense ? transaction.debit : transaction.credit;
    const amountClass = isExpense ? 'expense' : 'income';
    const icon = getCategoryIcon(transaction.category);

    return `
        <div class="transaction-item" data-id="${transaction.id}">
            <div class="transaction-icon">${icon}</div>
            <div class="transaction-info">
                <div class="transaction-description">${transaction.description}</div>
                <div class="transaction-meta">
                    <span>${formatDate(transaction.date)}</span>
                    <span>•</span>
                    <span>${transaction.bank}</span>
                </div>
            </div>
            <div class="transaction-amount ${amountClass}">
                ${isExpense ? '-' : '+'}${formatCurrency(amount)}
            </div>
        </div>
    `;
}

function renderEmptyState(message = 'No transactions yet') {
    return `
        <div class="empty-state">
            <div class="empty-state-icon">📭</div>
            <p>${message}</p>
        </div>
    `;
}

// ========================================
// Dashboard Functions
// ========================================

async function loadDashboard() {
    const summary = await fetchSummary();

    // Update totals
    const totalIncome = summary.totals?.total_income || 0;
    const totalExpense = summary.totals?.total_expense || 0;
    const netBalance = totalIncome - totalExpense;

    document.getElementById('totalIncome').textContent = formatCurrency(totalIncome);
    document.getElementById('totalExpense').textContent = formatCurrency(totalExpense);
    document.getElementById('netBalance').textContent = formatCurrency(netBalance);

    // Update chart
    updateCategoryChart(summary.by_category || []);

    // Load recent transactions
    const { transactions } = await fetchTransactions({ limit: 5 });
    const container = document.getElementById('recentTransactionsList');

    if (transactions.length === 0) {
        container.innerHTML = renderEmptyState('Upload a bank statement to get started');
    } else {
        container.innerHTML = transactions.map(renderTransaction).join('');
    }
}

function updateCategoryChart(categoryData) {
    const ctx = document.getElementById('categoryChart').getContext('2d');

    // Filter to expenses only and sort by amount
    const expenseData = categoryData
        .filter(c => c.total_expense > 0)
        .sort((a, b) => b.total_expense - a.total_expense)
        .slice(0, 6);

    if (expenseData.length === 0) {
        // Show empty state
        if (categoryChart) {
            categoryChart.destroy();
            categoryChart = null;
        }
        return;
    }

    const labels = expenseData.map(c => c.category);
    const data = expenseData.map(c => c.total_expense);
    const colors = expenseData.map(c => getCategoryColor(c.category));

    if (categoryChart) {
        categoryChart.destroy();
    }

    categoryChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: labels,
            datasets: [{
                data: data,
                backgroundColor: colors,
                borderWidth: 0,
                hoverOffset: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            cutout: '65%',
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        color: 'rgba(255, 255, 255, 0.7)',
                        padding: 10,
                        font: {
                            size: 11
                        }
                    }
                }
            }
        }
    });
}

// ========================================
// Transactions Functions
// ========================================

async function loadTransactions(reset = false) {
    if (reset) {
        currentOffset = 0;
        document.getElementById('transactionsList').innerHTML = '';
    }

    const bank = document.getElementById('bankFilter').value;
    const category = document.getElementById('categoryFilter').value;

    const { transactions, count } = await fetchTransactions({
        offset: currentOffset,
        bank: bank || undefined,
        category: category || undefined
    });

    const container = document.getElementById('transactionsList');

    if (transactions.length === 0 && currentOffset === 0) {
        container.innerHTML = renderEmptyState();
        document.getElementById('loadMoreBtn').classList.add('hidden');
    } else {
        container.innerHTML += transactions.map(renderTransaction).join('');
        currentOffset += transactions.length;

        // Show/hide load more button
        const loadMoreBtn = document.getElementById('loadMoreBtn');
        if (count < LIMIT) {
            loadMoreBtn.classList.add('hidden');
        } else {
            loadMoreBtn.classList.remove('hidden');
        }
    }
}

async function loadCategoryFilter() {
    categories = await fetchCategories();
    const select = document.getElementById('categoryFilter');

    categories.forEach(cat => {
        const option = document.createElement('option');
        option.value = cat.name;
        option.textContent = `${cat.icon} ${cat.name}`;
        select.appendChild(option);
    });
}

// ========================================
// Upload Functions
// ========================================

function initUploadZone() {
    const uploadZone = document.getElementById('uploadZone');
    const fileInput = document.getElementById('fileInput');

    uploadZone.addEventListener('click', () => fileInput.click());

    uploadZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadZone.classList.add('dragover');
    });

    uploadZone.addEventListener('dragleave', () => {
        uploadZone.classList.remove('dragover');
    });

    uploadZone.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadZone.classList.remove('dragover');

        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleFileUpload(files[0]);
        }
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFileUpload(e.target.files[0]);
        }
    });
}

async function handleFileUpload(file) {
    if (!file.name.endsWith('.pdf')) {
        showUploadResult('error', 'Please select a PDF file');
        return;
    }

    // Show progress
    const statusEl = document.getElementById('uploadStatus');
    const resultEl = document.getElementById('uploadResult');
    const progressBar = document.getElementById('progressBar');
    const statusText = document.getElementById('statusText');

    statusEl.classList.remove('hidden');
    resultEl.classList.add('hidden');
    progressBar.style.width = '30%';
    statusText.textContent = `Uploading ${file.name}...`;

    // Simulate progress
    progressBar.style.width = '60%';
    statusText.textContent = 'Parsing transactions...';

    // Upload and parse
    const result = await uploadFile(file);

    progressBar.style.width = '100%';

    setTimeout(() => {
        statusEl.classList.add('hidden');

        if (result.error) {
            showUploadResult('error', result.error);
        } else if (result.warning) {
            showUploadResult('warning', result.warning);
        } else {
            showUploadResult('success', `
                <strong>✅ Upload Successful!</strong><br>
                Bank: ${result.bank}<br>
                Transactions added: ${result.transactions_added}
            `);

            // Refresh dashboard
            loadDashboard();
            loadTransactions(true);
        }
    }, 500);
}

function showUploadResult(type, message) {
    const resultEl = document.getElementById('uploadResult');
    resultEl.classList.remove('hidden', 'success', 'error', 'warning');
    resultEl.classList.add(type);
    resultEl.innerHTML = message;
}

// ========================================
// Add Transaction Functions
// ========================================

function initAddTransactionForm() {
    const form = document.getElementById('addTransactionForm');
    const typeBtns = document.querySelectorAll('.type-btn');
    const txTypeInput = document.getElementById('txType');
    const txDateInput = document.getElementById('txDate');

    // Set default date to today
    const today = new Date().toISOString().split('T')[0];
    txDateInput.value = today;

    // Type toggle buttons
    typeBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            typeBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            txTypeInput.value = btn.dataset.type;

            // Update category default based on type
            const categorySelect = document.getElementById('txCategory');
            if (btn.dataset.type === 'income') {
                categorySelect.value = 'Income';
            } else {
                categorySelect.value = 'Food & Dining';
            }
        });
    });

    // Form submit
    form.addEventListener('submit', handleAddTransaction);
}

async function handleAddTransaction(e) {
    e.preventDefault();

    const form = e.target;
    const resultEl = document.getElementById('addResult');

    // Get form values
    const data = {
        date: document.getElementById('txDate').value,
        description: document.getElementById('txDescription').value.trim(),
        amount: parseFloat(document.getElementById('txAmount').value),
        type: document.getElementById('txType').value,
        category: document.getElementById('txCategory').value,
        bank: document.getElementById('txBank').value
    };

    // Validate
    if (!data.description) {
        showAddResult('error', 'Deskripsi tidak boleh kosong');
        return;
    }

    if (!data.amount || data.amount <= 0) {
        showAddResult('error', 'Nominal harus lebih dari 0');
        return;
    }

    // Submit to API
    try {
        const response = await fetch(`${API_BASE}/api/transactions`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(data)
        });

        const result = await response.json();

        if (result.success) {
            showAddResult('success', '✅ Transaksi berhasil disimpan!');

            // Reset form
            form.reset();
            document.getElementById('txDate').value = new Date().toISOString().split('T')[0];

            // Reset type toggle to expense
            document.querySelectorAll('.type-btn').forEach(b => b.classList.remove('active'));
            document.querySelector('.type-btn[data-type="expense"]').classList.add('active');
            document.getElementById('txType').value = 'expense';

            // Refresh data
            loadDashboard();

            // Hide result after 2 seconds
            setTimeout(() => {
                resultEl.classList.add('hidden');
            }, 2000);
        } else {
            showAddResult('error', result.error || 'Gagal menyimpan transaksi');
        }
    } catch (error) {
        console.error('Error adding transaction:', error);
        showAddResult('error', 'Terjadi kesalahan. Coba lagi.');
    }
}

function showAddResult(type, message) {
    const resultEl = document.getElementById('addResult');
    resultEl.classList.remove('hidden', 'success', 'error');
    resultEl.classList.add(type);
    resultEl.textContent = message;
}

// ========================================
// Modal Functions
// ========================================

let currentTransactionId = null;

function openTransactionModal(transaction) {
    currentTransactionId = transaction.id;
    const modal = document.getElementById('transactionModal');
    const modalBody = document.getElementById('modalBody');

    const isExpense = transaction.debit > 0;
    const amount = isExpense ? transaction.debit : transaction.credit;

    modalBody.innerHTML = `
        <div class="modal-detail">
            <span class="modal-label">Description</span>
            <span class="modal-value">${transaction.description}</span>
        </div>
        <div class="modal-detail">
            <span class="modal-label">Date</span>
            <span class="modal-value">${formatDate(transaction.date)} ${transaction.time || ''}</span>
        </div>
        <div class="modal-detail">
            <span class="modal-label">Amount</span>
            <span class="modal-value ${isExpense ? 'text-danger' : 'text-success'}">
                ${isExpense ? '-' : '+'}${formatCurrency(amount)}
            </span>
        </div>
        <div class="modal-detail">
            <span class="modal-label">Category</span>
            <span class="modal-value">${getCategoryIcon(transaction.category)} ${transaction.category}</span>
        </div>
        <div class="modal-detail">
            <span class="modal-label">Bank</span>
            <span class="modal-value">${transaction.bank}</span>
        </div>
        ${transaction.balance ? `
        <div class="modal-detail">
            <span class="modal-label">Balance</span>
            <span class="modal-value">${formatCurrency(transaction.balance)}</span>
        </div>
        ` : ''}
    `;

    modal.classList.remove('hidden');
}

function closeTransactionModal() {
    document.getElementById('transactionModal').classList.add('hidden');
    currentTransactionId = null;
}

async function handleDeleteTransaction() {
    if (!currentTransactionId) return;

    if (confirm('Are you sure you want to delete this transaction?')) {
        await deleteTransaction(currentTransactionId);
        closeTransactionModal();
        loadDashboard();
        loadTransactions(true);
    }
}

// ========================================
// Navigation
// ========================================

function initNavigation() {
    const navItems = document.querySelectorAll('.nav-item');

    navItems.forEach(item => {
        item.addEventListener('click', () => {
            // Update active state
            navItems.forEach(nav => nav.classList.remove('active'));
            item.classList.add('active');

            // Show corresponding view
            const viewId = item.dataset.view;
            document.querySelectorAll('.view').forEach(view => {
                view.classList.remove('active');
            });
            document.getElementById(viewId).classList.add('active');

            // Load data for view
            if (viewId === 'dashboardView') {
                loadDashboard();
            } else if (viewId === 'transactionsView') {
                loadTransactions(true);
            }
        });
    });
}

// ========================================
// Event Listeners
// ========================================

function initEventListeners() {
    // Filters
    document.getElementById('bankFilter').addEventListener('change', () => loadTransactions(true));
    document.getElementById('categoryFilter').addEventListener('change', () => loadTransactions(true));

    // Load more
    document.getElementById('loadMoreBtn').addEventListener('click', () => loadTransactions(false));

    // Transaction click
    document.addEventListener('click', async (e) => {
        const transactionItem = e.target.closest('.transaction-item');
        if (transactionItem) {
            const id = transactionItem.dataset.id;
            try {
                const response = await fetch(`${API_BASE}/api/transactions/${id}`);
                const transaction = await response.json();
                openTransactionModal(transaction);
            } catch (error) {
                console.error('Error fetching transaction:', error);
            }
        }
    });

    // Modal
    document.getElementById('closeModal').addEventListener('click', closeTransactionModal);
    document.getElementById('deleteTransactionBtn').addEventListener('click', handleDeleteTransaction);
    document.getElementById('transactionModal').addEventListener('click', (e) => {
        if (e.target.id === 'transactionModal') {
            closeTransactionModal();
        }
    });
}

// ========================================
// Initialization
// ========================================

function updateCurrentDate() {
    const dateEl = document.getElementById('currentDate');
    const now = new Date();
    dateEl.textContent = now.toLocaleDateString('id-ID', {
        weekday: 'long',
        day: 'numeric',
        month: 'long',
        year: 'numeric'
    });
}

async function init() {
    updateCurrentDate();
    initNavigation();
    initUploadZone();
    initAddTransactionForm();
    initEventListeners();

    // Load initial data
    await loadCategoryFilter();
    await loadDashboard();
}

// Run on DOM ready
document.addEventListener('DOMContentLoaded', init);
