"""
Sayfa içeriği biçimlendirme (7.1 icerik.php ve onizleme.js ile aynı kurallar).
İki diyez ara başlık, tire liste maddesi, boş satır yeni paragraf.
[iletisim-formu] ve [iletisim-bilgi] kısa kodları. HTML yazılamaz, her şey kaçışlıdır.
"""
import re

from django.utils.html import strip_tags

from .ayarlar import ayar


def icerik_bloklari(metin):
    bloklar = []
    paragraf = []
    liste = []

    def paragrafi_kapat():
        if paragraf:
            bloklar.append({'tur': 'p', 'metin': ' '.join(paragraf)})
            paragraf.clear()

    def listeyi_kapat():
        if liste:
            bloklar.append({'tur': 'ul', 'maddeler': list(liste)})
            liste.clear()

    for ham in re.split(r'\r\n|\n|\r', str(metin or '')):
        satir = ham.strip()
        if satir == '':
            paragrafi_kapat()
            listeyi_kapat()
            continue
        if satir == '[iletisim-formu]':
            paragrafi_kapat()
            listeyi_kapat()
            bloklar.append({'tur': 'form'})
            continue
        if satir == '[iletisim-bilgi]':
            paragrafi_kapat()
            listeyi_kapat()
            bloklar.append({'tur': 'bilgi'})
            continue
        if satir.startswith('## '):
            paragrafi_kapat()
            listeyi_kapat()
            bloklar.append({'tur': 'h2', 'metin': satir[3:].strip()})
            continue
        if satir.startswith('- '):
            paragrafi_kapat()
            liste.append(satir[2:].strip())
            continue
        listeyi_kapat()
        paragraf.append(satir)
    paragrafi_kapat()
    listeyi_kapat()
    return bloklar


def sayfa_aciklamasi(metin=''):
    metin = re.sub(r'\s+', ' ', strip_tags(str(metin or ''))).strip()
    metin = re.sub(r'^(##\s*|-\s*)', '', metin)
    if len(metin) < 20:
        return ayar('site_aciklamasi') or (ayar('site_adi') + ' canlı yayın sitesi. Şarkı isteği gönder, yayın akışını gör.')
    if len(metin) <= 155:
        return metin
    kisa = metin[:155]
    son = kisa.rfind(' ')
    return (kisa[:son] if son > 0 else kisa) + '...'


def whatsapp_numarasi(telefon):
    rakam = re.sub(r'[^0-9]', '', telefon or '')
    if len(rakam) < 10:
        return ''
    wa = rakam
    if wa.startswith('0'):
        wa = '9' + wa
    if not wa.startswith('90'):
        wa = '90' + wa.lstrip('0')
    return wa
