"""Panel çerçevesi ve erişim denetimi (7.1 yonetim/ortak.php)."""
from functools import wraps

from django.shortcuts import render

from cekirdek.ayarlar import ayar, ayar_kaydet, ham_ayar
from cekirdek.oturum import ROL_ADLARI, bolum_durumu, panel_bolumleri
from cekirdek.yardimci import bildir, yonlendir


def panel(istek, sablon, baglam=None, baslik='', ek_atla=None, betikler=None, durum=200):
    kullanici = istek.user
    if kullanici.yonetici_mi and ham_ayar('smtp_uyari_bekliyor') == '1':
        bildir(istek, 'hata', 'Bir e-posta gönderilecekti ama e-posta ayarları yapılmadığı için gönderilmedi. '
                              'Site ayarları, İletişim sekmesindeki SMTP bölümünü doldurursan e-postalar gitmeye başlar.')
        ayar_kaydet('smtp_uyari_bekliyor', '0')
    cerceve = {
        'panel_baslik': baslik,
        'site_ad_ham': ham_ayar('site_adi') or ayar('site_adi'),
        'panel_menu': panel_bolumleri(kullanici),
        'rol_adi': ROL_ADLARI.get(kullanici.rol, kullanici.rol),
        'ek_atla': ek_atla,
        'ek_betikler': betikler or [],
    }
    if baglam:
        cerceve.update(baglam)
    return render(istek, sablon, cerceve, status=durum)


def yasak_sayfasi(istek):
    return panel(istek, 'panel/yasak.html', {}, 'Bu bölüm için yetkin yok', durum=403)


def bolum(ad):
    """Panel sayfası erişim denetimi."""
    def sarici(gorunum):
        @wraps(gorunum)
        def denetle(istek, *args, **kwargs):
            durum = bolum_durumu(istek.user, ad)
            if durum == 'giris':
                # Panel adresleri dışarıdan bakan birine var olmayan sayfa gibi görünür.
                from onyuz.goruntuler import bulunamadi
                return bulunamadi(istek)
            if durum == 'yayin_gerek':
                bildir(istek, 'hata', 'Bu bölüm yayına başladığını bildirdikten sonra açılır.')
                return yonlendir('/dj/canli')
            if durum == 'yasak':
                return yasak_sayfasi(istek)
            return gorunum(istek, *args, **kwargs)
        return denetle
    return sarici
