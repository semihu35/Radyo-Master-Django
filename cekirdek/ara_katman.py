"""Her istekte çalışan ara katmanlar."""
import ipaddress
import secrets
from urllib.parse import urlsplit

from .ayarlar import acik_mi, ayar_var_mi, ham_ayar, istek_basi_temizle


def _yerel_mi(adres):
    if not adres:
        return True
    try:
        return ipaddress.ip_address(adres).is_loopback
    except ValueError:
        return False


class IstekHazirligi:
    """Ayar önbelleğini tazeler, gerçek ziyaretçi adresini alır, süresi dolmuş yayını kapatır."""

    def __init__(self, sonraki):
        self.sonraki = sonraki

    def __call__(self, istek):
        istek_basi_temizle()
        # Uygulama yalnızca Nginx arkasında, yerel soketten çalışır. Gerçek adres Nginx'in
        # yazdığı başlıktan alınır; dışarıdan gelen sahte başlık Nginx tarafından ezilir.
        if _yerel_mi(istek.META.get('REMOTE_ADDR', '')):
            gercek = istek.META.get('HTTP_X_REAL_IP', '').strip()
            try:
                ipaddress.ip_address(gercek)
                istek.META['REMOTE_ADDR'] = gercek
            except ValueError:
                pass
        if not istek.path.startswith(('/varliklar/', '/yukleme/')):
            try:
                from .yayin import yayin_suresini_denetle
                yayin_suresini_denetle()
            except Exception:
                pass
        return self.sonraki(istek)


BAKIM_DISI = ('/api/', '/varliklar/', '/yukleme/', '/robots.txt', '/site-haritasi.xml',
              '/sw.js', '/site.webmanifest', '/ayar-boyut-hatasi')


class BakimKapisi:
    def __init__(self, sonraki):
        self.sonraki = sonraki

    def __call__(self, istek):
        if acik_mi('bakim_modu') and not istek.user.is_authenticated:
            # Panel adresleri bakımda da diğer adreslerden ayırt edilemez; yalnızca giriş sayfası açık kalır.
            if istek.path not in ('/dj', '/dj/') and not istek.path.startswith(BAKIM_DISI):
                from onyuz.goruntuler import bakim
                return bakim(istek)
        return self.sonraki(istek)


class GuvenlikBasliklari:
    def __init__(self, sonraki):
        self.sonraki = sonraki

    def __call__(self, istek):
        istek.csp_nonce = secrets.token_urlsafe(16)
        istek.istatistik_kodu_var = False
        yanit = self.sonraki(istek)
        tur = yanit.get('Content-Type', '')
        if tur.startswith('text/html'):
            yanit['Content-Security-Policy'] = self._csp(istek)
        yanit.setdefault('Permissions-Policy', 'camera=(), microphone=(), geolocation=(), payment=(), usb=()')
        yanit.setdefault('X-Content-Type-Options', 'nosniff')
        # Bulunamadı yanıtları her adreste aynı kalsın diye bu başlıklar 404'e eklenmez.
        if yanit.status_code != 404 and (istek.path == '/dj' or istek.path.startswith(('/dj/', '/api/'))):
            yanit.setdefault('Cache-Control', 'no-store')
            yanit['X-Robots-Tag'] = 'noindex, nofollow'
        return yanit

    def _csp(self, istek):
        nonce = istek.csp_nonce
        medya = ["'self'"]
        try:
            yayin = ham_ayar('yayin_url')
            if yayin:
                parca = urlsplit(yayin)
                if parca.scheme in ('http', 'https') and parca.hostname:
                    medya.append(parca.scheme + '://' + parca.netloc.rsplit('@', 1)[-1])
        except Exception:
            pass
        betik = ["'self'", "'nonce-%s'" % nonce]
        resim = ["'self'", 'data:']
        baglanti = ["'self'"]
        host = istek.get_host()
        baglanti.append(('wss://' if istek.is_secure() else 'ws://') + host)
        if getattr(istek, 'istatistik_kodu_var', False):
            # Yöneticinin yapıştırdığı takip kodu çalışabilsin diye yalnızca o sayfalarda gevşetilir.
            betik += ["'strict-dynamic'", 'https:']
            resim.append('https:')
            baglanti.append('https:')
        return '; '.join([
            "default-src 'self'",
            'script-src ' + ' '.join(betik),
            "style-src 'self'",
            'img-src ' + ' '.join(resim),
            'media-src ' + ' '.join(medya),
            'connect-src ' + ' '.join(baglanti),
            "font-src 'self'",
            "manifest-src 'self'",
            "worker-src 'self'",
            "object-src 'none'",
            "base-uri 'none'",
            "form-action 'self'",
            "frame-ancestors 'none'",
        ])
