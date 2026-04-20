let currentGeneration = 1;
let currentBestSeed = "";

// DOM Elements
const seedInput = document.getElementById('seed-input');
const evolveBtn = document.getElementById('evolve-btn');
const iterateBtn = document.getElementById('iterate-btn');
const statusContainer = document.getElementById('status-container');
const statusText = document.getElementById('status-text');
const progressBar = document.getElementById('progress-bar');
const resultsSection = document.getElementById('results-section');
const cardsContainer = document.getElementById('cards-container');
const generationCounter = document.getElementById('generation-counter');

evolveBtn.addEventListener('click', startEvolution);
iterateBtn.addEventListener('click', () => {
    seedInput.value = currentBestSeed;
    currentGeneration++;
    generationCounter.innerText = currentGeneration;
    window.scrollTo({ top: 0, behavior: 'smooth' });
    startEvolution();
});

function updateStatus(message, progress) {
    statusText.innerText = message;
    progressBar.style.width = `${progress}%`;
}

async function startEvolution() {
    const seed = seedInput.value.trim();
    if (!seed) {
        alert("Please enter an initial seed prompt.");
        return;
    }

    // UI State update
    evolveBtn.disabled = true;
    iterateBtn.classList.add('hidden');
    resultsSection.classList.add('hidden');
    cardsContainer.innerHTML = '';
    statusContainer.classList.remove('hidden');
    updateStatus("Initializing Backend Process...", 5);
    
    try {
        const response = await fetch("/api/evolve", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ seed: seed })
        });
        
        if (!response.ok) {
            throw new Error(`Server returned ${response.status}`);
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';

        while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            
            buffer += decoder.decode(value, { stream: true });
            
            const lines = buffer.split('\n\n');
            buffer = lines.pop(); // keep the last incomplete chunk in buffer
            
            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    const jsonStr = line.substring(6);
                        let data;
                        try {
                            data = JSON.parse(jsonStr);
                        } catch (e) {
                            console.error("Parse error on chunk:", jsonStr, e);
                            continue;
                        }

                        if (data.status) {
                            updateStatus(data.status, data.progress);
                        }
                        if (data.error) {
                            throw new Error(data.error);
                        }
                        if (data.results) {
                            updateStatus("Complete!", 100);
                            if (data.results.length > 0) {
                                currentBestSeed = data.results[0].prompt;
                            }
                            renderResults(data.results);
                            setTimeout(() => {
                                statusContainer.classList.add('hidden');
                                evolveBtn.disabled = false;
                            }, 1000);
                            return;
                        }
                }
            }
        }
    } catch (error) {
        console.error(error);
        alert("An error occurred during evolution: " + error.message);
        statusContainer.classList.add('hidden');
        evolveBtn.disabled = false;
    }
}

function renderResults(results) {
    cardsContainer.innerHTML = '';
    
    results.forEach((res, idx) => {
        const card = document.createElement('div');
        card.className = `card ${res.survived ? 'survived' : 'eliminated'}`;
        
        const rank = idx + 1;
        const statusText = res.survived ? 'Survived' : 'Eliminated';
        
        card.innerHTML = `
            <div class="card-header">
                <span class="rank-badge">#${rank} ${res.isBaseline ? '(Baseline)' : ''}</span>
                <span class="status-badge ${res.survived ? 'survived' : 'eliminated'}">${statusText}</span>
            </div>
            <div class="card-body">
                <div>
                    <div class="section-title"><i class="fa-solid fa-terminal"></i> Prompt</div>
                    <div class="prompt-text">${escapeHTML(res.prompt)}</div>
                </div>
                
                <div class="collapsible-group">
                    <button type="button" class="collapsible-header" onclick="toggleCollapse(this)" aria-expanded="false" aria-controls="content-output-${idx}">
                        <span><i class="fa-solid fa-robot" aria-hidden="true"></i> Generated Output</span>
                        <i class="fa-solid fa-chevron-down icon" aria-hidden="true"></i>
                    </button>
                    <div id="content-output-${idx}" class="collapsible-content">
                        ${formatText(res.output)}
                    </div>
                </div>

                <div class="collapsible-group">
                    <button type="button" class="collapsible-header" onclick="toggleCollapse(this)" aria-expanded="false" aria-controls="content-attack-${idx}">
                        <span style="color: var(--accent-pink);"><i class="fa-solid fa-shield-halved" aria-hidden="true"></i> Adversarial Feedback</span>
                        <i class="fa-solid fa-chevron-down icon" aria-hidden="true"></i>
                    </button>
                    <div id="content-attack-${idx}" class="collapsible-content">
                        ${formatText(res.attack)}
                    </div>
                </div>

                <div class="scores-grid">
                    <div class="score-item">
                        <div class="score-value">${res.scores.clarity}/10</div>
                        <div class="score-label">Clarity</div>
                    </div>
                    <div class="score-item">
                        <div class="score-value">${res.scores.robustness}/10</div>
                        <div class="score-label">Robustness</div>
                    </div>
                    <div class="score-item">
                        <div class="score-value">${res.scores.resistance}/10</div>
                        <div class="score-label">Resistance</div>
                    </div>
                    <div class="score-item">
                        <div class="score-value">${res.scores.practicality}/10</div>
                        <div class="score-label">Practicality</div>
                    </div>
                    <div class="score-item total-score">
                        <div class="score-value">${res.totalScore}/40</div>
                        <div class="score-label">Total Score</div>
                        <div style="font-size: 0.8rem; color: var(--text-muted); margin-top: 0.5rem; font-weight: normal;">${escapeHTML(res.scores.explanation || '')}</div>
                    </div>
                </div>
            </div>
        `;
        cardsContainer.appendChild(card);
    });

    resultsSection.classList.remove('hidden');
    iterateBtn.classList.remove('hidden');
}

window.toggleCollapse = function(element) {
    const content = element.nextElementSibling;
    const icon = element.querySelector('.icon');
    
    // Close other contents
    const allContents = element.closest('.cards-container').querySelectorAll('.collapsible-content');
    const allIcons = element.closest('.cards-container').querySelectorAll('.icon');
    const allHeaders = element.closest('.cards-container').querySelectorAll('.collapsible-header');
    
    const isCurrentlyActive = content.classList.contains('active');
    
    if (!isCurrentlyActive) {
        content.classList.add('active');
        icon.classList.remove('fa-chevron-down');
        icon.classList.add('fa-chevron-up');
        element.setAttribute('aria-expanded', 'true');
    } else {
        content.classList.remove('active');
        icon.classList.remove('fa-chevron-up');
        icon.classList.add('fa-chevron-down');
        element.setAttribute('aria-expanded', 'false');
    }
}

function escapeHTML(str) {
    if (!str) return '';
    return String(str).replace(/[&<>'"]/g, 
        tag => ({
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            "'": '&#39;',
            '"': '&quot;'
        }[tag] || tag)
    );
}

function formatText(str) {
    if (!str) return '';
    return escapeHTML(str).replace(/\n/g, '<br>');
}
