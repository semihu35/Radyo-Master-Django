from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Sunucuda yedek alır. Güncelleme betiği güncellemeden önce bunu çalıştırır.'

    def add_arguments(self, ayristirici):
        ayristirici.add_argument('--neden', default='elle', choices=['elle', 'gece', 'guncelleme'])

    def handle(self, *args, **secenekler):
        from cekirdek.yedek import yedek_al
        yol = yedek_al(secenekler['neden'])
        self.stdout.write('Yedek alındı: %s' % yol)
