import logging
import traceback


class DatabaseErrorHandler(logging.Handler):
    """Writes ERROR records to ErrorLog. Configured in settings.LOGGING."""

    def emit(self, record):
        try:
            from apps.core.models import ErrorLog

            request = getattr(record, "request", None)
            user = getattr(request, "user", None)
            error_class, trace = record.levelname, ""
            if record.exc_info and record.exc_info[0]:
                error_class = record.exc_info[0].__name__
                trace = "".join(traceback.format_exception(*record.exc_info))

            ErrorLog.objects.create(
                user_id=user.pk if user is not None and user.is_authenticated else None,
                source="request" if request is not None else record.name,
                path=request.path[:500] if request is not None else "",
                method=request.method if request is not None else "",
                error_class=error_class[:200],
                message=record.getMessage(),
                traceback=trace,
            )
        except Exception:
            self.handleError(record)