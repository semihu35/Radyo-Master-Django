"""
Tarayıcı bildirimleri için anahtar çifti ve SMTP şifresini saklamakta kullanılan anahtarı üretir.
Kurulum betiği bunu bir kez çağırır; elle kurulumda da kullanılabilir.
Çıktı ortam dosyasına olduğu gibi eklenebilir.
"""
import base64

from django.core.management.base import BaseCommand


def _b64(veri):
    return base64.urlsafe_b64encode(veri).rstrip(b'=').decode()


class Command(BaseCommand):
    help = 'Bildirim anahtarlarını ve şifreleme anahtarını üretir.'

    def handle(self, *args, **secenekler):
        from cryptography.fernet import Fernet
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import ec
        anahtar = ec.generate_private_key(ec.SECP256R1())
        ozel = anahtar.private_numbers().private_value.to_bytes(32, 'big')
        acik = anahtar.public_key().public_bytes(serialization.Encoding.X962,
                                                 serialization.PublicFormat.UncompressedPoint)
        self.stdout.write('RM_VAPID_OZEL=' + _b64(ozel))
        self.stdout.write('RM_VAPID_ACIK=' + _b64(acik))
        self.stdout.write('RM_SIFRELEME_ANAHTARI=' + Fernet.generate_key().decode())
