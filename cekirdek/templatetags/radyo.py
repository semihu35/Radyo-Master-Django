"""Şablonlarda kullanılan küçük süzgeçler."""
from django import template
from django.utils.html import conditional_escape, linebreaks
from django.utils.safestring import mark_safe

from cekirdek.saat import saat_yaz, tarih_yaz
from cekirdek.yayin import gun_adi, ss_dd

register = template.Library()


@register.filter
def br(metin):
    """Satır sonlarını <br> yapar; metin önce kaçıştan geçer (7.1 nl2br(e(...)))."""
    kacisli = conditional_escape(metin or '')
    return mark_safe(str(kacisli).replace('\r\n', '\n').replace('\r', '\n').replace('\n', '<br>\n'))


@register.filter
def tarih(deger):
    return tarih_yaz(deger)


@register.filter
def saat(deger):
    return saat_yaz(deger)


@register.filter
def ssdd(deger):
    return ss_dd(deger)


@register.filter
def gunadi(no):
    return gun_adi(no)


@register.simple_tag(takes_context=True)
def nonce(context):
    istek = context.get('request')
    return getattr(istek, 'csp_nonce', '') if istek else ''


@register.filter
def birlestir(liste, ayrac=', '):
    return ayrac.join(str(x) for x in (liste or []))


__all__ = ['register', 'linebreaks']
