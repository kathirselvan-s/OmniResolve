"""
OmniResolve v2 — Celery Application
Configured with Redis broker + beat schedule for SLA monitoring.
"""
from celery import Celery
from celery.schedules import crontab
from app.config import settings

celery_app = Celery(
    "omniresolve",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "app.tasks.complaint_tasks",
        "app.tasks.sla_tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    # Beat schedule — SLA check every 5 minutes
    beat_schedule={
        "check-sla-breaches": {
            "task": "app.tasks.sla_tasks.check_and_alert_breaches",
            "schedule": 300.0,  # every 5 minutes
        },
    },
)
