# Отчёт о выполнении этапа 03 (`STAGE-03`)

**Проект:** GigaLegal Demo 2026 (Редакция 2.0 / Этап 03 из 08)  
**Дата:** 2026-12-22  
**Предыдущий коммит:** `bec1725` (`feat(stage-02): workplace modules W01-W15, W24-W26, migration 003, live UI workbench, and tests`)  
**Резервная копия БД до миграции `004`:** `backups/demo.sqlite3.pre-stage03.bak` (игнорируется `.gitignore`)

---

## 1. Область этапа
Реализованы модули **W16–W23** и углублена **авторская мастерская W14**:
- **W14:** история ревизий документов (`document_revision`) с типом изменения (`substantive` / `technical`), автором, версиями и связанными источниками (`document.revised`).
- **W16 / W17:** каталог скиллов и промптов (`instruction_item`, `instruction_version`), черновики и утверждённые версии, `unified diff`, экспорт Markdown, происхождение (`author | ai | snapshot`), события `skill.revised`, `prompt.revised`.
- **W18:** полигон A/B двух версий инструкции на одном вопросе (`playground_run`, `mode=mock`, оценка юриста, замечания, повторный тест, событие `skill.tested`).
- **W19:** диалоги (`dialog_thread`, `dialog_message`, `text` / `voice_mock`, разрешение `collector_allowed`).
- **W20:** структурированное интервью (`interview_session`: `primary`, `thematic`, `clarifying`, `conflict`, `shift`, `methodology`; основание вопроса, источники, ответ, уточнение, интерпретация, коррекция, подтверждение, событие `interview.completed`).
- **W21:** многоголосие (`polyphony_session`, `polyphony_turn`: автор + 3 различимые ИИ-роли с `is_ai=1`, голосовыми профилями `mock`, адресатом, очерёдностью, паузой/возобновлением/завершением, режимом Собирателя `observer | participant`, событие `discussion.completed`). Реплики ИИ не приписываются автору.
- **W22:** анкеты (`survey_response`, `replaces_archive=false`).
- **W23:** многоисточниковая обратная связь (`feedback_entry`, роли `client | colleague | editor | reader | lawyer_to_ai`, реакции `accepted | rejected | research | fix | instruction_change | position_change`, событие `feedback.recorded`).

---

## 2. Внесённые изменения и файлы
- **Новые файлы:** `app/intellectual_seed.py`, `app/intellectual_service.py`, `app/intellectual_routes.py`, `app/static/intellectual_v3.js`, `tests/test_stage03_intellectual.py`, `reports/STAGE-03.md`.
- **Обновлённые файлы:** `app/migrations.py` (обратимая миграция `004_intellectual_workspace` — 11 новых таблиц + `down_sql`), `app/db.py`, `app/server.py`, `app/registry.py` (`MOCK-09`, `MOCK-10`, статусы `W14`, `W17`, `W21–W23`), `app/static/index.html`, `docs/*`, `tests/test_stage02_workplace.py`.

---

## 3. Миграции БД
- Применена миграция `004` (`intellectual_workspace`, обратима через `rollback_to(conn, "003")`).
- Проверено на `data/demo.sqlite3`:
  - `migrations`: `['001', '002', '003', '004']`
  - Seed: `instruction_item: 2`, `instruction_version: 2`, `polyphony_session: 1`, `polyphony_turn: 1`.

---

## 4. Команды и фактические результаты проверок

### Автотесты (`.\RUN_TESTS.bat`)
```text
Ran 26 tests in 10.064s
OK
```
Все 26 тестов (`test_demo`, `test_stage01_architecture`, `test_stage02_workplace`, `test_stage03_intellectual`) пройдены успешно.

### Проверка UI в браузере (`http://127.0.0.1:18891/`)
- **0 консольных ошибок**, **0 сетевых ошибок** (`29/29 HTTP 200 OK`).
- **«Мастерская v3»:** открыта чисто.
- **Скиллы и Промпты (`W16`/`W17`):** отображены `SKL-01` и `PRM-01`, экспорт `SKL-01` вернул YAML frontmatter + Markdown.
- **Полигон A/B (`W18`):** отображены бейдж `mode=mock` и таблица истории.
- **Многоголосие (`W21`):** тема, статус `active`, режим Собирателя `participant`, 4 различимые роли (`Автор-юрист`, `Теоретик права`, `Оппонент / Критик`, `Собиратель`) и стенограмма.
- **Интервью и Анкеты (`W20`/`W22`):** явно отображается пометка `replaces_archive=false`.
- Временный сервер на `18891` остановлен.

---

## 5. Реализованные и замоканные механизмы
- **Реально работает:** хранение и версионирование ревизий документов, скиллов и промптов (`unified diff`, экспорт), обратная связь, интервью, анкеты, диалоги, многоголосие (раздельное авторство `is_ai`, статусы, стенограмма), журнал событий `domain_event`.
- **Симулируется (`mock`):** генерация ответов A/B на полигоне (`MOCK-09`), голосовые профили `voice_mock` и генерация реплик ИИ-ролей в многоголосии (`MOCK-10`).

---

## 6. Незакрытые дефекты и зависимости следующего этапа
- Голосовой ввод/вывод (STT/TTS) представлен симуляцией (`modality=voice_mock`).
- Для обновления UI на порту `18890` пользователю нужно перезапустить `START_DEMO.bat`.
- Следующий этап (04) сможет опираться на готовые контракты `W14`, `W16–W23` и журнал событий `domain_event`.

---

## 7. Статус этапа
Этап **03 из 08** завершён. Переход к этапу 04 не выполнялся.
