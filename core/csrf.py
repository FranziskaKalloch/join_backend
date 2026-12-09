from functools import wraps

from django.http import JsonResponse
from django.middleware.csrf import CsrfViewMiddleware
from django.views.csrf import csrf_failure as django_csrf_failure


class ApiCsrfViewMiddleware(CsrfViewMiddleware):
    """Apply Django's CSRF checks to all API views, including DRF views."""

    def process_view(self, request, callback, callback_args, callback_kwargs):
        """Require CSRF verification even when DRF exempts its view callback."""
        if request.path_info.startswith("/api/"):
            original_callback = callback

            @wraps(original_callback)
            def protected_callback(*args, **kwargs):
                return original_callback(*args, **kwargs)

            protected_callback.csrf_exempt = False
            callback = protected_callback
        return super().process_view(request, callback, callback_args, callback_kwargs)


def csrf_failure(request, reason=""):
    """Return a JSON error for API clients and Django's default page elsewhere."""
    if request.path_info.startswith("/api/"):
        return JsonResponse({
            "detail": "CSRF verification failed. Obtain a fresh token and try again.",
            "code": "csrf_failed",
        }, status=403)
    return django_csrf_failure(request, reason=reason)
