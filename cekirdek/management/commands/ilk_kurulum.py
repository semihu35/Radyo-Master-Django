"""
Kurulum betiğinin çağırdığı komut: varsayılan ayarları yazar ve yönetici hesabını açar.
Bilgiler ortam değişkenlerinden okunur, şifre komut satırında görünmez.
Kurulum zaten yapılmışsa hiçbir şeyi ezmez.
"""
import os

from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'İlk kurulum ayarlarını ve yönetici hesabını oluşturur.'

    def handle(self, *args, **secenekler):
        from cekirdek.ayarlar import ayarlari_kaydet, ham_ayar
        from cekirdek.models import Kullanici
        site = os.environ.get('RM_KUR_SITE_ADI', '').strip()[:80]
        ad = os.environ.get('RM_KUR_AD', '').strip()[:80]
        kadi = os.environ.get('RM_KUR_KULLANICI', '').strip()[:40]
        sifre = os.environ.get('RM_KUR_SIFRE', '')
        adres = os.environ.get('RM_KUR_EPOSTA', '').strip()[:120]
        if ham_ayar('surum'):
            self.stdout.write('Kurulum daha önce yapılmış, ayarlara ve hesaplara dokunulmadı.')
            return
        if not site or not ad or not kadi or len(sifre) < 8:
            raise CommandError('Site adı, yönetici adı, kullanıcı adı ve en az 8 karakterlik şifre gerekli.')
        ayarlari_kaydet({
            'site_adi': site,
            'site_basligi': 'Canlı yayın, herkes için',
            'site_aciklamasi': site + ' canlı yayın sitesi. Şarkı isteği gönder, yayın akışını gör.',
            'iletisim_acik': '0',
            'iletisim_eposta': adres,
            'surum': '1.0.0',
        })
        if not Kullanici.objects.filter(kullanici_adi__iexact=kadi).exists():
            Kullanici.objects.create_user(kadi, sifre, ad_soyad=ad, eposta=adres or None, rol='yonetici')
        self.stdout.write(self.style.SUCCESS('Ayarlar yazıldı, yönetici hesabı açıldı.'))
