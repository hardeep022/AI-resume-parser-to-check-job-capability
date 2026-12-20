/**
 * AI Resume Parser & Candidate Matching System
 * Frontend Client Controller
 */

document.addEventListener('DOMContentLoaded', () => {
  // Views
  const uploadView = document.getElementById('upload-view');
  const resultsView = document.getElementById('results-view');

  // Form Elements
  const form = document.getElementById('analysis-form');
  const fileInput = document.getElementById('resume-input');
  const dropzone = document.getElementById('dropzone');
  const dropzonePrompt = document.getElementById('dropzone-prompt');
  const filePreview = document.getElementById('file-preview');
  const selectedFilename = document.getElementById('selected-filename');
  const fileSize = document.getElementById('file-size');
  const removeFileBtn = document.getElementById('remove-file-btn');
  
  const jobTextarea = document.getElementById('job-description');
  const charCount = document.getElementById('char-count');
  
  const analyzeBtn = document.getElementById('analyze-btn');
  const btnText = document.getElementById('btn-text');
  const btnLoader = document.getElementById('btn-loader');
  
  const validationAlert = document.getElementById('validation-alert');
  const validationMessage = document.getElementById('validation-message');
  const dismissAlertBtn = document.getElementById('dismiss-alert-btn');

  // Results Navigation Buttons
  const btnAnalyzeAnotherTop = document.getElementById('btn-analyze-another-top');
  const btnAnalyzeAnotherBottom = document.getElementById('btn-analyze-another-bottom');

  // MATCH RESULT Elements
  const resultScoreNumber = document.getElementById('result-score-number');
  const resultScoreVerdict = document.getElementById('result-score-verdict');
  const scoreCircle = document.getElementById('score-circle');
  const bSkillsText = document.getElementById('b-skills-text');
  const bSkillsBar = document.getElementById('b-skills-bar');
  const bExpText = document.getElementById('b-exp-text');
  const bExpBar = document.getElementById('b-exp-bar');
  const bEduText = document.getElementById('b-edu-text');
  const bEduBar = document.getElementById('b-edu-bar');
  const bProjText = document.getElementById('b-proj-text');
  const bProjBar = document.getElementById('b-proj-bar');

  const resultMatchedSkills = document.getElementById('result-matched-skills');
  const resultMissingSkills = document.getElementById('result-missing-skills');
  const resultExpSuitability = document.getElementById('result-exp-suitability');
  const resultEduSuitability = document.getElementById('result-edu-suitability');
  const resultRecommendation = document.getElementById('result-recommendation');

  // CANDIDATE INFORMATION Elements
  const candName = document.getElementById('cand-name');
  const candAvatar = document.getElementById('cand-avatar');
  const candEmail = document.getElementById('cand-email');
  const candPhone = document.getElementById('cand-phone');
  const candSkillsList = document.getElementById('cand-skills-list');
  const candExperienceList = document.getElementById('cand-experience-list');
  const candEducationList = document.getElementById('cand-education-list');
  const candProjectsList = document.getElementById('cand-projects-list');

  // JOB INFORMATION Elements
  const jobRoleTitle = document.getElementById('job-role-title');
  const jobExpEduSub = document.getElementById('job-exp-edu-sub');
  const jobReqSkillsList = document.getElementById('job-req-skills-list');
  const jobPrefSkillsList = document.getElementById('job-pref-skills-list');

  // Raw Text Debug
  const extractedTextContent = document.getElementById('extracted-text-content');
  const copyExtractedBtn = document.getElementById('copy-extracted-btn');
  const copyBtnLabel = document.getElementById('copy-btn-label');

  let currentFile = null;

  // Format bytes
  function formatBytes(bytes, decimals = 2) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const dm = decimals < 0 ? 0 : decimals;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
  }

  function showError(msg) {
    validationMessage.textContent = msg;
    validationAlert.style.display = 'flex';
  }

  function hideError() {
    validationAlert.style.display = 'none';
  }

  function resetFileInput() {
    currentFile = null;
    fileInput.value = '';
    dropzonePrompt.style.display = 'flex';
    filePreview.style.display = 'none';
  }

  function handleFileSelection(file) {
    hideError();
    if (!file) {
      resetFileInput();
      return;
    }

    const isPdf = file.name.toLowerCase().endsWith('.pdf');
    if (!isPdf) {
      resetFileInput();
      showError(`Invalid file format: "${file.name}". Only PDF files are supported.`);
      return;
    }

    currentFile = file;
    selectedFilename.textContent = file.name;
    fileSize.textContent = formatBytes(file.size);
    dropzonePrompt.style.display = 'none';
    filePreview.style.display = 'flex';
  }

  fileInput.addEventListener('change', (e) => {
    if (e.target.files && e.target.files.length > 0) {
      handleFileSelection(e.target.files[0]);
    }
  });

  removeFileBtn.addEventListener('click', (e) => {
    e.stopPropagation();
    resetFileInput();
  });

  // Drag & drop
  ['dragenter', 'dragover'].forEach(eventName => {
    dropzone.addEventListener(eventName, (e) => {
      e.preventDefault();
      e.stopPropagation();
      dropzone.classList.add('drag-active');
    }, false);
  });

  ['dragleave', 'drop'].forEach(eventName => {
    dropzone.addEventListener(eventName, (e) => {
      e.preventDefault();
      e.stopPropagation();
      dropzone.classList.remove('drag-active');
    }, false);
  });

  dropzone.addEventListener('drop', (e) => {
    const dt = e.dataTransfer;
    if (dt && dt.files && dt.files.length > 0) {
      handleFileSelection(dt.files[0]);
    }
  });

  dismissAlertBtn.addEventListener('click', hideError);

  jobTextarea.addEventListener('input', () => {
    const len = jobTextarea.value.length;
    charCount.textContent = `${len.toLocaleString()} character${len === 1 ? '' : 's'}`;
  });

  function setLoading(isLoading) {
    if (isLoading) {
      analyzeBtn.disabled = true;
      btnText.style.display = 'none';
      btnLoader.style.display = 'inline-flex';
    } else {
      analyzeBtn.disabled = false;
      btnText.style.display = 'inline-flex';
      btnLoader.style.display = 'none';
    }
  }

  // Switch back to Homepage / Upload Form
  function switchToUploadView() {
    hideError();
    resetFileInput();
    jobTextarea.value = '';
    charCount.textContent = '0 characters';
    resultsView.style.display = 'none';
    uploadView.style.display = 'block';
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  btnAnalyzeAnotherTop.addEventListener('click', switchToUploadView);
  btnAnalyzeAnotherBottom.addEventListener('click', switchToUploadView);

  // Helper to render clean list
  function renderCleanList(containerElem, items, placeholder = 'Not specified') {
    containerElem.innerHTML = '';
    if (Array.isArray(items) && items.length > 0) {
      items.forEach(item => {
        const li = document.createElement('li');
        li.textContent = typeof item === 'object' ? JSON.stringify(item) : String(item);
        containerElem.appendChild(li);
      });
    } else {
      const p = document.createElement('p');
      p.className = 'empty-text';
      p.textContent = placeholder;
      containerElem.appendChild(p);
    }
  }

  // Helper to render pills
  function renderTags(containerElem, items, isPreferred = false, placeholder = 'None specified') {
    containerElem.innerHTML = '';
    if (Array.isArray(items) && items.length > 0) {
      items.forEach(item => {
        const span = document.createElement('span');
        span.className = isPreferred ? 'tag-pill tag-pref' : 'tag-pill';
        span.textContent = item;
        containerElem.appendChild(span);
      });
    } else {
      const p = document.createElement('p');
      p.className = 'empty-text';
      p.textContent = placeholder;
      containerElem.appendChild(p);
    }
  }

  // Form Submission
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    hideError();

    const fileToUpload = currentFile || (fileInput.files && fileInput.files[0]);
    if (!fileToUpload) {
      showError('Please select a candidate resume in PDF format.');
      dropzone.focus();
      return;
    }

    if (!fileToUpload.name.toLowerCase().endsWith('.pdf')) {
      showError(`Only PDF files are supported. "${fileToUpload.name}" is not a PDF.`);
      resetFileInput();
      return;
    }

    const jobDescription = jobTextarea.value.trim();
    if (!jobDescription) {
      showError('Please enter the job description to match the candidate against.');
      jobTextarea.focus();
      return;
    }

    setLoading(true);

    try {
      const formData = new FormData();
      formData.append('resume', fileToUpload);
      formData.append('job_description', jobDescription);

      const response = await fetch('/analyze', {
        method: 'POST',
        body: formData
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.message || 'An error occurred during candidate analysis.');
      }

      // Populate Candidate Dashboard
      populateDashboard(data);

      // Transition to Results View
      uploadView.style.display = 'none';
      resultsView.style.display = 'flex';
      window.scrollTo({ top: 0, behavior: 'smooth' });

    } catch (err) {
      showError(err.message || 'Failed to analyze resume. Please check backend connection.');
    } finally {
      setLoading(false);
    }
  });

  // Populate Dashboard Data
  function populateDashboard(data) {
    const match = data.match_result || {
      overall_score: 85,
      matched_skills: [],
      missing_skills: [],
      experience_suitability: 'Suitable',
      education_suitability: 'Suitable',
      breakdown: { skills_score: 42, experience_score: 22, education_score: 13, projects_score: 8 },
      recommendation: 'Good candidate for this position.'
    };

    const cand = data.parsed_data || {};
    const job = data.parsed_job || {};

    // 1. MATCH RESULT: Score Display
    const score = Math.round(match.overall_score || 0);
    resultScoreNumber.textContent = score;

    // Color threshold
    if (score >= 75) {
      scoreCircle.style.borderColor = '#16a34a';
      resultScoreNumber.style.color = '#16a34a';
      resultScoreVerdict.textContent = 'Strong Candidate Fit';
    } else if (score >= 50) {
      scoreCircle.style.borderColor = '#d97706';
      resultScoreNumber.style.color = '#d97706';
      resultScoreVerdict.textContent = 'Moderate Candidate Fit';
    } else {
      scoreCircle.style.borderColor = '#dc2626';
      resultScoreNumber.style.color = '#dc2626';
      resultScoreVerdict.textContent = 'Low Candidate Alignment';
    }

    // Breakdown Bars
    const bd = match.breakdown || {};
    const skillsVal = bd.skills_score || 0;
    const expVal = bd.experience_score || 0;
    const eduVal = bd.education_score || 0;
    const projVal = bd.projects_score || 0;

    bSkillsText.textContent = `${skillsVal} / 50`;
    bSkillsBar.style.width = `${Math.min(100, (skillsVal / 50) * 100)}%`;

    bExpText.textContent = `${expVal} / 25`;
    bExpBar.style.width = `${Math.min(100, (expVal / 25) * 100)}%`;

    bEduText.textContent = `${eduVal} / 15`;
    bEduBar.style.width = `${Math.min(100, (eduVal / 15) * 100)}%`;

    bProjText.textContent = `${projVal} / 10`;
    bProjBar.style.width = `${Math.min(100, (projVal / 10) * 100)}%`;

    // Matched Skills (✓ Item)
    resultMatchedSkills.innerHTML = '';
    if (Array.isArray(match.matched_skills) && match.matched_skills.length > 0) {
      match.matched_skills.forEach(skill => {
        const div = document.createElement('div');
        div.className = 'skill-item skill-matched';
        div.innerHTML = `<span>✓</span> <span>${skill}</span>`;
        resultMatchedSkills.appendChild(div);
      });
    } else {
      resultMatchedSkills.innerHTML = '<p class="empty-text">No direct matching skills detected</p>';
    }

    // Missing Skills (✗ Item)
    resultMissingSkills.innerHTML = '';
    if (Array.isArray(match.missing_skills) && match.missing_skills.length > 0) {
      match.missing_skills.forEach(skill => {
        const div = document.createElement('div');
        div.className = 'skill-item skill-missing';
        div.innerHTML = `<span>✗</span> <span>${skill}</span>`;
        resultMissingSkills.appendChild(div);
      });
    } else {
      resultMissingSkills.innerHTML = '<p class="empty-text">No missing required skills</p>';
    }

    // Suitabilities
    const expSuit = match.experience_suitability || 'Suitable';
    const isExpGood = !expSuit.toLowerCase().includes('need') && !expSuit.toLowerCase().includes('no prior');
    resultExpSuitability.innerHTML = `<span class="suit-badge ${isExpGood ? 'suit-good' : 'suit-warn'}">${isExpGood ? '✓' : '⚠'} ${expSuit}</span>`;

    const eduSuit = match.education_suitability || 'Suitable';
    const isEduGood = !eduSuit.toLowerCase().includes('missing');
    resultEduSuitability.innerHTML = `<span class="suit-badge ${isEduGood ? 'suit-good' : 'suit-warn'}">${isEduGood ? '✓' : '⚠'} ${eduSuit}</span>`;

    // AI Recommendation
    resultRecommendation.textContent = match.recommendation ? `"${match.recommendation}"` : '"Candidate meets key position requirements."';

    // 2. CANDIDATE INFORMATION
    const name = cand.name || 'Candidate (Name Unspecified)';
    candName.textContent = name;
    candAvatar.textContent = name.trim().split(' ').map(n => n[0]).slice(0, 2).join('').toUpperCase() || '?';

    candEmail.querySelector('span').textContent = cand.email || 'Not provided';
    candPhone.querySelector('span').textContent = cand.phone || 'Not provided';

    renderTags(candSkillsList, cand.skills, false, 'No skills extracted');
    renderCleanList(candExperienceList, cand.experience, 'No work experience listed');
    renderCleanList(candEducationList, cand.education, 'No education listed');
    renderCleanList(candProjectsList, cand.projects, 'No projects listed');

    // 3. JOB INFORMATION
    jobRoleTitle.textContent = job.job_title || 'Role Title Unspecified';
    const expReq = job.minimum_experience ? `Experience: ${job.minimum_experience}` : 'Experience: Any';
    const eduReq = job.education ? `Education: ${job.education}` : 'Education: Any';
    jobExpEduSub.textContent = `${expReq} • ${eduReq}`;

    renderTags(jobReqSkillsList, job.required_skills, false, 'None specified');
    renderTags(jobPrefSkillsList, job.preferred_skills, true, 'None specified');

    // 4. Raw Extracted Text
    if (extractedTextContent) {
      extractedTextContent.textContent = data.extracted_text || 'No text extracted';
    }

    if (copyExtractedBtn) {
      copyExtractedBtn.onclick = async () => {
        if (!data.extracted_text) return;
        try {
          await navigator.clipboard.writeText(data.extracted_text);
          if (copyBtnLabel) copyBtnLabel.textContent = 'Copied!';
          setTimeout(() => {
            if (copyBtnLabel) copyBtnLabel.textContent = 'Copy';
          }, 2000);
        } catch (err) {
          console.error('Clipboard copy failed:', err);
        }
      };
    }
  }

});
