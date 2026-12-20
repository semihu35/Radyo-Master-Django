"""
Hatalar ziyaretçinin ekranına basılmaz, sunucudaki hata kaydına yazılır (7.1 hata.php).
Dosya 512.000 baytı aşarsa son 500 satır korunur. Son kayıtlar Sağlık ve yedek bölümünde görünür.
Kayıt dosyası site klasörünün dışındadır, tarayıcıdan hiçbir şekilde açılamaz.
"""
import logging
import os
import time

from django.conf import settings

SINIR = 512000


class HataDosyasi(logging.Handler):
    def emit(self, record):
        try:
            yol = settings.HATA_KAYDI
            os.makedirs(os.path.dirname(yol), exist_ok=True)
            zaman = time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(record.created))
            mesaj = record.getMessage()
            if record.exc_info:
                tur, deger, _ = record.exc_info
                mesaj += ' (' + (tur.__name__ if tur else '') + ': ' + str(deger)[:300] + ')'
            satir = '[%s] %s: %s\n' % (zaman, record.levelname, mesaj.replace('\n', ' ')[:2000])
            with open(yol, 'a', encoding='utf-8') as dosya:
                dosya.write(satir)
            if os.path.getsize(yol) > SINIR:
                with open(yol, encoding='utf-8', errors='replace') as dosya:
                    satirlar = dosya.readlines()[-500:]
                with open(yol, 'w', encoding='utf-8') as dosya:
                    dosya.writelines(satirlar)
        except Exception:
            pass


def son_hatalar(adet=10):
    yol = settings.HATA_KAYDI
    try:
        boyut = os.path.getsize(yol)
        with open(yol, encoding='utf-8', errors='replace') as dosya:
            satirlar = [s.strip() for s in dosya.readlines() if s.strip()]
    except OSError:
        return 0, []
    return boyut, list(reversed(satirlar[-adet:]))
