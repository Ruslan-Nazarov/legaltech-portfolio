/* Генезис юриста — Выходной шлюз и внешняя передача опыта */
(function () {
  'use strict';

  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  let activeTab = 'overview';
  let overlayEl = null;
  let lastQueryResult = null;
  let lastMcpResult = null;
  let diffFromId = 'PKG-ZHKH-1.0';
  let diffToId = 'PKG-ZHKH-1.1';
  let extPkgId = 'PKG-ZHKH-1.1';
  let extQuery = 'Является ли договор управления МКД публичным договором по ст. 426 ГК РФ?';

  const PRODUCT_LABELS = {
    skill: 'Скилл',
    prompt: 'Промпт',
    expert_rule: 'Экспертное правило',
    assistant: 'Ассистент',
    teaching_tool: 'Преподавательский инструмент',
    expert_package: 'Экспертный пакет',
    rest_bundle: 'REST-бандл',
    mcp_bundle: 'MCP-бандл',
  };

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

  function statusPill(status) {
    const styles = {
      published: 'background:#e6f4ea;color:#137333;',
      approved: 'background:#e8f0fe;color:#1967d2;',
      compiled: 'background:#e8f0fe;color:#1967d2;',
      draft: 'background:#fef7e0;color:#b06000;',
      deprecated: 'background:#fce8e6;color:#c5221f;',
      ok: 'background:#e6f4ea;color:#137333;',
      fail: 'background:#fce8e6;color:#c5221f;',
    };
    return `<span style="display:inline-block;padding:2px 7px;border-radius:10px;font-size:11px;font-weight:500;${styles[status] || styles.approved}">${esc(status)}</span>`;
  }

  function ensureButton() {
    const bar = document.querySelector('.topbar-right');
    if (!bar || document.getElementById('btnStage06Hub')) return;
    const btn = document.createElement('button');
    btn.id = 'btnStage06Hub';
    btn.className = 'btn btn-sm';
    btn.textContent = 'Выход v6';
    btn.title = 'Этап 06: Выходной шлюз, пакеты и внешняя платформа (G03, X01–X04)';
    btn.addEventListener('click', () => openHub());
    const ref = document.getElementById('btnStage05Hub') || bar.firstChild;
    bar.insertBefore(btn, ref);
  }

  const TABS = [
    ['overview', 'Обзор и продукты'],
    ['packages', 'Пакеты и релизы (G03)'],
    ['diff', 'Сравнение выпусков (diff)'],
    ['external', 'Внешняя платформа'],
    ['mcp_logs', 'REST / MCP и журнал'],
  ];

  function openHub(tab) {
    if (typeof tab === 'string') activeTab = tab;
    if (!overlayEl) {
      overlayEl = document.createElement('div');
      overlayEl.id = 'stage06Modal';
      overlayEl.className = 'modal-backdrop';
      overlayEl.innerHTML = `
        <div class="modal-box" style="width:min(1180px,96vw);max-height:92vh;display:flex;flex-direction:column;">
          <div class="modal-head">
            <span>Выходной шлюз и внешняя платформа (Stage 06: G03, X01–X04)</span>
            <button class="btn btn-xs btn-ghost" id="btnCloseS06">×</button>
          </div>
          <div class="subtabs" id="s06Tabs" style="padding:0 12px;border-bottom:1px solid var(--border);flex-wrap:wrap;"></div>
          <div class="modal-body" id="s06Body" style="overflow:auto;flex:1;padding:14px;"></div>
        </div>
      `;
      document.body.appendChild(overlayEl);
      overlayEl.querySelector('#btnCloseS06').addEventListener('click', () => overlayEl.classList.add('hidden'));
      overlayEl.addEventListener('click', (e) => { if (e.target === overlayEl) overlayEl.classList.add('hidden'); });
    }
    overlayEl.classList.remove('hidden');
    renderHub();
  }

  async function renderHub() {
    const tabsEl = overlayEl.querySelector('#s06Tabs');
    tabsEl.innerHTML = TABS.map(([id, label]) =>
      `<button class="subtab ${activeTab === id ? 'active' : ''}" data-s06-tab="${id}">${esc(label)}</button>`
    ).join('');
    tabsEl.querySelectorAll('[data-s06-tab]').forEach(b =>
      b.addEventListener('click', () => { activeTab = b.dataset.s06Tab; renderHub(); })
    );

    const body = overlayEl.querySelector('#s06Body');
    body.innerHTML = '<div class="muted">Загрузка...</div>';

    try {
      if (activeTab === 'overview') await renderOverview(body);
      else if (activeTab === 'packages') await renderPackages(body);
      else if (activeTab === 'diff') await renderDiff(body);
      else if (activeTab === 'external') await renderExternal(body);
      else if (activeTab === 'mcp_logs') await renderMcpLogs(body);
    } catch (e) {
      body.innerHTML = `<div class="notice-bar" style="border-color:#c5221f;color:#c5221f;">Ошибка: ${esc(e.message)}</div>`;
    }
  }

  async function renderOverview(body) {
    const ov = await api('/api/v1/output/overview');
    body.innerHTML = `
      <div class="notice-bar ok" style="margin-bottom:12px;">
        <span><strong>Контур выхода (G03):</strong> публикация возможна только после проверок подтверждения, актуальности, условий, исключения клиентской фактуры и явного утверждения автором. Прямое редактирование собирателем запрещено.</span>
      </div>
      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px;margin-bottom:14px;">
        <div class="panel" style="padding:10px;"><div class="muted" style="font-size:11px;">Всего пакетов</div><div style="font-size:22px;font-weight:600;">${ov.total_packages}</div></div>
        <div class="panel" style="padding:10px;"><div class="muted" style="font-size:11px;">Опубликовано</div><div style="font-size:22px;font-weight:600;color:#137333;">${ov.published_packages}</div></div>
        <div class="panel" style="padding:10px;"><div class="muted" style="font-size:11px;">Черновиков (скрыто)</div><div style="font-size:22px;font-weight:600;color:#b06000;">${ov.draft_packages}</div></div>
        <div class="panel" style="padding:10px;"><div class="muted" style="font-size:11px;">Внешних запросов</div><div style="font-size:22px;font-weight:600;">${ov.external_requests}</div></div>
        <div class="panel" style="padding:10px;"><div class="muted" style="font-size:11px;">Заблокировано (403/404)</div><div style="font-size:22px;font-weight:600;color:#c5221f;">${ov.blocked_requests}</div></div>
        <div class="panel" style="padding:10px;"><div class="muted" style="font-size:11px;">Обратная связь</div><div style="font-size:22px;font-weight:600;">${ov.feedback_submissions}</div></div>
      </div>
      <div class="panel" style="margin-bottom:12px;">
        <div class="panel-head"><span class="panel-title">Типы выходных продуктов</span></div>
        <div class="panel-body" style="display:flex;flex-wrap:wrap;gap:6px;">
          ${ov.product_kinds.map(k => `<span class="sim-pill" style="background:#e8f0fe;color:#1967d2;">${esc(PRODUCT_LABELS[k] || k)} (<code>${esc(k)}</code>)</span>`).join('')}
        </div>
      </div>
      <div class="panel">
        <div class="panel-head"><span class="panel-title">Границы изоляции выходного шлюза</span></div>
        <div class="panel-body tight">
          <table class="tbl">
            <thead><tr><th>Политика</th><th>Значение</th></tr></thead>
            <tbody>
              <tr><td>Черновики доступны внешней платформе</td><td>${statusPill('ok')} <strong>Нет (false)</strong></td></tr>
              <tr><td>Клиентская фактура / ПДн включаются в пакет</td><td>${statusPill('ok')} <strong>Нет (false)</strong></td></tr>
              <tr><td>Произвольный доступ к архиву через MCP</td><td>${statusPill('ok')} <strong>Нет (false)</strong></td></tr>
              <tr><td>Произвольный доступ к интервью через MCP</td><td>${statusPill('ok')} <strong>Нет (false)</strong></td></tr>
              <tr><td>Прямая публикация собирателем без автора</td><td>${statusPill('ok')} <strong>Нет (false)</strong></td></tr>
            </tbody>
          </table>
        </div>
      </div>
    `;
  }

  async function renderPackages(body) {
    const data = await api('/api/v1/output/packages');
    const rows = data.packages.map(p => `
      <tr>
        <td class="mono"><strong>${esc(p.package_id)}</strong><div class="muted" style="font-size:10.5px;">${esc(p.version)} · ${esc(p.product_kind)}</div></td>
        <td>
          <div style="font-weight:500;">${esc(p.title)}</div>
          <div class="muted" style="font-size:11px;">Область: ${esc(p.domain_scope)} · Автор: ${esc(p.author_label)}</div>
          <div class="muted" style="font-size:11px;">Позиции: <code>${esc(p.selected_position_ids.join(', ') || '—')}</code> | Принципы: <code>${esc(p.selected_principle_ids.join(', ') || '—')}</code> | Методы: <code>${esc(p.selected_method_ids.join(', ') || '—')}</code></div>
          <div class="muted" style="font-size:10.5px;">Checksum: <code>${esc(p.checksum)}</code> · Происхождение: ${p.provenance.length} ссыл.</div>
        </td>
        <td>${statusPill(p.status)}<div class="muted" style="font-size:10.5px;margin-top:3px;">${p.approved_by ? `Утв.: ${esc(p.approved_by)}` : 'Не утверждён'}</div></td>
        <td style="font-size:11px;">
          <div>Подтв.: ${p.confirmation_check_passed ? '✓' : '✗'} | Актуал.: ${p.actuality_check_passed ? '✓' : '✗'}</div>
          <div>Усл.: ${p.conditions_check_passed ? '✓' : '✗'} | ПДн-фильтр: ${p.privacy_check_passed ? '✓' : '✗'}</div>
        </td>
        <td style="white-space:nowrap;">
          ${p.status === 'draft' ? `<button class="btn btn-xs" data-pkg-compile="${esc(p.package_id)}">Скомпилировать</button>` : ''}
          ${p.status === 'compiled' ? `<button class="btn btn-xs btn-accent" data-pkg-approve="${esc(p.package_id)}">Утвердить</button>` : ''}
          ${p.status === 'approved' ? `<button class="btn btn-xs btn-accent" data-pkg-publish="${esc(p.package_id)}">Опубликовать</button>` : ''}
          ${p.status === 'published' ? `<button class="btn btn-xs" data-pkg-try="${esc(p.package_id)}">Открыть →</button>` : ''}
        </td>
      </tr>
    `).join('');

    body.innerHTML = `
      <div class="panel" style="margin-bottom:12px;">
        <div class="panel-head"><span class="panel-title">Реестр экспертных пакетов и версий</span></div>
        <div class="panel-body tight">
          <table class="tbl">
            <thead><tr><th>ID / Версия</th><th>Состав, область, checksum</th><th>Статус</th><th>Проверки</th><th>Действие</th></tr></thead>
            <tbody>${rows}</tbody>
          </table>
        </div>
      </div>
      <div id="s06PkgActionMsg" class="muted" style="font-size:12px;"></div>
    `;

    const msgEl = body.querySelector('#s06PkgActionMsg');
    body.querySelectorAll('[data-pkg-compile]').forEach(btn => btn.addEventListener('click', async () => {
      try {
        await api(`/api/v1/output/packages/${encodeURIComponent(btn.dataset.pkgCompile)}/compile`, { method: 'POST' });
        msgEl.textContent = 'Пакет скомпилирован (событие package.compiled записано).';
        renderHub();
      } catch (e) {
        msgEl.innerHTML = `<span style="color:#c5221f;"><strong>Отказ компиляции:</strong> ${esc(e.message)}</span>`;
      }
    }));
    body.querySelectorAll('[data-pkg-approve]').forEach(btn => btn.addEventListener('click', async () => {
      try {
        await api(`/api/v1/output/packages/${encodeURIComponent(btn.dataset.pkgApprove)}/approve`, {
          method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ author_id: 'expert-civil-zhkh' }),
        });
        renderHub();
      } catch (e) { msgEl.textContent = e.message; }
    }));
    body.querySelectorAll('[data-pkg-publish]').forEach(btn => btn.addEventListener('click', async () => {
      try {
        await api(`/api/v1/output/packages/${encodeURIComponent(btn.dataset.pkgPublish)}/publish`, {
          method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ published_by: 'expert-civil-zhkh' }),
        });
        renderHub();
      } catch (e) { msgEl.textContent = e.message; }
    }));
    body.querySelectorAll('[data-pkg-try]').forEach(btn => btn.addEventListener('click', () => {
      extPkgId = btn.dataset.pkgTry;
      activeTab = 'external';
      renderHub();
    }));
  }

  async function renderDiff(body) {
    const pkgData = await api('/api/v1/output/packages');
    const opts = pkgData.packages.map(p => `<option value="${esc(p.package_id)}">${esc(p.package_id)} (${esc(p.version)} · ${esc(p.status)})</option>`).join('');
    const diff = await api(`/api/v1/output/packages/diff?from_id=${encodeURIComponent(diffFromId)}&to_id=${encodeURIComponent(diffToId)}`);

    body.innerHTML = `
      <div style="display:flex;gap:8px;align-items:center;margin-bottom:12px;flex-wrap:wrap;">
        <label class="muted">Базовый:</label>
        <select class="select" id="s06DiffFrom" style="width:auto;">${opts}</select>
        <label class="muted">→ Новый:</label>
        <select class="select" id="s06DiffTo" style="width:auto;">${opts}</select>
        <button class="btn btn-sm btn-accent" id="s06RunDiff">Сравнить</button>
      </div>
      <div style="display:flex;gap:10px;flex-wrap:wrap;margin-bottom:10px;font-size:12px;">
        <span><strong>+ Позиции:</strong> <code>${esc(diff.added_positions.join(', ') || '—')}</code></span>
        <span><strong>+ Принципы:</strong> <code>${esc(diff.added_principles.join(', ') || '—')}</code></span>
        <span><strong>+ Методы:</strong> <code>${esc(diff.added_methods.join(', ') || '—')}</code></span>
      </div>
      <div class="panel">
        <div class="panel-head"><span class="panel-title">Unified diff (${esc(diff.from_package.version)} → ${esc(diff.to_package.version)})</span></div>
        <div class="panel-body">
          <pre class="mono" style="font-size:11.5px;white-space:pre-wrap;margin:0;max-height:380px;overflow:auto;">${esc(diff.unified_diff)}</pre>
        </div>
      </div>
    `;
    body.querySelector('#s06DiffFrom').value = diffFromId;
    body.querySelector('#s06DiffTo').value = diffToId;
    body.querySelector('#s06RunDiff').addEventListener('click', () => {
      diffFromId = body.querySelector('#s06DiffFrom').value;
      diffToId = body.querySelector('#s06DiffTo').value;
      renderHub();
    });
  }

  async function renderExternal(body) {
    const pkgData = await api('/api/v1/output/packages');
    const opts = pkgData.packages.map(p =>
      `<option value="${esc(p.package_id)}">${esc(p.package_id)} (${esc(p.version)} · ${esc(p.status)})</option>`
    ).join('');

    let resultHtml = '';
    if (lastQueryResult) {
      if (lastQueryResult.error) {
        resultHtml = `<div class="notice-bar" style="border-color:#c5221f;color:#c5221f;margin-top:10px;"><strong>HTTP ${esc(lastQueryResult.status)}:</strong> ${esc(lastQueryResult.error)}</div>`;
      } else {
        const elems = (lastQueryResult.used_elements || []).map(el =>
          `<li><code>${esc(el.object_id)}</code> (${esc(el.version)}) — ${esc(el.title)} <span class="muted">${esc(el.allowed_link)}</span></li>`
        ).join('');
        resultHtml = `
          <div style="margin-top:12px;">
            <div class="notice-bar ok" style="margin-bottom:8px;"><span><strong>Синтетическое сравнение:</strong> ${esc(lastQueryResult.disclaimer)}</span></div>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:10px;">
              <div class="panel"><div class="panel-head"><span class="panel-title">1. Базовый ответ (без пакета)</span></div><div class="panel-body">${esc(lastQueryResult.base_answer)}</div></div>
              <div class="panel"><div class="panel-head"><span class="panel-title">2. Уточнённый ответ (${esc(lastQueryResult.package_id)} ${esc(lastQueryResult.package_version)})</span></div><div class="panel-body">${esc(lastQueryResult.refined_answer)}</div></div>
            </div>
            <div class="panel" style="margin-bottom:10px;">
              <div class="panel-head"><span class="panel-title">3. Использованные элементы и разрешённые ссылки (Журнал: <code>${esc(lastQueryResult.request_id)}</code>)</span></div>
              <div class="panel-body"><ul style="margin:0;padding-left:18px;font-size:12px;">${elems}</ul></div>
            </div>
            <div class="panel">
              <div class="panel-head"><span class="panel-title">4. Обратная связь через входной шлюз (G01 / G04)</span></div>
              <div class="panel-body" style="display:flex;gap:8px;align-items:center;">
                <input class="input" id="s06FbText" placeholder="Замечание или условие (ПДн автоматически маскируются)..." style="flex:1;" />
                <button class="btn btn-sm" id="s06FbSend">Отправить</button>
              </div>
              <div id="s06FbStatus" class="muted" style="padding:0 12px 10px;font-size:11.5px;"></div>
            </div>
          </div>
        `;
      }
    }

    body.innerHTML = `
      <div class="panel">
        <div class="panel-head"><span class="panel-title">Внешний запрос к экспертному пакету (черновики отклоняются с HTTP 403)</span></div>
        <div class="panel-body" style="display:flex;flex-direction:column;gap:8px;">
          <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
            <select class="select" id="s06ExtPkg" style="width:auto;">${opts}</select>
            <input class="input" id="s06ExtQuery" style="flex:1;min-width:260px;" value="${esc(extQuery)}" />
            <button class="btn btn-sm btn-accent" id="s06ExtRun">Выполнить запрос</button>
          </div>
        </div>
      </div>
      ${resultHtml}
    `;
    body.querySelector('#s06ExtPkg').value = extPkgId;
    body.querySelector('#s06ExtRun').addEventListener('click', async () => {
      extPkgId = body.querySelector('#s06ExtPkg').value;
      extQuery = body.querySelector('#s06ExtQuery').value;
      try {
        lastQueryResult = await api('/api/v1/output/external/query', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ package_id: extPkgId, query: extQuery, transport: 'EXTERNAL_UI' }),
        });
      } catch (e) {
        lastQueryResult = { error: e.message, status: e.status || 400 };
      }
      renderHub();
    });

    const fbBtn = body.querySelector('#s06FbSend');
    if (fbBtn) {
      fbBtn.addEventListener('click', async () => {
        const text = body.querySelector('#s06FbText').value.trim();
        if (!text) return;
        const resp = await api('/api/v1/output/external/feedback', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            request_id: lastQueryResult.request_id,
            package_id: lastQueryResult.package_id,
            package_version: lastQueryResult.package_version,
            text,
          }),
        });
        body.querySelector('#s06FbStatus').textContent = `Принято в ${resp.feedback.routed_to_gateway} (ID: ${resp.feedback.feedback_id}, ПДн скрыто: ${resp.feedback.pii_redacted ? 'да' : 'нет'}).`;
        body.querySelector('#s06FbText').value = '';
      });
    }
  }

  async function renderMcpLogs(body) {
    const [logsData, fbData] = await Promise.all([
      api('/api/v1/output/external/logs?limit=25'),
      api('/api/v1/output/external/feedback?limit=15'),
    ]);
    const mcpTools = [
      ['ping', {}],
      ['list_published_packages', {}],
      ['fetch_published_principles', { package_id: 'PKG-ZHKH-1.1' }],
      ['fetch_published_methods', { package_id: 'PKG-ZHKH-1.1' }],
      ['list_package_versions', {}],
      ['fetch_published_principles', { package_id: 'PKG-ZHKH-DRAFT-01' }],
      ['fetch_archive', {}],
    ];
    body.innerHTML = `
      <div class="panel" style="margin-bottom:12px;">
        <div class="panel-head"><span class="panel-title">Проверка MCP Read-Only инструментов (включая отказы доступа)</span></div>
        <div class="panel-body">
          <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:8px;">
            ${mcpTools.map(([name, args], idx) => {
              const label = name === 'fetch_published_principles' && args.package_id === 'PKG-ZHKH-DRAFT-01'
                ? 'draft (ожидаем отказ)'
                : (name === 'fetch_archive' ? 'fetch_archive (отказ)' : name);
              return `<button class="btn btn-xs" data-mcp-idx="${idx}">${esc(label)}</button>`;
            }).join('')}
          </div>
          ${lastMcpResult ? `<pre class="mono" style="font-size:11px;max-height:220px;overflow:auto;margin:0;padding:8px;background:var(--surface);border:1px solid var(--border);border-radius:6px;">${esc(JSON.stringify(lastMcpResult, null, 2))}</pre>` : '<div class="muted" style="font-size:12px;">Нажмите инструмент для фактического вызова MCP.</div>'}
        </div>
      </div>
      <div class="panel" style="margin-bottom:12px;">
        <div class="panel-head"><span class="panel-title">Журнал внешних запросов (<code>external_request_log</code>, ${logsData.logs.length})</span></div>
        <div class="panel-body tight">
          <table class="tbl">
            <thead><tr><th>ID</th><th>Транспорт</th><th>Пакет</th><th>HTTP</th><th>Вопрос / причина отказа</th></tr></thead>
            <tbody>
              ${logsData.logs.map(l => `
                <tr>
                  <td class="mono">${esc(l.request_id)}</td>
                  <td>${esc(l.transport)}</td>
                  <td class="mono">${esc(l.package_id || '—')} ${esc(l.package_version || '')}</td>
                  <td>${statusPill(l.http_status >= 400 ? 'fail' : 'ok')} ${l.http_status}</td>
                  <td style="font-size:11.5px;">${esc(l.blocked_reason || l.query_text)}</td>
                </tr>
              `).join('') || '<tr><td colspan="5" class="muted">Запросов пока нет</td></tr>'}
            </tbody>
          </table>
        </div>
      </div>
      <div class="panel">
        <div class="panel-head"><span class="panel-title">Обратная связь из внешней платформы (${fbData.feedback.length})</span></div>
        <div class="panel-body tight">
          <table class="tbl">
            <thead><tr><th>ID</th><th>Шлюз</th><th>Пакет</th><th>Обезличенный текст</th></tr></thead>
            <tbody>
              ${fbData.feedback.map(f => `
                <tr>
                  <td class="mono">${esc(f.feedback_id)}</td>
                  <td><code>${esc(f.routed_to_gateway)}</code></td>
                  <td class="mono">${esc(f.package_id || '—')}</td>
                  <td style="font-size:11.5px;">${esc(f.sanitized_text)}</td>
                </tr>
              `).join('') || '<tr><td colspan="4" class="muted">Записей обратной связи пока нет</td></tr>'}
            </tbody>
          </table>
        </div>
      </div>
    `;
    body.querySelectorAll('[data-mcp-idx]').forEach(btn => btn.addEventListener('click', async () => {
      const [name, args] = mcpTools[Number(btn.dataset.mcpIdx)];
      lastMcpResult = await api('/api/v1/mcp/call', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tool_name: name, arguments: args }),
      });
      renderHub();
    }));
  }

  document.addEventListener('DOMContentLoaded', () => {
    ensureButton();
    setTimeout(ensureButton, 800);
  });
})();
