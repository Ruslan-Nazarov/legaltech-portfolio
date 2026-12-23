# CONTRACTS — Типизированные контракты системы

Реализация: `app/contracts.py` (Pydantic v2).

## 1. Общий контракт обработчика (`DomainHandler`)
И mock-, и реальные алгоритмы реализуют один и тот же интерфейс:

```python
class DomainHandler(ABC):
    handler_id: str
    mode: str  # "real" | "mock" | "partial"
    subscribed_types: tuple[str, ...]

    @abstractmethod
    def handle(self, event: EventEnvelope) -> HandlerResult: ...
```

- **Вход:** `EventEnvelope`
- **Выход:** `HandlerResult(ok, handler_id, mode, output, emitted_events, error)`
- **Замена алгоритма:** выполняется регистрацией нового обработчика в `EventBus` без изменения контракта вызывающего модуля.

## 2. Контракт события (`EventEnvelope`)
Обязательные и трассировочные поля:
- `event_id` (UUID, unique)
- `type` (тип события)
- `schema_version` (`"1.0"`)
- `occurred_at` (ISO-8601 UTC)
- `recorded_at` (ISO-8601 UTC)
- `producer` (ID модуля-источника, например `T02`, `W01`, `C05`)
- `actor_id` (идентификатор актора)
- `object_type` / `object_id` (ссылка на объект)
- `correlation_id` (идентификатор цепочки/прогона)
- `causation_id` (родительское событие)
- `payload` (JSON-объект)
- `demo_flag` (`true` для всех синтетических событий демо-стенда)
- `idempotency_key` (опциональный ключ идемпотентности; unique в БД)

## 3. Основные DTO и совместимость API
- `PositionDTO` — экспертная позиция (с битемпоральными полями и аргументацией `claim/ground/warrant/rebuttal`).
- `ShiftObjectDTO` — объект сдвига с диагностическими вопросами и `interrupt_decision`.
- `ExternalQueryDTO` — запрос к внешнему REST API (`X-API-Key`).
- `MigrationInfo` — метаданные применённой миграции SQLite.
- Все существующие маршруты `/api/v1/*` сохранены без ломающих изменений.
