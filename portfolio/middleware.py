import hashlib
import json
import logging
import re
import time
import uuid

from django.conf import settings

from .models import PortfolioEvent

request_logger = logging.getLogger('portfolio.request')


class PortfolioSecurityHeadersMiddleware:
    """Add browser-facing policies that are safe for this portfolio's integrations."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response.setdefault('Referrer-Policy', 'strict-origin-when-cross-origin')
        response.setdefault('Permissions-Policy', 'camera=(), geolocation=(), microphone=(), payment=()')
        response.setdefault('Cross-Origin-Opener-Policy', 'same-origin-allow-popups')
        return response


class PortfolioRequestContextMiddleware:
    """Attach a short correlation ID and emit a privacy-conscious request log."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        incoming_id = request.META.get('HTTP_X_REQUEST_ID', '')
        request_id = incoming_id if re.fullmatch(r'[A-Za-z0-9._-]{8,64}', incoming_id) else uuid.uuid4().hex[:16]
        request.request_id = request_id
        started = time.perf_counter()
        response = self.get_response(request)
        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        response['X-Request-ID'] = request_id
        request_logger.info(json.dumps({
            'request_id': request_id,
            'method': request.method,
            'path': request.path,
            'status': response.status_code,
            'duration_ms': elapsed_ms,
        }, separators=(',', ':')))
        return response


class PortfolioMetricsMiddleware:
    """Record small, privacy-conscious page-view events after successful HTML responses."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        path = request.path
        should_track = (
            request.method == 'GET'
            and response.status_code < 400
            and response.headers.get('Content-Type', '').startswith('text/html')
            and not path.startswith('/static/')
            and not path.startswith('/admin/')
            and path != '/dashboard/'
            and path != '/healthz/'
        )
        if should_track:
            try:
                project_slug = path.removeprefix('/projects/').strip('/') if path.startswith('/projects/') else ''
                blog_slug = path.removeprefix('/blog/').strip('/') if path.startswith('/blog/') else ''
                raw_identity = f'{request.META.get("REMOTE_ADDR", "unknown")}|{request.META.get("HTTP_USER_AGENT", "")}'
                visitor_hash = hashlib.sha256(f'{settings.SECRET_KEY}|{raw_identity}'.encode()).hexdigest()
                PortfolioEvent.objects.create(
                    event_type='page_view',
                    path=path[:255],
                    project_slug=project_slug[:180],
                    blog_slug=blog_slug[:180],
                    visitor_hash=visitor_hash,
                )
            except Exception:
                # Metrics must never make a public page fail.
                pass
        return response
