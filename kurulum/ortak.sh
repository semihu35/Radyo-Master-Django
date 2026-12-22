# Radyo Master Django - kurulum, onarım ve SSL komutlarının ortak parçaları
# Tasarım ve kodlama: Semih Uzunoğlu
#
# Bu dosya tek başına çalıştırılmaz. kur.sh ve radyo-master komutu içine alır.

KOK="${KOK:-/opt/radyo-master}"
KOD="${KOD:-$KOK/kod}"
SANAL="${SANAL:-$KOK/venv}"
VERI="${VERI:-/var/lib/radyo-master}"
AYAR_KLASORU="${AYAR_KLASORU:-/etc/radyo-master}"
ORTAM="${ORTAM:-$AYAR_KLASORU/ortam}"
KULLANICI="${KULLANICI:-radyo}"
SOKET="${SOKET:-/run/radyo-master/web.sock}"
TAILWIND_SURUMU="${TAILWIND_SURUMU:-v4.3.5}"
NGINX_DOSYA="/etc/nginx/sites-available/radyo-master"
SSL_KAYIT="/var/log/radyo-master-ssl.log"
KAYIT="${KAYIT:-/var/log/radyo-master-onarim.log}"

# ---------------------------------------------------------------- ekrana yazma
# Her satır kendi başına anlaşılır. Durum renkle değil, satırın başındaki sözcükle anlatılır.
adim() { printf '\n%s\n' "$*"; }
tamam() { printf 'Tamam: %s\n' "$*"; }
bilgi() { printf '%s\n' "$*"; }
uyari() { printf 'UYARI: %s\n' "$*"; }
hata() { printf 'HATA: %s\n' "$*" >&2; }

# evet_mi "Soru" [E|H]
# Varsayılan cevap büyük harfle gösterilir, Enter varsayılanı seçer.
# Ekranda (Y/n) ya da (y/N) görünür. y, yes, e, evet ile n, no, h, hayır kabul edilir; büyük küçük harf fark etmez.
evet_mi() {
    local soru=$1 varsayilan=${2:-E} ipucu cevap
    if [ "$varsayilan" = "E" ]; then ipucu="(Y/n)"; else ipucu="(y/N)"; fi
    while true; do
        read -r -p "$soru $ipucu: " cevap || cevap=""
        cevap="$(printf '%s' "$cevap" | tr -d '[:space:]' | tr '[:upper:]' '[:lower:]')"
        case "$cevap" in
            "") [ "$varsayilan" = "E" ] && return 0 || return 1 ;;
            e|evet|y|yes) return 0 ;;
            h|hayir|hayır|hayIr|n|no) return 1 ;;
        esac
        case "$cevap" in
            hay*r) return 1 ;;
        esac
        bilgi "Lütfen y ya da n yaz (evet için y, hayır için n). Sadece Enter'a basarsan $([ "$varsayilan" = "E" ] && echo evet || echo hayır) sayılır."
    done
}

ortam_oku() {
    [ -f "$ORTAM" ] || return 0
    grep -E "^$1=" "$ORTAM" | head -n 1 | cut -d= -f2- || true
}

ortam_yaz_deger() {
    # ortam_yaz_deger ANAHTAR DEGER
    if grep -qE "^$1=" "$ORTAM"; then
        sed -i "s#^$1=.*#$1=$2#" "$ORTAM"
    else
        printf '%s=%s\n' "$1" "$2" >>"$ORTAM"
    fi
}

django() {
    (cd "$KOD" && runuser -u "$KULLANICI" -- "$SANAL/bin/python" manage.py "$@")
}

# ---------------------------------------------------------------- web portunu tutan programlar
# Ekrana "program paket" çiftleri yazar. Nginx bu listeye girmez.
web_portu_tutanlar() {
    local satirlar ad
    satirlar="$(ss -Hltnp 2>/dev/null | awk '$4 ~ /:(80|443)$/' || true)"
    {
        printf '%s\n' "$satirlar" | grep -oE 'users:\(\("[^"]+"' | cut -d'"' -f2 || true
        for ad in apache2 lighttpd caddy httpd; do
            if systemctl is-enabled "$ad" >/dev/null 2>&1; then
                echo "$ad"
            fi
        done
    } | { grep -v -E '^(nginx|)$' || true; } | sort -u
}

web_sunucusu_adi() {
    case "$1" in
        apache2|httpd) echo "Apache" ;;
        lighttpd) echo "Lighttpd" ;;
        caddy) echo "Caddy" ;;
        *) echo "$1" ;;
    esac
}

web_sunucusu_paketleri() {
    local desen
    case "$1" in
        apache2|httpd) desen='^(apache2|apache2-bin|apache2-data|apache2-utils|libapache2-mod-.*)$' ;;
        lighttpd) desen='^(lighttpd|lighttpd-mod-.*)$' ;;
        caddy) desen='^caddy$' ;;
        *) return 0 ;;
    esac
    dpkg-query -W -f='${Package} ${db:Status-Abbrev}\n' 2>/dev/null | awk '$2 ~ /^ii/ {print $1}' | grep -E "$desen" || true
}

kaldirilabilir_mi() {
    case "$1" in apache2|httpd|lighttpd|caddy) return 0 ;; *) return 1 ;; esac
}

web_sunucusu_kaldir() {
    # web_sunucusu_kaldir PROGRAM
    local servis=$1 paketler
    [ "$servis" = "httpd" ] && servis="apache2"
    systemctl stop "$servis" >/dev/null 2>&1 || true
    systemctl disable "$servis" >/dev/null 2>&1 || true
    paketler="$(web_sunucusu_paketleri "$1" | tr '\n' ' ')"
    if [ -n "${paketler// /}" ]; then
        # shellcheck disable=SC2086
        DEBIAN_FRONTEND=noninteractive apt-get purge -y $paketler >>"$KAYIT" 2>&1 || return 1
    fi
    pkill -x "$1" >/dev/null 2>&1 || true
    return 0
}

# ---------------------------------------------------------------- alan adı denetimi
sunucu_ipleri() {
    {
            { ip -o addr show scope global 2>/dev/null || true; } | awk '{print $4}' | cut -d/ -f1
        if command -v curl >/dev/null 2>&1; then
            { curl -4 -fsS --max-time 4 https://api.ipify.org 2>/dev/null && echo; } || true
            { curl -6 -fsS --max-time 4 https://api64.ipify.org 2>/dev/null && echo; } || true
        fi
    } | { grep -v '^$' || true; } | sort -u
}

alan_ipleri() {
    { getent ahosts "$1" 2>/dev/null || true; } | awk '{print $1}' | sort -u
}

# Alan adının bu sunucuyu gösterip göstermediğini tek cümleyle yazar.
# Dönüş: 0 gösteriyor, 1 göstermiyor ya da bilinmiyor.
dns_durumu_yaz() {
    local alan=$1 alan_ip sunucu_ip ortak
    alan_ip="$(alan_ipleri "$alan")"
    sunucu_ip="$(sunucu_ipleri)"
    if [ -z "$alan_ip" ]; then
        bilgi "$alan henüz bir IP adresine yönlenmiyor. Kurulum devam edecek, sertifika alan adı hazır olunca kendiliğinden alınacak."
        return 1
    fi
    ortak="$(comm -12 <(printf '%s\n' "$alan_ip") <(printf '%s\n' "$sunucu_ip") | head -n 1)"
    if [ -n "$ortak" ]; then
        bilgi "$alan bu sunucuyu gösteriyor ($ortak)."
        return 0
    fi
    if printf '%s\n' "$alan_ip" | grep -qE '^(127\.|::1$)'; then
        bilgi "$alan bu sunucunun kendi içinde tanımlı görünüyor. Dışarıdan erişim kurulumun sonunda ayrıca denetlenecek."
        return 1
    fi
    bilgi "$alan şu an $(printf '%s' "$alan_ip" | tr '\n' ' ' | sed 's/ $//') adresini gösteriyor, bu sunucunun adresi $(printf '%s' "$sunucu_ip" | head -n 1). Cloudflare gibi bir aracı kullanmıyorsan alan adı panelinden A kaydını düzelt. Kurulum devam edecek, sertifika kayıt düzelince kendiliğinden alınacak."
    return 1
}

# Alan adına dışarıdan gelen isteğin bu sunucudaki Nginx'e ulaşıp ulaşmadığını gerçekten dener.
# Bunun için SSL doğrulama klasörüne geçici bir dosya koyup alan adı üzerinden okur.
alan_bu_sunucuya_ulasiyor_mu() {
    local alan=$1 klasor=/var/www/html/.well-known/acme-challenge ad icerik cevap
    mkdir -p "$klasor"
    ad="rm-denetim-$(tr -dc 'a-z0-9' </dev/urandom 2>/dev/null | head -c 16 || true)"
    icerik="$(tr -dc 'A-Za-z0-9' </dev/urandom 2>/dev/null | head -c 32 || true)"
    printf '%s' "$icerik" >"$klasor/$ad"
    chmod 644 "$klasor/$ad"
    cevap="$(curl -fsS --noproxy '*' --max-time 10 "http://$alan/.well-known/acme-challenge/$ad" 2>/dev/null || true)"
    rm -f "$klasor/$ad"
    [ "$cevap" = "$icerik" ]
}

# ---------------------------------------------------------------- SSL
sertifika_kapsiyor_mu() {
    # sertifika_kapsiyor_mu ANA_ALAN ALAN
    local dosya="/etc/letsencrypt/live/$1/fullchain.pem"
    [ -f "$dosya" ] || return 1
    openssl x509 -noout -ext subjectAltName -in "$dosya" 2>/dev/null | grep -qE "DNS:$2(,|$| )"
}

# ssl_al: hazır olan alan adları için sertifika alır ya da var olanı Nginx'e yeniden bağlar.
# Dönüş: 0 bütün alan adları https, 2 bekleyen alan adı var, 1 Let's Encrypt hata verdi.
ssl_al() {
    local alanlar eposta ana alan hazir=() bekleyen=() argumanlar=() eposta_arg=()
    alanlar="$(ortam_oku RM_ALAN_ADLARI | tr ',' ' ')"
    eposta="$(ortam_oku RM_SSL_EPOSTA)"
    ana="${alanlar%% *}"
    if [ -z "$ana" ]; then
        hata "Ayar dosyasında alan adı yok."
        return 1
    fi
    for alan in $alanlar; do
        if alan_bu_sunucuya_ulasiyor_mu "$alan"; then
            hazir+=("$alan")
        else
            bekleyen+=("$alan")
        fi
    done
    if [ "${#hazir[@]}" -eq 0 ] || [ "${hazir[0]}" != "$ana" ]; then
        bilgi "$ana henüz bu sunucuya ulaşmıyor, sertifika şimdilik alınamaz."
        SSL_BEKLEYEN="${bekleyen[*]}"
        return 2
    fi
    for alan in "${hazir[@]}"; do argumanlar+=(-d "$alan"); done
    if [ -n "$eposta" ]; then eposta_arg=(-m "$eposta"); else eposta_arg=(--register-unsafely-without-email); fi
    printf '\n%s sertifika denemesi: %s\n' "$(date '+%F %T')" "${hazir[*]}" >>"$SSL_KAYIT"
    if ! certbot --nginx "${argumanlar[@]}" "${eposta_arg[@]}" --non-interactive --agree-tos \
            --redirect --expand --keep-until-expiring >>"$SSL_KAYIT" 2>&1; then
        uyari "Let's Encrypt sertifikayı şimdilik vermedi. Ayrıntı: $SSL_KAYIT"
        return 1
    fi
    if [ "$(ortam_oku RM_HTTPS)" != "1" ]; then
        ortam_yaz_deger RM_HTTPS 1
        systemctl restart radyo-master-web.service >/dev/null 2>&1 || true
    fi
    SSL_BEKLEYEN="${bekleyen[*]}"
    if [ "${#bekleyen[@]}" -gt 0 ]; then
        bilgi "Sertifika ${hazir[*]} için alındı. ${bekleyen[*]} henüz bu sunucuya ulaşmıyor, hazır olunca eklenecek."
        return 2
    fi
    return 0
}

ssl_zamanlayici() {
    # ssl_zamanlayici ac|kapat
    if [ "$1" = "ac" ]; then
        systemctl enable --now radyo-master-ssl.timer >/dev/null 2>&1 || true
    else
        systemctl disable --now radyo-master-ssl.timer >/dev/null 2>&1 || true
    fi
}

# ---------------------------------------------------------------- dosyalar, tasarım, servisler, Nginx
izinleri_duzelt() {
    chown -R root:root "$KOD"
    find "$KOD" -type d -exec chmod 755 {} +
    find "$KOD" -type f -exec chmod 644 {} +
    chmod 755 "$KOD/manage.py" "$KOD"/kurulum/*.sh "$KOD/kurulum/radyo-master"
    mkdir -p "$VERI"/{statik,yukleme,yedekler,kayitlar} "$AYAR_KLASORU"
    chown -R "$KULLANICI:$KULLANICI" "$VERI"
    chmod 750 "$VERI" "$VERI/yedekler" "$VERI/kayitlar"
    chmod 755 "$VERI/statik" "$VERI/yukleme"
    if [ -f "$ORTAM" ]; then
        chown root:"$KULLANICI" "$ORTAM"
        chmod 640 "$ORTAM"
    fi
    usermod -a -G "$KULLANICI" www-data >/dev/null 2>&1 || true
}

tasarimi_derle() {
    local tw="$KOK/araclar/tailwindcss" mimari=""
    case "$(uname -m)" in
        x86_64|amd64) mimari="x64" ;;
        aarch64|arm64) mimari="arm64" ;;
    esac
    mkdir -p "$KOK/araclar"
    if [ ! -x "$tw" ] && [ -n "$mimari" ]; then
        if curl -fsSL "https://github.com/tailwindlabs/tailwindcss/releases/download/$TAILWIND_SURUMU/tailwindcss-linux-$mimari" \
                -o "$tw.yeni" 2>>"$KAYIT"; then
            mv "$tw.yeni" "$tw"
            chmod 755 "$tw"
        else
            rm -f "$tw.yeni"
        fi
    fi
    if [ -x "$tw" ] && (cd "$KOD" && "$tw" -i tasarim/stil.css -o varliklar/css/stil.css.yeni --minify) >>"$KAYIT" 2>&1; then
        mv "$KOD/varliklar/css/stil.css.yeni" "$KOD/varliklar/css/stil.css"
        chmod 644 "$KOD/varliklar/css/stil.css"
        return 0
    fi
    rm -f "$KOD/varliklar/css/stil.css.yeni"
    return 1
}

servis_dosyalarini_yaz() {
    local dosya
    for dosya in "$KOD"/kurulum/systemd/*; do
        sed -e "s#__KOD__#$KOD#g; s#__SANAL__#$SANAL#g; s#__VERI__#$VERI#g; s#__KULLANICI__#$KULLANICI#g" \
            "$dosya" >"/etc/systemd/system/$(basename "$dosya")"
    done
    install -m 755 "$KOD/kurulum/radyo-master" /usr/local/bin/radyo-master
    systemctl daemon-reload
}

nginx_ayarini_yaz() {
    local alanlar
    alanlar="$(ortam_oku RM_ALAN_ADLARI | tr ',' ' ')"
    sed -e "s#__ALANLAR__#$alanlar#g; s#__VERI__#$VERI#g; s#__SOKET__#unix:$SOKET#g" \
        "$KOD/kurulum/nginx.conf.sablon" >"$NGINX_DOSYA"
    if [ ! -f /proc/net/if_inet6 ]; then
        # IPv6 kapalı sunucuda bu satır Nginx'in açılmasını engeller.
        sed -i '/listen \[::\]:80;/d' "$NGINX_DOSYA"
    fi
    ln -sf "$NGINX_DOSYA" /etc/nginx/sites-enabled/radyo-master
    rm -f /etc/nginx/sites-enabled/default
    mkdir -p /var/www/html/.well-known/acme-challenge
}

# RAM 2 GB'tan azsa ve takas alanı yoksa 2 GB'lık takas dosyası açar.
# Dönüş: 0 gerek yok ya da açıldı, 1 açılamadı (iletisi yazılır).
takas_alani_ayarla() {
    local ram_mb bos_mb
    ram_mb="$(awk '/^MemTotal:/ {print int($2 / 1024)}' /proc/meminfo)"
    if [ "$ram_mb" -ge 1900 ]; then
        return 0
    fi
    if [ -n "$(swapon --show --noheadings 2>/dev/null || true)" ]; then
        bilgi "Bellek $ram_mb MB, takas alanı zaten var."
        return 0
    fi
    if systemd-detect-virt --container --quiet 2>/dev/null; then
        uyari "Bellek $ram_mb MB ama bu sunucu bir konteyner olduğu için takas dosyası açılamıyor. Kurulum yine de devam ediyor."
        return 1
    fi
    bos_mb="$(df -Pm / | awk 'NR==2 {print $4}')"
    if [ "$bos_mb" -lt 4096 ]; then
        uyari "Bellek $ram_mb MB ama diskte takas dosyası için yeterli boş yer yok. Kurulum yine de devam ediyor."
        return 1
    fi
    if [ -e /swapfile ]; then
        uyari "Bellek $ram_mb MB, /swapfile adında bir dosya zaten var ama kullanılmıyor. Ona dokunulmadı."
        return 1
    fi
    if { fallocate -l 2G /swapfile 2>/dev/null || dd if=/dev/zero of=/swapfile bs=1M count=2048 status=none; } \
            && chmod 600 /swapfile && mkswap /swapfile >/dev/null 2>&1 && swapon /swapfile 2>/dev/null; then
        grep -q '^/swapfile ' /etc/fstab || echo '/swapfile none swap sw 0 0' >>/etc/fstab
        bilgi "Bellek $ram_mb MB olduğu için 2 GB takas dosyası açıldı."
        return 0
    fi
    swapoff /swapfile >/dev/null 2>&1 || true
    rm -f /swapfile
    uyari "Bellek $ram_mb MB, takas dosyası açılamadı. Kurulum yine de devam ediyor."
    return 1
}
