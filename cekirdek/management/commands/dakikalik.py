"""
Her dakika systemd zamanlayıcısıyla çalışır. 7.1'de bu işler ancak biri siteyi açınca yapılıyordu;
burada ziyaretçiden bağımsızdır:
- süresi dolmuş canlı yayını kapatır,
- saatte bir eski istekleri, şarkı geçmişini ve dinleyici kayıtlarını temizler,
- kayıt tutma açıksa yayın sunucusunu 20 saniyede bir okur,
- program hatırlatma bildirimlerini gönderir,
- her gece saat 04:00'ten sonra bir kez yedek alır.
"""
import datetime as dt
import logging
import time

from django.core.cache import cache
from django.core.management.base import BaseCommand

kayit = logging.getLogger('radyo')


class Command(BaseCommand):
    help = 'Dakikalık zamanlı işleri çalıştırır.'

    def handle(self, *args, **secenekler):
        from cekirdek.ayarlar import istek_basi_temizle
        istek_basi_temizle()
        try:
            cache.set('zamanlayici-son', time.time(), None)
        except Exception:
            pass
        for ad, is_ in (('yayın süresi', self.yayin), ('temizlik', self.temizlik),
                        ('hatırlatma', self.hatirlatma), ('gece yedeği', self.gece_yedegi),
                        ('sunucu okuma', self.sunucu)):
            try:
                istek_basi_temizle()
                is_()
            except Exception:
                kayit.exception('Zamanlı iş yapılamadı: %s', ad)

    def yayin(self):
        from cekirdek.yayin import yayin_suresini_denetle
        yayin_suresini_denetle()

    def temizlik(self):
        from cekirdek.ayarlar import ayar, ayar_kaydet, ham_ayar
        from cekirdek.gecmis import gecmisi_temizle
        from cekirdek.models import Istek
        from cekirdek.saat import simdi_utc
        try:
            son = int(ham_ayar('temizlik_zamani') or 0)
        except ValueError:
            son = 0
        if time.time() - son < 3600:
            return
        ayar_kaydet('temizlik_zamani', int(time.time()))
        try:
            gun = max(1, min(90, int(ayar('istek_saklama_gunu'))))
        except ValueError:
            gun = 7
        Istek.objects.filter(tarih__lt=simdi_utc() - dt.timedelta(days=gun)).delete()
        gecmisi_temizle()

    def sunucu(self):
        from cekirdek.ayarlar import acik_mi, ham_ayar, istek_basi_temizle
        if not ham_ayar('yayin_url') or not acik_mi('sunucu_takip'):
            return
        if not (acik_mi('gecmis_acik') or acik_mi('top_acik') or acik_mi('dinleyici_kayit')):
            return
        from cekirdek.sunucu import sunucu_durumu
        for tur in range(3):
            istek_basi_temizle()
            sunucu_durumu()
            if tur < 2:
                time.sleep(20)

    def hatirlatma(self):
        from cekirdek.ayarlar import acik_mi, ayar
        from cekirdek.isler import sablon_doldur
        from cekirdek.models import Akis, PushAbone
        from cekirdek.push import hatirlatma_dakikasi, hepsine_gonder, push_hazir_mi
        from cekirdek.saat import yerel_zaman
        from cekirdek.yayin import _uzaklik, yerel_an
        if not acik_mi('push_acik') or not push_hazir_mi():
            return
        dakika = hatirlatma_dakikasi()
        an = yerel_an()
        bugun = yerel_zaman().strftime('%Y-%m-%d')
        for akis in Akis.objects.filter(hatirlatmalar__isnull=False).distinct():
            kalan = _uzaklik(akis, an)
            # Dakikalık çalışma bir dakika kaçırırsa diye bir dakikalık pay bırakılır.
            if not (dakika - 1 <= kalan <= dakika):
                continue
            anahtar = 'hatirlatildi:%d:%s:%s' % (akis.id, bugun, akis.baslangic)
            if not cache.add(anahtar, 1, 3 * 3600):
                continue
            degerler = {'radyo': ayar('site_adi'), 'program': akis.program, 'dj': akis.dj_adi or '',
                        'dakika': kalan}
            aboneler = PushAbone.objects.filter(hatirlatmalar__akis=akis)
            hepsine_gonder(sablon_doldur(ayar('push_hatirlat_baslik'), degerler),
                           sablon_doldur(ayar('push_hatirlat_metin'), degerler), '/yayin-akisi',
                           aboneler=list(aboneler))

    def gece_yedegi(self):
        from cekirdek.ayarlar import ayar_kaydet, ham_ayar
        from cekirdek.saat import yerel_zaman
        from cekirdek.yedek import yedek_al
        simdi = yerel_zaman()
        if simdi.hour < 4:
            return
        bugun = simdi.strftime('%Y-%m-%d')
        if ham_ayar('gece_yedegi_gun') == bugun:
            return
        ayar_kaydet('gece_yedegi_gun', bugun)
        yedek_al('gece')
