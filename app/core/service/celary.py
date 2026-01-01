from celery import Celery
import os

# Настройки Celery из переменных окружения
CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/1")
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/2")

# Создание экземпляра Celery
celery_app = Celery(
    "fastapi_app",
    broker=CELERY_BROKER_URL,
    backend=CELERY_RESULT_BACKEND,
)

# Конфигурация Celery
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    result_expires=3600,
)

# Пример задачи для тестирования
@celery_app.task(bind=True)
def debug_task(self):
    """Отладочная задача для проверки работы Celery"""
    print(f'Request: {self.request!r}')
    return "Debug task completed successfully"

@celery_app.task
def send_email_task(to_email: str, subject: str, body: str):
    """Пример задачи для отправки email"""
    import time
    time.sleep(2)  # Имитация отправки email
    print(f"Email sent to {to_email} with subject: {subject}")
    return {"status": "sent", "to": to_email, "subject": subject}
