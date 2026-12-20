"""Şifresini unutan yöneticinin şifresini sunucudan sıfırlar."""
import getpass

from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Bir hesabın şifresini sıfırlar. Kullanım: radyo-master sifre KULLANICI_ADI'

    def add_arguments(self, ayristirici):
        ayristirici.add_argument('kullanici_adi', nargs='?')

    def handle(self, *args, **secenekler):
        from cekirdek.models import Kullanici
        ad = secenekler.get('kullanici_adi')
        if not ad:
            yoneticiler = list(Kullanici.objects.filter(rol='yonetici').values_list('kullanici_adi', flat=True))
            self.stdout.write('Yönetici hesapları: ' + ', '.join(yoneticiler))
            ad = input('Şifresi sıfırlanacak kullanıcı adı: ').strip()
        kullanici = Kullanici.objects.filter(kullanici_adi__iexact=ad).first()
        if not kullanici:
            raise CommandError('Bu kullanıcı adıyla bir hesap yok: ' + ad)
        while True:
            sifre = getpass.getpass('Yeni şifre (en az 8 karakter, yazarken görünmez): ')
            if len(sifre) < 8:
                self.stdout.write('Şifre en az 8 karakter olmalı.')
                continue
            if getpass.getpass('Yeni şifre tekrar: ') != sifre:
                self.stdout.write('İki şifre aynı değil, baştan yaz.')
                continue
            break
        kullanici.set_password(sifre)
        kullanici.save(update_fields=['password'])
        from cekirdek.sinir import sifirla
        sifirla('giris-ad', kullanici.kullanici_adi.lower())
        self.stdout.write(self.style.SUCCESS('%s için şifre değiştirildi. Artık /dj adresinden girebilirsin.' % kullanici.kullanici_adi))
