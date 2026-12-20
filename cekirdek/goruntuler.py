"""Genel hata görünümleri."""
from urllib.parse import urlsplit

from django.http import JsonResponse

from .yardimci import bildir, yonlendir

# Ziyaretçinin form gönderebildiği adresler. Giriş yapmamış birinin başka bir adrese yaptığı
# gönderim, var olmayan adrese yapılmış gibi bulunamadı yanıtı alır; panel adresleri böyle de
# ele verilmez.
HERKESE_ACIK_FORMLAR = ('/istek', '/iletisim', '/dj-basvuru', '/dj', '/dj/')
HERKESE_ACIK_UCLAR = ('/api/push/abone', '/api/push/iptal', '/api/push/durum', '/api/push/hatirlat')


def csrf_hatasi(istek, reason=''):
    """Form doğrulaması tutmazsa 7.1'deki gibi bildirimle aynı sayfaya dönülür."""
    if istek.path.startswith('/api/') and (istek.user.is_authenticated or istek.path in HERKESE_ACIK_UCLAR):
        return JsonResponse({'sonuc': 'hata', 'mesaj': 'İstek doğrulanamadı. Sayfayı yenileyip tekrar dene.'},
                            status=403)
    if not istek.user.is_authenticated and istek.path not in HERKESE_ACIK_FORMLAR:
        from onyuz.goruntuler import bulunamadi
        return bulunamadi(istek)
    try:
        bildir(istek, 'hata', 'Oturum doğrulaması başarısız. Formu tekrar gönder.')
    except Exception:
        pass
    hedef = istek.path
    if hedef in ('/istek',):
        hedef = '/'
    # Yalnızca sitenin kendi yoluna dönülür.
    if not hedef.startswith('/') or hedef[1:2] in ('/', '\\') or '\\' in hedef or urlsplit(hedef).netloc:
        hedef = '/'
    return yonlendir(hedef)
