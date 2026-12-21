/* TimeTrack Rail — Home quick search, Smart Search, Deadline-First Planner & Delay Intelligence */

const PERSONA_NOTES = {
  standard: '+0m (Personal Travel)',
  exam: '+30m (Exam Gate Closure)',
  interview: '+20m (Security Check-in)',
  hospital: '+25m (Hospital OPD Registration)',
  flight: '+60m (Flight Check-in/Bag Drop)',
  meeting: '+15m (Business Reception)',
};

function selectPersona(key, btn) {
  $('selectedPersona').value = key;
  document.querySelectorAll('#personaPills .chip').forEach(b => b.classList.remove('active'));
  if (btn) btn.classList.add('active');
  else {
    const target = document.querySelector(`#personaPills .chip[data-persona="${key}"]`);
    if (target) target.classList.add('active');
  }
  $('personaBufferNote').textContent = `Applied: ${PERSONA_NOTES[key] || '+0m'}`;
}

function syncDeadlineTime() {
  const h = Number($('hour12').value);
  const m = $('minute12').value;
  const ap = $('ampm').value;
  const h24 = (h % 12) + (ap === 'PM' ? 12 : 0);
  $('deadline').value = `${String(h24).padStart(2, '0')}:${m}`;
}

function setDeadlineControls(time24) {
  const [h, m] = time24.split(':').map(Number);
  const ap = h >= 12 ? 'PM' : 'AM';
  const h12 = (h % 12) || 12;
  $('hour12').value = String(h12);
  $('minute12').value = String(m).padStart(2, '0');
  $('ampm').value = ap;
  syncDeadlineTime();
}

function applyPlannerPreset(src, dst, deadline24, venueMins, persona = 'standard', venueName = '') {
  $('source').value = src;
  $('destination').value = dst;
  $('venueTravelInput').value = venueMins;
  $('venueName').value = venueName;
  selectPersona(persona);
  setDeadlineControls(deadline24);
  $('plannerForm').requestSubmit();
}

function quickGoDeadline() {
  const s = $('homeSource').value.trim();
  const d = $('homeDest').value.trim();
  const dt = $('homeDate').value;
  if (s) $('source').value = s;
  if (d) $('destination').value = d;
  if (dt) $('journey_date').value = dt;
  navigate('planner');
}

function addMinutesHHMM(hhmm, addMins) {
  if (!hhmm || !hhmm.includes(':')) return hhmm;
  const [h, m] = hhmm.split(':').map(Number);
  const total = (h * 60 + m + addMins + 1440 * 4) % 1440;
  return `${String(Math.floor(total / 60)).padStart(2, '0')}:${String(total % 60).padStart(2, '0')}`;
}

/* Fixed overnight Google Calendar URL using backend dep_date and arr_date */
function buildGoogleCalendarUrl(train, deadline, adjustedSpare) {
  const title = encodeURIComponent(`Train ${train.train_number} ${train.train_name}${deadline ? ' (Deadline: ' + deadline + ')' : ''}`);
  const depDate = (train.dep_date || todayISO()).replaceAll('-', '');
  const arrDate = (train.arr_date || train.dep_date || todayISO()).replaceAll('-', '');
  const depT = (train.dep_time || '00:00').replace(':', '') + '00';
  const arrT = (train.arr_time || '00:00').replace(':', '') + '00';
  const lines = [
    'TimeTrack Rail Journey Plan (Scheduled Reference)',
    `Train: ${train.train_number} ${train.train_name}`,
    `Route: ${train.source} (${train.dep_time}) -> ${train.destination} (${train.arr_time})`,
  ];
  if (deadline) lines.push(`Venue Deadline: ${deadline}`);
  if (typeof adjustedSpare === 'number') lines.push(`Estimated Spare Buffer: ${adjustedSpare} mins`);
  lines.push('Verify live timing on NTES/IRCTC before departure.');
  return `https://calendar.google.com/calendar/render?action=TEMPLATE&text=${title}&dates=${depDate}T${depT}/${arrDate}T${arrT}&details=${encodeURIComponent(lines.join('\n'))}`;
}

function shareJourneyPlan(train, deadline, venueArr, spare) {
  const tag = spare >= 60 ? 'SAFE' : (spare >= 30 ? 'TIGHT' : (spare >= 0 ? 'RISKY' : 'MISSED DEADLINE'));
  const text = [
    `*TimeTrack Rail Journey Plan*`,
    `Train: ${train.train_number} ${train.train_name}`,
    `Route: ${train.source} (${train.dep_time}) → ${train.destination} (${train.arr_time})`,
    `Estimated Venue Arrival: ${venueArr} (Deadline: ${deadline})`,
    `Buffer Status: ${spare >= 0 ? `${spare}m spare (${tag})` : `${Math.abs(spare)}m LATE (${tag})`}`,
    `Note: Scheduled timetable — verify live status on NTES before departure.`,
  ].join('\n');
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text)
      .then(() => showToast('Journey plan copied! Ready to paste in WhatsApp/SMS.'))
      .catch(() => prompt('Copy journey plan:', text));
  } else {
    prompt('Copy journey plan:', text);
  }
}

async function saveTrainToJourneys(train, journeyDate, deadline = '', venueName = '', purpose = 'standard', spare = null, risk = 'Planned') {
  if (!AppState.user) {
    showToast('Please sign in first to save journeys.');
    navigate('profile');
    return;
  }
  const res = await api('/api/journeys', jsonBody('POST', {
    title: `${train.train_number} ${train.train_name}`,
    purpose,
    venue_name: venueName,
    source: train.source,
    destination: train.destination,
    journey_date: journeyDate,
    deadline,
    train_number: train.train_number,
    train_name: train.train_name,
    dep_time: train.dep_time,
    arr_time: train.arr_time,
    venue_travel_minutes: train.venue_travel_minutes || 0,
    spare_minutes: spare,
    risk_tag: risk,
    status: 'Upcoming',
  }));
  if (res.error) showToast(res.error);
  else showToast('Saved to My Journeys!');
}

function sendToDemoBooking(train, journeyDate) {
  $('bookFrom').value = train.source;
  $('bookTo').value = train.destination;
  $('bookDate').value = journeyDate;
  $('bookTrain').value = train.train_number;
  navigate('journeys');
  switchJourneyTab('bookings');
}

function renderStopsTableHtml(stops) {
  if (!stops || !stops.length) return '';
  return `
    <details class="stops-details">
      <summary>View Scheduled Route (${stops.length} stops)</summary>
      <div class="table-wrap mt-1">
        <table class="data-table">
          <thead><tr><th>Station</th><th>Arrival</th><th>Departure</th><th>Day</th></tr></thead>
          <tbody>
            ${stops.map(s => `
              <tr>
                <td><strong>${esc(s.station)}</strong></td>
                <td>${esc(s.arr)}</td>
                <td>${esc(s.dep)}</td>
                <td>Day ${esc(s.day)}</td>
              </tr>
            `).join('')}
          </tbody>
        </table>
      </div>
    </details>
  `;
}

/* --- DEADLINE-FIRST SEARCH --- */
function renderDeadlineResults(data) {
  const wrap = $('planResultsContainer');
  wrap.replaceChildren();
  AppState.lastSearch = data;

  const aiBanner = document.createElement('div');
  aiBanner.className = 'ai-banner mb-2';
  const skipNote = data.skipped_day_count ? ` · ${data.skipped_day_count} non-running` : '';
  aiBanner.innerHTML = `
    <div class="ai-banner-head">
      <span class="trust-pill ${data.ai_mode === 'gemini' ? 'trust-live' : 'trust-scheduled'}">${data.ai_mode === 'gemini' ? 'Gemini AI Recommendation' : 'Journey Recommendation'}</span>
      <span class="trust-pill trust-missed">${esc(data.rejected_count || 0)} late train(s) filtered out${esc(skipNote)}</span>
    </div>
    <p class="ai-banner-text">${esc(data.ai_recommendation || data.message)}</p>
  `;
  wrap.appendChild(aiBanner);

  if (!data.trains || !data.trains.length) {
    const empty = document.createElement('div');
    empty.className = 'empty-state';
    empty.innerHTML = `
      <strong>No scheduled trains arrive before ${esc(data.deadline)}</strong>
      No trains from ${esc(data.source)} to ${esc(data.destination)} can cover ${esc(data.total_transit_minutes)}m transit + reporting buffer in time.
      Consider travelling the evening prior or adjusting your deadline window.
    `;
    wrap.appendChild(empty);
    return;
  }

  const simBox = document.createElement('div');
  simBox.className = 'delay-sim-box mb-2';
  simBox.innerHTML = `
    <div class="flex-row between">
      <div><strong>Delay Stress-Test Simulator</strong> <span style="font-size:12px;color:var(--tight)">(Scenario simulation — not live GPS)</span></div>
      <span class="risk-badge badge-Safe" id="delaySimBadge">+0m (On Time)</span>
    </div>
    <input type="range" id="delaySlider" min="0" max="120" step="5" value="0" aria-label="Simulate delay minutes"/>
    <div class="delay-ticks"><span>0m</span><span>+30m</span><span>+60m</span><span>+90m</span><span>+120m</span></div>
  `;
  wrap.appendChild(simBox);

  const list = document.createElement('div');
  list.id = 'deadlineCardsList';
  list.style.display = 'flex';
  list.style.flexDirection = 'column';
  list.style.gap = '14px';
  wrap.appendChild(list);

  simBox.querySelector('#delaySlider').addEventListener('input', e => renderDeadlineCardsWithDelay(Number(e.target.value)));
  renderDeadlineCardsWithDelay(0);
}

function renderDeadlineCardsWithDelay(delayMins) {
  const data = AppState.lastSearch;
  if (!data || !data.trains) return;
  const badge = $('delaySimBadge');
  if (badge) {
    if (delayMins === 0) { badge.className = 'risk-badge badge-Safe'; badge.textContent = '+0m (On Time)'; }
    else if (delayMins <= 30) { badge.className = 'risk-badge badge-Tight'; badge.textContent = `+${delayMins}m Minor Delay`; }
    else { badge.className = 'risk-badge badge-Missed'; badge.textContent = `+${delayMins}m Heavy Delay`; }
  }

  const list = $('deadlineCardsList');
  list.replaceChildren();
  const transitMins = data.total_transit_minutes || 0;

  data.trains.forEach(train => {
    const simArr = addMinutesHHMM(train.arr_time, delayMins);
    const simVenueArr = addMinutesHHMM(train.venue_arrival_time, delayMins);
    const simSpare = train.spare_minutes - delayMins;
    let riskLabel = 'Safe', riskKey = 'Safe';
    if (simSpare < 0) { riskLabel = 'MISSED DEADLINE'; riskKey = 'Missed'; }
    else if (simSpare < 30) { riskLabel = 'Risky'; riskKey = 'Risky'; }
    else if (simSpare < 60) { riskLabel = 'Tight'; riskKey = 'Tight'; }

    const totalSpan = Math.max(train.ride_minutes + transitMins + Math.max(simSpare, 0), 1);
    const ridePct = Math.round((train.ride_minutes / totalSpan) * 100);
    const transitPct = Math.round((transitMins / totalSpan) * 100);
    const sparePct = Math.max(0, 100 - ridePct - transitPct);

    const card = document.createElement('div');
    card.className = `train-card card-risk-${riskKey}`;
    card.innerHTML = `
      <div class="flex-row between">
        <div>
          <div style="font-size:17px;font-weight:800">${esc(train.train_number)} · ${esc(train.train_name)}</div>
          <div style="font-size:12.5px;color:var(--ink-muted)">
            ${esc(train.train_type)} · ${esc(formatDuration(train.ride_minutes))} · Classes: ${esc(train.classes.join(', '))}
            ${train.is_overnight ? ' · Overnight (Departs ' + esc(train.dep_date) + ')' : ''}
          </div>
        </div>
        <span class="risk-badge badge-${riskKey}">${esc(riskLabel)} · ${simSpare >= 0 ? simSpare + 'm spare' : Math.abs(simSpare) + 'm late'}</span>
      </div>

      <div class="timeline-grid">
        <div class="timeline-step">
          <small>Departs</small>
          <strong>${esc(train.dep_time)}</strong>
          <span>${esc(train.source)}</span>
        </div>
        <div class="timeline-arrow">→</div>
        <div class="timeline-step">
          <small>Arrives (Scheduled${delayMins ? ' +' + delayMins + 'm' : ''})</small>
          <strong>${esc(simArr)}</strong>
          <span>${esc(train.destination)}</span>
        </div>
        <div class="timeline-arrow">→</div>
        <div class="timeline-step">
          <small>Est. Venue Arrival (+${esc(transitMins)}m)</small>
          <strong style="color:${simSpare < 0 ? 'var(--missed)' : 'var(--safe)'}">${esc(simVenueArr)}</strong>
          <span>Deadline ${esc(data.deadline)} · Tolerates +${esc(train.max_tolerable_delay_mins)}m delay</span>
        </div>
      </div>

      <div class="buffer-track">
        <div class="seg-ride" style="width:${ridePct}%"></div>
        <div class="seg-transit" style="width:${transitPct}%"></div>
        <div class="seg-spare-${riskKey}" style="width:${sparePct}%"></div>
      </div>
      <div class="buffer-legend">
        <span>Ride: <b>${esc(formatDuration(train.ride_minutes))}</b></span>
        <span>Transit + Buffer: <b>${esc(transitMins)}m</b></span>
        <span>Spare Buffer: <b>${simSpare >= 0 ? simSpare + 'm' : 'Missed by ' + Math.abs(simSpare) + 'm'}</b></span>
      </div>
      ${renderStopsTableHtml(train.stops)}
      <div class="flex-row mt-2" data-actions></div>
    `;

    const actions = card.querySelector('[data-actions]');
    const saveBtn = document.createElement('button');
    saveBtn.type = 'button'; saveBtn.className = 'btn btn-primary btn-sm'; saveBtn.textContent = 'Save Journey';
    saveBtn.onclick = () => saveTrainToJourneys(train, data.journey_date, data.deadline, data.venue_name, data.persona?.key || 'standard', simSpare, riskLabel);

    const calLink = document.createElement('a');
    calLink.className = 'btn btn-outline btn-sm';
    calLink.href = buildGoogleCalendarUrl(train, data.deadline, simSpare);
    calLink.target = '_blank'; calLink.rel = 'noopener'; calLink.textContent = 'Google Calendar';

    const shareBtn = document.createElement('button');
    shareBtn.type = 'button'; shareBtn.className = 'btn btn-soft btn-sm'; shareBtn.textContent = 'Share Plan';
    shareBtn.onclick = () => shareJourneyPlan(train, data.deadline, simVenueArr, simSpare);

    const irctcLink = document.createElement('a');
    irctcLink.className = 'btn btn-outline btn-sm';
    irctcLink.href = 'https://www.irctc.co.in/nget/train-search';
    irctcLink.target = '_blank'; irctcLink.rel = 'noopener'; irctcLink.textContent = 'Book on IRCTC ↗';

    const demoBtn = document.createElement('button');
    demoBtn.type = 'button'; demoBtn.className = 'btn btn-outline btn-sm'; demoBtn.textContent = 'Demo Booking';
    demoBtn.onclick = () => sendToDemoBooking(train, data.journey_date);

    actions.append(saveBtn, calLink, shareBtn, irctcLink, demoBtn);
    list.appendChild(card);
  });
}

/* --- SMART TRAIN SEARCH --- */
function loadSmartDemo() {
  $('smartSource').value = 'Pune Jn (PUNE)';
  $('smartDest').value = 'Mumbai CSMT (CSMT)';
  $('smartSearchForm').requestSubmit();
}

function renderSmartResults(data) {
  const wrap = $('smartResults');
  wrap.replaceChildren();
  if (!data.trains || !data.trains.length) {
    wrap.innerHTML = `<div class="empty-state"><strong>No matching trains found</strong>Try clearing filters or switching to another corridor (e.g. Pune → CSMT, NDLS → CNB, KOTA → NDLS, PNBE → NDLS, SBC → MAS).</div>`;
    return;
  }
  const info = document.createElement('div');
  info.className = 'notice notice-info mb-2';
  info.innerHTML = `<span>ℹ</span><div>${esc(data.message)}</div>`;
  wrap.appendChild(info);

  data.trains.forEach(train => {
    const card = document.createElement('div');
    card.className = 'train-card mb-2';
    card.innerHTML = `
      <div class="flex-row between">
        <div>
          <div style="font-size:17px;font-weight:800">${esc(train.train_number)} · ${esc(train.train_name)}</div>
          <div style="font-size:12.5px;color:var(--ink-muted)">${esc(train.train_type)} · Runs: ${esc(train.days)}</div>
        </div>
        <span class="trust-pill trust-scheduled">Scheduled</span>
      </div>
      <div class="timeline-grid">
        <div class="timeline-step"><small>Departure</small><strong>${esc(train.dep_time)}</strong><span>${esc(train.source)}</span></div>
        <div class="timeline-arrow">→</div>
        <div class="timeline-step"><small>Arrival</small><strong>${esc(train.arr_time)}</strong><span>${esc(train.destination)}</span></div>
        <div class="timeline-arrow">·</div>
        <div class="timeline-step"><small>Duration / Stops</small><strong>${esc(formatDuration(train.ride_minutes))}</strong><span>${esc(train.intermediate_stops_count)} intermediate stop(s) · ${esc(train.classes.join(', '))}</span></div>
      </div>
      ${renderStopsTableHtml(train.stops)}
      <div class="flex-row mt-2" data-actions></div>
    `;
    const actions = card.querySelector('[data-actions]');
    const saveBtn = document.createElement('button');
    saveBtn.type = 'button'; saveBtn.className = 'btn btn-primary btn-sm'; saveBtn.textContent = 'Save Journey';
    saveBtn.onclick = () => saveTrainToJourneys(train, data.journey_date);
    const calLink = document.createElement('a');
    calLink.className = 'btn btn-outline btn-sm'; calLink.href = buildGoogleCalendarUrl(train, '', null);
    calLink.target = '_blank'; calLink.rel = 'noopener'; calLink.textContent = 'Add to Calendar';
    const irctc = document.createElement('a');
    irctc.className = 'btn btn-outline btn-sm'; irctc.href = 'https://www.irctc.co.in/nget/train-search';
    irctc.target = '_blank'; irctc.rel = 'noopener'; irctc.textContent = 'Check Fare on IRCTC ↗';
    actions.append(saveBtn, calLink, irctc);
    wrap.appendChild(card);
  });
}

/* --- DELAY INTELLIGENCE MATRIX --- */
function loadDelayDemo() {
  $('delaySource').value = 'Pune Jn (PUNE)';
  $('delayDest').value = 'Mumbai CSMT (CSMT)';
  $('delayDeadline').value = '12:00';
  $('delayVenueMins').value = 45;
  $('delayForm').requestSubmit();
}

function renderDelayMatrix(data) {
  const wrap = $('delayMatrixResult');
  if (!data.trains || !data.trains.length) {
    wrap.innerHTML = `<div class="empty-state"><strong>No qualifying trains to stress-test</strong>All trains already miss the ${esc(data.deadline)} deadline on schedule.</div>`;
    return;
  }
  wrap.innerHTML = `
    <div class="card">
      <div class="card-header">
        <div>
          <h3 class="card-title">${esc(data.source)} → ${esc(data.destination)}</h3>
          <p class="card-sub">Deadline ${esc(data.deadline)} · ${esc(data.total_transit_minutes)}m transit + buffer · ${esc(data.note)}</p>
        </div>
        <span class="trust-pill trust-simulated">Simulated Matrix</span>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Train</th>
              <th>Resilience</th>
              ${data.scenarios.map(s => `<th>+${esc(s)}m</th>`).join('')}
            </tr>
          </thead>
          <tbody>
            ${data.trains.map(t => `
              <tr>
                <td><strong>${esc(t.train_number)}</strong><br/><span style="font-size:12px;color:var(--ink-muted)">${esc(t.train_name)}</span></td>
                <td><span class="risk-badge badge-${t.resilience_grade === 'High' ? 'Safe' : (t.resilience_grade === 'Moderate' ? 'Tight' : 'Risky')}">Max +${esc(t.max_tolerable_delay_mins)}m</span></td>
                ${t.outcomes.map(o => {
                  const key = o.remaining_mins < 0 ? 'Missed' : (o.remaining_mins < 30 ? 'Risky' : (o.remaining_mins < 60 ? 'Tight' : 'Safe'));
                  return `<td><span class="risk-badge badge-${key}">${o.remaining_mins >= 0 ? o.remaining_mins + 'm' : o.remaining_mins + 'm'}</span></td>`;
                }).join('')}
              </tr>
            `).join('')}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

document.addEventListener('DOMContentLoaded', () => {
  ['hour12', 'minute12', 'ampm'].forEach(id => $(id)?.addEventListener('change', syncDeadlineTime));

  $('homeQuickForm')?.addEventListener('submit', e => {
    e.preventDefault();
    $('smartSource').value = $('homeSource').value;
    $('smartDest').value = $('homeDest').value;
    $('smartDate').value = $('homeDate').value;
    navigate('search');
    $('smartSearchForm').requestSubmit();
  });

  $('plannerForm')?.addEventListener('submit', async e => {
    e.preventDefault();
    syncDeadlineTime();
    const wrap = $('planResultsContainer');
    wrap.innerHTML = `<div class="card">Analyzing scheduled timetables and arrival buffers...</div>`;
    const data = await api('/api/trains/search', jsonBody('POST', {
      source: $('source').value.trim(),
      destination: $('destination').value.trim(),
      venue_name: $('venueName').value.trim(),
      journey_date: $('journey_date').value,
      deadline: $('deadline').value,
      persona: $('selectedPersona').value || 'standard',
      venue_travel_minutes: Number($('venueTravelInput').value) || 0,
    }));
    if (data.error) {
      wrap.innerHTML = `<div class="notice notice-danger"><span>⚠</span><div>${esc(data.error)}</div></div>`;
      return;
    }
    renderDeadlineResults(data);
  });

  $('smartSearchForm')?.addEventListener('submit', async e => {
    e.preventDefault();
    $('smartResults').innerHTML = `<div class="card">Searching scheduled trains...</div>`;
    const data = await api('/api/trains/smart-search', jsonBody('POST', {
      source: $('smartSource').value.trim(),
      destination: $('smartDest').value.trim(),
      journey_date: $('smartDate').value,
      travel_class: $('smartClass').value,
      train_type: $('smartType').value,
      dep_window: $('smartWindow').value,
      max_stops: $('smartMaxStops').value,
      sort_by: $('smartSort').value,
    }));
    if (data.error) {
      $('smartResults').innerHTML = `<div class="notice notice-danger"><span>⚠</span><div>${esc(data.error)}</div></div>`;
      return;
    }
    renderSmartResults(data);
  });

  $('delayForm')?.addEventListener('submit', async e => {
    e.preventDefault();
    $('delayMatrixResult').innerHTML = `<div class="card">Computing delay scenarios...</div>`;
    const data = await api('/api/delay/analyze', jsonBody('POST', {
      source: $('delaySource').value.trim(),
      destination: $('delayDest').value.trim(),
      journey_date: $('delayDate').value,
      deadline: $('delayDeadline').value,
      venue_travel_minutes: Number($('delayVenueMins').value) || 0,
      persona: $('delayPersona').value,
    }));
    if (data.error) {
      $('delayMatrixResult').innerHTML = `<div class="notice notice-danger"><span>⚠</span><div>${esc(data.error)}</div></div>`;
      return;
    }
    renderDelayMatrix(data);
  });
});
