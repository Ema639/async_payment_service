# Async Payment Service

Микросервис асинхронного процессинга платежей по тестовому заданию.

## Что реализовано

- FastAPI API:
  - `POST /api/v1/payments` (создание платежа)
  - `GET /api/v1/payments/{payment_id}` (получение платежа)
- Статический API ключ в заголовке `X-API-Key`
- Идемпотентность через обязательный заголовок `Idempotency-Key`
- Async SQLAlchemy + PostgreSQL
- Outbox pattern (`payments` + `outbox`)
- RabbitMQ + FastStream consumer
- Эмуляция платежного шлюза (2-5 сек, 90% успех)
- Webhook с retry (3 попытки, экспоненциальная задержка)
- DLQ (`payments.dlq`) для неуспешных уведомлений
- Docker + docker-compose

## Запуск

1. Скопировать env:

```bash
cp .env.example .env
```

2. Поднять окружение:

```bash
docker compose up --build
```

## Пример создания платежа

```bash
curl -X POST http://localhost:8000/api/v1/payments \
  -H "Content-Type: application/json" \
  -H "X-API-Key: super-secret-key" \
  -H "Idempotency-Key: payment-001" \
  -d '{
    "amount": 1500.50,
    "currency": "RUB",
    "description": "Order #123",
    "metadata": {"user_id": 42, "order_id": 123},
    "webhook_url": "https://webhook.site/your-id"
  }'
```

Ожидаемый ответ: `202 Accepted`.

## Получение платежа

```bash
curl http://localhost:8000/api/v1/payments/<payment_id> \
  -H "X-API-Key: super-secret-key"
```

## Очереди

- `payments.new` — новые/повторные события обработки
- `payments.dlq` — сообщения, упавшие после 3 попыток
