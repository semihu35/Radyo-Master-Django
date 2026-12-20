"""Hız sınırları. Sayaçlar Redis'te tutulur, süre dolunca kendiliğinden silinir."""
import hashlib

from django.core.cache import cache


def _anahtar(ad, deger):
    return 'sinir:%s:%s' % (ad, hashlib.sha256(str(deger).encode('utf-8')).hexdigest()[:32])


def asildi_mi(ad, deger, en_cok, saniye):
    """Sayacı bir artırır; sınır aşıldıysa True döner."""
    anahtar = _anahtar(ad, deger)
    try:
        if cache.add(anahtar, 1, saniye):
            return False
        sayi = cache.incr(anahtar)
    except Exception:
        return False
    return sayi > en_cok


def sayac(ad, deger):
    try:
        return int(cache.get(_anahtar(ad, deger)) or 0)
    except Exception:
        return 0


def sifirla(ad, deger):
    try:
        cache.delete(_anahtar(ad, deger))
    except Exception:
        pass
