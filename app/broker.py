from faststream.rabbit import RabbitBroker

from app.core.config import get_settings

settings = get_settings()
broker = RabbitBroker(settings.rabbitmq_url)
