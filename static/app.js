// StockLogic AI Frontend JavaScript

// Global variables
let vectorCount = 0;

// Initialize the application
document.addEventListener('DOMContentLoaded', function() {
    loadHealthStatus();
    setupEventListeners();
});

// Load health status and vector count
async function loadHealthStatus() {
    try {
        const response = await fetch('/health');
        const data = await response.json();
        
        if (data.status === 'healthy') {
            vectorCount = data.vector_index_count;
            document.getElementById('vectorCount').textContent = vectorCount;
        }
    } catch (error) {
        console.error('Error loading health status:', error);
        document.getElementById('vectorCount').textContent = 'Error';
    }
}

// Setup event listeners
function setupEventListeners() {
    // Ask form
    document.getElementById('askForm').addEventListener('submit', function(e) {
        e.preventDefault();
        askQuestion();
    });
    
    // ROP calculator
    document.getElementById('ropForm').addEventListener('submit', function(e) {
        e.preventDefault();
        calculateROP();
    });
    
    // EOQ calculator
    document.getElementById('eoqForm').addEventListener('submit', function(e) {
        e.preventDefault();
        calculateEOQ();
    });
    
    // Safety stock calculator
    document.getElementById('safetyForm').addEventListener('submit', function(e) {
        e.preventDefault();
        calculateSafetyStock();
    });
}

// Ask question
async function askQuestion() {
    const question = document.getElementById('question').value;
    
    if (!question.trim()) {
        alert('Please enter a question');
        return;
    }
    
    // Show loading
    showLoading();
    
    try {
        const response = await fetch('/ask', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                question: question,
                top_k: 5
            })
        });
        
        const data = await response.json();
        displayResults(data);
        
    } catch (error) {
        console.error('Error asking question:', error);
        showError('Error asking question: ' + error.message);
    } finally {
        hideLoading();
    }
}

// Search only
async function searchOnly() {
    const question = document.getElementById('question').value;
    
    if (!question.trim()) {
        alert('Please enter a search query');
        return;
    }
    
    // Show loading
    showLoading();
    
    try {
        const response = await fetch('/search', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                query: question,
                top_k: 10
            })
        });
        
        const data = await response.json();
        displaySearchResults(data);
        
    } catch (error) {
        console.error('Error searching:', error);
        showError('Error searching: ' + error.message);
    } finally {
        hideLoading();
    }
}

// Display results
function displayResults(data) {
    const resultsDiv = document.getElementById('results');
    const searchCard = document.getElementById('searchResultsCard');
    searchCard.style.display = 'none';
    
    let html = `
        <div class="mb-4">
            <h6 class="text-primary"><i class="fas fa-question-circle me-2"></i>Question</h6>
            <p class="mb-3">${data.question}</p>
        </div>
        
        <div class="mb-4">
            <h6 class="text-success"><i class="fas fa-lightbulb me-2"></i>Decision Summary</h6>
            <div class="alert alert-success">
                ${data.decision_summary}
            </div>
        </div>

        <div class="mb-4">
            <h6 class="text-primary"><i class="fas fa-chart-line me-2"></i>Confidence</h6>
            <div class="alert alert-primary">
                ${typeof data.confidence === 'number' ? data.confidence.toFixed(2) : '0.00'}%
            </div>
        </div>
        
        <div class="mb-4">
            <h6 class="text-info"><i class="fas fa-info-circle me-2"></i>Explanation</h6>
            <div class="alert alert-info">
                ${data.explanation}
            </div>
        </div>
        
        <div class="mb-4">
            <h6 class="text-warning"><i class="fas fa-shield-alt me-2"></i>Evidence & Sources</h6>
    `;
    
    if (data.evidence && data.evidence.length > 0) {
        data.evidence.forEach(evidence => {
            html += `
                <div class="evidence-item">
                    <div class="d-flex justify-content-between align-items-start mb-2">
                        <span class="badge bg-primary confidence-badge">Confidence: ${Number(evidence.confidence || 0).toFixed(2)}%</span>
                    </div>
                    <p class="mb-2">${evidence.rule}</p>
                    <small class="text-muted"><i class="fas fa-book me-1"></i>${evidence.source}</small>
                </div>
            `;
        });
    } else {
        html += '<p class="text-muted">No evidence found</p>';
    }
    
    html += '</div>';
    
    resultsDiv.innerHTML = html;
}

// Display search results
function displaySearchResults(data) {
    const resultsDiv = document.getElementById('results');
    const searchCard = document.getElementById('searchResultsCard');
    const searchResultsDiv = document.getElementById('searchResults');
    
    searchCard.style.display = 'block';
    
    // Clear main results
    resultsDiv.innerHTML = `
        <div class="text-center text-muted py-3">
            <i class="fas fa-search fa-2x mb-2"></i>
            <p>Search completed. See results below.</p>
        </div>
    `;
    
    let html = `<p class="mb-3"><strong>Found ${data.count} results for "${data.query}"</strong></p>`;
    
    if (data.results && data.results.length > 0) {
        data.results.forEach(result => {
            html += `
                <div class="card mb-3">
                    <div class="card-body">
                        <div class="d-flex justify-content-between align-items-start mb-2">
                            <span class="badge bg-info">Relevance: ${(result.relevance_score * 100).toFixed(0)}%</span>
                        </div>
                        <p class="card-text">${result.text.substring(0, 300)}...</p>
                        <div class="row text-muted small">
                            <div class="col-md-12"><strong>Source:</strong> ${result.metadata.source || 'N/A'}</div>
                        </div>
                    </div>
                </div>
            `;
        });
    } else {
        html += '<p class="text-muted">No results found</p>';
    }
    
    searchResultsDiv.innerHTML = html;
}

// Calculate ROP
async function calculateROP() {
    const demand = parseFloat(document.getElementById('ropDemand').value);
    const leadTime = parseFloat(document.getElementById('ropLeadTime').value);
    const safetyStock = parseFloat(document.getElementById('ropSafetyStock').value) || 0;
    const serviceLevel = parseFloat(document.getElementById('ropServiceLevel').value);
    const demandStdDev = document.getElementById('ropDemandStdDev').value ? parseFloat(document.getElementById('ropDemandStdDev').value) : null;
    const leadTimeStdDev = document.getElementById('ropLeadTimeStdDev').value ? parseFloat(document.getElementById('ropLeadTimeStdDev').value) : null;
    
    try {
        const response = await fetch('/calculate/rop', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                demand: demand,
                lead_time: leadTime,
                safety_stock: safetyStock,
                service_level: serviceLevel,
                demand_std_dev: demandStdDev,
                lead_time_std_dev: leadTimeStdDev
            })
        });
        
        const data = await response.json();
        displayCalculationResult(data);
        
    } catch (error) {
        console.error('Error calculating ROP:', error);
        showError('Error calculating ROP: ' + error.message);
    }
}

// Calculate EOQ
async function calculateEOQ() {
    const annualDemand = parseFloat(document.getElementById('eoqAnnualDemand').value);
    const orderCost = parseFloat(document.getElementById('eoqOrderCost').value);
    const holdingCost = parseFloat(document.getElementById('eoqHoldingCost').value);
    
    try {
        const response = await fetch('/calculate/eoq', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                annual_demand: annualDemand,
                order_cost: orderCost,
                holding_cost: holdingCost
            })
        });
        
        const data = await response.json();
        displayCalculationResult(data);
        
    } catch (error) {
        console.error('Error calculating EOQ:', error);
        showError('Error calculating EOQ: ' + error.message);
    }
}

// Calculate Safety Stock
async function calculateSafetyStock() {
    const demandStdDev = parseFloat(document.getElementById('safetyDemandStdDev').value);
    const leadTime = parseFloat(document.getElementById('safetyLeadTime').value);
    const serviceLevel = parseFloat(document.getElementById('safetyServiceLevel').value);
    const leadTimeStdDev = document.getElementById('safetyLeadTimeStdDev').value ? parseFloat(document.getElementById('safetyLeadTimeStdDev').value) : null;
    
    try {
        const response = await fetch('/calculate/safety_stock', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                demand_std_dev: demandStdDev,
                lead_time: leadTime,
                service_level: serviceLevel,
                lead_time_std_dev: leadTimeStdDev
            })
        });
        
        const data = await response.json();
        displayCalculationResult(data);
        
    } catch (error) {
        console.error('Error calculating safety stock:', error);
        showError('Error calculating safety stock: ' + error.message);
    }
}

// Display calculation result
function displayCalculationResult(data) {
    const resultDiv = document.getElementById('calcResult');
    const contentDiv = document.getElementById('calcResultContent');
    
    let html = `
        <div class="row">
            <div class="col-md-6">
                <strong>Calculation Type:</strong> ${data.calculation_type}<br>
                <strong>Result:</strong> <span class="fs-4 text-primary">${data.result}</span><br>
                <strong>Formula:</strong> <code>${data.formula}</code>
            </div>
            <div class="col-md-6">
                <strong>Explanation:</strong><br>
                ${data.explanation}
            </div>
        </div>
    `;
    
    contentDiv.innerHTML = html;
    resultDiv.style.display = 'block';
}

// Show loading state
function showLoading() {
    const spinners = document.querySelectorAll('.spinner-border');
    spinners.forEach(spinner => {
        spinner.style.display = 'inline-block';
    });
    
    const buttons = document.querySelectorAll('button');
    buttons.forEach(button => {
        button.disabled = true;
    });
}

// Hide loading state
function hideLoading() {
    const spinners = document.querySelectorAll('.spinner-border');
    spinners.forEach(spinner => {
        spinner.style.display = 'none';
    });
    
    const buttons = document.querySelectorAll('button');
    buttons.forEach(button => {
        button.disabled = false;
    });
}

// Show error message
function showError(message) {
    const resultsDiv = document.getElementById('results');
    resultsDiv.innerHTML = `
        <div class="alert alert-danger">
            <i class="fas fa-exclamation-triangle me-2"></i>
            <strong>Error:</strong> ${message}
        </div>
    `;
}

// Utility function to format numbers
function formatNumber(num) {
    return new Intl.NumberFormat('en-US', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    }).format(num);
}
