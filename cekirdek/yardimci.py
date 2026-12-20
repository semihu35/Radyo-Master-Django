"""Ortak yardımcı işlevler (7.1 yardimci.php karşılığı)."""
import re

from django.http import HttpResponseRedirect

TR_HARF = str.maketrans({'ç': 'c', 'ğ': 'g', 'ı': 'i', 'ö': 'o', 'ş': 's', 'ü': 'u',
                         'Ç': 'c', 'Ğ': 'g', 'İ': 'i', 'Ö': 'o', 'Ş': 's', 'Ü': 'u'})


class Yonlendir(HttpResponseRedirect):
    status_code = 303


def yonlendir(adres):
    return Yonlendir(adres)


def girdi(istek, ad, varsayilan=''):
    deger = istek.POST.get(ad, istek.GET.get(ad, varsayilan))
    return deger.strip() if isinstance(deger, str) else deger


def kes(metin, uzunluk):
    return (metin or '')[:uzunluk]


def bildir(istek, tip, metin):
    """Ekranda bir kez gösterilip kaybolan bildirim. tip: 'hata' ya da 'basari'."""
    liste = istek.session.get('bildirimler', [])
    liste.append({'tip': tip, 'metin': metin})
    istek.session['bildirimler'] = liste


def kutu_bildir(istek, metin):
    """Tarayıcının uyarı kutusuyla gösterilecek mesaj. Ekran okuyucu kutuyu mutlaka okur."""
    istek.session['kutu_mesaji'] = metin


def slug_yap(metin):
    metin = (metin or '').translate(TR_HARF).lower()
    metin = re.sub(r'[^a-z0-9]+', '-', metin)
    return metin[:60].strip('-')


def ip_adresi(istek):
    return istek.META.get('REMOTE_ADDR', '')[:45]


def eposta_gecerli_mi(adres):
    if not adres or len(adres) > 120 or '\n' in adres or '\r' in adres:
        return False
    return re.fullmatch(r"[^@\s,;<>\"']+@[^@\s,;<>\"']+\.[^@\s,;<>\"']{2,}", adres) is not None


def saat_gecerli_mi(metin):
    return re.fullmatch(r'([01][0-9]|2[0-3]):[0-5][0-9]', metin or '') is not None


def tamsayi(deger, varsayilan=0):
    try:
        return int(str(deger).strip())
    except (TypeError, ValueError):
        return varsayilan


def idler(metin):
    sonuc = []
    for parca in str(metin or '').split(','):
        sayi = tamsayi(parca, 0)
        if sayi > 0:
            sonuc.append(sayi)
    return sonuc[:500]


def csv_hucresi(deger):
    """Hesap tablosu programları =, +, -, @ ile başlayan hücreyi formül sanmasın."""
    if deger is None:
        return ''
    metin = str(deger)
    if metin and metin[0] in ('=', '+', '-', '@', '\t', '\r'):
        return "'" + metin
    return metin
