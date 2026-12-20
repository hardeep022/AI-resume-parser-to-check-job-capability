/**
 * AI Resume Parser - History Page Controller
 */

// Modal elements
const modal = document.getElementById('candidate-modal');
const modalCloseBtn = document.getElementById('modal-close-btn');
const modalCloseFooterBtn = document.getElementById('modal-close-footer-btn');

function closeModal() {
  if (modal) modal.style.display = 'none';
}

if (modalCloseBtn) modalCloseBtn.addEventListener('click', closeModal);
if (modalCloseFooterBtn) modalCloseFooterBtn.addEventListener('click', closeModal);

window.addEventListener('click', (e) => {
  if (e.target === modal) {
    closeModal();
  }
});

// View saved candidate analysis
async function viewCandidate(candidateId) {
  try {
    const response = await fetch(`/api/candidates/${candidateId}`);
    const data = await response.json();

    if (!response.ok || data.status !== 'success') {
      alert(data.message || 'Unable to load candidate details.');
      return;
    }

    const c = data.candidate;

    // Header & Score
    document.getElementById('modal-candidate-name').textContent = c.name || 'Candidate Analysis';
    const scoreNum = document.getElementById('modal-score-num');
    const scoreCircle = document.getElementById('modal-score-circle');
    const scoreVerdict = document.getElementById('modal-score-verdict');
    const jobSub = document.getElementById('modal-job-title-sub');

    const score = Math.round(c.match_score || 0);
    scoreNum.textContent = score;

    if (score >= 75) {
      scoreCircle.style.borderColor = '#16a34a';
      scoreNum.style.color = '#16a34a';
      scoreVerdict.textContent = 'Strong Candidate Fit';
    } else if (score >= 50) {
      scoreCircle.style.borderColor = '#d97706';
      scoreNum.style.color = '#d97706';
      scoreVerdict.textContent = 'Moderate Candidate Fit';
    } else {
      scoreCircle.style.borderColor = '#dc2626';
      scoreNum.style.color = '#dc2626';
      scoreVerdict.textContent = 'Low Candidate Alignment';
    }

    jobSub.textContent = c.job_title || 'Role Requirements';

    // Matched skills
    const matchedContainer = document.getElementById('modal-matched-skills');
    matchedContainer.innerHTML = '';
    if (Array.isArray(c.matched_skills) && c.matched_skills.length > 0) {
      c.matched_skills.forEach(s => {
        const item = document.createElement('div');
        item.className = 'skill-item skill-matched';
        item.innerHTML = `<span>✓</span> <span>${s}</span>`;
        matchedContainer.appendChild(item);
      });
    } else {
      matchedContainer.innerHTML = '<p class="empty-text">No direct matching skills recorded</p>';
    }

    // Missing skills
    const missingContainer = document.getElementById('modal-missing-skills');
    missingContainer.innerHTML = '';
    if (Array.isArray(c.missing_skills) && c.missing_skills.length > 0) {
      c.missing_skills.forEach(s => {
        const item = document.createElement('div');
        item.className = 'skill-item skill-missing';
        item.innerHTML = `<span>✗</span> <span>${s}</span>`;
        missingContainer.appendChild(item);
      });
    } else {
      missingContainer.innerHTML = '<p class="empty-text">No missing required skills</p>';
    }

    // Recommendation
    document.getElementById('modal-recommendation').textContent = c.recommendation ? `"${c.recommendation}"` : '"No specific recommendation available."';

    // Contacts
    document.getElementById('modal-email').textContent = c.email || 'Email: Not provided';
    document.getElementById('modal-phone').textContent = c.phone || 'Phone: Not provided';

    // Candidate skills
    const candSkillsContainer = document.getElementById('modal-cand-skills');
    candSkillsContainer.innerHTML = '';
    if (Array.isArray(c.skills) && c.skills.length > 0) {
      c.skills.forEach(s => {
        const pill = document.createElement('span');
        pill.className = 'tag-pill';
        pill.textContent = s;
        candSkillsContainer.appendChild(pill);
      });
    } else {
      candSkillsContainer.innerHTML = '<p class="empty-text">No skills extracted</p>';
    }

    // Experience, Education, Projects
    function renderList(elemId, items, placeholder) {
      const container = document.getElementById(elemId);
      container.innerHTML = '';
      if (Array.isArray(items) && items.length > 0) {
        items.forEach(i => {
          const li = document.createElement('li');
          li.textContent = typeof i === 'object' ? JSON.stringify(i) : String(i);
          container.appendChild(li);
        });
      } else {
        container.innerHTML = `<p class="empty-text">${placeholder}</p>`;
      }
    }

    renderList('modal-cand-exp', c.experience, 'No work experience details recorded');
    renderList('modal-cand-edu', c.education, 'No education details recorded');
    renderList('modal-cand-proj', c.projects, 'No project details recorded');

    // Job description
    const jobDescElem = document.getElementById('modal-job-desc');
    jobDescElem.textContent = c.job_description || 'No job description text recorded.';

    // Show modal
    modal.style.display = 'flex';

  } catch (err) {
    alert('Error fetching candidate details: ' + err.message);
  }
}

// Delete candidate record
async function deleteCandidate(candidateId, candidateName) {
  const confirmMsg = `Are you sure you want to delete the analysis record for "${candidateName || 'Candidate'}"? This cannot be undone.`;
  if (!confirm(confirmMsg)) {
    return;
  }

  try {
    const response = await fetch(`/api/candidates/${candidateId}`, {
      method: 'DELETE'
    });
    const data = await response.json();

    if (!response.ok || data.status !== 'success') {
      alert(data.message || 'Failed to delete record.');
      return;
    }

    // Animate and remove table row
    const row = document.getElementById(`row-${candidateId}`);
    if (row) {
      row.style.opacity = '0';
      row.style.transform = 'scale(0.95)';
      setTimeout(() => {
        row.remove();
        updateRecordCounter();
      }, 250);
    }

  } catch (err) {
    alert('Error deleting candidate record: ' + err.message);
  }
}

// Update count or render empty state
function updateRecordCounter() {
  const tbody = document.getElementById('history-tbody');
  const counter = document.getElementById('record-counter');
  const tableContainer = document.getElementById('table-container');

  if (!tbody) return;

  const count = tbody.querySelectorAll('tr').length;
  if (counter) {
    counter.textContent = `${count} Record${count === 1 ? '' : 's'}`;
  }

  if (count === 0 && tableContainer) {
    tableContainer.innerHTML = `
      <div class="empty-state">
        <div class="empty-icon-wrap">📂</div>
        <h3>No Analyses Found</h3>
        <p>You haven't analyzed any resumes yet. Upload a resume to see the saved matching results here.</p>
        <a href="/" class="analyze-btn btn-inline">Analyze a Resume</a>
      </div>
    `;
  }
}
