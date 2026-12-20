"""ASGI girişi: sayfalar ve canlı istek akışı (WebSocket) aynı süreçte çalışır."""
import os

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'radyomaster.settings')

from django.core.asgi import get_asgi_application  # noqa: E402

django_uygulamasi = get_asgi_application()

from django.conf import settings  # noqa: E402

if settings.DEBUG:
    # Yalnızca geliştirme sırasında; sunucuda dosyaları Nginx verir.
    from django.contrib.staticfiles.handlers import ASGIStaticFilesHandler
    django_uygulamasi = ASGIStaticFilesHandler(django_uygulamasi)

from channels.auth import AuthMiddlewareStack  # noqa: E402
from channels.routing import ProtocolTypeRouter, URLRouter  # noqa: E402
from channels.security.websocket import AllowedHostsOriginValidator  # noqa: E402

from canli.yonlendirme import websocket_adresleri  # noqa: E402

application = ProtocolTypeRouter({
    'http': django_uygulamasi,
    'websocket': AllowedHostsOriginValidator(AuthMiddlewareStack(URLRouter(websocket_adresleri))),
})
