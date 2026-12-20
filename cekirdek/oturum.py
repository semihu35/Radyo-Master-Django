"""
Roller ve yetkiler.

Yönetici her şeyi yapar. DJ'nin temel hakları 7.1'deki gibidir: yayına başladığını bildirene kadar
yalnızca Canlı yayın ve Hesabım açılır; yayındayken panel, akışa program ekleme, kendi eklediği
programı düzenleme, şu an çalanı değiştirme ve bu yayının istekleri açılır.
Yönetici her DJ'ye ek yetki verebilir; ek yetkiler yayında olmasa da çalışır.
Hiçbir ek yetkiyle verilemeyenler: site ayarları, kullanıcılar, sağlık ve yedek, yayını devralma.
"""
from .ayarlar import acik_mi
from .models import EK_YETKI_ADLARI
from .yayin import dj_yayinda_mi

ROL_ADLARI = {'yonetici': 'Yönetici', 'dj': 'DJ'}

# Bölüm: (temel DJ yayındayken açık mı, açan ek yetki)
BOLUMLER = {
    'canli': (True, None),
    'hesabim': (True, None),
    'panel': (True, None),
    'akis': (True, 'akis_tam'),
    'istekler': (True, 'gecmis_istekler'),
    'basvurular': (False, 'basvurular'),
    'mesajlar': (False, 'mesajlar'),
    'duyurular': (False, 'duyurular'),
    'sayfalar': (False, 'sayfalar'),
    'bildirim': (False, 'bildirim'),
    'istatistik': (False, 'istatistik'),
    'kayitlar': (False, 'kayitlar'),
    'kullanicilar': (False, None),
    'ayarlar': (False, None),
    'saglik': (False, None),
}
HER_ZAMAN_ACIK = {'canli', 'hesabim'}


def bolum_durumu(kullanici, bolum):
    """'tamam', 'giris', 'yayin_gerek' ya da 'yasak' döner."""
    if not kullanici or not kullanici.is_authenticated:
        return 'giris'
    if kullanici.yonetici_mi:
        return 'tamam'
    if bolum in HER_ZAMAN_ACIK:
        return 'tamam'
    temel, ek = BOLUMLER.get(bolum, (False, None))
    if ek and kullanici.ek_yetki_var(ek):
        return 'tamam'
    if temel:
        return 'tamam' if dj_yayinda_mi(kullanici) else 'yayin_gerek'
    return 'yasak'


def izin(kullanici, bolum):
    return bolum_durumu(kullanici, bolum) == 'tamam'


def ek_yetki(kullanici, yetki):
    if not kullanici or not kullanici.is_authenticated:
        return False
    return kullanici.yonetici_mi or kullanici.ek_yetki_var(yetki)


def tum_istekleri_gorur(kullanici):
    """Geçmiş istekleri görme ve CSV hakkı."""
    return ek_yetki(kullanici, 'gecmis_istekler')


def akis_tam(kullanici):
    return ek_yetki(kullanici, 'akis_tam')


def panel_bolumleri(kullanici):
    liste = [
        ('canli', '/dj/canli', 'Canlı yayın'),
        ('panel', '/dj/panel', 'Panel'),
        ('akis', '/dj/akis', 'Yayın akışı'),
        ('istekler', '/dj/istekler', 'Şarkı istekleri'),
        ('basvurular', '/dj/basvurular', 'DJ başvuruları'),
    ]
    if acik_mi('iletisim_acik'):
        liste.append(('mesajlar', '/dj/mesajlar', 'İletişim mesajları'))
    liste.append(('duyurular', '/dj/duyurular', 'Duyurular'))
    if acik_mi('push_acik'):
        liste.append(('bildirim', '/dj/bildirim', 'Bildirim gönder'))
    liste.append(('sayfalar', '/dj/sayfalar', 'Sayfalar'))
    liste.append(('kullanicilar', '/dj/kullanicilar', 'Kullanıcılar'))
    liste.append(('ayarlar', '/dj/ayarlar', 'Site ayarları'))
    if acik_mi('dinleyici_kayit'):
        liste.append(('istatistik', '/dj/istatistik', 'Dinleyici istatistikleri'))
    liste.append(('saglik', '/dj/saglik', 'Sağlık ve yedek'))
    liste.append(('kayitlar', '/dj/yayinlar', 'Yayın kayıtları'))
    liste.append(('hesabim', '/dj/hesabim', 'Hesabım'))
    return [{'adres': adres, 'ad': ad} for bolum, adres, ad in liste if izin(kullanici, bolum)]


def _kucuk(ad):
    """Cümle içinde küçük harfle başlatır; DJ gibi kısaltmalar olduğu gibi kalır."""
    ilk = ad.split(' ', 1)[0]
    if ilk.isupper() and len(ilk) > 1:
        return ad
    return ad[:1].replace('İ', 'i').replace('I', 'ı').lower() + ad[1:]


def yetki_ozeti(kullanici):
    """Kullanıcılar sayfasında görünen düz özet cümlesi."""
    if kullanici.yonetici_mi:
        return 'Bu kişi yönetici. Sitedeki her bölüme girer ve her işlemi yapar.'
    verilen = [_kucuk(EK_YETKI_ADLARI[y].split(' (')[0]) for y in EK_YETKI_ADLARI if kullanici.ek_yetki_var(y)]
    temel = ('Bu kişi yayına başladığını bildirdikten sonra panele girer, bu yayının isteklerini görür, '
             'akışa program ekler, kendi eklediği programı düzenler ve şu an çalanı değiştirir.')
    if verilen:
        ek = ' Yayında olmasa da şunlara erişebilir: ' + ', '.join(verilen) + '.'
    else:
        ek = ' Ek yetkisi yok.'
    erisemez = ' Site ayarlarına, kullanıcılara, sağlık ve yedek bölümüne erişemez, başkasının yayınını devralamaz.'
    kapali = [_kucuk(EK_YETKI_ADLARI[y].split(' (')[0]) for y in EK_YETKI_ADLARI if not kullanici.ek_yetki_var(y)]
    if kapali:
        erisemez = (' Şunlara erişemez: ' + ', '.join(kapali) +
                    '. Site ayarlarına, kullanıcılara, sağlık ve yedek bölümüne hiçbir zaman erişemez, '
                    'başkasının yayınını devralamaz.')
    return temel + ek + erisemez
