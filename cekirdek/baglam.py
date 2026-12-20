"""Her şablona giden ortak bilgiler."""
from django.conf import settings

from .ayarlar import TUM_ERISIM_ARACLARI, ayar


def _kutu_mesaji(istek):
    def al():
        if not hasattr(istek, 'session'):
            return ''
        return istek.session.pop('kutu_mesaji', '')
    return al


def _bildirimler(istek):
    def al():
        if not hasattr(istek, 'session'):
            return []
        return istek.session.pop('bildirimler', [])
    return al


def _erisim_araclari():
    secili = set((ayar('erisim_araclari') or '').split(','))
    return [{'kod': kod, 'ad': ad} for kod, ad in TUM_ERISIM_ARACLARI if kod in secili]


def genel(istek):
    return {
        'kutu_mesaji': _kutu_mesaji(istek),
        'bildirimler': _bildirimler(istek),
        'erisim_araclari': _erisim_araclari,
        'csp_nonce': getattr(istek, 'csp_nonce', ''),
        'surum': settings.SURUM,
    }
