/* Генезис юриста — Входной шлюз и кабинет Собирателя */
(function () {
  'use strict';

  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  let activeTab = 'sources';
  let overlayEl = null;

  async function api(url, opts) {
    const res = await fetch(url, opts);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const err = new Error(data.detail || `HTTP ${res.status}`);
      err.status = res.status;
      throw err;
    }
    return data;
  }

  function ensureButton() {
    const bar = document.querySelector('.topbar-right');
    if (!bar || document.getElementById('btnStage04Hub')) return;
    const btn = document.createElement('button');
    btn.id = 'btnStage04Hub';
    btn.className = 'btn btn-sm';
    btn.textContent = 'Собиратель v4';
    btn.title = 'Этап 04: Входной Read-Only шлюз и Собиратель (C01–C15, C18, контракты C16–C20)';
    btn.addEventListener('click', () => openHub());
    const ref = document.getElementById('btnStage03Hub') || bar.firstChild;
    bar.insertBefore(btn, ref);
  }

  const TABS = [
    ['sources', 'Источники (C01)'],
    ['processing', 'Обработка (C02–C06)'],
    ['events', 'События (C09)'],
    ['researches', 'Исследования (C08)'],
    ['hypotheses', 'Гипотезы (C12)'],
    ['contradictions', 'Противоречия (C11)'],
    ['questions', 'Вопросы и интервью (C13)'],
    ['quality', 'Качество (C18)'],
    ['contracts', 'Контракты (C16–C20)'],
  ];

  function openHub(tab) {
    if (typeof tab === 'string') activeTab = tab;
    if (!overlayEl) {
      overlayEl = document.createElement('div');
      overlayEl.id = 'stage04Modal';
      overlayEl.className = 'modal-backdrop';
      overlayEl.innerHTML = `
        <div class="modal-box" style="width:min(1120px,96vw);max-height:92vh;display:flex;flex-direction:column;">
          <div class="modal-head">
            <span>Кабинет Собирателя и Read-Only шлюз (Stage 04: C01–C15, C18)</span>
            <button class="btn btn-xs btn-ghost" id="btnCloseS04">×</button>
          </div>
          <div class="subtabs" id="s04Tabs" style="padding:0 12px;border-bottom:1px solid var(--border);flex-wrap:wrap;"></div>
          <div class="modal-body" id="s04Body" style="overflow:auto;flex:1;padding:14px;"></div>
        </div>
      `;
      document.body.appendChild(overlayEl);
      overlayEl.querySelector('#btnCloseS04').addEventListener('click', () => overlayEl.classList.add('hidden'));
      overlayEl.addEventListener('click', (e) => { if (e.target === overlayEl) overlayEl.classList.add('hidden'); });
    }
    overlayEl.classList.remove('hidden');
    renderHub();
  }

  async function renderHub() {
    const tabsEl = overlayEl.querySelector('#s04Tabs');
    tabsEl.innerHTML = TABS.map(([id, label]) =>
      `<button class="subtab ${activeTab === id ? 'active' : ''}" data-s04-tab="${id}">${esc(label)}</button>`
    ).join('');
    tabsEl.querySelectorAll('[data-s04-tab]').forEach(b =>
      b.addEventListener('click', () => { activeTab = b.dataset.s04Tab; renderHub(); })
    );

    const body = overlayEl.querySelector('#s04Body');
    body.innerHTML = '<div class="muted">Загрузка...</div>';

    try {
      if (activeTab === 'sources') {
        const data = await api('/api/v1/collector/sources');
        body.innerHTML = `
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;gap:8px;flex-wrap:wrap;">
            <div><strong>Read-Only источники</strong> · всего: ${data.count} <span class="sim-pill warn">Запрет записи / удаления / публикации</span></div>
            <button class="btn btn-xs btn-accent" id="s04IngestDemo">Прогнать демо-правку консультации</button>
          </div>
          <table class="table">
            <thead><tr><th>ID</th><th>Тип / Модуль</th><th>Ref</th><th>Хеш</th><th>Права</th><th>Статус</th><th>Действия</th></tr></thead>
            <tbody>
              ${data.sources.map(s => `
                <tr>
                  <td class="mono">${esc(s.source_id)}</td>
                  <td>${esc(s.type)} <span class="muted">(${esc(s.origin_module)})</span></td>
                  <td class="mono" style="font-size:11px;">${esc(s.content_ref)}</td>
                  <td class="mono" style="font-size:11px;">${esc(s.content_hash.slice(0, 10))}…</td>
                  <td><span class="badge">${esc(s.permissions)}</span></td>
                  <td>${esc(s.status)} ${s.enabled ? '' : '<span class="sim-pill warn">откл</span>'}</td>
                  <td style="white-space:nowrap;">
                    <button class="btn btn-xs" data-toggle-src="${esc(s.source_id)}" data-next="${s.enabled ? 0 : 1}">${s.enabled ? 'Откл.' : 'Вкл.'}</button>
                    <button class="btn btn-xs btn-ghost" data-test-ro="${esc(s.source_id)}" title="Проверить блокировку записи (HTTP 403)">Тест RO</button>
                  </td>
                </tr>
              `).join('')}
            </tbody>
          </table>
          <div id="s04SrcStatus" class="muted" style="margin-top:8px;font-size:12px;"></div>
        `;
        body.querySelector('#s04IngestDemo').addEventListener('click', async () => {
          const stamp = new Date().toISOString().slice(11, 19);
          const res = await api('/api/v1/collector/sources/ingest', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              source_type: 'consultation_edit',
              origin_module: 'W01',
              content_ref: `workplace_case:DEMO-101@${stamp}`,
              content_text: `Правка консультации (${stamp}): договор управления МКД не является публичным договором (ст. 426 ГК РФ), условия утверждает ОСС (ст. 162 ЖК РФ).`,
              shift_id: 'SHIFT-101',
            }),
          });
          body.querySelector('#s04SrcStatus').textContent = res.duplicate
            ? res.message
            : `Выполнен конвейер: ${res.events_emitted.join(' → ')} | Знание: ${res.confirmation_status}`;
          setTimeout(() => renderHub(), 350);
        });
        body.querySelectorAll('[data-toggle-src]').forEach(btn => {
          btn.addEventListener('click', async () => {
            await api(`/api/v1/collector/sources/${btn.dataset.toggleSrc}/enabled`, {
              method: 'PATCH',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ enabled: btn.dataset.next === '1' }),
            });
            renderHub();
          });
        });
        body.querySelectorAll('[data-test-ro]').forEach(btn => {
          btn.addEventListener('click', async () => {
            try {
              await api(`/api/v1/collector/sources/${btn.dataset.testRo}/content`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ content_text: 'attempt-write' }),
              });
            } catch (e) {
              body.querySelector('#s04SrcStatus').textContent = `Блокировка Read-Only подтверждена (HTTP ${e.status}): ${e.message}`;
            }
          });
        });
      } else if (activeTab === 'processing') {
        const data = await api('/api/v1/collector/processing');
        body.innerHTML = `
          <h4 style="margin-top:0;">Наблюдения (C02–C04): ${data.observations.length}</h4>
          <table class="table">
            <thead><tr><th>ID</th><th>Источник</th><th>Класс</th><th>Группа</th><th>Значимость</th><th>Очередь</th></tr></thead>
            <tbody>${data.observations.map(o => `<tr><td class="mono">${esc(o.observation_id)}</td><td class="mono">${esc(o.source_id)}</td><td>${esc(o.classification)}</td><td>${esc(o.group_key)}</td><td>${esc(o.significance)}</td><td>${esc(o.queue_status)}</td></tr>`).join('')}</tbody>
          </table>
          <h4 style="margin-top:16px;">Извлечённые знания (C05–C06): ${data.knowledge.length} <span class="sim-pill warn">unconfirmed не утверждается автоматически</span></h4>
          <table class="table">
            <thead><tr><th>ID</th><th>Вид</th><th>Заголовок</th><th>Совпадения</th><th>Статус</th></tr></thead>
            <tbody>${data.knowledge.map(k => `<tr><td class="mono">${esc(k.knowledge_id)}</td><td>${esc(k.unit_kind)}</td><td>${esc(k.title)}</td><td class="mono">${esc((k.matched_position_ids || []).join(', ') || '—')}</td><td><span class="badge">${esc(k.confirmation_status)}</span></td></tr>`).join('')}</tbody>
          </table>
        `;
      } else if (activeTab === 'events' || activeTab === 'contradictions') {
        const q = activeTab === 'contradictions' ? '?event_kind=contradiction' : '';
        const data = await api(`/api/v1/collector/events${q}`);
        body.innerHTML = `
          <div style="margin-bottom:8px;"><strong>${activeTab === 'contradictions' ? 'Противоречия (C11)' : 'Профессиональные события (C09)'}</strong> · ${data.count}</div>
          <table class="table">
            <thead><tr><th>ID</th><th>Тип</th><th>shift_id</th><th>valid / recorded</th><th>Описание</th><th>Статус</th></tr></thead>
            <tbody>${data.events.length ? data.events.map(e => `<tr><td class="mono">${esc(e.event_id)}</td><td><span class="badge">${esc(e.event_kind)}</span></td><td class="mono">${esc(e.shift_id || '—')}</td><td class="mono" style="font-size:11px;">${esc(e.valid_time || '—')} / ${esc(e.recorded_time || '—')}</td><td>${esc(e.summary)}</td><td>${esc(e.status)}</td></tr>`).join('') : '<tr><td colspan="6" class="muted">Записей пока нет.</td></tr>'}</tbody>
          </table>
        `;
      } else if (activeTab === 'researches') {
        const data = await api('/api/v1/collector/researches');
        body.innerHTML = data.researches.map(r => `
          <div class="card" style="margin-bottom:10px;">
            <div style="display:flex;justify-content:space-between;gap:8px;">
              <strong>${esc(r.title)}</strong>
              <span class="sim-pill warn">${esc(r.prototype_mode)}</span>
            </div>
            <div class="muted" style="font-size:12px;margin:4px 0;">ID: <span class="mono">${esc(r.research_id)}</span> · Событие: <span class="mono">${esc(r.event_id)}</span> · Причина: <strong>${esc(r.primary_cause)}</strong> · Статус: ${esc(r.status)}</div>
            <div style="font-size:12.5px;"><strong>Источники:</strong> ${esc((r.sources || []).join(', '))}</div>
            <div style="font-size:12.5px;"><strong>Нормы:</strong> ${esc((r.norms || []).join('; '))}</div>
            <div style="font-size:12.5px;"><strong>Практика:</strong> ${esc((r.practice || []).join('; '))}</div>
          </div>
        `).join('') || '<div class="muted">Исследований пока нет.</div>';
      } else if (activeTab === 'hypotheses') {
        const data = await api('/api/v1/collector/hypotheses');
        body.innerHTML = data.hypotheses.map(h => `
          <div class="card" style="margin-bottom:10px;">
            <div style="display:flex;justify-content:space-between;gap:8px;">
              <strong>${esc(h.hypothesis_id)} · ${esc(h.cause_kind)}</strong>
              <span class="badge">${esc(h.status)}</span>
            </div>
            <div style="margin:6px 0;">${esc(h.statement)}</div>
            <div style="font-size:12px;"><strong>За:</strong> ${esc((h.evidence_for || []).join(' | ') || '—')}</div>
            <div style="font-size:12px;"><strong>Против:</strong> ${esc((h.evidence_against || []).join(' | ') || '—')}</div>
            <div class="muted" style="font-size:11.5px;margin-top:4px;">Альтернативы: ${esc((h.alternatives || []).join(', '))}</div>
          </div>
        `).join('') || '<div class="muted">Гипотез пока нет.</div>';
      } else if (activeTab === 'questions') {
        const data = await api('/api/v1/collector/questions');
        body.innerHTML = data.questions.map(q => `
          <div class="card" style="margin-bottom:10px;">
            <div style="display:flex;justify-content:space-between;gap:8px;">
              <strong>${esc(q.question_id)} · приоритет: ${esc(q.priority)}</strong>
              <span class="badge">${esc(q.status)}</span>
            </div>
            <div style="margin:6px 0;">${esc(q.question_text)}</div>
            <div class="muted" style="font-size:12px;">Основание: ${esc(q.basis)}</div>
            ${q.status === 'answered'
              ? `<div style="margin-top:6px;font-size:12.5px;"><strong>Ответ:</strong> ${esc(q.answer_text)}</div>`
              : `<div style="display:flex;gap:6px;margin-top:8px;"><input class="input" data-ans-input="${esc(q.question_id)}" placeholder="Введите ответ автора..." /><button class="btn btn-xs btn-accent" data-ans-btn="${esc(q.question_id)}">Ответить</button></div>`}
          </div>
        `).join('') || '<div class="muted">Вопросов пока нет.</div>';
        body.querySelectorAll('[data-ans-btn]').forEach(btn => {
          btn.addEventListener('click', async () => {
            const qid = btn.dataset.ansBtn;
            const input = body.querySelector(`[data-ans-input="${qid}"]`);
            if (!input || !input.value.trim()) return;
            await api(`/api/v1/collector/questions/${qid}/answer`, {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ answer_text: input.value.trim() }),
            });
            renderHub();
          });
        });
      } else if (activeTab === 'quality') {
        const q = await api('/api/v1/collector/quality');
        body.innerHTML = `
          <div class="card">
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <strong>Отчёт качества (C18): ${esc(q.report_id)}</strong>
              <span class="badge">score = ${esc(q.score)}</span>
            </div>
            <ul style="margin:10px 0 0 18px;font-size:13px;">
              ${(q.findings || []).map(f => `<li>${esc(f)}</li>`).join('')}
            </ul>
          </div>
        `;
      } else if (activeTab === 'contracts') {
        const data = await api('/api/v1/collector/contracts/c16-c20');
        body.innerHTML = `
          <table class="table">
            <thead><tr><th>Модуль</th><th>Название</th><th>Статус</th><th>Endpoint</th><th>Примечание</th></tr></thead>
            <tbody>${data.contracts.map(c => `<tr><td class="mono">${esc(c.id)}</td><td>${esc(c.name)}</td><td><span class="badge">${esc(c.status)}</span></td><td class="mono" style="font-size:11px;">${esc(c.endpoint)}</td><td>${esc(c.note)}</td></tr>`).join('')}</tbody>
          </table>
        `;
      }
    } catch (e) {
      body.innerHTML = `<div class="card" style="color:var(--danger,#b00020);">Ошибка: ${esc(e.message)}</div>`;
    }
  }

  function wireFloatingChatPersistence() {
    const cabBtn = document.getElementById('btnCollectorCabinet');
    if (cabBtn && !cabBtn.dataset.s04Bound) {
      cabBtn.dataset.s04Bound = '1';
      cabBtn.addEventListener('click', () => openHub('sources'));
    }
    const levelSel = document.getElementById('collectorLevelSelect');
    if (levelSel && !levelSel.dataset.s04Bound) {
      levelSel.dataset.s04Bound = '1';
      levelSel.addEventListener('change', async () => {
        await api('/api/v1/collector/settings', {
          method: 'PATCH',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ intervention_level: levelSel.value }),
        }).catch(() => {});
      });
    }
    const sendBtn = document.getElementById('btnCollectorSend');
    const inputEl = document.getElementById('collectorInput');
    if (sendBtn && inputEl && !sendBtn.dataset.s04Bound) {
      sendBtn.dataset.s04Bound = '1';
      sendBtn.addEventListener('click', () => {
        const text = inputEl.value.trim();
        if (!text) return;
        api('/api/v1/collector/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ content: text, modality: 'text' }),
        }).catch(() => {});
      });
    }
    const voiceBtn = document.getElementById('btnCollectorVoice');
    if (voiceBtn && !voiceBtn.dataset.s04Bound) {
      voiceBtn.dataset.s04Bound = '1';
      voiceBtn.addEventListener('click', () => {
        api('/api/v1/collector/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ content: '[Голосовой mock] Уточнить статус гипотезы по DEMO-101', modality: 'voice_mock' }),
        }).catch(() => {});
      });
    }
  }

  window.openStage04Collector = openHub;
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => { ensureButton(); wireFloatingChatPersistence(); });
  } else {
    ensureButton();
    wireFloatingChatPersistence();
  }
})();
