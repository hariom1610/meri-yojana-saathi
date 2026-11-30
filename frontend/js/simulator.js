/** Pure DOM renderers for transcript, slots, schemes, checklist, kiosk, SMS, and recovery plan. */

const STAGE_ORDER = [
  "GREETING", "CONSENT", "UNDERSTAND", "SUGGEST",
  "PAPERS", "APPLY", "FOLLOW_UP", "REJECTION",
];

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

export function renderSession(session, rateLimit) {
  // Status & meta
  const statusBadge = document.getElementById("call-status-badge");
  if (session.ended) {
    statusBadge.textContent = `Ended (${session.end_reason || "done"})`;
    statusBadge.className = "pill pill-neutral";
  } else if (session.dropped) {
    statusBadge.textContent = "Dropped (Callback Ready)";
    statusBadge.className = "pill pill-danger";
  } else if (session.stage === "KEYPAD_FALLBACK") {
    statusBadge.textContent = "Keypad Fallback";
    statusBadge.className = "pill pill-warn";
  } else {
    statusBadge.textContent = "Connected";
    statusBadge.className = "pill pill-ok";
  }

  document.getElementById("meta-lang").textContent = session.language;
  document.getElementById("meta-consent").textContent =
    session.consent_given === true ? "Consented (90d)" :
    session.consent_given === false ? "Anonymous (No Save)" : "Not asked";
  document.getElementById("stage-badge").textContent = session.stage;

  // Stepper
  const activeIdx = STAGE_ORDER.indexOf(session.stage);
  document.querySelectorAll("#stage-stepper li").forEach((li, idx) => {
    li.className = "";
    if (idx === activeIdx) li.classList.add("active");
    else if (activeIdx > -1 && idx < activeIdx) li.classList.add("done");
  });

  // Transcript
  const transcriptEl = document.getElementById("transcript");
  transcriptEl.innerHTML = session.transcript.map((t) => {
    const cls = t.speaker === "bot" ? "bubble-bot" : t.speaker === "caller" ? "bubble-caller" : "bubble-system";
    const meta = [
      t.speaker.toUpperCase(),
      t.stage,
      t.speaker === "caller" ? `conf:${t.confidence}` : "",
      t.slow_mode ? "SLOW" : "",
    ].filter(Boolean).join(" · ");
    return `
      <div class="bubble ${cls}">
        <div class="bubble-meta">${escapeHtml(meta)}</div>
        <div>${escapeHtml(t.text)}</div>
      </div>
    `;
  }).join("");
  transcriptEl.scrollTop = transcriptEl.scrollHeight;

  // Slots
  const slotsEl = document.getElementById("slots-grid");
  const entries = Object.entries(session.slots || {}).filter(([, v]) => v !== null && v !== undefined && v !== "");
  slotsEl.innerHTML = entries.length
    ? entries.map(([k, v]) => `<span class="slot-chip"><strong>${escapeHtml(k)}:</strong> ${escapeHtml(v)}</span>`).join("")
    : `<span class="muted">No caller facts captured yet.</span>`;

  // Matched Schemes
  const schemesEl = document.getElementById("schemes-list");
  if (session.matched_schemes && session.matched_schemes.length) {
    schemesEl.innerHTML = `<div class="muted" style="margin-bottom:4px;"><em>Prototype rules - always confirm at e-Mitra or 181.</em></div>` +
      session.matched_schemes.map((s) => `
      <div class="scheme-item">
        <strong>${escapeHtml(s.name_hi)}</strong>
        <span class="pill ${s.is_stale ? "pill-warn" : "pill-ok"}">Rules reviewed: ${escapeHtml(s.last_verified)}</span>
        <div style="margin:4px 0;">${escapeHtml(s.disclaimer)}</div>
        <div class="muted">${escapeHtml(s.benefit_summary)}</div>
        <div class="muted" style="margin-top:4px;">Source: <a href="${escapeHtml(s.source_url)}" target="_blank" rel="noopener">${escapeHtml(s.source_url)}</a></div>
      </div>
    `).join("");
  } else {
    schemesEl.innerHTML = `<span class="muted">Schemes appear once basic caller details are gathered.</span>`;
  }

  // Document Checklist
  const checklistEl = document.getElementById("checklist-list");
  const mismatchBanner = document.getElementById("mismatch-banner");
  if (session.checklist && session.checklist.length) {
    mismatchBanner.classList.remove("hidden");
    checklistEl.innerHTML = session.checklist.map((d) => `
      <div class="doc-item ${escapeHtml(d.status)}">
        <div style="display:flex; justify-content:space-between;">
          <strong>${escapeHtml(d.name_hi)}</strong>
          <span class="pill ${d.status === "have" ? "pill-ok" : d.status === "missing" ? "pill-danger" : "pill-neutral"}">${escapeHtml(d.status.toUpperCase())}</span>
        </div>
        <div class="muted">Where: ${escapeHtml(d.where_to_get_hi)}</div>
        <div class="muted">Check: ${escapeHtml(d.mismatch_risk)}</div>
      </div>
    `).join("");
  } else {
    mismatchBanner.classList.add("hidden");
    checklistEl.innerHTML = `<span class="muted">Document checklist builds automatically after scheme match.</span>`;
  }

  // Kiosk
  const kioskEl = document.getElementById("kiosk-box");
  if (session.selected_kiosk) {
    const k = session.selected_kiosk;
    kioskEl.innerHTML = `
      <strong>${escapeHtml(k.name)}</strong> <span class="pill pill-neutral">sample data</span>
      <div class="muted">${escapeHtml(k.address_hi)}</div>
      <div class="muted">Hours: ${escapeHtml(k.hours)}</div>
      <div class="muted" style="margin-top:4px;">${escapeHtml(k.fee_note_hi)}</div>
    `;
  } else {
    kioskEl.innerHTML = `<span class="muted">Pending district/block.</span>`;
  }

  // SMS & Callbacks
  const smsEl = document.getElementById("sms-box");
  const blocks = [];
  (session.sms_log || []).forEach((m) => {
    blocks.push(`<div class="sms-item"><strong>SMS → ${escapeHtml(m.to_masked)}</strong> <span class="pill pill-info">${escapeHtml(m.mode)}</span><pre style="white-space:pre-wrap;margin:4px 0 0;font-family:inherit;">${escapeHtml(m.body)}</pre></div>`);
  });
  (session.callbacks || []).forEach((c) => {
    blocks.push(`<div class="sms-item"><strong>Callback Scheduled</strong><div class="muted">${escapeHtml(c.scheduled_window)} · ${escapeHtml(c.reason)}</div></div>`);
  });
  smsEl.innerHTML = blocks.length ? blocks.join("") : `<span class="muted">No SMS or callbacks scheduled yet.</span>`;

  // Rejection Recovery Card
  const recCard = document.getElementById("recovery-card");
  const recBox = document.getElementById("recovery-box");
  if (session.rejection_recovery) {
    const r = session.rejection_recovery;
    recCard.classList.remove("hidden");
    recBox.innerHTML = `
      <strong>${escapeHtml(r.title)} (${escapeHtml(r.reason_code)})</strong>
      <p style="margin:4px 0;font-size:12px;">${escapeHtml(r.explanation)}</p>
      <ol style="margin:4px 0 6px 18px;padding:0;font-size:12px;">
        ${r.fix_steps.map((s) => `<li>${escapeHtml(s)}</li>`).join("")}
      </ol>
      <div class="muted"><strong>Corrected Docs:</strong> ${escapeHtml(r.corrected_docs.join(", "))}</div>
      <div class="muted" style="margin-top:4px;"><strong>Grievance Route:</strong> ${escapeHtml(r.grievance_route)}</div>
    `;
  } else {
    recCard.classList.add("hidden");
  }

  // Telemetry
  const usedTok = session.tokens_used || 0;
  document.getElementById("tel-tokens").textContent = `${usedTok} / 4000`;
  document.getElementById("token-bar").style.width = `${Math.min(100, Math.round((usedTok / 4000) * 100))}%`;
  if (rateLimit) {
    document.getElementById("tel-rate").textContent = `${rateLimit.used} / ${rateLimit.max} today`;
  }
  document.getElementById("tel-scam").textContent = String(session.scam_warnings_issued || 0);
  document.getElementById("tel-distress").textContent = session.distress_triggered ? "YES (181/112 Issued)" : "No";
}
