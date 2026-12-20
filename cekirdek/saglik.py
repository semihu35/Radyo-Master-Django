"""Site sağlık kontrolü (7.1 yonetim/saglik.php'nin sunucuya uyarlanmış hali)."""
import os
import shutil
import sys
import time

import django
from django.conf import settings
from django.core.cache import cache
from django.db import connection

from .ayarlar import ayar_var_mi
from .eposta import smtp_tanimli_mi
from .push import push_hazir_mi


def _kontrol(ad, deger, tamam, not_):
    return {'ad': ad, 'deger': deger, 'tamam': tamam, 'not': not_}


def _yazilabilir(yol):
    try:
        os.makedirs(yol, exist_ok=True)
        deneme = os.path.join(yol, '.yazma-denemesi')
        with open(deneme, 'w') as dosya:
            dosya.write('1')
        os.remove(deneme)
        return True
    except OSError:
        return False


def kontroller(istek):
    from .sunucu import sunucu_durumu
    from .yedek import yedekler
    liste = []
    surum = '%d.%d.%d' % sys.version_info[:3]
    liste.append(_kontrol('Python sürümü', surum, sys.version_info >= (3, 10), '3.10 ve üstü gerekir.'))
    liste.append(_kontrol('Django sürümü', django.get_version(), True, 'Güncelleme komutu bunu kendisi günceller.'))
    try:
        with connection.cursor() as imlec:
            imlec.execute('SELECT version()')
            vt = imlec.fetchone()[0].split(' on ')[0]
        liste.append(_kontrol('Veri tabanı (PostgreSQL)', 'çalışıyor, ' + vt, True,
                              'Bu sayfayı görüyorsan bağlantı zaten kurulmuş.'))
    except Exception:
        liste.append(_kontrol('Veri tabanı (PostgreSQL)', 'bağlanılamadı', False, 'sudo systemctl status postgresql komutuyla bak.'))
    try:
        cache.set('saglik-deneme', 1, 10)
        redis_tamam = cache.get('saglik-deneme') == 1
    except Exception:
        redis_tamam = False
    liste.append(_kontrol('Redis', 'çalışıyor' if redis_tamam else 'çalışmıyor', redis_tamam,
                          'Canlı istek akışı, hız sınırları ve önbellek için gerekir.'))
    try:
        son = cache.get('zamanlayici-son')
    except Exception:
        son = None
    zaman_tamam = bool(son and time.time() - son < 180)
    liste.append(_kontrol('Zamanlayıcı', 'çalışıyor' if zaman_tamam else 'son üç dakikada çalışmamış', zaman_tamam,
                          'Yayının kendiliğinden kapanması, temizlik, gece yedeği ve hatırlatmalar bununla çalışır.'))
    try:
        isci = cache.get('isci-son')
    except Exception:
        isci = None
    isci_tamam = bool(isci and time.time() - isci < 120)
    liste.append(_kontrol('Arka plan işçisi', 'çalışıyor' if isci_tamam else 'çalışmıyor', isci_tamam,
                          'Bildirimler ve e-postalar bununla gönderilir.'))
    for ad, yol, not_ in (('Yükleme klasörü yazılabilir', settings.YUKLEME_KLASORU, 'Logo ve görseller buraya yüklenir.'),
                          ('Yedek klasörü yazılabilir', settings.YEDEK_KLASORU, 'Gece yedekleri buraya yazılır.')):
        tamam = _yazilabilir(yol)
        liste.append(_kontrol(ad, 'evet' if tamam else 'hayır', tamam, not_))
    try:
        bos = shutil.disk_usage(str(settings.VERI_KLASORU)).free
        bos_gb = bos / (1024 ** 3)
        liste.append(_kontrol('Diskte boş yer', ('%.1f gigabayt' % bos_gb).replace('.', ','), bos_gb >= 1,
                              'Bir gigabayttan azsa yedekler yazılamayabilir. Eski yedekleri sil.'))
    except OSError:
        pass
    son_yedek = yedekler()[:1]
    if son_yedek:
        gecen = (time.time() - son_yedek[0]['zaman']) / 3600
        liste.append(_kontrol('Son yedek', '%d saat önce' % int(gecen), gecen < 48,
                              'Gece yedeği her gece kendiliğinden alınır.'))
    else:
        liste.append(_kontrol('Son yedek', 'henüz yedek yok', True, 'İlk gece yedeği bu gece alınır. İstersen aşağıdan şimdi al.'))
    adres_var = ayar_var_mi('yayin_url')
    liste.append(_kontrol('Yayın adresi tanımlı', 'evet' if adres_var else 'hayır', adres_var,
                          'Site ayarları, Yayın sekmesinden girilir.'))
    ulasildi = bool(adres_var and sunucu_durumu(zorla=True).get('ulasildi'))
    liste.append(_kontrol('Yayın sunucusuna ulaşım', 'ulaşıldı' if ulasildi else 'ulaşılamadı', ulasildi,
                          'Ulaşılamazsa ses yine çalabilir, sadece parça adı gelmez.'))
    guvenli = istek.is_secure()
    liste.append(_kontrol('Güvenli bağlantı (https)', 'açık' if guvenli else 'kapalı', guvenli,
                          'Site https ise yayın adresi de https olmalı.'))
    liste.append(_kontrol('Bildirim anahtarları', 'tanımlı' if push_hazir_mi() else 'tanımlı değil', push_hazir_mi(),
                          'Kurulum betiği üretir. Yoksa tarayıcı bildirimleri çalışmaz.'))
    smtp = smtp_tanimli_mi()
    liste.append(_kontrol('E-posta (SMTP)', 'tanımlı' if smtp else 'tanımlı değil', True,
                          'Tanımlı değilse site çalışır, yalnızca e-posta gönderilmez. Site ayarları, İletişim sekmesinden girilir.'))
    return liste
