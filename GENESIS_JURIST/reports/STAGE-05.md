# Отчёт о выполнении этапа 05 (`STAGE-05`)

**Проект:** GigaLegal Demo 2026 (Редакция 2.0 / Этап 05 из 08)  
**Дата:** 2026-12-22  
**Предыдущий коммит:** `fb0915f` (`feat(stage-04): collector gateway C01-C15, C18, contracts C16-C20, migration 005, UI cabinet, and tests`)  
**Резервная копия БД до миграции `006`:** `backups/demo.sqlite3.pre-stage05.bak` (игнорируется `.gitignore`)

---

## 1. Область этапа
Завершены модули **C16–C20** (единая непрерывная модель профессионального слепка, история версий, первичное снятие и пять отдельных графов):
- **Первичное снятие (`C20`):** 12 параллельных задач `profile_init_task` (`blocks_lawyer_work = 0` — юрист продолжает работу в кабинете), таблица охвата источников `profile_source_coverage` по типам. Абсолютный процент полноты намеренно равен `null` (не выдумывается).
- **Модель объектов (`C16`):** единая таблица `profile_object` для 9 типов (`knowledge`, `position`, `principle`, `method`, `operation`, `diagnostic`, `worldview`, `event`, `history_entry`). Мировоззренческие основания помечены флагом `author_disclosed = 1`.
  - Разделены поля происхождения (`origin_kind`), подтверждения (`confirmation_status`) и актуальности (`actuality_status`).
  - Восьмипольная временная модель: `source_created_at`, `first_observed_at`, `emerged_at` (`NULL`, если дата возникновения не доказана), `law_effective_at`, `observed_at`, `author_confirmed_at`, `recorded_at`, `superseded_at`.
  - Сопоставление ИИ и автора (`ai_comparison_json` и `/api/v1/profile/ai-compare`): не выводит изменение мышления из одного изменения стиля (`style_only_change` vs `substantive_shift`).
  - Защита от дубликатов через `UNIQUE(canonical_key)` и запрет авто-утверждения гипотез (`ai_proposal`, `hypothesis`, `reconstruction` всегда создаются с `confirmation_status = 'unconfirmed'`).
- **История и версии (`C19`):** append-only таблица `profile_object_version` и релизы снимков единого профиля `profile_snapshot` (`SNAP-001` `v1.0-initial`, `SNAP-002` `v1.1`). Подтверждение автором создаёт новую версию (`vN+1`), прежняя помечается `superseded` (`superseded_at`) и сохраняется в истории.
- **Пять графов (`C17`):** таблицы `profile_graph_node` и `profile_graph_edge` для 5 отдельных графов (`sources`, `positions`, `principles`, `methods_operations`, `history`), не смешиваемых с правовыми графами рабочего кабинета (`W10`). Узлы кликабельны, происхождение прослеживается через `/api/v1/profile/graphs/{graph_kind}/node/{node_id}/provenance`.
- **События в шину `domain_event`:** `knowledge.confirmed`, `knowledge.rejected`, `profile.updated`, `profile.released`.

---

## 2. Внесённые изменения и файлы
- **Новые файлы:**
  - `app/profile_seed.py`
  - `app/profile_service.py`
  - `app/profile_routes.py`
  - `app/static/profile_v5.js`
  - `tests/test_stage05_profile.py`
  - `reports/STAGE-05.md`
- **Обновлённые файлы:**
  - `app/migrations.py` (обратимая миграция `006_professional_profile` — 7 новых таблиц + `down_sql`)
  - `app/db.py` (вызов `seed_profile_data(conn)`)
  - `app/server.py` (подключение `build_profile_router`)
  - `app/collector_service.py` (обновление `build_c16_c20_contracts`: статус `implemented` для `C16–C20`, `stage: "05"`)
  - `app/registry.py` (`C17` переведён из `planned` в `implemented`)
  - `app/static/index.html` (подключён `/static/profile_v5.js?v=1`)
  - `docs/*` (регенерированы через `scripts/generate_stage01_docs.py`)
  - `tests/test_stage01_architecture.py`, `tests/test_stage04_collector.py` (обновлены устаревшие утверждения о наличии `planned` и точном списке миграций `['001'..'005']`)

---

## 3. Миграции БД
- Применена миграция `006` (`professional_profile`, обратима через `rollback_to(conn, "005")`).
- Проверено на `data/demo.sqlite3`:
  - `migrations`: `['001', '002', '003', '004', '005', '006']`
  - Seed: `profile_object: 13`, `profile_object_version: 15`, `profile_graph_node: 19`, `profile_graph_edge: 13`, `profile_init_task: 12`, `profile_snapshot: 2`.

---

## 4. Команды и фактические результаты проверок

### Регенерация документации и применение миграции `006`
```text
Generated 7 Stage 01 documents in docs
migrations: ['001', '002', '003', '004', '005', '006']
profile_object: 13
versions: 15
graph_nodes: 19
graph_edges: 13
```

### Автотесты (`.\RUN_TESTS.bat`)
```text
Ran 37 tests in 21.886s
OK
```
Все 37 тестов (включая 7 новых тестов `test_stage05_profile.py`) пройдены успешно:
- первичное снятие (12 параллельных неблокирующих задач) и отсутствие ложного % полноты;
- постепенный сдвиг позиции по договору управления МКД (`PO-POS-MKD`: v1 → v2 → v3) с альтернативными причинами и разделением `origin_kind`/`confirmation_status`/`actuality_status`;
- запрет авто-утверждения гипотез и дедупликация по `canonical_key`;
- подтверждение/отклонение/релиз снимка с публикацией `knowledge.confirmed`, `knowledge.rejected`, `profile.updated`, `profile.released`;
- 5 отдельных графов и кликабельная трассировка происхождения узла;
- сравнение ИИ vs Автор (`style_only_change` vs `substantive_shift`);
- статус `implemented` для `C16–C20` и обратимость миграции `006`.

### Проверка UI в браузере
Выполнена через браузерного субагента на свежем сервере `http://127.0.0.1:18891/` (порт `18890` на момент проверки был занят более старым процессом без маршрутов `/api/v1/profile/*`):
- Кнопка **`Слепок v5`** открывает модальный кабинет `Stage 05: C16–C20` без ошибок консоли JS и сетевых ошибок (все запросы `HTTP 200`).
- Проверены вкладки:
  1. **«Обзор и охват (C20)»** — карточки KPI (`13` объектов, `12` подтверждено, `1` ожидает автора, `15` версий, `2` снимка, `10/12` задач, `19 / 13` узлов/рёбер), заметка `absolute_completeness_pct: null` и таблица охвата 6 типов источников.
  2. **«История версий (MKD v1→v3)»** — отображены `v3`, `v2`, `v1` с альтернативными причинами (`practice_change`, `gradual_migration`, `law_change`, `ai_influence`).
  3. **«5 графов профиля (C17)»** — SVG-граф с переключением всех 5 графов; клик по узлу `MKD v3 (2026: непубличный)` (`GN-HIS-3`) обновил правую панель происхождения (реквизиты, `Связи (2)`, объект и `Версий в истории: 3`).

---

## 5. Реализованные и замоканные механизмы
- **Реально работает:** 7 таблиц SQLite WAL (`profile_init_task`, `profile_source_coverage`, `profile_object`, `profile_object_version`, `profile_snapshot`, `profile_graph_node`, `profile_graph_edge`), дедупликация по `canonical_key`, запрет авто-утверждения гипотез, append-only версионирование, выпуск снимков, 5 отдельных графов с трассировкой происхождения, события `knowledge.confirmed`, `knowledge.rejected`, `profile.updated`, `profile.released`, UI-кабинет `Слепок v5`.
- **Симулируется (`mock`):** эвристика сравнения `ИИ vs Автор` (`/api/v1/profile/ai-compare`), синтетический набор источников/интервью/эволюции.

---

## 6. Незакрытые дефекты и зависимости следующего этапа
- Косметическое замечание по UI графов: подписи на рёбрах SVG (`version_of`, `caused_by`) отображаются поверх линий без подложки.
- Существующий процесс на порту `18890` нужно перезапустить (`START_DEMO.bat`), чтобы он подхватил маршруты `/api/v1/profile/*`.
- Следующий этап (06) может опираться на готовые таблицы `profile_*`, 5 графов, снимки `profile_snapshot` и события `domain_event`.

---

## 7. Статус этапа
Этап **05 из 08** завершён. Переход к этапу 06 не выполнялся.
