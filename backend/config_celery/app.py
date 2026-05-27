from celery import Celery
from celery.schedules import crontab

from config.settings import settings

celery_app = Celery(
    "worker",
    backend=str(settings.redis_url),
    broker=str(settings.rabbit_url),
)

celery_app.conf.update(
    task_track_started=True,
    broker_connection_retry_on_startup=True,
    beat_schedule={
        "analyze-stale-lessons-daily": {
            "task": "src.lessons.analyze_stale_lessons",
            "schedule": crontab(hour=11, minute=0),  # Run daily at midnight
        },
    },
)
celery_app.autodiscover_tasks(
    [
        "src.users",
        "src.lessons",
    ],
)
