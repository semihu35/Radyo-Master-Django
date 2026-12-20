"""
Site görselleri: logo, favicon ve banner (7.1 gorsel.php).
Dosya içeriğinden doğrulanır, uzantıya güvenilmez. Görsel Pillow ile baştan kaydedilir;
resmin içine gizlenmiş başka bir veri yeni dosyaya geçemez. SVG kabul edilmez.
Dosya adı script tarafından konur. Klasör web sunucusunda yalnızca resim olarak sunulur.
"""
import os
import re
import secrets

from django.conf import settings
from PIL import Image, ImageOps, UnidentifiedImageError

from .ayarlar import ayar_kaydet, ham_ayar

Image.MAX_IMAGE_PIXELS = 40_000_000

TURLER = {
    'logo': {'ad': 'Logo', 'en': 600, 'uzantilar': ['jpg', 'png', 'webp', 'gif']},
    'favicon': {'ad': 'Favicon', 'en': 180, 'uzantilar': ['png', 'webp', 'ico']},
    'banner': {'ad': 'Banner', 'en': 1600, 'uzantilar': ['jpg', 'png', 'webp', 'gif']},
}
BICIM_UZANTI = {'JPEG': 'jpg', 'PNG': 'png', 'WEBP': 'webp', 'GIF': 'gif', 'ICO': 'ico'}
AD_DESENI = re.compile(r'^(logo|favicon|banner)-[a-f0-9]{6}\.(jpg|png|webp|gif|ico)$')
EN_COK_BOYUT = 2 * 1024 * 1024


def klasor():
    yol = settings.YUKLEME_KLASORU
    os.makedirs(yol, mode=0o755, exist_ok=True)
    return yol


def gorsel_dosyasi(tur):
    ad = os.path.basename(ham_ayar('gorsel_' + tur))
    if not ad or not AD_DESENI.match(ad) or not ad.startswith(tur + '-'):
        return ''
    if not os.path.isfile(os.path.join(settings.YUKLEME_KLASORU, ad)):
        return ''
    return ad


def gorsel_bagi(tur):
    ad = gorsel_dosyasi(tur)
    return settings.MEDIA_URL + ad if ad else ''


def gorsel_var_mi(tur):
    return gorsel_dosyasi(tur) != ''


def gorsel_kaldir(tur):
    ad = gorsel_dosyasi(tur)
    if ad:
        try:
            os.remove(os.path.join(settings.YUKLEME_KLASORU, ad))
        except OSError:
            pass
    ayar_kaydet('gorsel_' + tur, '')


def gorsel_yukle(tur, dosya):
    """Başarıda (True, ''), dosya yoksa (None, ''), hatada (False, mesaj) döner."""
    if tur not in TURLER:
        return False, 'Bilinmeyen görsel türü.'
    if dosya is None:
        return None, ''
    bilgi = TURLER[tur]
    if dosya.size > EN_COK_BOYUT:
        return False, bilgi['ad'] + ' için dosya 2 megabayttan büyük olamaz.'
    try:
        dosya.seek(0)
        bas = dosya.read(4)
        dosya.seek(0)
        resim = Image.open(dosya)
        resim.verify()
        dosya.seek(0)
        resim = Image.open(dosya)
        bicim = resim.format
        resim.load()
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError, SyntaxError):
        return False, 'Yüklenen dosya geçerli bir resim değil.'
    uzanti = BICIM_UZANTI.get(bicim)
    if not uzanti:
        return False, 'Bu resim biçimi kabul edilmiyor. JPG, PNG ya da WEBP kullan.'
    if uzanti == 'ico' and bas != b'\x00\x00\x01\x00':
        return False, 'Yüklenen dosya geçerli bir resim değil.'
    if uzanti not in bilgi['uzantilar']:
        return False, 'Bu resim biçimi bu alan için kabul edilmiyor.'

    try:
        hedef_klasor = klasor()
    except OSError:
        return False, 'Yükleme klasörü oluşturulamadı. Sunucuda klasör iznini kontrol et.'

    yeni_ad = '%s-%s.%s' % (tur, secrets.token_hex(3), uzanti)
    hedef = os.path.join(hedef_klasor, yeni_ad)
    gecici = hedef + '.gecici'
    try:
        resim = ImageOps.exif_transpose(resim) if uzanti in ('jpg', 'webp') else resim
        if uzanti != 'ico' and resim.width > bilgi['en']:
            oran = bilgi['en'] / float(resim.width)
            resim = resim.resize((bilgi['en'], max(1, round(resim.height * oran))), Image.LANCZOS)
        kaydet = {}
        if uzanti == 'jpg':
            if resim.mode not in ('RGB', 'L'):
                resim = resim.convert('RGB')
            kaydet = {'format': 'JPEG', 'quality': 85, 'optimize': True}
        elif uzanti == 'webp':
            kaydet = {'format': 'WEBP', 'quality': 85}
        elif uzanti == 'png':
            kaydet = {'format': 'PNG', 'compress_level': 6}
        elif uzanti == 'gif':
            kaydet = {'format': 'GIF'}
        elif uzanti == 'ico':
            kaydet = {'format': 'ICO'}
        resim.save(gecici, **kaydet)
        os.chmod(gecici, 0o644)
        os.replace(gecici, hedef)
    except Exception:
        try:
            os.remove(gecici)
        except OSError:
            pass
        return False, 'Dosya yükleme klasörüne kaydedilemedi. Sunucuda klasör iznini kontrol et.'

    # Yeni dosya yerine konmadan eskisi silinmez.
    eski = gorsel_dosyasi(tur)
    ayar_kaydet('gorsel_' + tur, yeni_ad)
    if eski and eski != yeni_ad:
        try:
            os.remove(os.path.join(hedef_klasor, eski))
        except OSError:
            pass
    return True, ''
