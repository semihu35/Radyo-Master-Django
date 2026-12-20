"""
DJ yayın ekranına ve panel canlı akışına anında haber veren WebSocket bağlantısı.
Bağlantı yalnızca istekleri görme hakkı olan, giriş yapmış hesaplara açılır.
Kanal üzerinden istek bilgisi gönderilmez; yalnızca "yeni istek var" ya da "yayın bitti"
gibi kısa haberler gider. Tarayıcı ayrıntıyı yetkisi denetlenen /api/istekler ucundan alır.
"""
from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer


@database_sync_to_async
def _yetkili_mi(kullanici):
    from cekirdek.ayarlar import istek_basi_temizle
    from cekirdek.oturum import tum_istekleri_gorur
    from cekirdek.yayin import dj_yayinda_mi
    istek_basi_temizle()
    if not kullanici or not kullanici.is_authenticated:
        return False
    return kullanici.yonetici_mi or tum_istekleri_gorur(kullanici) or dj_yayinda_mi(kullanici)


class IstekAkisi(AsyncJsonWebsocketConsumer):
    gruplar = ('istekler', 'yayin')

    async def connect(self):
        self.katildi = False
        if not await _yetkili_mi(self.scope.get('user')):
            await self.close(code=4403)
            return
        for grup in self.gruplar:
            await self.channel_layer.group_add(grup, self.channel_name)
        self.katildi = True
        await self.accept()

    async def disconnect(self, kod):
        if getattr(self, 'katildi', False):
            for grup in self.gruplar:
                await self.channel_layer.group_discard(grup, self.channel_name)

    async def receive_json(self, icerik, **kwargs):
        # İstemciden yalnızca canlılık sorusu beklenir.
        if isinstance(icerik, dict) and icerik.get('tur') == 'ping':
            await self.send_json({'tur': 'pong'})

    async def olay(self, ileti):
        # Hak sonradan kalkmış olabilir (DJ yayını bitirdi gibi); yayın bitti haberi her zaman iletilir.
        veri = ileti.get('veri', {})
        if veri.get('tur') != 'yayin_bitti' and not await _yetkili_mi(self.scope.get('user')):
            await self.close(code=4403)
            return
        await self.send_json(veri)
