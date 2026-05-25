import services  # noqa
from celery import Celery
from config.settings import settings

celery_app = Celery(
    "worker",
    backend=str(settings.redis_url),
    broker=str(settings.rabbit_url),
)

celery_app.conf.update(task_track_started=True, broker_connection_retry_on_startup=True)
celery_app.autodiscover_tasks(
    [
        "src.users",
        "src.lessons",
    ],
)
