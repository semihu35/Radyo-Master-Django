"""Ön yüz ve panel sayfalarının ortak çerçevesi (7.1 sablon.php ve yonetim/ortak.php)."""
import re

from django.shortcuts import render
from django.utils import timezone
from django.db.models import Q

from .ayarlar import acik_mi, ayar, ayar_var_mi, ham_ayar
from .gecmis import gecmis_acik_mi, top_acik_mi
from .gorsel import gorsel_bagi, gorsel_var_mi
from .icerik import sayfa_aciklamasi
from .models import Duyuru, Kullanici, Sayfa


def menu_hedefleri():
    liste = [{'adres': '/', 'ad': 'Ana sayfa'}, {'adres': '/yayin-akisi', 'ad': 'Yayın akışı'}]
    if ayar_var_mi('hakkimizda_metni'):
        liste.append({'adres': '/hakkimizda', 'ad': 'Hakkımızda'})
    if Kullanici.objects.filter(kadroda=True).exists():
        liste.append({'adres': '/yayincilar', 'ad': 'Yayıncılarımız'})
    for s in Sayfa.objects.filter(menude=True).order_by('sira', 'id'):
        liste.append({'adres': '/sayfa/' + s.slug, 'ad': s.baslik})
    if acik_mi('basvuru_acik'):
        liste.append({'adres': '/dj-basvuru', 'ad': 'DJ başvurusu'})
    if gecmis_acik_mi():
        liste.append({'adres': '/gecmis', 'ad': 'Çalınan şarkılar'})
    if top_acik_mi():
        liste.append({'adres': '/top-liste', 'ad': 'En çok çalınanlar'})
    if aktif_duyurular().exists():
        liste.append({'adres': '/duyurular', 'ad': 'Duyurular'})
    liste.append({'adres': '/iletisim', 'ad': 'İletişim'})
    return liste


def aktif_duyurular():
    return Duyuru.objects.filter(Q(bitis__isnull=True) | Q(bitis__gt=timezone.now())).order_by('-id')


def pencere_duyurulari():
    return list(aktif_duyurular().filter(pencere=True))


def tam_adres(istek, yol=''):
    return istek.build_absolute_uri('/' + yol.lstrip('/'))


def _istatistik_kodu(istek):
    kod = ham_ayar('istatistik_kodu')
    if not kod.strip():
        return ''
    istek.istatistik_kodu_var = True
    # Yöneticinin yapıştırdığı koddaki betiklere bu sayfanın güvenlik anahtarı eklenir,
    # böylece içerik güvenlik politikası takip kodunu engellemez.
    nonce = getattr(istek, 'csp_nonce', '')
    return re.sub(r'<script(?=[\s>])', '<script nonce="%s"' % nonce, kod, flags=re.IGNORECASE)


def onyuz(istek, sablon, baglam=None, baslik='', aciklama=None, durum=200):
    site = ayar('site_adi')
    tam_baslik = (baslik + ' - ' + site) if baslik else (site + ' - ' + ayar('site_basligi'))
    sayfa_aciklama = sayfa_aciklamasi(aciklama) if aciklama else (
        ayar('site_aciklamasi') or (site + ' canlı yayın sitesi. Şarkı isteği gönder, yayın akışını gör.'))
    paylasim = ''
    if gorsel_var_mi('banner'):
        paylasim = tam_adres(istek, gorsel_bagi('banner'))
    elif gorsel_var_mi('logo'):
        paylasim = tam_adres(istek, gorsel_bagi('logo'))
    cerceve = {
        'tam_baslik': tam_baslik,
        'sayfa_aciklama': sayfa_aciklama,
        'site_adi': site,
        'site_ad_ham': ham_ayar('site_adi'),
        'site_basligi': ayar('site_basligi'),
        'alt_bilgi': ayar('alt_bilgi'),
        'favicon': gorsel_bagi('favicon'),
        'logo': gorsel_bagi('logo'),
        'paylasim_gorseli': paylasim,
        'menu': menu_hedefleri(),
        'pencereler': pencere_duyurulari(),
        'cerez_kutusu': acik_mi('cerez_kutusu'),
        'cerez_metni': ayar('cerez_metni'),
        'istatistik_kodu': _istatistik_kodu(istek),
        'push_acik': acik_mi('push_acik'),
        'istek_takip': istek.session.pop('istek_takip', None) if hasattr(istek, 'session') else None,
    }
    if baglam:
        cerceve.update(baglam)
    return render(istek, sablon, cerceve, status=durum)
