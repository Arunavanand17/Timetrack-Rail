/* TimeTrack Rail — Live Status, PNR, Stations, AI, My Journeys, Budget, Groups, Community & Profile */

/* --- LIVE TRAIN STATUS --- */
async function trackTrain() {
  const num = $('trainNumber').value.trim();
  const wrap = $('statusResultCard');
  if (!num) { wrap.innerHTML = `<div class="notice notice-warn">Enter a train number or name.</div>`; return; }
  wrap.innerHTML = `<div class="card">Loading train schedule...</div>`;
  const d = await api('/api/trains/live?train_number=' + encodeURIComponent(num));
  if (d.error) { wrap.innerHTML = `<div class="notice notice-danger">${esc(d.error)}</div>`; return; }
  if (d.mode !== 'timetable') {
    wrap.innerHTML = `<div class="notice notice-warn"><span>⚠</span><div>${esc(d.message)}</div></div>`;
    return;
  }
  wrap.innerHTML = `
    <div class="card">
      <div class="card-header">
        <div>
          <h3 class="card-title">${esc(d.train_number)} — ${esc(d.train_name)}</h3>
          <p class="card-sub">${esc(d.route)} · Scheduled ${esc(d.dep_time)} → ${esc(d.arr_time)} · ${esc(d.train_type)} · ${esc(d.distance_km)} km</p>
        </div>
        <span class="trust-pill trust-demo">Scheduled (Not Live GPS)</span>
      </div>
      <div class="notice notice-info mb-2"><span>ℹ</span><div>${esc(d.message)}</div></div>
      <div class="stop-timeline">
        ${(d.stops || []).map(s => `
          <div class="stop-row">
            <div style="font-size:12px;font-weight:700;color:var(--ink-secondary);text-align:right">${esc(s.dep !== 'Ends' ? s.dep : s.arr)}</div>
            <div class="stop-dot"></div>
            <div><strong>${esc(s.station)}</strong><div style="font-size:12px;color:var(--ink-muted)">Arr: ${esc(s.arr)} · Dep: ${esc(s.dep)}</div></div>
            <span class="trust-pill">Day ${esc(s.day)}</span>
          </div>
        `).join('')}
      </div>
    </div>
  `;
}

/* --- PNR ASSISTANT --- */
async function checkPNR() {
  const pnr = $('pnrInput').value.trim();
  const wrap = $('pnrResultCard');
  if (!/^\d{10}$/.test(pnr)) {
    wrap.innerHTML = `<div class="notice notice-danger">PNR must be exactly 10 digits.</div>`;
    return;
  }
  const d = await api('/api/pnr/' + encodeURIComponent(pnr));
  if (d.error) { wrap.innerHTML = `<div class="notice notice-danger">${esc(d.error)}</div>`; return; }
  if (!d.sample) {
    wrap.innerHTML = `<div class="notice notice-warn"><span>⚠</span><div><strong>Live PNR Unavailable:</strong> ${esc(d.message)}</div></div>`;
    return;
  }
  const s = d.sample;
  wrap.innerHTML = `
    <div class="card">
      <div class="card-header">
        <div>
          <h3 class="card-title">PNR ${esc(d.pnr_number)} — ${esc(s.train_number)} ${esc(s.train_name)}</h3>
          <p class="card-sub">${esc(s.source)} → ${esc(s.destination)} · Class ${esc(s.travel_class)}</p>
        </div>
        <span class="trust-pill trust-demo">DEMO SAMPLE</span>
      </div>
      <div class="notice notice-warn mb-2"><span>⚠</span><div>${esc(d.message)}</div></div>
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>Passenger</th><th>Booking Status</th><th>Current Status</th></tr></thead>
          <tbody>
            ${s.passengers.map(p => `<tr><td>${esc(p.label)}</td><td>${esc(p.booking_status)}</td><td><strong>${esc(p.current_status)}</strong></td></tr>`).join('')}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

/* --- STATION INTELLIGENCE --- */
async function loadStationsList(query = '') {
  const wrap = $('stationsListWrap');
  if (!wrap) return;
  const d = await api('/api/stations?q=' + encodeURIComponent(query));
  if (!d.stations || !d.stations.length) {
    wrap.innerHTML = `<div class="empty-state"><strong>No stations matched</strong>Try searching NDLS, CSMT, PUNE, HWH, or KOTA.</div>`;
    return;
  }
  wrap.replaceChildren();
  d.stations.forEach(st => {
    const row = document.createElement('div');
    row.className = 'list-item';
    row.style.cursor = 'pointer';
    row.innerHTML = `
      <div><strong>${esc(st.name)} (${esc(st.code)})</strong><div class="card-sub">${esc(st.city)}, ${esc(st.state)} · Zone ${esc(st.zone)}</div></div>
      <span class="trust-pill">${esc(st.platforms || '?')} PF</span>
    `;
    row.onclick = () => loadStationDetail(st.code);
    wrap.appendChild(row);
  });
}

async function loadStationDetail(code) {
  const wrap = $('stationDetailWrap');
  wrap.innerHTML = `<div class="card-sub">Loading station intelligence...</div>`;
  const d = await api('/api/stations/' + encodeURIComponent(code));
  if (d.error) { wrap.innerHTML = `<div class="notice notice-danger">${esc(d.error)}</div>`; return; }
  const st = d.station;
  wrap.innerHTML = `
    <div class="flex-row between mb-1">
      <h3 class="card-title">${esc(st.name)} (${esc(st.code)})</h3>
      <span class="trust-pill trust-scheduled">Indicative Static</span>
    </div>
    <p class="card-sub mb-2">${esc(st.city)}, ${esc(st.state)} · Zone ${esc(st.zone)} · Approx. ${esc(st.platforms || 'N/A')} platforms</p>
    ${st.notes ? `<div class="notice notice-info mb-2"><span>ℹ</span><div>${esc(st.notes)}</div></div>` : ''}
    <div class="mb-2"><strong>Facilities</strong><div class="chip-row mt-1">${st.facilities.map(f => `<span class="chip">${esc(f)}</span>`).join('')}</div></div>
    <div class="mb-2"><strong>Nearby Transport</strong><div class="chip-row mt-1">${st.transport.map(t => `<span class="chip">${esc(t)}</span>`).join('')}</div></div>
    <div class="mb-2"><strong>Accessibility</strong><div class="chip-row mt-1">${st.accessibility.map(a => `<span class="chip">${esc(a)}</span>`).join('')}</div></div>
    <div class="mb-2"><strong>Verified Emergency Contacts</strong>
      <div class="mt-1" style="font-size:13px">${Object.entries(st.contacts || {}).map(([k, v]) => `<div>${esc(k)}: <strong>${esc(v)}</strong></div>`).join('')}</div>
    </div>
    <div><strong>Scheduled Halting Trains (${d.trains.length})</strong>
      <div class="table-wrap mt-1"><table class="data-table"><thead><tr><th>Train</th><th>Arr</th><th>Dep</th></tr></thead><tbody>
        ${d.trains.map(t => `<tr><td><strong>${esc(t.train_number)}</strong> ${esc(t.train_name)}</td><td>${esc(t.arr)}</td><td>${esc(t.dep)}</td></tr>`).join('')}
      </tbody></table></div>
    </div>
  `;
}

/* --- AI TRAVEL ASSISTANT --- */
function appendAiBubble(text, who) {
  const chat = $('aiChat');
  const div = document.createElement('div');
  div.className = 'ai-bubble ' + (who === 'user' ? 'ai-user' : 'ai-bot');
  div.textContent = text;
  chat.appendChild(div);
  chat.scrollTop = chat.scrollHeight;
  return div;
}

function askAiQuick(q) {
  $('aiQuestion').value = q;
  $('aiForm').requestSubmit();
}

/* --- MY JOURNEYS DASHBOARD --- */
function switchJourneyTab(tab) {
  document.querySelectorAll('[data-jtab]').forEach(b => b.classList.toggle('active', b.dataset.jtab === tab));
  ['saved', 'searches', 'bookings', 'notifs'].forEach(t => { $('jtab-' + t).hidden = (t !== tab); });
  if (tab === 'searches') loadSearchHistory();
  if (tab === 'bookings') loadDemoBookings();
  if (tab === 'notifs') loadNotifications();
}

function toggleAddJourneyForm(force) {
  const f = $('addJourneyForm');
  f.hidden = typeof force === 'boolean' ? !force : !f.hidden;
}

function filterJourneys(status, btn) {
  AppState.journeyFilter = status;
  btn.parentElement.querySelectorAll('.chip').forEach(c => c.classList.remove('active'));
  btn.classList.add('active');
  loadSavedJourneys();
}

async function refreshJourneysDashboard() {
  if (!AppState.user) {
    $('savedJourneysList').innerHTML = `<div class="empty-state"><strong>Sign in to view My Journeys</strong>Create a free account in Profile &amp; Settings to organize upcoming trips, reminders, and demo bookings.</div>`;
    $('searchHistoryList').innerHTML = `<div class="empty-state"><strong>Sign in required</strong></div>`;
    $('demoBookingsList').innerHTML = `<div class="empty-state"><strong>Sign in required</strong></div>`;
    $('notificationsList').innerHTML = `<div class="empty-state"><strong>Sign in required</strong></div>`;
    return;
  }
  await Promise.all([loadSavedJourneys(), loadSearchHistory(), loadDemoBookings(), loadNotifications()]);
}

async function loadSavedJourneys() {
  const url = '/api/journeys' + (AppState.journeyFilter ? '?status=' + encodeURIComponent(AppState.journeyFilter) : '');
  const d = await api(url);
  if (d.error) return;
  const rows = d.journeys || [];
  if (!AppState.journeyFilter) {
    $('kpiJourneys').textContent = rows.length;
    $('kpiUpcoming').textContent = rows.filter(r => ['Planned', 'Upcoming', 'In Progress'].includes(r.status)).length;
  }
  const wrap = $('savedJourneysList');
  if (!rows.length) {
    wrap.innerHTML = `<div class="empty-state"><strong>No saved journeys yet</strong>Save a train from Deadline Planner or Smart Search, or click "+ Add Journey".</div>`;
    return;
  }
  wrap.replaceChildren();
  rows.forEach(j => {
    const item = document.createElement('div');
    item.className = 'list-item';
    item.innerHTML = `
      <div style="flex:1;min-width:220px">
        <div class="flex-row"><strong>${esc(j.title)}</strong><span class="trust-pill">${esc(j.status)}</span></div>
        <div class="card-sub">${esc(j.source)} → ${esc(j.destination)} · ${esc(j.journey_date)}${j.deadline ? ' · Deadline ' + esc(j.deadline) : ''}${j.train_number ? ' · Train ' + esc(j.train_number) : ''}</div>
        ${j.notes ? `<div style="font-size:12.5px;margin-top:4px;color:var(--ink-secondary)">Note: ${esc(j.notes)}</div>` : ''}
      </div>
      <div class="flex-row" data-jact></div>
    `;
    const act = item.querySelector('[data-jact]');
    const sel = document.createElement('select');
    sel.style.cssText = 'padding:6px 8px;border-radius:7px;border:1px solid var(--border-strong);background:var(--surface-alt);font-size:12px;';
    ['Planned', 'Upcoming', 'In Progress', 'Completed', 'Cancelled'].forEach(st => {
      const opt = document.createElement('option');
      opt.value = st; opt.textContent = st; if (j.status === st) opt.selected = true;
      sel.appendChild(opt);
    });
    sel.onchange = async () => {
      await api('/api/journeys/' + j.id, jsonBody('PATCH', { status: sel.value }));
      showToast('Journey status updated.');
      loadSavedJourneys();
    };
    const del = document.createElement('button');
    del.className = 'btn btn-danger btn-sm'; del.textContent = 'Delete';
    del.onclick = async () => {
      await api('/api/journeys/' + j.id, { method: 'DELETE' });
      showToast('Journey removed.');
      loadSavedJourneys();
    };
    act.append(sel, del);
    wrap.appendChild(item);
  });
}

async function loadSearchHistory() {
  const d = await api('/api/searches');
  if (d.error) return;
  const rows = d.searches || [];
  $('kpiSearches').textContent = rows.length;
  const wrap = $('searchHistoryList');
  if (!rows.length) { wrap.innerHTML = `<div class="empty-state"><strong>No search history yet</strong></div>`; return; }
  wrap.replaceChildren();
  rows.forEach(s => {
    const row = document.createElement('div');
    row.className = 'list-item';
    row.innerHTML = `<div><strong>${esc(s.source)} → ${esc(s.destination)}</strong><div class="card-sub">${esc(s.journey_date)} · Deadline ${esc(s.deadline)} · +${esc(s.buffer)}m transit</div></div>`;
    const btn = document.createElement('button');
    btn.className = 'btn btn-outline btn-sm'; btn.textContent = 'Delete';
    btn.onclick = async () => {
      await api('/api/searches/' + s.id, { method: 'DELETE' });
      loadSearchHistory();
    };
    row.appendChild(btn);
    wrap.appendChild(row);
  });
}

async function loadDemoBookings() {
  const d = await api('/api/bookings');
  if (d.error) return;
  const wrap = $('demoBookingsList');
  const rows = d.bookings || [];
  if (!rows.length) { wrap.innerHTML = `<div class="empty-state"><strong>No demo bookings yet</strong></div>`; return; }
  wrap.replaceChildren();
  rows.forEach(b => {
    const row = document.createElement('div');
    row.className = 'list-item';
    row.innerHTML = `
      <div>
        <strong>${esc(b.reference)} · ${esc(b.status)}</strong>
        <div class="card-sub">${esc(b.source)} → ${esc(b.destination)} · ${esc(b.journey_date)} · Train ${esc(b.train_number)} (${esc(b.travel_class)})</div>
        <div class="card-sub">${esc(b.passenger_name)} (${esc(b.passenger_age)}y, ${esc(b.passenger_gender)}) — Demo only, not a real ticket.</div>
      </div>
    `;
    if (b.status === 'DEMO CONFIRMED') {
      const btn = document.createElement('button');
      btn.className = 'btn btn-danger btn-sm'; btn.textContent = 'Cancel Demo';
      btn.onclick = async () => {
        await api('/api/bookings/' + b.id, { method: 'DELETE' });
        showToast('Demo booking cancelled.');
        loadDemoBookings();
      };
      row.appendChild(btn);
    }
    wrap.appendChild(row);
  });
}

async function loadNotifications() {
  const d = await api('/api/notifications');
  if (d.error) return;
  $('kpiNotifs').textContent = d.unread_count || 0;
  const wrap = $('notificationsList');
  const rows = d.notifications || [];
  if (!rows.length) { wrap.innerHTML = `<div class="empty-state"><strong>No notifications yet</strong></div>`; return; }
  wrap.innerHTML = rows.map(n => `
    <div class="list-item">
      <div><strong>${n.is_read ? '' : '● '}${esc(n.title)}</strong><div class="card-sub">${esc(n.message)}</div></div>
      <span class="trust-pill">${esc(n.kind)}</span>
    </div>
  `).join('');
}

async function markAllNotifsRead() {
  if (!AppState.user) return;
  await api('/api/notifications/read-all', { method: 'POST' });
  loadNotifications();
}

/* --- TRAVEL BUDGET --- */
async function loadExpenses() {
  if (!AppState.user) {
    $('budgetBreakdown').innerHTML = `<div class="empty-state"><strong>Sign in to track your travel budget</strong></div>`;
    $('expensesList').innerHTML = `<div class="empty-state"><strong>Sign in required</strong></div>`;
    return;
  }
  const d = await api('/api/expenses');
  if (d.error) return;
  const s = d.summary;
  $('budEst').textContent = `₹${s.estimated_total.toLocaleString('en-IN')}`;
  $('budAct').textContent = `₹${s.actual_total.toLocaleString('en-IN')}`;
  $('budRem').textContent = `₹${s.remaining_budget.toLocaleString('en-IN')}`;

  $('budgetBreakdown').innerHTML = Object.entries(s.by_category).map(([cat, vals]) => {
    const pct = vals.estimated > 0 ? Math.min(100, Math.round((vals.actual / vals.estimated) * 100)) : (vals.actual > 0 ? 100 : 0);
    return `
      <div class="mb-2">
        <div class="flex-row between" style="font-size:13px;margin-bottom:5px">
          <strong>${esc(cat)}</strong>
          <span>Actual ₹${vals.actual.toLocaleString('en-IN')} / Est. ₹${vals.estimated.toLocaleString('en-IN')}</span>
        </div>
        <div class="progress-bar"><div class="progress-fill" style="width:${pct}%"></div></div>
      </div>
    `;
  }).join('');

  const wrap = $('expensesList');
  if (!d.expenses.length) { wrap.innerHTML = `<div class="empty-state"><strong>No expense entries yet</strong></div>`; return; }
  wrap.replaceChildren();
  d.expenses.forEach(e => {
    const row = document.createElement('div');
    row.className = 'list-item';
    row.innerHTML = `
      <div>
        <strong>${esc(e.label)} — ₹${Number(e.amount).toLocaleString('en-IN')}</strong>
        <div class="card-sub">${esc(e.category)} · ${esc(e.expense_date)} · <span class="trust-pill ${e.entry_type === 'actual' ? 'trust-live' : 'trust-scheduled'}">${esc(e.entry_type)}</span></div>
      </div>
    `;
    const btn = document.createElement('button');
    btn.className = 'btn btn-danger btn-sm'; btn.textContent = 'Delete';
    btn.onclick = async () => { await api('/api/expenses/' + e.id, { method: 'DELETE' }); loadExpenses(); };
    row.appendChild(btn);
    wrap.appendChild(row);
  });
}

/* --- GROUP TRAVEL --- */
async function loadGroups() {
  const wrap = $('groupsList');
  if (!AppState.user) { wrap.innerHTML = `<div class="empty-state"><strong>Sign in to create or join group journeys</strong></div>`; return; }
  const d = await api('/api/groups');
  if (d.error) return;
  if (!d.groups.length) { wrap.innerHTML = `<div class="empty-state"><strong>No group journeys yet</strong>Create one above or join using an invite code.</div>`; return; }
  wrap.replaceChildren();
  d.groups.forEach(g => {
    const card = document.createElement('div');
    card.className = 'card mb-2';
    card.style.background = 'var(--surface-alt)';
    card.innerHTML = `
      <div class="flex-row between">
        <div>
          <strong>${esc(g.title)}</strong>
          <div class="card-sub">${esc(g.source)} → ${esc(g.destination)} · ${esc(g.journey_date)}${g.deadline ? ' · Deadline ' + esc(g.deadline) : ''}${g.train_number ? ' · Train ' + esc(g.train_number) : ''}</div>
        </div>
        <span class="trust-pill trust-scheduled">Invite: ${esc(g.invite_code)}</span>
      </div>
      ${g.notes ? `<p style="font-size:13px;margin:8px 0">${esc(g.notes)}</p>` : ''}
      <div class="chip-row mt-1">${g.members.map(m => `<span class="chip">${esc(m.display_name)} (${esc(m.preference)})</span>`).join('')}</div>
      <div class="flex-row mt-2" data-gact></div>
    `;
    const act = card.querySelector('[data-gact]');
    const copy = document.createElement('button');
    copy.className = 'btn btn-soft btn-sm'; copy.textContent = 'Copy Invite Code';
    copy.onclick = () => navigator.clipboard?.writeText(g.invite_code).then(() => showToast('Invite code copied!'));
    act.appendChild(copy);
    if (g.is_creator) {
      const del = document.createElement('button');
      del.className = 'btn btn-danger btn-sm'; del.textContent = 'Delete Group';
      del.onclick = async () => { await api('/api/groups/' + g.id, { method: 'DELETE' }); loadGroups(); };
      act.appendChild(del);
    }
    wrap.appendChild(card);
  });
}

/* --- TRAVEL COMMUNITY --- */
async function loadCommunityPosts() {
  const cat = $('commFilter')?.value || 'All';
  const d = await api('/api/community/posts?category=' + encodeURIComponent(cat));
  const wrap = $('communityPostsList');
  if (!d.posts || !d.posts.length) { wrap.innerHTML = `<div class="empty-state"><strong>No posts in this category yet</strong></div>`; return; }
  wrap.replaceChildren();
  d.posts.forEach(p => {
    const item = document.createElement('div');
    item.className = 'list-item';
    item.style.flexDirection = 'column';
    item.innerHTML = `
      <div class="flex-row between" style="width:100%">
        <strong>${esc(p.title)}</strong>
        <span class="trust-pill">${esc(p.category)}</span>
      </div>
      <div class="card-sub">${esc(p.author_name)}${p.station_or_route ? ' · ' + esc(p.station_or_route) : ''}</div>
      <p style="font-size:13.5px;margin:6px 0 8px;line-height:1.55">${esc(p.body)}</p>
      <div class="flex-row" data-pact></div>
    `;
    const pact = item.querySelector('[data-pact]');
    const up = document.createElement('button');
    up.className = 'btn btn-soft btn-sm';
    up.textContent = p.user_has_voted ? `Helpful ✓ (${p.helpful_count})` : `Helpful (${p.helpful_count})`;
    if (p.user_has_voted) up.disabled = true;
    up.onclick = async () => {
      if (!AppState.user) { showToast('Please sign in to vote on posts.'); navigate('profile'); return; }
      const r = await api(`/api/community/posts/${p.id}/helpful`, { method: 'POST' });
      if (r.error) {
        showToast(r.error);
        if (typeof r.helpful_count === 'number') { up.textContent = `Helpful ✓ (${r.helpful_count})`; up.disabled = true; }
      } else {
        up.textContent = `Helpful ✓ (${r.helpful_count})`;
        up.disabled = true;
      }
    };
    pact.appendChild(up);

    if (p.is_owner) {
      const del = document.createElement('button');
      del.className = 'btn btn-danger btn-sm';
      del.textContent = 'Delete';
      del.onclick = async () => {
        const r = await api(`/api/community/posts/${p.id}`, { method: 'DELETE' });
        showToast(r.error || r.message);
        if (!r.error) loadCommunityPosts();
      };
      pact.appendChild(del);
    } else {
      const rep = document.createElement('button');
      rep.className = 'btn btn-outline btn-sm';
      rep.textContent = p.user_has_reported ? 'Reported' : 'Report';
      if (p.user_has_reported) rep.disabled = true;
      rep.onclick = async () => {
        if (!AppState.user) { showToast('Please sign in to report posts.'); navigate('profile'); return; }
        const reasons = ['Spam', 'Personal Info / PNR', 'Inaccurate Information', 'Abusive / Harassment', 'Other'];
        const chosen = prompt(`Select report reason:\n- ${reasons.join('\n- ')}`, 'Spam');
        if (!chosen) return;
        const r = await api(`/api/community/posts/${p.id}/report`, jsonBody('POST', { reason: chosen.trim() }));
        showToast(r.message || r.error);
        if (!r.error) { rep.textContent = 'Reported'; rep.disabled = true; }
      };
      pact.appendChild(rep);
    }
    wrap.appendChild(item);
  });
}

/* --- AUTH & PROFILE --- */
async function doRegister() {
  const d = await api('/api/auth/register', jsonBody('POST', { name: $('authName').value, email: $('authEmail').value, password: $('authPassword').value }));
  $('authMsg').textContent = d.error || 'Account created! You are now signed in.';
  if (!d.error) { await refreshProfile(); showToast('Welcome to TimeTrack Rail!'); }
}
async function doLogin() {
  const d = await api('/api/auth/login', jsonBody('POST', { email: $('authEmail').value, password: $('authPassword').value }));
  $('authMsg').textContent = d.error || 'Signed in successfully.';
  if (!d.error) { await refreshProfile(); showToast('Signed in!'); }
}
async function doLogout() {
  await api('/api/auth/logout', { method: 'POST' });
  AppState.user = null;
  updateUserUI();
  showToast('Signed out.');
}
async function saveProfileName() {
  const d = await api('/api/auth/profile', jsonBody('PATCH', { name: $('profNameInput').value }));
  showToast(d.error || d.message);
  if (!d.error) refreshProfile();
}
async function savePreferences() {
  const d = await api('/api/auth/preferences', jsonBody('PATCH', {
    default_persona: $('prefPersona').value,
    default_buffer_mins: Number($('prefBuffer').value) || 0,
    home_station: $('prefHomeStation').value,
    theme: document.body.classList.contains('dark-theme') ? 'dark' : 'light',
    notifications_enabled: $('prefNotifs').checked,
  }));
  showToast(d.error || d.message);
  if (!d.error) refreshProfile();
}
async function changePassword() {
  const d = await api('/api/auth/change-password', jsonBody('POST', { current_password: $('pwCurrent').value, new_password: $('pwNew').value }));
  showToast(d.error || d.message);
  if (!d.error) { $('pwCurrent').value = ''; $('pwNew').value = ''; }
}

document.addEventListener('DOMContentLoaded', () => {
  $('liveStatusForm')?.addEventListener('submit', e => { e.preventDefault(); trackTrain(); });
  $('pnrForm')?.addEventListener('submit', e => { e.preventDefault(); checkPNR(); });

  $('aiForm')?.addEventListener('submit', async e => {
    e.preventDefault();
    const input = $('aiQuestion');
    const q = input.value.trim();
    if (!q) return;
    appendAiBubble(q, 'user');
    input.value = '';
    const send = $('aiSend'); send.disabled = true; send.textContent = 'Thinking...';
    const pending = appendAiBubble('Thinking...', 'bot');
    const context = AppState.lastSearch ? {
      source: AppState.lastSearch.source,
      destination: AppState.lastSearch.destination,
      journey_date: AppState.lastSearch.journey_date,
      deadline: AppState.lastSearch.deadline,
      venue_travel_minutes: AppState.lastSearch.venue_travel_minutes,
      persona: AppState.lastSearch.persona?.label,
      top_trains: (AppState.lastSearch.trains || []).slice(0, 3).map(t => `${t.train_number} ${t.train_name} (${t.dep_time}->${t.arr_time}, ${t.spare_minutes}m spare)`),
    } : null;
    const res = await api('/api/assistant', jsonBody('POST', { message: q, context }));
    pending.textContent = res.error ? `Error: ${res.error}` : res.reply;
    send.disabled = false; send.textContent = 'Send →';
  });

  $('addJourneyForm')?.addEventListener('submit', async e => {
    e.preventDefault();
    const d = await api('/api/journeys', jsonBody('POST', {
      title: $('jTitle').value, source: $('jSource').value, destination: $('jDest').value,
      journey_date: $('jDate').value, deadline: $('jDeadline').value, train_number: $('jTrainNum').value,
      notes: $('jNotes').value, status: $('jStatus').value,
    }));
    showToast(d.error || d.message);
    if (!d.error) { e.target.reset(); $('jDate').value = todayISO(); toggleAddJourneyForm(false); loadSavedJourneys(); }
  });

  $('demoBookingForm')?.addEventListener('submit', async e => {
    e.preventDefault();
    const d = await api('/api/bookings/demo', jsonBody('POST', {
      source: $('bookFrom').value, destination: $('bookTo').value, journey_date: $('bookDate').value,
      train_number: $('bookTrain').value, travel_class: $('bookClass').value,
      passenger_name: $('bookName').value, passenger_age: Number($('bookAge').value), passenger_gender: $('bookGender').value,
    }));
    showToast(d.error || `${d.message} Ref: ${d.reference}`);
    if (!d.error) loadDemoBookings();
  });

  $('expenseForm')?.addEventListener('submit', async e => {
    e.preventDefault();
    if (!AppState.user) { showToast('Sign in to add expenses.'); navigate('profile'); return; }
    const d = await api('/api/expenses', jsonBody('POST', {
      category: $('expCat').value, label: $('expLabel').value, amount: Number($('expAmount').value),
      entry_type: $('expType').value, expense_date: $('expDate').value, notes: $('expNotes').value,
    }));
    showToast(d.error || d.message);
    if (!d.error) { e.target.reset(); $('expDate').value = todayISO(); loadExpenses(); }
  });

  $('createGroupForm')?.addEventListener('submit', async e => {
    e.preventDefault();
    if (!AppState.user) { showToast('Sign in first.'); navigate('profile'); return; }
    const d = await api('/api/groups', jsonBody('POST', {
      title: $('grpTitle').value, source: $('grpSource').value, destination: $('grpDest').value,
      journey_date: $('grpDate').value, deadline: $('grpDeadline').value, train_number: $('grpTrain').value,
      preference: $('grpPref').value, notes: $('grpNotes').value,
    }));
    showToast(d.error || `Group created! Invite code: ${d.invite_code}`);
    if (!d.error) { e.target.reset(); $('grpDate').value = todayISO(); loadGroups(); }
  });

  $('joinGroupForm')?.addEventListener('submit', async e => {
    e.preventDefault();
    if (!AppState.user) { showToast('Sign in first.'); navigate('profile'); return; }
    const d = await api('/api/groups/join', jsonBody('POST', { invite_code: $('joinCode').value, preference: $('joinPref').value }));
    showToast(d.error || d.message);
    if (!d.error) { e.target.reset(); loadGroups(); }
  });

  $('communityPostForm')?.addEventListener('submit', async e => {
    e.preventDefault();
    if (!AppState.user) { showToast('Sign in to post in the community.'); navigate('profile'); return; }
    const d = await api('/api/community/posts', jsonBody('POST', {
      category: $('postCat').value, station_or_route: $('postLoc').value,
      title: $('postTitle').value, body: $('postBody').value,
    }));
    showToast(d.error || d.message, 3800);
    if (!d.error) { e.target.reset(); loadCommunityPosts(); }
  });
});
