"""
E-posta gönderimi. SMTP bilgileri Site ayarları, İletişim sekmesindeki SMTP bölümünden girilir.
SMTP tanımlı değilse hiçbir hata çıkmaz, e-posta gönderilmez ve panel yöneticiyi bir kez uyarır.
SMTP şifresi veri tabanında şifrelenmiş olarak tutulur.
"""
import base64
import hashlib
import logging
from email.utils import formataddr

from django.conf import settings
from django.core.mail import EmailMessage
from django.core.mail.backends.smtp import EmailBackend

from .ayarlar import ayar, ayar_kaydet, ham_ayar
from .yardimci import eposta_gecerli_mi

kayit = logging.getLogger('radyo')


def _fernet():
    from cryptography.fernet import Fernet
    kaynak = (settings.SIFRELEME_ANAHTARI or settings.SECRET_KEY).encode('utf-8')
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(kaynak).digest()))


def sifrele(metin):
    if not metin:
        return ''
    return _fernet().encrypt(metin.encode('utf-8')).decode('ascii')


def coz(metin):
    if not metin:
        return ''
    try:
        return _fernet().decrypt(metin.encode('ascii')).decode('utf-8')
    except Exception:
        return ''


def smtp_tanimli_mi():
    return bool(ham_ayar('smtp_sunucu') and ham_ayar('smtp_gonderen'))


def _baglanti():
    guvenlik = ayar('smtp_guvenlik')
    try:
        port = int(ayar('smtp_port'))
    except ValueError:
        port = 587
    return EmailBackend(
        host=ham_ayar('smtp_sunucu'), port=port,
        username=ham_ayar('smtp_kullanici') or None,
        password=coz(ham_ayar('smtp_sifre')) or None,
        use_tls=(guvenlik == 'starttls'), use_ssl=(guvenlik == 'ssl'),
        timeout=15, fail_silently=False,
    )


def _gonderen():
    ad = (ham_ayar('smtp_gonderen_adi') or ayar('site_adi')).replace('\n', ' ').replace('\r', ' ')
    return formataddr((ad, ham_ayar('smtp_gonderen')))


def hemen_gonder(alicilar, konu, metin, yanit_adresi=None):
    """Hata olursa istisna fırlatır (test düğmesi sonucu söyleyebilsin diye)."""
    alicilar = [a for a in alicilar if eposta_gecerli_mi(a)]
    if not alicilar:
        return 0
    konu = konu.replace('\n', ' ').replace('\r', ' ')[:200]
    ileti = EmailMessage(subject=konu, body=metin, from_email=_gonderen(), to=alicilar,
                         reply_to=[yanit_adresi] if yanit_adresi and eposta_gecerli_mi(yanit_adresi) else None,
                         connection=_baglanti())
    return ileti.send(fail_silently=False)


def gonder(alicilar, konu, metin, yanit_adresi=None):
    """Kuyruğa ekler. SMTP yoksa sessizce atlar, panelde bir kez uyarı gösterilir."""
    if not smtp_tanimli_mi():
        ayar_kaydet('smtp_uyari_bekliyor', '1')
        return False
    from .isler import kuyruga_ekle
    kuyruga_ekle({'tur': 'eposta', 'alicilar': list(alicilar), 'konu': konu, 'metin': metin,
                  'yanit_adresi': yanit_adresi})
    return True


def yonetici_adresleri():
    from .models import Kullanici
    adresler = []
    if ham_ayar('iletisim_eposta'):
        adresler.append(ham_ayar('iletisim_eposta'))
    for k in Kullanici.objects.filter(rol='yonetici').exclude(eposta__isnull=True).exclude(eposta=''):
        if k.eposta not in adresler:
            adresler.append(k.eposta)
    return [a for a in adresler if eposta_gecerli_mi(a)]
