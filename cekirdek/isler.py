"""
Arka plan işleri: tarayıcı bildirimi ve e-posta gönderimi isci servisinde yapılır,
ziyaretçi ya da DJ bekletilmez. Kuyruk Redis'tedir; Redis'e ulaşılamazsa iş hemen
ayrı bir iş parçacığında yapılır.
"""
import json
import logging
import threading

from django.conf import settings

kayit = logging.getLogger('radyo')
KUYRUK = 'rm:isler'


def _redis():
    import redis
    return redis.Redis.from_url(settings.REDIS_ADRESI, socket_timeout=3)


def kuyruga_ekle(is_):
    try:
        _redis().rpush(KUYRUK, json.dumps(is_, ensure_ascii=False))
    except Exception:
        threading.Thread(target=isi_yap, args=(is_,), daemon=True).start()


def isi_yap(is_):
    tur = is_.get('tur')
    try:
        if tur == 'push_hepsi':
            from .push import hepsine_gonder
            hepsine_gonder(is_['baslik'], is_['metin'], is_.get('adres', '/'), is_.get('gecmis_id'))
        elif tur == 'push_tek':
            from .push import aboneye_gonder_id
            aboneye_gonder_id(is_['abone_id'], is_['baslik'], is_['metin'], is_.get('adres', '/'))
        elif tur == 'eposta':
            from .eposta import hemen_gonder
            hemen_gonder(is_['alicilar'], is_['konu'], is_['metin'], is_.get('yanit_adresi'))
    except Exception:
        kayit.exception('Arka plan işi yapılamadı: %s', tur)


def kanala_gonder(grup, veri):
    """DJ yayın ekranına ve panel canlı akışına anında haber verir."""
    try:
        from asgiref.sync import async_to_sync
        from channels.layers import get_channel_layer
        katman = get_channel_layer()
        if katman is not None:
            async_to_sync(katman.group_send)(grup, {'type': 'olay', 'veri': veri})
    except Exception:
        kayit.warning('Canlı kanala ileti gönderilemedi (%s)', grup)


def yayin_basladi_bildirimi(program, dj):
    from .ayarlar import acik_mi, ayar
    if not acik_mi('push_acik'):
        return
    degerler = {'radyo': ayar('site_adi'), 'program': program, 'dj': dj, 'dakika': ''}
    kuyruga_ekle({'tur': 'push_hepsi', 'baslik': sablon_doldur(ayar('push_yayin_baslik'), degerler),
                  'metin': sablon_doldur(ayar('push_yayin_metin'), degerler), 'adres': '/'})


def sablon_doldur(metin, degerler):
    sonuc = str(metin or '')
    for anahtar, deger in degerler.items():
        sonuc = sonuc.replace('{' + anahtar + '}', str(deger or ''))
    return sonuc.replace(', sunan .', '.').replace(', sunan  ', ' ').strip()
