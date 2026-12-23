/* Генезис юриста — Интеллектуальная мастерская */
(function () {
  'use strict';

  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  let activeTab = 'instructions';
  let overlayEl = null;

  async function api(url, opts) {
    const res = await fetch(url, opts);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
  }

  function ensureButton() {
    const bar = document.querySelector('.topbar-right');
    if (!bar || document.getElementById('btnStage03Hub')) return;
    const btn = document.createElement('button');
    btn.id = 'btnStage03Hub';
    btn.className = 'btn btn-sm';
    btn.textContent = 'Мастерская v3';
    btn.title = 'Этап 03: W14, W16–W23 (Скиллы, Полигон, Интервью, Многоголосие, Анкеты, Обратная связь)';
    btn.addEventListener('click', () => openHub());
    const ref = document.getElementById('btnStage02Hub') || bar.firstChild;
    bar.insertBefore(btn, ref);
  }

  function openHub(tab) {
    if (typeof tab === 'string') activeTab = tab;
    if (!overlayEl) {
      overlayEl = document.createElement('div');
      overlayEl.id = 'stage03Modal';
      overlayEl.className = 'modal-backdrop';
      overlayEl.innerHTML = `
        <div class="modal-box" style="width:min(1080px,96vw);max-height:90vh;display:flex;flex-direction:column;">
          <div class="modal-head">
            <span>Мастерская инструкций и интеллектуальное общение (Stage 03: W14, W16–W23)</span>
            <button class="btn btn-xs btn-ghost" id="btnCloseS03">×</button>
          </div>
          <div class="subtabs" id="s03Tabs" style="padding:0 12px;border-bottom:1px solid var(--border);flex-wrap:wrap;"></div>
          <div class="modal-body" id="s03Body" style="overflow:auto;flex:1;padding:14px;"></div>
        </div>
      `;
      document.body.appendChild(overlayEl);
      overlayEl.querySelector('#btnCloseS03').addEventListener('click', () => overlayEl.classList.add('hidden'));
      overlayEl.addEventListener('click', (e) => { if (e.target === overlayEl) overlayEl.classList.add('hidden'); });
    }
    overlayEl.classList.remove('hidden');
    renderHub();
  }

  const TABS = [
    ['instructions', 'Скиллы и Промпты (W16/W17)'],
    ['playground', 'Полигон A/B (W18)'],
    ['authoring', 'Авторская мастерская (W14)'],
    ['interview', 'Интервью и Анкеты (W20/W22)'],
    ['polyphony', 'Многоголосие (W21)'],
    ['feedback', 'Обратная связь (W23)'],
  ];

  async function renderHub() {
    const tabsEl = document.getElementById('s03Tabs');
    const bodyEl = document.getElementById('s03Body');
    tabsEl.innerHTML = TABS.map(([id, label]) =>
      `<button class="subtab ${activeTab === id ? 'active' : ''}" data-s03-tab="${id}">${esc(label)}</button>`
    ).join('');
    tabsEl.querySelectorAll('[data-s03-tab]').forEach(b => b.addEventListener('click', () => {
      activeTab = b.dataset.s03Tab;
      renderHub();
    }));

    bodyEl.innerHTML = '<div class="muted">Загрузка...</div>';
    try {
      if (activeTab === 'instructions') await renderInstructions(bodyEl);
      else if (activeTab === 'playground') await renderPlayground(bodyEl);
      else if (activeTab === 'authoring') await renderAuthoring(bodyEl);
      else if (activeTab === 'interview') await renderInterview(bodyEl);
      else if (activeTab === 'polyphony') await renderPolyphony(bodyEl);
      else if (activeTab === 'feedback') await renderFeedback(bodyEl);
    } catch (err) {
      bodyEl.innerHTML = `<div class="sim-pill err">Ошибка: ${esc(err.message)}</div>`;
    }
  }

  async function renderInstructions(el) {
    const data = await api('/api/v1/instructions/items');
    el.innerHTML = `
      <table class="tbl"><thead><tr><th>ID</th><th>Тип</th><th>Название</th><th>Происхождение</th><th>Утв. версия</th><th>Версий</th><th></th></tr></thead>
      <tbody>${data.items.map(it => `<tr><td class="mono">${esc(it.item_id)}</td><td class="mono">${esc(it.item_kind)}</td><td>${esc(it.title)}</td><td class="mono">${esc(it.provenance)}</td><td class="mono">v${it.approved_version_no || '—'}</td><td class="mono">${it.versions.length}</td><td><button class="btn btn-xs" data-exp-id="${esc(it.item_id)}">Экспорт</button></td></tr>`).join('')}</tbody></table>
      <div style="margin-top:12px;display:flex;gap:6px;flex-wrap:wrap;align-items:center;">
        <select id="s03ItemId" class="select" style="width:130px;">${data.items.map(it => `<option value="${esc(it.item_id)}">${esc(it.item_id)}</option>`).join('')}</select>
        <input id="s03VerText" class="input" placeholder="Текст новой версии инструкции..." style="flex:1;min-width:220px;" />
        <label style="font-size:12px;"><input type="checkbox" id="s03Approve" checked /> Утвердить</label>
        <button class="btn btn-sm btn-accent" id="s03SaveVer">Сохранить версию + diff</button>
      </div>
      <pre id="s03InstrOut" style="margin-top:10px;background:var(--bg);padding:8px;border:1px solid var(--border);display:none;"></pre>
    `;
    el.querySelectorAll('[data-exp-id]').forEach(b => b.addEventListener('click', async () => {
      const r = await api(`/api/v1/instructions/items/${encodeURIComponent(b.dataset.expId)}/export`);
      const pre = el.querySelector('#s03InstrOut');
      pre.style.display = 'block';
      pre.textContent = r.markdown;
    }));
    el.querySelector('#s03SaveVer').addEventListener('click', async () => {
      const id = el.querySelector('#s03ItemId').value;
      const text = el.querySelector('#s03VerText').value.trim();
      if (!text) return;
      const r = await api(`/api/v1/instructions/items/${encodeURIComponent(id)}/versions`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ body_text: text, provenance: 'author', approve: el.querySelector('#s03Approve').checked })
      });
      await renderInstructions(el);
      const pre = document.getElementById('s03InstrOut');
      if (pre) { pre.style.display = 'block'; pre.textContent = `Сохранена v${r.version_no} (${r.status})\n${r.diff_text}`; }
    });
  }

  async function renderPlayground(el) {
    const [items, runs] = await Promise.all([api('/api/v1/instructions/items'), api('/api/v1/playground/runs')]);
    el.innerHTML = `
      <div style="margin-bottom:8px;"><span class="sim-pill warn">mode=mock · один вопрос, две версии инструкции, оценка юриста</span></div>
      <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px;">
        <input id="s03PgQ" class="input" value="Является ли договор управления МКД публичным по ст. 426 ГК РФ?" style="flex:1;min-width:240px;" />
        <button class="btn btn-sm btn-accent" id="s03PgRun">Сравнить версии SKL-01</button>
      </div>
      <div id="s03PgOut"></div>
      <h4 style="margin:12px 0 6px;">История прогонов (${runs.runs.length})</h4>
      <table class="tbl"><thead><tr><th>ID</th><th>Инструкция</th><th>Версии</th><th>Оценка</th><th>Режим</th></tr></thead>
      <tbody>${runs.runs.slice(0, 6).map(r => `<tr><td class="mono">${esc(r.run_id)}</td><td class="mono">${esc(r.item_id)}</td><td class="mono">v${r.version_a} vs v${r.version_b}</td><td>${esc(r.lawyer_score || '—')}</td><td><span class="sim-pill warn">${esc(r.mode)}</span></td></tr>`).join('') || '<tr><td colspan="5" class="muted">Пока нет прогонов (для A/B нужны ≥2 версии SKL-01)</td></tr>'}</tbody></table>
    `;
    el.querySelector('#s03PgRun').addEventListener('click', async () => {
      const skl = items.items.find(i => i.item_id === 'SKL-01');
      if (!skl || skl.versions.length < 2) {
        el.querySelector('#s03PgOut').innerHTML = '<div class="sim-pill warn">Создайте вторую версию SKL-01 во вкладке «Скиллы и Промпты».</div>';
        return;
      }
      const va = skl.versions[skl.versions.length - 1].version_no;
      const vb = skl.versions[0].version_no;
      const r = await api('/api/v1/playground/ab', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ item_id: 'SKL-01', question: el.querySelector('#s03PgQ').value, version_a: va, version_b: vb, lawyer_score: 'v_new_better' })
      });
      renderPlayground(el);
    });
  }

  async function renderAuthoring(el) {
    const docs = await api('/api/v1/authoring/documents');
    const first = docs.documents[0];
    el.innerHTML = `
      <table class="tbl"><thead><tr><th>ID</th><th>Название</th><th>Версия</th><th>Автор</th><th>Доступ Собирателя</th></tr></thead>
      <tbody>${docs.documents.map(d => `<tr><td class="mono">${esc(d.doc_id)}</td><td>${esc(d.title)}</td><td class="mono">v${d.version_no}</td><td>${esc(d.author)}</td><td>${d.collector_allowed ? '<span class="sim-pill ok">RO</span>' : '<span class="sim-pill warn">Закрыто</span>'}</td></tr>`).join('')}</tbody></table>
      ${first ? `
      <div style="margin-top:12px;display:flex;gap:6px;flex-wrap:wrap;align-items:center;">
        <select id="s03RevKind" class="select" style="width:150px;"><option value="substantive">Содержательная</option><option value="technical">Техническая</option></select>
        <input id="s03RevSummary" class="input" placeholder="Описание правки для ${esc(first.doc_id)}..." style="flex:1;" />
        <button class="btn btn-sm btn-accent" id="s03DoRev">Создать ревизию</button>
      </div>` : ''}
    `;
    const btn = el.querySelector('#s03DoRev');
    if (btn && first) {
      btn.addEventListener('click', async () => {
        await api(`/api/v1/authoring/documents/${encodeURIComponent(first.doc_id)}/revise`, {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            body_text: first.body_text + '\n[Дополнение из мастерской]',
            change_kind: el.querySelector('#s03RevKind').value,
            change_summary: el.querySelector('#s03RevSummary').value || 'Правка этапа 03',
            linked_sources: ['DEMO-101']
          })
        });
        renderAuthoring(el);
      });
    }
  }

  async function renderInterview(el) {
    const [ivs, srvs] = await Promise.all([api('/api/v1/communication/interviews'), api('/api/v1/communication/surveys')]);
    el.innerHTML = `
      <div style="margin-bottom:8px;"><span class="sim-pill warn">Анкеты не заменяют архивное исследование (replaces_archive=false)</span></div>
      <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px;">
        <input id="s03IvQ" class="input" value="Как определять момент сдвига позиции?" style="flex:1;" />
        <input id="s03IvA" class="input" value="По дате осознания принципа в реальном кейсе (recorded_time)." style="flex:1;" />
        <button class="btn btn-sm btn-accent" id="s03IvSave">Завершить первичное интервью</button>
      </div>
      <table class="tbl"><thead><tr><th>ID</th><th>Тип</th><th>Вопрос</th><th>Подтверждено</th></tr></thead>
      <tbody>${ivs.interviews.map(i => `<tr><td class="mono">${esc(i.session_id)}</td><td class="mono">${esc(i.interview_kind)}</td><td>${esc(i.question_text)}</td><td>${i.confirmed ? 'Да' : 'Нет'}</td></tr>`).join('') || '<tr><td colspan="4" class="muted">Интервью пока нет</td></tr>'}</tbody></table>
      <div style="margin-top:12px;font-size:12px;" class="muted">Анкет сохранено: ${srvs.surveys.length}</div>
    `;
    el.querySelector('#s03IvSave').addEventListener('click', async () => {
      await api('/api/v1/communication/interviews', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          interview_kind: 'primary',
          question_text: el.querySelector('#s03IvQ').value,
          question_basis: 'Уточнение битемпорального метода',
          author_answer: el.querySelector('#s03IvA').value,
          confirmed: true
        })
      });
      renderInterview(el);
    });
  }

  async function renderPolyphony(el) {
    const data = await api('/api/v1/communication/polyphony');
    const sess = data.sessions[0];
    if (!sess) { el.innerHTML = '<div class="muted">Нет сессий многоголосия</div>'; return; }
    el.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;flex-wrap:wrap;gap:6px;">
        <div><strong>${esc(sess.topic)}</strong> · Собиратель: <span class="mono">${esc(sess.collector_mode)}</span> · Статус: <span class="sim-pill ok">${esc(sess.status)}</span></div>
        <div style="display:flex;gap:4px;">
          <button class="btn btn-xs" id="s03PolyPause">Пауза</button>
          <button class="btn btn-xs btn-accent" id="s03PolyDone">Завершить</button>
        </div>
      </div>
      <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px;">
        ${sess.roles.map(r => `<span class="sim-pill ${r.is_ai ? 'warn' : 'ok'}">${esc(r.role)} (${r.is_ai ? 'ИИ · ' + esc(r.voice_profile) : 'Автор'})</span>`).join('')}
      </div>
      <table class="tbl"><thead><tr><th>#</th><th>Роль</th><th>Тип</th><th>Адресат</th><th>Реплика</th></tr></thead>
      <tbody>${sess.turns.map(t => `<tr><td class="mono">${t.turn_order}</td><td><strong>${esc(t.speaker_role)}</strong></td><td>${t.is_ai ? '<span class="sim-pill warn">ИИ (mock)</span>' : '<span class="sim-pill ok">Автор</span>'}</td><td class="mono">${esc(t.addressed_to)}</td><td>${esc(t.content)}</td></tr>`).join('')}</tbody></table>
    `;
    el.querySelector('#s03PolyPause').addEventListener('click', async () => {
      await api(`/api/v1/communication/polyphony/${encodeURIComponent(sess.session_id)}/status`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ status: 'paused' }) });
      renderPolyphony(el);
    });
    el.querySelector('#s03PolyDone').addEventListener('click', async () => {
      await api(`/api/v1/communication/polyphony/${encodeURIComponent(sess.session_id)}/status`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ status: 'completed' }) });
      renderPolyphony(el);
    });
  }

  async function renderFeedback(el) {
    const data = await api('/api/v1/feedback/entries');
    el.innerHTML = `
      <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px;">
        <select id="s03FbRole" class="select" style="width:150px;"><option value="lawyer_to_ai">Юрист → ИИ</option><option value="client">Клиент</option><option value="colleague">Коллега</option><option value="editor">Редактор</option><option value="reader">Читатель</option></select>
        <select id="s03FbReact" class="select" style="width:165px;"><option value="accepted">Принято</option><option value="rejected">Отклонено</option><option value="research">Исследование</option><option value="instruction_change">Смена инструкции</option><option value="position_change">Смена позиции</option></select>
        <input id="s03FbComment" class="input" placeholder="Замечание к SKL-01..." style="flex:1;" />
        <button class="btn btn-sm btn-accent" id="s03FbSave">Добавить</button>
      </div>
      <table class="tbl"><thead><tr><th>ID</th><th>Источник</th><th>Объект</th><th>Реакция</th><th>Комментарий</th></tr></thead>
      <tbody>${data.entries.map(e => `<tr><td class="mono">${esc(e.fb_id)}</td><td class="mono">${esc(e.source_role)}</td><td class="mono">${esc(e.target_type)}:${esc(e.target_id)}</td><td class="mono">${esc(e.reaction)}</td><td>${esc(e.comment)}</td></tr>`).join('') || '<tr><td colspan="5" class="muted">Записей пока нет</td></tr>'}</tbody></table>
    `;
    el.querySelector('#s03FbSave').addEventListener('click', async () => {
      const c = el.querySelector('#s03FbComment').value.trim();
      if (!c) return;
      await api('/api/v1/feedback/entries', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ source_role: el.querySelector('#s03FbRole').value, target_type: 'skill', target_id: 'SKL-01', comment: c, reaction: el.querySelector('#s03FbReact').value })
      });
      renderFeedback(el);
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', ensureButton);
  } else {
    ensureButton();
  }
})();
