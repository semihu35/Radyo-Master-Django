"""Arka plan işçisi: kuyruktaki bildirim ve e-posta işlerini sırayla yapar. systemd ile sürekli çalışır."""
import json
import logging
import time

from django.core.cache import cache
from django.core.management.base import BaseCommand
from django.db import close_old_connections

kayit = logging.getLogger('radyo')


class Command(BaseCommand):
    help = 'Bildirim ve e-posta kuyruğunu işler.'

    def handle(self, *args, **secenekler):
        from cekirdek.ayarlar import istek_basi_temizle
        from cekirdek.isler import KUYRUK, _redis, isi_yap
        self.stdout.write('İşçi başladı.')
        baglanti = None
        while True:
            try:
                cache.set('isci-son', time.time(), None)
            except Exception:
                pass
            try:
                if baglanti is None:
                    baglanti = _redis()
                    baglanti.socket_timeout = None
                sonuc = baglanti.blpop([KUYRUK], timeout=30)
            except Exception:
                kayit.warning('İşçi Redis kuyruğuna ulaşamadı, 5 saniye sonra yeniden denenecek.')
                baglanti = None
                time.sleep(5)
                continue
            if not sonuc:
                continue
            try:
                is_ = json.loads(sonuc[1])
            except ValueError:
                continue
            close_old_connections()
            istek_basi_temizle()
            isi_yap(is_)
