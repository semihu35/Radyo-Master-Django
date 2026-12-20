"""
Icecast ve Shoutcast sunucusundan o an çalan parça ile dinleyici sayısını okur (7.1 sunucu.php).
Sonuç Redis'te kısa süre saklanır: ulaşılabiliyorsa 20 saniye, ulaşılamıyorsa 5 dakika.

Güvenlik: yalnızca http ve https, en çok 3 yönlendirme (yine yalnızca http/https),
4 saniye zaman aşımı, en çok 256 kilobayt okuma. Bulut sunucularının iç bilgi adresleri
(169.254.x.x gibi) hiçbir zaman sorulmaz. Sunucunun yanıtı olduğu gibi hiçbir yere basılmaz,
yalnızca parça adı ve dinleyici sayısı alınır.
"""
import http.client
import ipaddress
import json
import logging
import socket
import ssl
import time
import urllib.request
from urllib.parse import urljoin, urlsplit

from django.core.cache import cache

from .ayarlar import ham_ayar

kayit = logging.getLogger('radyo')
ONBELLEK = 'sunucu-durumu'
EN_COK_BAYT = 256 * 1024
KULLANICI_ARACI = 'RadyoMaster'


class AdresReddedildi(Exception):
    pass


def _ip_yasak_mi(metin):
    """Yayın sunucusu aynı makinede olabilir (127.0.0.1:8000 gibi), buna izin verilir.
    Bağlantı yerel adresler (bulut iç bilgi servisi 169.254.169.254 dahil), çoklu yayın ve
    ayrılmış adresler hiçbir zaman sorulmaz."""
    try:
        ip = ipaddress.ip_address(str(metin).split('%')[0])
    except ValueError:
        return True
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    if ip.is_link_local or ip.is_multicast or ip.is_unspecified or ip.is_reserved:
        return True
    return any(ip in ag for ag in _YASAK_AGLAR if ag.version == ip.version)


# Bulut sağlayıcılarının iç bilgi servisleri ve "bu ağ" adresleri.
_YASAK_AGLAR = [ipaddress.ip_network(a) for a in (
    '0.0.0.0/8', '100.100.100.200/32', '192.0.0.192/32', 'fd00:ec2::254/128')]


def adres_guvenli_mi(adres):
    try:
        parca = urlsplit(adres)
    except ValueError:
        return False
    if parca.scheme not in ('http', 'https') or not parca.hostname:
        return False
    if parca.username or parca.password:
        return False
    try:
        bilgiler = socket.getaddrinfo(parca.hostname, parca.port or (443 if parca.scheme == 'https' else 80),
                                      proto=socket.IPPROTO_TCP)
    except (socket.gaierror, UnicodeError, ValueError):
        return False
    for bilgi in bilgiler:
        if _ip_yasak_mi(bilgi[4][0]):
            return False
    return True


class _YonlendirmeDenetimi(urllib.request.HTTPRedirectHandler):
    max_redirections = 3

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        newurl = urljoin(req.full_url, newurl)
        if not adres_guvenli_mi(newurl):
            raise AdresReddedildi(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _bagli_adresi_denetle(baglanti):
    # Ad çözümlemesi denetimden sonra değişse bile (DNS rebinding) gerçekten bağlanılan adres
    # yasaklı bir adresse bağlantı hemen kesilir.
    if _ip_yasak_mi(baglanti.sock.getpeername()[0]):
        baglanti.close()
        raise AdresReddedildi('yasak adres')


class _GuvenliHTTPBaglantisi(http.client.HTTPConnection):
    def connect(self):
        super().connect()
        _bagli_adresi_denetle(self)


class _GuvenliHTTPSBaglantisi(http.client.HTTPSConnection):
    def connect(self):
        super().connect()
        _bagli_adresi_denetle(self)


class _GuvenliHTTP(urllib.request.HTTPHandler):
    def http_open(self, req):
        return self.do_open(_GuvenliHTTPBaglantisi, req)


class _GuvenliHTTPS(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(_GuvenliHTTPSBaglantisi, req, context=self._context)


def _acici():
    # 7.1'deki gibi sertifika doğrulaması kapalı değildir. Geçersiz sertifikalı sunucuda
    # bilgi gelmez ama ses yine çalar.
    baglam = ssl.create_default_context()
    return urllib.request.build_opener(
        _YonlendirmeDenetimi(),
        _GuvenliHTTP(),
        _GuvenliHTTPS(context=baglam),
        urllib.request.ProxyHandler({}),
    )


def uzak_getir(adres, saniye=4, yalnizca_baslik=False):
    if not adres_guvenli_mi(adres):
        return None
    istek = urllib.request.Request(adres, headers={'User-Agent': KULLANICI_ARACI, 'Icy-MetaData': '0'},
                                   method='GET')
    try:
        with _acici().open(istek, timeout=saniye) as yanit:
            kod = yanit.status
            if kod < 200 or kod >= 400:
                return None
            if yalnizca_baslik:
                return b''
            return yanit.read(EN_COK_BAYT)
    except Exception:
        return None


def yayin_taban_adresi():
    adres = ham_ayar('yayin_url')
    if not adres:
        return ''
    try:
        parca = urlsplit(adres)
    except ValueError:
        return ''
    if not parca.hostname or parca.scheme not in ('http', 'https'):
        return ''
    taban = parca.scheme + '://' + parca.netloc.rsplit('@', 1)[-1]
    return taban


def _json(ham):
    try:
        return json.loads(ham.decode('utf-8', 'replace'))
    except Exception:
        return None


def _taze_oku():
    taban = yayin_taban_adresi()
    sonuc = {'parca': '', 'dinleyici': None, 'ulasildi': False}
    if not taban:
        return sonuc

    veri = _json(uzak_getir(taban + '/status-json.xsl') or b'')
    if isinstance(veri, dict) and isinstance(veri.get('icestats'), dict) and 'source' in veri['icestats']:
        kaynaklar = veri['icestats']['source']
        if isinstance(kaynaklar, dict):
            kaynaklar = [kaynaklar]
        if not isinstance(kaynaklar, list):
            kaynaklar = []
        yol = urlsplit(ham_ayar('yayin_url')).path
        secilen = None
        for kaynak in kaynaklar:
            if isinstance(kaynak, dict) and yol and str(kaynak.get('listenurl', '')).endswith(yol):
                secilen = kaynak
                break
        if secilen is None and kaynaklar:
            secilen = kaynaklar[0]
        if not isinstance(secilen, dict):
            secilen = {}
        parca = ''
        if secilen.get('title'):
            parca = str(secilen['title'])
        elif secilen.get('yp_currently_playing'):
            parca = str(secilen['yp_currently_playing'])
        elif secilen.get('artist') or secilen.get('song'):
            parca = (str(secilen.get('artist', '')) + ' - ' + str(secilen.get('song', ''))).strip(' -')
        try:
            dinleyici = int(secilen['listeners']) if 'listeners' in secilen else None
        except (TypeError, ValueError):
            dinleyici = None
        sonuc = {'parca': parca.strip()[:300], 'dinleyici': dinleyici, 'ulasildi': True}

    if not sonuc['ulasildi']:
        veri = _json(uzak_getir(taban + '/stats?json=1') or b'')
        if isinstance(veri, dict) and ('songtitle' in veri or 'currentlisteners' in veri):
            try:
                dinleyici = int(veri['currentlisteners']) if 'currentlisteners' in veri else None
            except (TypeError, ValueError):
                dinleyici = None
            sonuc = {'parca': str(veri.get('songtitle') or '').strip()[:300], 'dinleyici': dinleyici,
                     'ulasildi': True}
    return sonuc


def sunucu_durumu(zorla=False):
    if not zorla:
        try:
            onbellek = cache.get(ONBELLEK)
        except Exception:
            onbellek = None
        if onbellek:
            bekleme = 20 if onbellek.get('ulasildi') else 300
            if time.time() - onbellek.get('zaman', 0) < bekleme:
                return onbellek
    sonuc = _taze_oku()
    sonuc['zaman'] = time.time()
    try:
        cache.set(ONBELLEK, sonuc, 600)
    except Exception:
        pass
    if sonuc['ulasildi']:
        try:
            cache.set('sunucu-son-ulasim', int(time.time()), None)
        except Exception:
            pass
    from .gecmis import gecmisi_isle
    try:
        gecmisi_isle(sonuc)
    except Exception:
        kayit.exception('Parça geçmişi işlenemedi')
    return sonuc


def son_ulasim():
    try:
        return cache.get('sunucu-son-ulasim')
    except Exception:
        return None


def yayin_adresine_ulasiliyor_mu():
    adres = ham_ayar('yayin_url')
    if not adres:
        return False
    return uzak_getir(adres, saniye=4, yalnizca_baslik=True) is not None
