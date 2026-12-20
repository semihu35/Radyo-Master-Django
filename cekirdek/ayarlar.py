"""
Site ayarları anahtar değer olarak tek tabloda tutulur (7.1'deki gibi).
Okuma her istekte bir kez yapılır ve Redis'te kısa süre saklanır.
"""
import contextvars

from django.core.cache import cache
from django.db import transaction

from .models import Ayar

# İstek başına ayar önbelleği. contextvars, ASGI altında her isteğe kendi kopyasını verir;
# böylece bir istekte okunan ayar başka bir isteğe, örneğin bulunamadı sayfasına, eski hâliyle taşınmaz.
_yerel = contextvars.ContextVar('radyo_ayarlar', default=None)
_ONBELLEK_ANAHTARI = 'ayarlar-tumu'

# Okumada boş değer yerine kullanılacak varsayılanlar (7.1 ile birebir).
VARSAYILANLAR = {
    'site_adi': 'Radyo',
    'site_basligi': 'Canlı yayın, herkes için',
    'alt_bilgi': 'Bu site erişilebilirlik gözetilerek hazırlanmıştır.',
    'zaman_dilimi': 'Europe/Istanbul',
    'saat_yontemi': 'dilim',
    'saat_farki_dakika': '180',
    'otomatik_dj': 'Auto DJ',
    'akis_esnemesi': '30',
    'suan_goster': '1',
    'parca_goster': '1',
    'dinleyici_goster': '0',
    'sunucu_takip': '1',
    'gecmis_acik': '0',
    'top_acik': '0',
    'dinleyici_kayit': '0',
    'sunucu_ozet': '0',
    'istek_acik': '1',
    'istek_yayinda': '1',
    'istek_sinir': '60',
    'istek_saklama_gunu': '7',
    'basvuru_acik': '1',
    'iletisim_acik': '0',
    'istek_metni': 'Dinlemek istediğin şarkıyı yaz, yayına almaya çalışalım.',
    'istek_kapali_metni': 'Şu anda Auto DJ çalıyor. İstek gönderimi, bir yayıncı yayına geçtiğinde açılır.',
    'yayin_yok_metni': 'Şu anda canlı yayın yok. Sizin için seçtiğimiz birbirinden güzel müziklerin keyfini çıkarın. Canlı yayınlarda görüşmek üzere.',
    'bos_gun_metni': 'Bu gün için canlı program yok, gün boyu seçkimiz çalıyor.',
    'iletisim_metni': 'Görüş, öneri ve sorularını aşağıdaki formdan bize iletebilirsin.',
    'cerez_metni': 'Bu sitede yalnızca ses seviyesi ve duyuru tercihi gibi ayarları hatırlamak için çerez kullanılır. Reklam ya da takip amaçlı çerez yoktur.',
    'cerez_kutusu': '1',
    'bakim_modu': '0',
    'bakim_metni': 'Site şu anda bakımda. Kısa süre içinde tekrar yayındayız.',
    # Yeni ayarlar
    'push_acik': '1',
    'push_hosgeldin_baslik': '{radyo}',
    'push_hosgeldin_metin': 'Bildirimlere abone oldun. Canlı yayın başladığında haber vereceğiz.',
    'push_yayin_baslik': '{radyo}: canlı yayın başladı',
    'push_yayin_metin': '{program}, sunan {dj}. Dinlemek için dokun.',
    'push_hatirlat_baslik': '{radyo}: program birazdan başlıyor',
    'push_hatirlat_metin': '{program} {dakika} dakika sonra başlıyor.',
    'push_hatirlat_dakika': '10',
    'smtp_port': '587',
    'smtp_guvenlik': 'starttls',
    'eposta_kabul_metni': 'Merhaba {ad},\n\n{radyo} için yaptığın DJ başvurusunu kabul ettik. Hesabını açıp giriş bilgilerini ayrıca ileteceğiz.\n\nGörüşmek üzere.',
    'eposta_red_metni': 'Merhaba {ad},\n\n{radyo} için yaptığın DJ başvurusunu değerlendirdik. Şu an için olumlu dönüş yapamıyoruz. İlgin için teşekkür ederiz.',
    'yedek_sayisi': '7',
    'erisim_araclari': 'buyut,kucult,kontrast,tema,satir,harf,odak,baglanti,hareket,disleksi,sifirla',
}

TUM_ERISIM_ARACLARI = [
    ('buyut', 'Yazıyı büyüt'),
    ('kucult', 'Yazıyı küçült'),
    ('kontrast', 'Yüksek kontrast'),
    ('tema', 'Tema: açık, koyu, sistem'),
    ('satir', 'Satır aralığını artır'),
    ('harf', 'Harf aralığını artır'),
    ('odak', 'Belirgin odak çerçevesi'),
    ('baglanti', 'Bağlantıları vurgula'),
    ('hareket', 'Hareketleri durdur'),
    ('disleksi', 'Disleksi yazı tipi'),
    ('sifirla', 'Hepsini sıfırla'),
]


def _tumu():
    veri = _yerel.get()
    if veri is not None:
        return veri
    try:
        veri = cache.get(_ONBELLEK_ANAHTARI)
    except Exception:
        veri = None
    if veri is None:
        veri = {a.anahtar: (a.deger if a.deger is not None else '') for a in Ayar.objects.all()}
        try:
            cache.set(_ONBELLEK_ANAHTARI, veri, 60)
        except Exception:
            pass
    _yerel.set(veri)
    return veri


def istek_basi_temizle():
    _yerel.set(None)


def ayar(anahtar, varsayilan=None):
    """Boş değer yok sayılır, varsayılan döner (7.1 ayar() ile aynı)."""
    deger = _tumu().get(anahtar, '')
    if deger is None or deger == '':
        if varsayilan is not None:
            return varsayilan
        return VARSAYILANLAR.get(anahtar, '')
    return deger


def ham_ayar(anahtar):
    """Varsayılan uygulanmadan, kayıttaki değer."""
    return _tumu().get(anahtar, '') or ''


def ayar_var_mi(anahtar):
    return (_tumu().get(anahtar) or '').strip() != ''


def acik_mi(anahtar):
    return ayar(anahtar) == '1'


def ayarlari_kaydet(sozluk):
    with transaction.atomic():
        for anahtar, deger in sozluk.items():
            Ayar.objects.update_or_create(anahtar=anahtar, defaults={'deger': '' if deger is None else str(deger)})
    _onbellegi_sil()


def ayar_kaydet(anahtar, deger):
    ayarlari_kaydet({anahtar: deger})


def _onbellegi_sil():
    _yerel.set(None)
    try:
        cache.delete(_ONBELLEK_ANAHTARI)
    except Exception:
        pass


def sosyal_hesaplar():
    tanim = [
        ('sosyal_facebook', 'Facebook'),
        ('sosyal_instagram', 'Instagram'),
        ('sosyal_x', 'X'),
        ('sosyal_tiktok', 'TikTok'),
        ('sosyal_youtube', 'YouTube'),
        ('sosyal_telegram', 'Telegram'),
        ('sosyal_whatsapp', 'WhatsApp'),
    ]
    liste = []
    for anahtar, ad in tanim:
        adres = ham_ayar(anahtar).strip()
        # Yalnızca http ve https adresleri bağlantıya girer.
        if adres and adres.lower().startswith(('http://', 'https://')):
            liste.append({'ad': ad, 'adres': adres})
    return liste
