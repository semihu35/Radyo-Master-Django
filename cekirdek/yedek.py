"""
Yedek alma ve geri dönme.
Yedek tek bir .tar.gz dosyasıdır: veri tabanının tamamı (JSON) ve yüklenen görseller.
Yedekler site klasörünün dışında, sunucuda /var/lib/radyo-master/yedekler altında durur;
tarayıcıdan doğrudan açılamaz, yalnızca giriş yapmış yönetici panelden indirebilir.
"""
import io
import json
import logging
import os
import re
import shutil
import tarfile
import tempfile
from pathlib import Path

from django.conf import settings
from django.core.cache import cache
from django.core.management import call_command
from django.db import connection, transaction

from .ayarlar import ayar
from .gorsel import AD_DESENI
from .saat import yerel_zaman

kayit = logging.getLogger('radyo')
AD_KALIBI = re.compile(r'^radyo-yedek-\d{4}-\d{2}-\d{2}-\d{4}(-[a-z]+)?(-\d+)?\.tar\.gz$')
NEDENLER = {'gece': 'gece yedeği', 'elle': 'elle alındı', 'guncelleme': 'güncellemeden önce',
            'geri-donus': 'geri dönmeden önce', 'indirme': 'indirme'}


def klasor():
    yol = Path(settings.YEDEK_KLASORU)
    yol.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(yol, 0o750)
    except OSError:
        pass
    return yol


def _ad(neden):
    temel = 'radyo-yedek-%s-%s' % (yerel_zaman().strftime('%Y-%m-%d-%H%M'), neden)
    ad = temel + '.tar.gz'
    sira = 2
    while (klasor() / ad).exists():
        ad = '%s-%d.tar.gz' % (temel, sira)
        sira += 1
    return ad


def yedek_al(neden='elle', kaydet=True):
    """Yedeği oluşturur, dosya yolunu döner. kaydet=False ise geçici klasöre yazılır."""
    hedef_klasor = klasor() if kaydet else Path(tempfile.mkdtemp(prefix='rm-yedek-'))
    hedef = hedef_klasor / _ad(neden)
    veri = io.StringIO()
    call_command('dumpdata', 'cekirdek', format='json', indent=None, stdout=veri,
                 exclude=['cekirdek.TanidikCihaz'])
    bilgi = {'surum': settings.SURUM, 'tarih': yerel_zaman().strftime('%d.%m.%Y %H:%M'), 'neden': neden,
             'site': ayar('site_adi')}
    gecici = str(hedef) + '.yaziliyor'
    with tarfile.open(gecici, 'w:gz') as arsiv:
        for ad, icerik in (('veritabani.json', veri.getvalue()), ('bilgi.json', json.dumps(bilgi, ensure_ascii=False))):
            ham = icerik.encode('utf-8')
            uye = tarfile.TarInfo(ad)
            uye.size = len(ham)
            uye.mode = 0o640
            arsiv.addfile(uye, io.BytesIO(ham))
        yukleme = Path(settings.YUKLEME_KLASORU)
        if yukleme.is_dir():
            for dosya in sorted(yukleme.iterdir()):
                if dosya.is_file() and AD_DESENI.match(dosya.name):
                    arsiv.add(str(dosya), arcname='yukleme/' + dosya.name, recursive=False)
    os.chmod(gecici, 0o640)
    os.replace(gecici, hedef)
    if kaydet:
        eskileri_sil()
    return hedef


def yedekler():
    liste = []
    for dosya in klasor().iterdir():
        if dosya.is_file() and AD_KALIBI.match(dosya.name):
            neden = ''
            eslesme = re.match(r'^radyo-yedek-\d{4}-\d{2}-\d{2}-\d{4}-([a-z]+)', dosya.name)
            if eslesme:
                neden = NEDENLER.get(eslesme.group(1), '')
            liste.append({'ad': dosya.name, 'boyut': dosya.stat().st_size, 'zaman': dosya.stat().st_mtime,
                          'neden': neden})
    liste.sort(key=lambda x: x['zaman'], reverse=True)
    return liste


def yedek_yolu(ad):
    """Yalnızca kalıba uyan ve yedek klasöründe gerçekten duran dosya kabul edilir."""
    ad = os.path.basename(str(ad or ''))
    if not AD_KALIBI.match(ad):
        return None
    yol = klasor() / ad
    return yol if yol.is_file() else None


def eskileri_sil():
    try:
        tut = max(1, min(60, int(ayar('yedek_sayisi'))))
    except ValueError:
        tut = 7
    for fazla in yedekler()[tut:]:
        try:
            (klasor() / fazla['ad']).unlink()
        except OSError:
            pass


def _guvenli_uyeler(arsiv):
    for uye in arsiv.getmembers():
        if not uye.isfile():
            continue
        if uye.name in ('veritabani.json', 'bilgi.json'):
            yield uye
        elif uye.name.startswith('yukleme/') and AD_DESENI.match(uye.name[len('yukleme/'):]):
            yield uye


def geri_don(ad):
    """Seçilen yedeğe geri döner. Önce o anki durumun yedeği alınır."""
    yol = yedek_yolu(ad)
    if not yol:
        raise ValueError('Yedek bulunamadı.')
    with tarfile.open(str(yol), 'r:gz') as arsiv:
        uyeler = {u.name: u for u in _guvenli_uyeler(arsiv)}
        if 'veritabani.json' not in uyeler:
            raise ValueError('Yedek dosyası bozuk.')
        veri = arsiv.extractfile(uyeler['veritabani.json']).read()
        json.loads(veri.decode('utf-8'))
        gorseller = {ad[len('yukleme/'):]: arsiv.extractfile(u).read()
                     for ad, u in uyeler.items() if ad.startswith('yukleme/')}

    yedek_al('geri-donus')

    from django.apps import apps
    modeller = [m for m in apps.get_app_config('cekirdek').get_models()]
    with tempfile.NamedTemporaryFile('wb', suffix='.json', delete=False) as gecici:
        gecici.write(veri)
        gecici_yol = gecici.name
    try:
        with transaction.atomic():
            for model in reversed(modeller):
                model.objects.all().delete()
            call_command('loaddata', gecici_yol, verbosity=0)
            # Kimlik sayaçları geri yüklenen kayıtlara göre ayarlanır.
            cikti = io.StringIO()
            call_command('sqlsequencereset', 'cekirdek', stdout=cikti, no_color=True)
            with connection.cursor() as imlec:
                for komut in cikti.getvalue().split(';'):
                    if komut.strip() and 'setval' in komut:
                        imlec.execute(komut)
    finally:
        os.unlink(gecici_yol)

    yukleme = Path(settings.YUKLEME_KLASORU)
    yukleme.mkdir(parents=True, exist_ok=True)
    for dosya in yukleme.iterdir():
        if dosya.is_file() and AD_DESENI.match(dosya.name):
            dosya.unlink()
    for ad_, icerik in gorseller.items():
        hedef = yukleme / ad_
        with open(hedef, 'wb') as cikti_dosyasi:
            cikti_dosyasi.write(icerik)
        os.chmod(hedef, 0o644)
    # Geri dönülen veride hesaplar değişmiş olabilir; açık oturumların hepsi kapatılır.
    from django.contrib.sessions.models import Session
    Session.objects.all().delete()
    cache.clear()


__all__ = ['shutil']
