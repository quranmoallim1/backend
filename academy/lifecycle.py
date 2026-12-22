"""Time-based lesson lifecycle shared by the scheduled cron and live reads."""
from datetime import timedelta

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import transaction
from django.utils import timezone

from .models import Lesson


def _room_group(room):
    value = str(room or "")[:64]
    return "class_%s" % "".join(
        char if (char.isalnum() or char in "-_") else "_"
        for char in value
    )


def _end_at(lesson):
    return lesson.starts_at + timedelta(minutes=max(1, lesson.duration_min or 30))


def advance_lesson_lifecycle(now=None):
    """Promote scheduled lessons at start and close them at their exact end.

    Idempotent and safe for cron/user-driven reads. The first pass is read-only
    and uses the ``status + starts_at`` index; row locks/writes happen only for
    lessons that actually need a transition. This avoids waking/locking Neon on
    routine polls when no class is due.
    """
    now = now or timezone.now()
    candidates = list(
        Lesson.objects.filter(
            status__in=("scheduled", "live"),
            starts_at__isnull=False,
            starts_at__lte=now,
        )
        .only("id", "room", "starts_at", "duration_min", "status")
        .order_by("starts_at")[:2000]
    )
    due = []
    for lesson in candidates:
        if lesson.status == "scheduled":
            due.append(lesson.id)
        elif lesson.status == "live" and _end_at(lesson) <= now:
            due.append(lesson.id)
    if not due:
        return {"started": [], "ended": []}

    started_ids, ended = [], []
    with transaction.atomic():
        lessons = list(
            Lesson.objects.select_for_update()
            .filter(pk__in=due, status__in=("scheduled", "live"))
            .only("id", "room", "starts_at", "duration_min", "status")
            .order_by("starts_at")
        )
        for lesson in lessons:
            end_at = _end_at(lesson)
            if end_at <= now and lesson.status in ("scheduled", "live"):
                lesson.status = "ended"
                lesson.save(update_fields=["status"])
                ended.append((lesson.id, lesson.room))
            elif lesson.status == "scheduled" and lesson.starts_at <= now < end_at:
                lesson.status = "live"
                lesson.save(update_fields=["status"])
                started_ids.append(lesson.id)

    # Close connected clients at scheduled end, independent of teacher actions.
    if ended:
        layer = get_channel_layer()
        if layer:
            for lesson_id, room in ended:
                try:
                    async_to_sync(layer.group_send)(
                        _room_group(room),
                        {"type": "class.ended", "lessonId": "L-%d" % lesson_id},
                    )
                except Exception:
                    # The database state remains authoritative; clients also
                    # re-check the lesson window when reconnecting.
                    pass
    return {"started": started_ids, "ended": [lesson_id for lesson_id, _ in ended]}
