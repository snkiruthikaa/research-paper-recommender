// JavaScript for Research Paper Recommender System

// Topic chips functionality
document.addEventListener('DOMContentLoaded', function() {
    // Add click handlers to topic chips
    const topicChips = document.querySelectorAll('.topic-chip');
    topicChips.forEach(chip => {
        chip.addEventListener('click', function() {
            const topic = this.getAttribute('data-topic');
            const searchInput = document.getElementById('query');
            if (searchInput) {
                searchInput.value = topic;
                // Auto-submit the form after a short delay
                setTimeout(() => {
                    const form = document.getElementById('searchForm');
                    if (form) form.submit();
                }, 500);
            }
        });
    });

    // Add loading state to search button
    const searchForm = document.getElementById('searchForm');
    if (searchForm) {
        searchForm.addEventListener('submit', function() {
            const button = this.querySelector('.search-button');
            if (button) {
                button.innerHTML = '<span class="loading"></span> Searching...';
                button.disabled = true;
            }
        });
    }
});

// Function to save papers to localStorage
function savePaper(paperId, title, authors, abstract, link) {
    let savedPapers = JSON.parse(localStorage.getItem('savedPapers') || '[]');
    
    // Check if paper already saved
    if (!savedPapers.some(paper => paper.id === paperId)) {
        savedPapers.push({
            id: paperId,
            title: title,
            authors: authors,
            abstract: abstract,
            link: link,
            savedAt: new Date().toISOString()
        });
        localStorage.setItem('savedPapers', JSON.stringify(savedPapers));
        alert('Paper saved successfully!');
    } else {
        alert('Paper already saved!');
    }
}

// Function to remove saved paper
function removePaper(paperId) {
    let savedPapers = JSON.parse(localStorage.getItem('savedPapers') || '[]');
    savedPapers = savedPapers.filter(paper => paper.id !== paperId);
    localStorage.setItem('savedPapers', JSON.stringify(savedPapers));
    location.reload(); // Refresh the page
}

// Function to load saved papers on saved.html page
function loadSavedPapers() {
    const savedContainer = document.getElementById('savedPapersList');
    if (!savedContainer) return;
    
    const savedPapers = JSON.parse(localStorage.getItem('savedPapers') || '[]');
    
    if (savedPapers.length === 0) {
        savedContainer.innerHTML = `
            <div class="empty-state">
                <h2>📚 No saved papers yet</h2>
                <p>Start searching and save papers you find interesting!</p>
                <a href="/search" class="btn btn-primary" style="margin-top: 1rem; display: inline-block;">🔍 Search Papers</a>
            </div>
        `;
        return;
    }
    
    savedContainer.innerHTML = `
        <div class="results-header">
            <h2>📚 Your Saved Papers (${savedPapers.length})</h2>
        </div>
        <div class="papers-grid">
            ${savedPapers.map(paper => `
                <div class="paper-card">
                    <h3 class="paper-title">
                        <a href="${paper.link}" target="_blank">${paper.title}</a>
                    </h3>
                    <div class="paper-meta">
                        <span>👨‍💻 Authors: ${paper.authors || 'Unknown'}</span>
                    </div>
                    <p class="paper-abstract">${paper.abstract.substring(0, 200)}...</p>
                    <button onclick="removePaper('${paper.id}')" class="save-btn" style="background: #f56565;">🗑️ Remove</button>
                </div>
            `).join('')}
        </div>
    `;
}

// Call loadSavedPapers when on saved page
if (window.location.pathname === '/saved') {
    loadSavedPapers();
}