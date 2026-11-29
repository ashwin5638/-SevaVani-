from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "sevavani",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.pipeline.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Kolkata",
    enable_utc=True,
    task_routes={
        "app.pipeline.tasks.process_voice_note_task": {"queue": "stt"},
        "app.pipeline.tasks.send_reminders_task": {"queue": "default"},
    },
    task_annotations={
        "app.pipeline.tasks.process_voice_note_task": {"rate_limit": "15/m"},
    },
    beat_schedule={
        "send-daily-reminders": {
            "task": "app.pipeline.tasks.send_reminders_task",
            "schedule": 3600.0,  # every hour
        },
    },
)