from django.core.cache import cache
from django.http import JsonResponse

SAFE = ('GET', 'HEAD', 'OPTIONS')
ALLOWED_PREFIXES = ('/api/auth/', '/api/v1/system/', '/api/v1/health/')


class MaintenanceReadOnlyMiddleware:
    """While a Super Administrator has switched on read-only mode, writes to /api/ return 503. Reads, sign-in and the
    maintenance switch itself keep working."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method not in SAFE and request.path.startswith('/api/') and not request.path.startswith(ALLOWED_PREFIXES):
            state = cache.get('system:maintenance')
            if state and state.get('read_only'):
                return JsonResponse({'error': 'The system is in read-only maintenance mode.', 'maintenance': True}, status=503)
        return self.get_response(request)
