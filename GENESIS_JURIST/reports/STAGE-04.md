# Отчёт о выполнении этапа 04 (`STAGE-04`)

**Проект:** GigaLegal Demo 2026 (Редакция 2.0 / Этап 04 из 08)  
**Дата:** 2026-12-22  
**Предыдущий коммит:** `b814975` (`feat(stage-03): intellectual workspace W14 deepened, W16-W23, migration 004, UI hub, and tests`)  
**Резервная копия БД до миграции `005`:** `backups/demo.sqlite3.pre-stage04.bak` (игнорируется `.gitignore`)

---

## 1. Область этапа
Реализованы модули **C01–C15, C18** и интерфейсные контракты **C16–C20**:
- **Read-Only входной шлюз (`C01`):** адаптеры разрешённых типов источников (`consultation_edit`, `book_article_note`, `instruction`, `interview`, `survey`, `dialog`, `polyphony`, `feedback`, `research`, `factcheck`, `news`, `npa`, `tool_result`) с полями `source_id`, `type`, `origin_module`, `author_id`, `created_at`, `observed_at`, `version`, `content_ref`, `content_hash`, `permissions`, `sensitivity`, `provenance`, `demo_flag`, `enabled`.
- **Защита Read-Only:** `PUT /api/v1/collector/sources/{source_id}/content` и `DELETE /api/v1/collector/sources/{source_id}` всегда возвращают HTTP `403` и инкрементируют счётчик заблокированных нарушений для отчёта качества `C18`. Переключение `enabled` изменяет только конфигурацию шлюза, не исходник.
- **Дедупликация:** уникальный индекс `idx_collector_source_dedup(origin_module, content_ref, content_hash)` — повторный источник возвращает `duplicate: true` и не создаёт новое событие.
- **Двигатель наблюдения и экстракции (`C02–C06`):** нормализация (`source.normalized`), классификация/группировка/значимость/очередь (`source.classified`), извлечение единиц знания (`knowledge.extracted`, всегда `confirmation_status='unconfirmed'`), сопоставление с позициями профиля (`knowledge.matched`).
- **Профессиональные события (`C09–C11`):** таблица `collector_event` (`ProfessionalEvent` — 13 типов, включая `shift`, `contradiction`, `method_discovery`, `instruction_change`, `feedback_response`) с сохранением обратной совместимости через ссылку `shift_id` на `shift_object`.
- **Исследователь (`C08`, `C10`, `C12`):** `collector_research` (`prototype_mode='methodology_mock'`, использует механики новостника и фактчекера как методологические прототипы, не поглощая самостоятельные модули `W06`/`W07`), `collector_hypothesis` с доказательствами за/против, альтернативами, историей и статусами (`proposed`, `researching`, `insufficient_data`, `interview`, `confirmed`, `rejected`, `revised`).
- **Вопросы и анти-повтор (`C13`):** `collector_question` с основанием, источниками, приоритетом, ответом и результатом; проверка, не был ли идентичный вопрос уже достоверно отвечен (`question_skipped_as_known`).
- **Интерактивный шлюз и плавающий чат (`C14`, `C15`):** сохранение истории сообщений (`collector_chat_message`, поддержка `modality='voice_mock'`, ссылки на `research_id`/`event_id`/`question_id`, инициирование собирателем), настройки `paused`, `intervention_level` (`silent`/`queue`/`immediate`), `auto_open`.
- **Качество (`C18`):** `GET /api/v1/collector/quality` с отчётом `collector_quality_report`.
- **Контракты `C16–C20`:** `GET /api/v1/collector/contracts/c16-c20`.

---

## 2. Внесённые изменения и файлы
- **Новые файлы:** `app/collector_seed.py`, `app/collector_service.py`, `app/collector_routes.py`, `app/static/collector_v4.js`, `tests/test_stage04_collector.py`, `reports/STAGE-04.md`.
- **Обновлённые файлы:** `app/migrations.py` (обратимая миграция `005_collector_gateway` — 10 новых таблиц + `down_sql`), `app/db.py`, `app/server.py`, `app/registry.py` (`C01`, `C03`, `C04`, `C08`, `C10`, `C12`, `C18`, `MOCK-11`, `MOCK-12`), `app/static/index.html`, `docs/*` (регенерированы через `scripts/generate_stage01_docs.py`), `tests/test_stage03_intellectual.py`.

---

## 3. Миграции БД
- Применена миграция `005` (`collector_gateway`, обратима через `rollback_to(conn, "004")`).
- Проверено на `data/demo.sqlite3`:
  - `migrations`: `['001', '002', '003', '004', '005']`
  - Seed: `collector_source: 5`, `collector_observation: 1`, `collector_knowledge: 1`, `collector_event: 1`, `collector_research: 1`, `collector_hypothesis: 1`, `collector_question: 1`, `collector_chat_message: 1`.

---

## 4. Команды и фактические результаты проверок

### Регенерация документации
```text
$env:PYTHONPATH = "..\zhkh_AI\experiments\workplace_integration\.deps"; ..\zhkh_AI\.venv\Scripts\python.exe scripts\generate_stage01_docs.py
Generated 7 Stage 01 documents in docs
```

### Автотесты (`.\RUN_TESTS.bat`)
```text
Ran 30 tests in 15.193s
OK
```
Все 30 тестов (`test_demo`, `test_stage01_architecture`, `test_stage02_workplace`, `test_stage03_intellectual`, `test_stage04_collector`) пройдены успешно, включая:
- полный приёмочный конвейер `source.discovered → source.normalized → source.classified → knowledge.extracted → knowledge.matched → professional_event.detected → research.started → hypothesis.created → evidence.added → collector_question.created → collector_question.answered`;
- дедупликацию повторного источника (без дубля события);
- сохранение статуса `unconfirmed` для извлечённых знаний;
- защиту от повторного вопроса (анти-повтор);
- блокировку записи и удаления исходника (HTTP `403`);
- совместимость с `shift_object` (`shift_id`);
- обратимость миграции `005`.

### Проверка UI в браузере
Не выполнялась в рамках текущего прогона (для визуальной проверки пользователю достаточно перезапустить `START_DEMO.bat` и открыть кнопку **«Собиратель v4»** в шапке и плавающий чат **«Собиратель»**).

---

## 5. Реализованные и замоканные механизмы
- **Реально работает:** Read-Only реестр источников, `content_hash`-дедупликация, блокировка записи/удаления (`HTTP 403`), хранение наблюдений/знаний/событий/исследований/гипотез/вопросов/чата/настроек/отчётов качества в SQLite WAL, публикация событий в `domain_event`, отчёт качества `C18`, контракты `C16–C20`, анти-повтор вопросов, совместимость `shift_object`.
- **Симулируется (`mock`):** классификатор, оценка значимости и экстрактор единиц знания (`MOCK-11`), исследователь на методологических прототипах новостника/фактчекера (`MOCK-12`), голосовой ввод `voice_mock`.

---

## 6. Незакрытые дефекты и зависимости следующего этапа
- Голосовой ввод/вывод (STT/TTS) остаётся в режиме `voice_mock`.
- Визуальная проверка кабинета `Собиратель v4` в живом браузере не запускалась в этой сессии.
- Следующий этап (05) может опираться на готовые таблицы `collector_*`, события `domain_event` и контракты `C16–C20`.

---

## 7. Статус этапа
Этап **04 из 08** завершён. Переход к этапу 05 не выполнялся.
