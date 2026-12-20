from django.urls import path

from .tuketici import IstekAkisi

websocket_adresleri = [
    path('ws/istekler', IstekAkisi.as_asgi()),
]
