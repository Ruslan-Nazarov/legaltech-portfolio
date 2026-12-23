/* Генезис юриста — Профессиональный опыт, история версий и графы */
(function () {
  'use strict';

  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  let activeTab = 'overview';
  let activeGraph = 'history';
  let objKindFilter = '';
  let selectedObjectId = 'PO-POS-MKD';
  let selectedNodeProv = null;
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
    if (!bar || document.getElementById('btnStage05Hub')) return;
    const btn = document.createElement('button');
    btn.id = 'btnStage05Hub';
    btn.className = 'btn btn-sm';
    btn.textContent = 'Слепок v5';
    btn.title = 'Этап 05: Профессиональный слепок, история версий и 5 графов (C16–C20)';
    btn.addEventListener('click', () => openHub());
    const ref = document.getElementById('btnStage04Hub') || bar.firstChild;
    bar.insertBefore(btn, ref);
  }

  const TABS = [
    ['overview', 'Обзор и охват (C20)'],
    ['init', 'Первичное снятие (12 задач)'],
    ['objects', 'Модель и объекты (C16)'],
    ['history', 'История версий (MKD v1→v3)'],
    ['graphs', '5 графов профиля (C17)'],
    ['snapshots', 'Снимки слепка (C19)'],
    ['compare', 'ИИ vs Автор'],
  ];

  const GRAPH_TABS = [
    ['sources', 'Источники'],
    ['positions', 'Позиции'],
    ['principles', 'Принципы'],
    ['methods_operations', 'Методы и операции'],
    ['history', 'История'],
  ];

  function openHub(tab) {
    if (typeof tab === 'string') activeTab = tab;
    if (!overlayEl) {
      overlayEl = document.createElement('div');
      overlayEl.id = 'stage05Modal';
      overlayEl.className = 'modal-backdrop';
      overlayEl.innerHTML = `
        <div class="modal-box" style="width:min(1180px,96vw);max-height:92vh;display:flex;flex-direction:column;">
          <div class="modal-head">
            <span>Профессиональный слепок, история и 5 графов (Stage 05: C16–C20)</span>
            <button class="btn btn-xs btn-ghost" id="btnCloseS05">×</button>
          </div>
          <div class="subtabs" id="s05Tabs" style="padding:0 12px;border-bottom:1px solid var(--border);flex-wrap:wrap;"></div>
          <div class="modal-body" id="s05Body" style="overflow:auto;flex:1;padding:14px;"></div>
        </div>
      `;
      document.body.appendChild(overlayEl);
      overlayEl.querySelector('#btnCloseS05').addEventListener('click', () => overlayEl.classList.add('hidden'));
      overlayEl.addEventListener('click', (e) => { if (e.target === overlayEl) overlayEl.classList.add('hidden'); });
    }
    overlayEl.classList.remove('hidden');
    renderHub();
  }

  function badgeStyle(kind) {
    if (kind === 'confirmed' || kind === 'current' || kind === 'completed') return 'background:#e6f4ea;color:#137333;';
    if (kind === 'unconfirmed' || kind === 'waiting_author' || kind === 'under_review') return 'background:#fef7e0;color:#b06000;';
    if (kind === 'rejected' || kind === 'superseded') return 'background:#fce8e6;color:#c5221f;';
    return 'background:#e8f0fe;color:#1967d2;';
  }

  function pill(text, kind) {
    return `<span style="display:inline-block;padding:2px 7px;border-radius:10px;font-size:11px;font-weight:500;${badgeStyle(kind)}">${esc(text)}</span>`;
  }

  async function renderHub() {
    const tabsEl = overlayEl.querySelector('#s05Tabs');
    tabsEl.innerHTML = TABS.map(([id, label]) =>
      `<button class="subtab ${activeTab === id ? 'active' : ''}" data-s05-tab="${id}">${esc(label)}</button>`
    ).join('');
    tabsEl.querySelectorAll('[data-s05-tab]').forEach(b =>
      b.addEventListener('click', () => { activeTab = b.dataset.s05Tab; renderHub(); })
    );

    const body = overlayEl.querySelector('#s05Body');
    body.innerHTML = '<div class="muted">Загрузка...</div>';

    try {
      if (activeTab === 'overview') {
        const [ov, cov] = await Promise.all([
          api('/api/v1/profile/overview'),
          api('/api/v1/profile/source-coverage'),
        ]);
        const c = ov.counts;
        body.innerHTML = `
          <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin-bottom:14px;">
            <div class="card"><div class="muted" style="font-size:11px;">Объектов модели</div><div style="font-size:22px;font-weight:600;">${c.objects}</div></div>
            <div class="card"><div class="muted" style="font-size:11px;">Подтверждено</div><div style="font-size:22px;font-weight:600;color:#137333;">${c.confirmed}</div></div>
            <div class="card"><div class="muted" style="font-size:11px;">Ожидают автора</div><div style="font-size:22px;font-weight:600;color:#b06000;">${c.unconfirmed}</div></div>
            <div class="card"><div class="muted" style="font-size:11px;">Версий (append-only)</div><div style="font-size:22px;font-weight:600;">${c.versions}</div></div>
            <div class="card"><div class="muted" style="font-size:11px;">Снимков слепка</div><div style="font-size:22px;font-weight:600;">${c.snapshots}</div></div>
            <div class="card"><div class="muted" style="font-size:11px;">Задач снятия</div><div style="font-size:22px;font-weight:600;">${c.init_tasks_done}/${c.init_tasks_total}</div></div>
            <div class="card"><div class="muted" style="font-size:11px;">Узлов / рёбер (5 графов)</div><div style="font-size:22px;font-weight:600;">${c.graph_nodes} / ${c.graph_edges}</div></div>
          </div>
          <div class="card" style="margin-bottom:12px;border-left:3px solid #1967d2;">
            <strong>Единая непрерывная модель:</strong> ${ov.single_continuous_model ? 'Да (один профиль эволюционирует через версии)' : 'Нет'} &nbsp;|&nbsp;
            <strong>Абсолютный % полноты:</strong> <code>null</code> (${esc(ov.completeness_note)})
          </div>
          <h4 style="margin:0 0 8px 0;">Охват подключённых источников по типам</h4>
          <table class="table" style="width:100%;font-size:12px;">
            <thead><tr><th>Тип источника</th><th>Подкл.</th><th>Индекс.</th><th>Извлеч.</th><th>Пров. автором</th><th>Пропущ.</th><th>Примечание</th></tr></thead>
            <tbody>
              ${cov.coverage.map(r => `<tr>
                <td><code>${esc(r.source_type)}</code></td>
                <td>${r.connected_count}</td>
                <td>${r.indexed_count}</td>
                <td>${r.extracted_count}</td>
                <td>${r.reviewed_count}</td>
                <td>${r.skipped_count}</td>
                <td class="muted">${esc(r.note)}</td>
              </tr>`).join('')}
            </tbody>
          </table>
        `;
      } else if (activeTab === 'init') {
        const data = await api('/api/v1/profile/init-tasks');
        body.innerHTML = `
          <div class="muted" style="margin-bottom:10px;">Параллельные задачи первичного снятия. Ни одна задача не блокирует работу юриста в кабинете (<code>blocks_lawyer_work = 0</code>).</div>
          <table class="table" style="width:100%;font-size:12px;">
            <thead><tr><th>#</th><th>ID</th><th>Задача</th><th>Волна</th><th>Источники</th><th>Статус</th><th>Комментарий</th></tr></thead>
            <tbody>
              ${data.tasks.map(t => `<tr>
                <td>${t.phase_order}</td>
                <td><code>${esc(t.task_id)}</code></td>
                <td><strong>${esc(t.title)}</strong></td>
                <td><code>${esc(t.parallel_group)}</code></td>
                <td>${t.source_count}</td>
                <td>${pill(t.status, t.status)}</td>
                <td class="muted">${esc(t.notes)}</td>
              </tr>`).join('')}
            </tbody>
          </table>
        `;
      } else if (activeTab === 'objects') {
        const qs = objKindFilter ? `?kind=${encodeURIComponent(objKindFilter)}` : '';
        const data = await api('/api/v1/profile/objects' + qs);
        const kinds = ['', 'position', 'principle', 'method', 'operation', 'diagnostic', 'worldview', 'knowledge', 'event', 'history_entry'];
        body.innerHTML = `
          <div style="display:flex;gap:8px;align-items:center;margin-bottom:10px;flex-wrap:wrap;">
            <span class="muted">Тип объекта:</span>
            <select class="select" id="s05KindFilter" style="width:auto;">
              ${kinds.map(k => `<option value="${k}" ${objKindFilter === k ? 'selected' : ''}>${k || 'Все типы (9)'}</option>`).join('')}
            </select>
            <span class="muted" style="font-size:11.5px;">Поля <code>origin_kind</code>, <code>confirmation_status</code> и <code>actuality_status</code> хранятся раздельно.</span>
          </div>
          <div style="display:grid;gap:10px;">
            ${data.objects.map(o => `
              <div class="card" style="font-size:12px;">
                <div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;margin-bottom:4px;">
                  <div><strong>${esc(o.title)}</strong> <code class="muted">${esc(o.object_id)} v${o.current_version}</code></div>
                  <div style="display:flex;gap:4px;flex-wrap:wrap;">
                    ${pill(o.object_kind, 'info')}
                    ${pill('origin: ' + o.origin_kind, 'info')}
                    ${pill('confirm: ' + o.confirmation_status, o.confirmation_status)}
                    ${pill('actual: ' + o.actuality_status, o.actuality_status)}
                    ${o.author_disclosed ? pill('раскрыто автором', 'confirmed') : ''}
                  </div>
                </div>
                <div style="margin-bottom:6px;">${esc(o.summary)}</div>
                <div class="muted" style="font-size:11px;display:flex;gap:12px;flex-wrap:wrap;">
                  <span>src_created: <code>${esc(o.source_created_at || '—')}</code></span>
                  <span>first_obs: <code>${esc(o.first_observed_at || '—')}</code></span>
                  <span>emerged: <code>${esc(o.emerged_at || 'NULL')}</code></span>
                  <span>law_eff: <code>${esc(o.law_effective_at || '—')}</code></span>
                  <span>confirmed: <code>${esc(o.author_confirmed_at || '—')}</code></span>
                  <span>superseded: <code>${esc(o.superseded_at || '—')}</code></span>
                </div>
                <div style="margin-top:8px;display:flex;gap:6px;">
                  <button class="btn btn-xs" data-s05-history="${esc(o.object_id)}">История версий</button>
                  ${o.confirmation_status === 'unconfirmed' ? `
                    <button class="btn btn-xs btn-accent" data-s05-confirm="${esc(o.object_id)}">Подтвердить автором</button>
                    <button class="btn btn-xs" data-s05-reject="${esc(o.object_id)}">Отклонить</button>
                  ` : ''}
                </div>
              </div>
            `).join('')}
          </div>
        `;
        body.querySelector('#s05KindFilter').addEventListener('change', (e) => { objKindFilter = e.target.value; renderHub(); });
        body.querySelectorAll('[data-s05-history]').forEach(b => b.addEventListener('click', () => {
          selectedObjectId = b.dataset.s05History; activeTab = 'history'; renderHub();
        }));
        body.querySelectorAll('[data-s05-confirm]').forEach(b => b.addEventListener('click', async () => {
          await api(`/api/v1/profile/objects/${encodeURIComponent(b.dataset.s05Confirm)}/confirm`, {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ change_reason: 'Явное подтверждение автором в UI Слепка v5', cause_kind: 'practice_change' }),
          });
          renderHub();
        }));
        body.querySelectorAll('[data-s05-reject]').forEach(b => b.addEventListener('click', async () => {
          await api(`/api/v1/profile/objects/${encodeURIComponent(b.dataset.s05Reject)}/reject`, {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ reason: 'Гипотеза отклонена автором в UI Слепка v5' }),
          });
          renderHub();
        }));
      } else if (activeTab === 'history') {
        const data = await api(`/api/v1/profile/objects/${encodeURIComponent(selectedObjectId)}`);
        const o = data.object;
        body.innerHTML = `
          <div style="margin-bottom:10px;">
            <strong>${esc(o.title)}</strong> <code>${esc(o.object_id)}</code> — текущая версия <strong>v${o.current_version}</strong>
            <div class="muted" style="font-size:11.5px;">Append-only история: подтверждение новой версии сохраняет прежнюю со статусом <code>superseded</code>.</div>
          </div>
          ${o.alt_causes && o.alt_causes.length ? `
            <div class="card" style="margin-bottom:12px;font-size:12px;">
              <strong>Альтернативные причины сдвига:</strong>
              <ul style="margin:6px 0 0 18px;">
                ${o.alt_causes.map(c => `<li><code>${esc(c.cause)}</code> (${esc(c.weight || 'n/a')}): ${esc(c.note)}</li>`).join('')}
              </ul>
            </div>` : ''}
          <div style="display:grid;gap:8px;">
            ${data.versions.map(v => `
              <div class="card" style="font-size:12px;border-left:3px solid ${v.actuality_status === 'current' ? '#137333' : '#9aa0a6'};">
                <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:6px;margin-bottom:4px;">
                  <strong>v${v.version_no} — ${esc(v.title)}</strong>
                  <div style="display:flex;gap:4px;">
                    ${pill(v.origin_kind, 'info')}
                    ${pill(v.confirmation_status, v.confirmation_status)}
                    ${pill(v.actuality_status, v.actuality_status)}
                  </div>
                </div>
                <div style="margin-bottom:4px;">${esc(v.summary)}</div>
                <div class="muted" style="font-size:11px;">
                  Причина: <code>${esc(v.cause_kind)}</code> · ${esc(v.change_reason)} · law_effective_at: <code>${esc(v.law_effective_at || '—')}</code> · recorded_at: <code>${esc(v.recorded_at)}</code> · superseded_at: <code>${esc(v.superseded_at || '—')}</code>
                </div>
              </div>
            `).join('')}
          </div>
        `;
      } else if (activeTab === 'graphs') {
        const g = await api(`/api/v1/profile/graphs/${encodeURIComponent(activeGraph)}`);
        const w = 700, h = 290;
        const n = g.nodes.length || 1;
        const coords = {};
        g.nodes.forEach((node, i) => {
          const angle = (2 * Math.PI * i) / n - Math.PI / 2;
          const rx = n <= 3 ? 210 : 250;
          const ry = 95;
          coords[node.node_id] = {
            x: Math.round(w / 2 + rx * Math.cos(angle)),
            y: Math.round(h / 2 + ry * Math.sin(angle)),
          };
        });
        const svgEdges = g.edges.map(e => {
          const a = coords[e.source_node_id], b = coords[e.target_node_id];
          if (!a || !b) return '';
          const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
          return `
            <line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" stroke="#6b7280" stroke-width="1.5" marker-end="url(#s05Arrow)" />
            <text x="${mx}" y="${my - 5}" text-anchor="middle" font-size="10" fill="#374151">${esc(e.edge_kind)}</text>
          `;
        }).join('');
        const svgNodes = g.nodes.map(node => {
          const p = coords[node.node_id];
          const fill = node.status === 'confirmed' || node.status === 'reviewed' ? '#e6f4ea' : node.status === 'superseded' ? '#fce8e6' : '#fef7e0';
          const stroke = node.status === 'confirmed' || node.status === 'reviewed' ? '#137333' : node.status === 'superseded' ? '#c5221f' : '#b06000';
          return `
            <g class="s05-gnode" data-node-id="${esc(node.node_id)}" style="cursor:pointer;">
              <rect x="${p.x - 95}" y="${p.y - 22}" width="190" height="44" rx="8" fill="${fill}" stroke="${stroke}" stroke-width="1.5" />
              <text x="${p.x}" y="${p.y - 3}" text-anchor="middle" font-size="11" font-weight="600" fill="#111827">${esc(node.label.slice(0, 28))}</text>
              <text x="${p.x}" y="${p.y + 13}" text-anchor="middle" font-size="10" fill="#4b5563">${esc(node.node_kind)} · ${esc(node.status)}</text>
            </g>
          `;
        }).join('');

        body.innerHTML = `
          <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin-bottom:10px;">
            ${GRAPH_TABS.map(([id, lbl]) => `<button class="btn btn-xs ${activeGraph === id ? 'btn-accent' : ''}" data-s05-graph="${id}">${esc(lbl)}</button>`).join('')}
            <span class="muted" style="font-size:11px;margin-left:auto;">Отдельно от правовых графов кабинета (W10)</span>
          </div>
          <div style="display:grid;grid-template-columns:1fr 310px;gap:12px;align-items:start;">
            <div class="card" style="padding:8px;overflow:auto;">
              <svg viewBox="0 0 ${w} ${h}" style="width:100%;height:auto;display:block;">
                <defs>
                  <marker id="s05Arrow" markerWidth="8" markerHeight="6" refX="8" refY="3" orient="auto">
                    <polygon points="0 0, 8 3, 0 6" fill="#6b7280" />
                  </marker>
                </defs>
                ${svgEdges}
                ${svgNodes}
              </svg>
            </div>
            <div class="card" id="s05ProvPanel" style="font-size:12px;">
              ${selectedNodeProv ? `
                <strong>${esc(selectedNodeProv.node.label)}</strong>
                <div class="muted" style="font-size:11px;margin:4px 0;">
                  node_id: <code>${esc(selectedNodeProv.node.node_id)}</code><br/>
                  origin: <code>${esc(selectedNodeProv.node.origin_kind)}</code><br/>
                  status: <code>${esc(selectedNodeProv.node.status)}</code><br/>
                  source_ref: <code>${esc(selectedNodeProv.node.source_ref || '—')}</code><br/>
                  valid_time: <code>${esc(selectedNodeProv.node.valid_time || '—')}</code>
                </div>
                <div style="margin-top:6px;"><strong>Связи (${selectedNodeProv.edges.length}):</strong>
                  <ul style="margin:4px 0 0 16px;">${selectedNodeProv.edges.map(e => `<li><code>${esc(e.edge_kind)}</code>: ${esc(e.label)}</li>`).join('')}</ul>
                </div>
                ${selectedNodeProv.referenced_object ? `
                  <div style="margin-top:6px;padding-top:6px;border-top:1px solid var(--border);">
                    <strong>Объект:</strong> ${esc(selectedNodeProv.referenced_object.title)}<br/>
                    <span class="muted">Версий в истории: ${selectedNodeProv.versions.length}</span>
                  </div>` : ''}
              ` : '<div class="muted">Нажмите на любой узел графа, чтобы проследить происхождение, связи и версии.</div>'}
            </div>
          </div>
        `;
        body.querySelectorAll('[data-s05-graph]').forEach(b => b.addEventListener('click', () => {
          activeGraph = b.dataset.s05Graph; selectedNodeProv = null; renderHub();
        }));
        body.querySelectorAll('.s05-gnode').forEach(el => el.addEventListener('click', async () => {
          const nid = el.dataset.nodeId;
          selectedNodeProv = await api(`/api/v1/profile/graphs/${encodeURIComponent(activeGraph)}/node/${encodeURIComponent(nid)}/provenance`);
          renderHub();
        }));
      } else if (activeTab === 'snapshots') {
        const data = await api('/api/v1/profile/snapshots');
        body.innerHTML = `
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;flex-wrap:wrap;gap:8px;">
            <div class="muted">Релизы единого профессионального слепка (гипотезы не включаются автоматически).</div>
            <button class="btn btn-sm btn-accent" id="btnS05Release">Выпустить новый снимок (profile.released)</button>
          </div>
          <div style="display:grid;gap:8px;">
            ${data.snapshots.map(s => `
              <div class="card" style="font-size:12px;">
                <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:6px;">
                  <strong>${esc(s.version_label)} — ${esc(s.title)}</strong>
                  <code>${esc(s.snapshot_id)}</code>
                </div>
                <div style="margin:4px 0;">${esc(s.changelog)}</div>
                <div class="muted" style="font-size:11px;">
                  Подтверждённых объектов: <strong>${s.confirmed_object_count}</strong> ·
                  Исключено неподтверждённых: <strong>${s.unconfirmed_excluded_count}</strong> ·
                  Абсолютный % полноты: <code>null</code>
                </div>
              </div>
            `).join('')}
          </div>
        `;
        body.querySelector('#btnS05Release').addEventListener('click', async () => {
          await api('/api/v1/profile/snapshots/release', {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title: 'Инкрементальный снимок из UI Слепка v5', changelog: 'Выпуск подтверждённых объектов с сохранением истории.' }),
          });
          renderHub();
        });
      } else if (activeTab === 'compare') {
        body.innerHTML = `
          <div class="muted" style="margin-bottom:10px;">Не выводить изменение мышления из одного изменения стиля текста.</div>
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:10px;">
            <div>
              <label style="font-size:12px;font-weight:600;">Черновик модели (до правки)</label>
              <textarea class="input" id="s05CmpA" rows="4">Договор управления МКД является публичным договором по ст. 426 ГК РФ.</textarea>
            </div>
            <div>
              <label style="font-size:12px;font-weight:600;">Правка автора</label>
              <textarea class="input" id="s05CmpB" rows="4">Договор управления МКД не является публичным договором; условия утверждает ОСС по ст. 162 ЖК РФ.</textarea>
            </div>
          </div>
          <button class="btn btn-sm btn-accent" id="btnS05Compare">Сравнить</button>
          <div id="s05CmpRes" style="margin-top:10px;"></div>
        `;
        body.querySelector('#btnS05Compare').addEventListener('click', async () => {
          const res = await api('/api/v1/profile/ai-compare', {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              before_ai: body.querySelector('#s05CmpA').value,
              author_edit: body.querySelector('#s05CmpB').value,
            }),
          });
          body.querySelector('#s05CmpRes').innerHTML = `
            <div class="card" style="font-size:12px;">
              <div><strong>style_only_change:</strong> <code>${res.style_only_change}</code> &nbsp;|&nbsp; <strong>substantive_shift:</strong> <code>${res.substantive_shift}</code></div>
              <div style="margin-top:4px;">${esc(res.comparison_note)}</div>
            </div>
          `;
        });
      }
    } catch (err) {
      body.innerHTML = `<div class="card" style="color:#c5221f;">Ошибка: ${esc(err.message)}</div>`;
    }
  }

  document.addEventListener('DOMContentLoaded', ensureButton);
  if (document.readyState !== 'loading') ensureButton();
  window.Stage05ProfileHub = { open: openHub };
})();
