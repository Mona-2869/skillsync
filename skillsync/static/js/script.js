// ---------- View / nav switching ----------
document.querySelectorAll('.nav-item').forEach(item=>{
  item.addEventListener('click', ()=>{
    document.querySelectorAll('.nav-item').forEach(i=>i.classList.remove('active'));
    document.querySelectorAll('.view').forEach(v=>v.classList.remove('active'));
    item.classList.add('active');
    document.getElementById('view-' + item.dataset.view).classList.add('active');
    if(item.dataset.view === 'roles') loadRoles();
    if(item.dataset.view === 'analytics') loadAnalytics();
  });
});

function escapeHtml(str){
  return String(str).replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

function conicGauge(pct, color){
  return `background: conic-gradient(${color} ${pct*3.6}deg, #E7E5DD 0deg);`;
}

// ---------- File upload ----------
const fileInput = document.getElementById('resume-file');
const fileNameEl = document.getElementById('file-name');
let uploadedFile = null;

fileInput.addEventListener('change', ()=>{
  if(fileInput.files.length){
    uploadedFile = fileInput.files[0];
    fileNameEl.textContent = uploadedFile.name;
  } else {
    uploadedFile = null;
    fileNameEl.textContent = 'No file selected';
  }
});

// ---------- Analyze ----------
const analyzeBtn = document.getElementById('analyze-btn');
const statusLine = document.getElementById('status-line');
const resultsPanel = document.getElementById('results-panel');

analyzeBtn.addEventListener('click', async ()=>{
  const text = document.getElementById('resume-text').value.trim();

  if(!uploadedFile && text.length < 30){
    statusLine.className = 'status-line error';
    statusLine.textContent = 'Paste at least a few sentences, or upload a file.';
    return;
  }

  statusLine.className = 'status-line loading';
  statusLine.textContent = 'Analyzing…';
  analyzeBtn.disabled = true;

  try{
    let res;
    if(uploadedFile){
      const form = new FormData();
      form.append('resume_file', uploadedFile);
      res = await fetch('/api/analyze', { method:'POST', body:form });
    } else {
      res = await fetch('/api/analyze', {
        method:'POST',
        headers:{ 'Content-Type':'application/json' },
        body: JSON.stringify({ resume_text: text })
      });
    }
    const data = await res.json();
    if(!res.ok){ throw new Error(data.error || 'Analysis failed'); }

    statusLine.className = 'status-line';
    statusLine.textContent = '';
    renderResults(data);
  }catch(e){
    statusLine.className = 'status-line error';
    statusLine.textContent = e.message;
  }
  analyzeBtn.disabled = false;
});

function renderResults(data){
  const atsColor = data.ats_score >= 70 ? 'var(--teal)' : data.ats_score >= 45 ? 'var(--amber)' : 'var(--red)';
  const topMatch = data.top_match;

  let html = `
    <div class="score-row">
      <div class="gauge" style="${conicGauge(data.ats_score, atsColor)}">
        <div class="gauge-inner">
          <div class="val">${data.ats_score}</div>
          <div class="lbl">ATS SCORE</div>
        </div>
      </div>
      <div class="score-meta">
        <h3>${topMatch ? escapeHtml(topMatch.title) : 'No strong match'}</h3>
        <p>Best-fit role · ${topMatch ? topMatch.match_score : 0}% match · ${data.word_count} words scanned</p>
      </div>
    </div>

    <div class="section-title"><span class="n">01</span>Top Role Matches</div>
    <div class="role-match-list">
      ${data.role_matches.map(r=>`
        <div class="role-match-item">
          <div class="role-match-top"><span class="title">${escapeHtml(r.title)}</span><span class="score">${r.match_score}%</span></div>
          <div class="bar-track"><div class="bar-fill" style="width:${Math.min(r.match_score,100)}%"></div></div>
        </div>
      `).join('')}
    </div>

    <div class="section-title"><span class="n">02</span>Skills Found (${data.found_skills.length})</div>
    <div class="chip-row">
      ${data.found_skills.length ? data.found_skills.map(s=>`<span class="chip found">${escapeHtml(s)}</span>`).join('') : '<span class="chip">No recognized skills found</span>'}
    </div>

    <div class="section-title"><span class="n">03</span>Skill Gap for ${topMatch ? escapeHtml(topMatch.title) : 'Top Match'}</div>
    <div class="chip-row">
      ${data.missing_skills_for_top_match.length ? data.missing_skills_for_top_match.map(s=>`<span class="chip missing">${escapeHtml(s)}</span>`).join('') : '<span class="chip found">All required skills covered</span>'}
    </div>

    <div class="section-title"><span class="n">04</span>Resume Structure</div>
    <div class="sections-check">
      ${Object.entries(data.sections_detected).map(([k,v])=>`<span class="${v?'yes':'no'}">${k}</span>`).join('')}
    </div>

    <div class="section-title"><span class="n">05</span>ATS Score Breakdown</div>
    <div class="ats-breakdown">
      ${Object.entries(data.ats_breakdown).map(([k,v])=>`<div class="ats-row"><span>${k}</span><span class="pts">${v} pts</span></div>`).join('')}
    </div>
  `;

  resultsPanel.innerHTML = html;
}

// ---------- Roles view ----------
let rolesLoaded = false;
async function loadRoles(){
  if(rolesLoaded) return;
  const res = await fetch('/api/roles');
  const roles = await res.json();
  document.getElementById('role-count').textContent = roles.length;
  const grid = document.getElementById('role-grid');
  grid.innerHTML = roles.map(r=>`
    <div class="panel role-card">
      <span class="cat">${escapeHtml(r.category)}</span>
      <h3>${escapeHtml(r.title)}</h3>
      <p>${escapeHtml(r.description)}</p>
      <div class="chip-row">
        ${r.required_skills.map(s=>`<span class="chip">${escapeHtml(s)}</span>`).join('')}
      </div>
    </div>
  `).join('');
  rolesLoaded = true;
}

// ---------- Analytics view ----------
let analyticsLoaded = false;
async function loadAnalytics(){
  if(analyticsLoaded) return;
  const res = await fetch('/api/roles');
  const roles = await res.json();

  const counts = {};
  roles.forEach(r=>{
    r.required_skills.forEach(s=>{ counts[s] = (counts[s]||0) + 1; });
  });
  const sorted = Object.entries(counts).sort((a,b)=>b[1]-a[1]).slice(0,15);
  const max = sorted.length ? sorted[0][1] : 1;

  const chart = document.getElementById('skill-bar-chart');
  chart.innerHTML = sorted.map(([skill,count])=>`
    <div class="bar-item">
      <div class="bar-label-row"><span class="name">${escapeHtml(skill)}</span><span class="count">${count} role${count>1?'s':''}</span></div>
      <div class="bar-outer"><div class="bar-inner" style="width:${(count/max)*100}%"></div></div>
    </div>
  `).join('');
  analyticsLoaded = true;
}
