# EVENTS — Устойчивый журнал и локальный диспетчер событий

Реализация: `app/event_bus.py` (таблицы `domain_event` и `event_dispatch_log` в SQLite WAL).

## 1. Механизмы
- **Устойчивый журнал:** каждое событие записывается в append-only таблицу `domain_event` до диспетчеризации.
- **Идемпотентность:** при повторной публикации с тем же `idempotency_key` или `event_id` возвращается `DispatchReceipt(duplicate=True, stored=False)` без создания дубля и повторного запуска обработчиков.
- **Обработка ошибок и повтор:** результат каждого обработчика фиксируется в `event_dispatch_log(status, attempts, last_error, output_json)`. Метод `EventBus.retry_failed(conn, event_id)` повторяет только упавшие обработчики с инкрементом `attempts`.
- **Обратная совместимость:** legacy-таблица `position_event` продолжает заполняться параллельно для всех шагов walkthrough и UI.

## 2. Базовые события цепочки (Этап 01)
| Тип события | Источник | Описание |
|---|---|---|
| `CONFLICT_DETECTED` | `W01` / `W08` / `C11` / `T02` | Зафиксировано расхождение ответа ИИ с позицией или изменение НПА |
| `BITEMPORAL_CHECKED` | `C09` / `T02` | Разделены даты `valid_time` и `recorded_time` |
| `SELF_CHECK_DONE` | `C07` / `T02` | Оценены затронутые узлы и `interrupt_decision` |
| `INTERVIEW_CAPTURED` | `W20` / `C15` / `T02` | Зафиксирован ответ эксперта на диагностические вопросы |
| `SHIFT_PACKAGED` | `C16` / `T02` | Позиция упакована, связанные узлы переведены в `needs_review`, собран `SKILL.md` |
| `RELEASE_PUBLISHED` | `G03` / `T02` | Релиз опубликован для внешнего REST/MCP доступа |

## 3. API журнала
- `GET /api/v1/domain-events?limit=50&correlation_id=...`
- `POST /api/v1/domain-events/publish`
