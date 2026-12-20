"""
Tarayıcı bildirimleri (Web Push). Dış servis kullanılmaz: anahtarlar kurulumda sunucuda üretilir,
bildirim doğrudan tarayıcının kendi bildirim sağlayıcısına gönderilir.
"""
import json
import logging
from urllib.parse import urlsplit

from django.conf import settings
from django.utils import timezone

from .ayarlar import ayar, ham_ayar
from .models import BildirimGecmisi, PushAbone

kayit = logging.getLogger('radyo')

# Tarayıcıların kendi bildirim sunucuları. Başka bir adrese gönderim yapılmaz.
IZINLI_SAGLAYICILAR = (
    'fcm.googleapis.com', 'android.googleapis.com', 'updates.push.services.mozilla.com',
    'push.services.mozilla.com', 'web.push.apple.com', 'notify.windows.com',
)


def push_hazir_mi():
    return bool(settings.VAPID_OZEL and settings.VAPID_ACIK)


def ucnokta_gecerli_mi(adres):
    try:
        parca = urlsplit(adres)
    except ValueError:
        return False
    if parca.scheme != 'https' or not parca.hostname or len(adres) > 1000:
        return False
    alan = parca.hostname.lower()
    return any(alan == s or alan.endswith('.' + s) for s in IZINLI_SAGLAYICILAR)


def _iletisim():
    adres = ham_ayar('iletisim_eposta') or ham_ayar('smtp_gonderen')
    if adres:
        return 'mailto:' + adres
    alan = settings.ALAN_ADLARI[0] if settings.ALAN_ADLARI else 'localhost'
    return ('https://' if settings.HTTPS_KULLAN else 'http://') + alan


def _gonder(abone, veri):
    from pywebpush import WebPushException, webpush
    try:
        webpush(
            subscription_info={'endpoint': abone.ucnokta, 'keys': {'p256dh': abone.p256dh, 'auth': abone.auth}},
            data=json.dumps(veri, ensure_ascii=False),
            vapid_private_key=settings.VAPID_OZEL,
            vapid_claims={'sub': _iletisim()},
            ttl=3600,
            timeout=8,
        )
        PushAbone.objects.filter(id=abone.id).update(son_basari=timezone.now())
        return True
    except WebPushException as hata:
        kod = getattr(getattr(hata, 'response', None), 'status_code', None)
        if kod in (404, 410):
            # Abonelik tarayıcıda kaldırılmış; kayıt tutmaya gerek yok.
            abone.delete()
        else:
            kayit.warning('Bildirim gönderilemedi (kod %s)', kod)
        return False
    except Exception:
        kayit.warning('Bildirim gönderilemedi')
        return False


def _veri(baslik, metin, adres='/'):
    from .gorsel import gorsel_bagi
    adres = adres if (adres.startswith('/') and not adres.startswith('//')) else '/'
    veri = {'baslik': str(baslik)[:80], 'metin': str(metin)[:240], 'adres': adres}
    simge = gorsel_bagi('logo') or gorsel_bagi('favicon')
    if simge:
        veri['simge'] = simge
    return veri


def aboneye_gonder(abone, baslik, metin, adres='/'):
    if not push_hazir_mi():
        return False
    return _gonder(abone, _veri(baslik, metin, adres))


def aboneye_gonder_id(abone_id, baslik, metin, adres='/'):
    abone = PushAbone.objects.filter(id=abone_id).first()
    if abone:
        aboneye_gonder(abone, baslik, metin, adres)


def hepsine_gonder(baslik, metin, adres='/', gecmis_id=None, aboneler=None):
    if not push_hazir_mi():
        return 0
    veri = _veri(baslik, metin, adres)
    basarili = 0
    for abone in (aboneler if aboneler is not None else PushAbone.objects.all().iterator()):
        if _gonder(abone, veri):
            basarili += 1
    if gecmis_id:
        BildirimGecmisi.objects.filter(id=gecmis_id).update(basarili=basarili)
    return basarili


def abone_sayisi():
    return PushAbone.objects.count()


def hatirlatma_dakikasi():
    try:
        return max(1, min(120, int(ayar('push_hatirlat_dakika'))))
    except ValueError:
        return 10
