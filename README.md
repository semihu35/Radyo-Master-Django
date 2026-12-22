# Radyo Master Django

Görme engelli dinleyiciler ve yayıncılar düşünülerek yazılmış, yönetim paneli olan radyo sitesi.
Radyo Master 7.1'in Django ile baştan yazılmış hâlidir. Görünüşü, düğmeleri ve yazıları 7.1 ile
aynıdır. Üstüne canlı istek akışı, tarayıcı bildirimleri, e-posta, erişilebilirlik araçları ve
sunucuda kendiliğinden alınan yedekler eklendi.

Sürüm: 1.0.0

**Tasarım ve kodlama: Semih Uzunoğlu**

---

## İçindekiler

1. Ne işe yarar
2. 7.1 ile farkları
3. Gereken şeyler
4. Kurulum
5. Kurulumdan sonra ilk ayarlar
6. Ana sayfa
7. Menü ve gezinme
8. Oynatıcı
9. Yayına çıkmak
10. Yayın ekranı
11. İstekler
12. Yayın akışı
13. Duyurular
14. Sabit sayfalar ve yayıncı kadrosu
15. Sayfa eklemek
16. Site ayarları
17. Site görselleri
18. Saat ayarı
19. Kayıt tutma özellikleri
20. Bakım modu
21. Ziyaretçi istatistiği
22. Arama motoru tarafı
23. Roller ve ek yetkiler
24. Panel bölümleri
25. Tarayıcı bildirimleri
26. E-posta
27. Erişilebilirlik araçları
28. Uygulama gibi kurmak
29. Bildirimler ve liste işlemleri
30. Erişilebilirlik
31. Yedek ve geri yükleme
32. Güncelleme
33. Sunucu komutları
34. Şifreni unutursan
35. Güvenlik
36. Elle kurulum
37. Windows Server üzerine kurulum (WSL2)
38. Sorun giderme
39. Dosya düzeni
40. Geliştirme notları

---

## 1. Ne işe yarar

- Dinleyici siteye girer, tek tuşla yayını açar, istediği şarkıyı ister.
- Yayıncı panele girer, yayına başladığını bildirir, gelen istekleri tek ekrandan yönetir.
- Yönetici her şeyi panelden yönetir: yayın akışı, sayfalar, duyurular, hesaplar, görseller,
  bildirimler, e-posta, yedekler ve ayarlar.

Sesin kendisi bu siteden geçmez. Ses, yayın sunucusundan (Icecast ya da Shoutcast) doğrudan
dinleyiciye gider. Site o adresi çalar ve sunucudan çalan parçayla dinleyici sayısını okur.
Sunucuda ses kaydı tutulmaz, bu yüzden küçük bir sanal sunucuda da rahat çalışır.

---

## 2. 7.1 ile farkları

7.1'de ne varsa burada da var. Ekranlar, düğme adları, oynatıcı ve bütün uyarı yazıları aynı.
Farklar şunlar:

- **Kurulum:** paylaşımlı hosting yerine kendi sunucuna (VPS ya da VDS) tek komutla kurulur.
  Kurulum yalnızca terminalden yapılır, tarayıcıda sihirbaz yoktur.
- **Tek giriş adresi:** panele de yayıncı girişine de site adresinin sonuna **dj** yazarak girilir.
  Bütün panel sayfaları /dj altındadır. Eski /yonetim adresi artık yok, var olmayan herhangi bir
  adres gibi "Sayfa bulunamadı" der.
- **Canlı istek akışı:** yeni istek DJ ekranına ve panele anında düşer. Bağlantı kurulamazsa
  sayfa eskisi gibi belirli aralıklarla kendisi sorar.
- **İsteğiniz çalındı duyurusu:** dinleyicinin isteği çalındığında, dinleyici hâlâ sitedeyse
  ekran okuyucusu "İsteğiniz çalındı" diye söyler.
- **Tarayıcı bildirimleri:** canlı yayın başlayınca abonelere haber gider. Dinleyici sevdiği
  programa hatırlatma kurabilir.
- **E-posta:** iletişim mesajları, DJ başvuruları ve panelden yazılan yanıtlar e-postayla gider.
- **Ek yetkiler:** her DJ'ye tek tek kutucukla ek yetki verilebilir.
- **Erişilebilirlik araçları:** sayfanın en altında yazı boyutu, yüksek kontrast, tema, satır ve
  harf aralığı, disleksi yazı tipi gibi araçlar vardır.
- **Kilit ekranı:** telefonda yayın çalarken kilit ekranında radyonun adı ve çalan parça görünür,
  oynat ve duraklat düğmeleri oradan da çalışır.
- **Yedekler:** her gece sunucuda kendiliğinden yedek alınır, panelden indirilir, silinir ve
  geri yüklenir.
- **Hata düzeltmeleri:** 7.1'de bilinen bütün hatalar düzeltildi. Görünen davranış aynı kaldı.

---

## 3. Gereken şeyler

- Ubuntu 22.04 ya da 24.04 kurulu, boş bir sunucu (VPS ya da VDS)
- En az 1 GB bellek ve 10 GB disk. Bellek 2 GB'tan azsa kurulum kendisi takas alanı açar.
- Sunucuya root olarak bağlanabilmek (SSH)
- Bir alan adı ve bu alan adının sunucunun IP adresini gösteren bir A kaydı
- Bir yayın adresi: Icecast ya da Shoutcast dinleme adresi

Kurulum betiği şunları kendisi kurar: Python, PostgreSQL, Redis, Nginx ve Let's Encrypt
sertifika aracı. Elle bir şey kurman gerekmez.

Betik boş bir sunucu için yapıldı. Sunucuda Apache gibi başka bir web sunucusu varsa onu
kaldırmak için sana sorar. O sunucuda başka bir site yayındaysa o site kapanır. Radyo için ayrı
bir sunucu kullanmanı öneririm.

Site https ile açılıyorsa yayın adresinin de https olması gerekir. Tarayıcılar https bir
sayfada http ses akışını çalmaz.

---

## 4. Kurulum

Kurulumun iki yolu var. İkisi de aynı betiği çalıştırır ve aynı sonucu verir.

### Başlamadan önce

1. Alan adının yönetim panelinden bir A kaydı aç ve sunucunun IP adresini yaz. www ile de
   açılsın istiyorsan www için de aynı kaydı aç.
2. Sunucuya root olarak bağlan.

Kaydın yayılmasını beklemene gerek yok. Kayıt henüz yayılmadıysa kurulum yine biter, site
önce http ile açılır, sertifikayı sunucu kayıt yayılınca kendisi alır.

### Yol 1: GitHub'dan kurulum

Sunucuda şu komutu yapıştırıp Enter'a bas:

```
apt-get update && apt-get install -y curl && curl -fsSL https://raw.githubusercontent.com/semihu35/Radyo-Master-Django/main/kurulum/kur.sh -o kur.sh && bash kur.sh
```

Komut önce curl aracını kurar (çoğu sunucuda zaten vardır), sonra betiği indirip çalıştırır.
Betik dosyaları GitHub'dan kendisi indirir.

### Yol 2: Zip dosyasından kurulum

Zip dosyasını sunucuya yükle (örneğin /root klasörüne), sonra şu komutu çalıştır:

```
cd /root && apt-get update && apt-get install -y unzip && unzip -o radyo-master-django-1.0.0.zip && bash radyo-master-django-1.0.0/kurulum/kur.sh
```

Bu yolda betik dosyaları zipten açılan klasörden alır, GitHub'a bağlanmaz.

### Evet ya da hayır soruları

Bu sorularda ekranda (Y/n) ya da (y/N) yazar. Büyük harfle yazılan seçenek varsayılandır,
sadece Enter'a basarsan o seçilir. Evet için y, yes, e ya da evet, hayır için n, no, h ya da
hayır yazabilirsin. Büyük küçük harf fark etmez. Başka bir şey yazarsan soru yeniden gelir.

### Önce yapılan denetim

Betik soru sormadan önce sunucuya bakar:

- İşletim sisteminin Ubuntu 22.04 ya da 24.04 olup olmadığına bakar. Başka bir sistemse
  devam edip etmeyeceğini sorar, varsayılan hayırdır.
- Belleği ve boş diski yazar. Diskte 2 GB'tan az yer varsa durur.
- Daha önce kurulum yapılmışsa bunu söyler. Bu durumda radyo-master onar ya da radyo-master
  guncelle komutu daha uygundur. Yine de yeniden kurmak istersen site ayarları, hesaplar ve
  veriler korunur.
- 80 ya da 443 portunu Apache, Lighttpd ya da Caddy tutuyorsa ya da bunlardan biri kuruluysa
  şunu sorar: **Apache kaldırılsın mı? (Y/n)** Enter'a basarsan ya da y yazarsan kurulum
  başladığında program durdurulur, açılışta başlaması kapatılır ve paketi kaldırılır. n yazarsan
  betik hiçbir şeyi değiştirmeden durur. Böyle bir program yoksa bu soru hiç çıkmaz.
- Portu tanımadığı bir program tutuyorsa (örneğin Docker) hangi program olduğunu yazıp durur.
  O programı kapatıp komutu yeniden çalıştırman gerekir.

### Betiğin sorduğu sorular

1. **Alan adı:** örnek radyom.com. Başına http, https ya da www yazsan, sonuna / koysan da
   betik kendisi temizler. Ardından alan adının bu sunucuyu gösterip göstermediğine bakıp tek
   cümleyle yazar. Göstermiyorsa da kurulum devam eder.
2. **www adresi de çalışsın mı? (Y/n):** varsayılan evettir. Evet dersen www adresine de aynı
   denetim yapılır.
3. **E-posta adresin:** sertifika uyarıları bu adrese gelir. Yönetici hesabının e-postası da bu
   olur, sonradan panelden değiştirebilirsin. İçinde @ ve nokta yoksa yeniden sorulur.
4. **Radyonun adı:** sitede, sekme adında ve bildirimlerde görünen ad.
5. **Adın ve soyadın:** panelde ve yayında görünen ad.
6. **Kullanıcı adın:** panele girerken kullanacağın ad. Türkçe karakter (ç, ğ, ı, ö, ş, ü) ya
   da boşluk yazarsan betik uyarıp yeniden sorar.
7. **Şifren:** en az 8 karakter. Yazarken ekranda hiçbir şey görünmez, bu normaldir. Doğru
   yazdığından emin olmak için bir kez daha sorulur.

En sonda bütün cevaplar alt alta yazılır, şifre gösterilmez. Kaldırılacak bir web sunucusu
varsa o da yazılır. Ardından **Bilgiler doğru mu? (Y/n)** diye sorulur. Enter'a basarsan
kurulum başlar. n yazarsan sorular baştan gelir ve önceki cevapların köşeli parantez içinde
durur. Değiştirmeyeceğin sorularda sadece Enter'a basarsın, şifre sorusunda da Enter'a
basarsan önceki şifre kalır.

Let's Encrypt'in kullanım koşulları için ayrıca soru sorulmaz. Kurulum ücretsiz sertifikayı
alırken koşulları senin adına kabul eder.

Bu sorulardan sonra kurulum bitene kadar hiçbir şey sorulmaz.

### Kurulum ne yapar

On adımda şunları yapar. Her adım "Adım 3 / 10: Sistem paketleri kuruluyor" gibi bir satırla
başlar, sonunda ne olduğu tek satırla yazılır. Uyarılar UYARI, hatalar HATA sözcüğüyle başlar.

1. Belleğe bakar. Bellek 2 GB'tan azsa ve takas alanı yoksa 2 GB'lık bir takas dosyası açar.
   Böylece kurulum küçük sunucularda bellek yetmediği için yarıda kesilmez.
2. Kaldırılmasına izin verdiğin web sunucusunu durdurup kaldırır.
3. Sistem paketlerini kurar.
4. Dosyaları /opt/radyo-master klasörüne yerleştirir, verilerin duracağı
   /var/lib/radyo-master klasörünü açar.
5. Python ortamını kurar.
6. PostgreSQL veri tabanını ve kullanıcısını oluşturur. Şifreyi kendisi üretir.
7. Ayar dosyasını yazar: gizli anahtar, veri tabanı şifresi, bildirim anahtarları ve e-posta
   şifresini saklamak için kullanılan anahtar burada durur.
8. Tasarımı Tailwind ile derler, tabloları kurar ve yönetici hesabını açar.
9. Servisleri kurar ve başlatır (web uygulaması, arka plan işçisi, dakikalık zamanlayıcı),
   Nginx ayarını yazar.
10. SSL sertifikasını alır ve siteyi https'e yönlendirir.

Kurulum sunucunun hızına göre 5 ile 15 dakika sürer. Bittiğinde site ve panel adresi ekrana
yazılır, kurulum betiği de kendini siler. Kurulu kopyası /opt/radyo-master/kod/kurulum
klasöründe durur.

Kurulumda veri tabanına yalnızca ayarlar ve senin yönetici hesabın yazılır. Örnek program,
örnek sayfa ya da örnek istek yoktur. Site tamamen boş başlar.

### Sertifika kendiliğinden alınır

Sertifika adımında betik önce alan adının gerçekten bu sunucuya ulaşıp ulaşmadığını dener.
Ulaşıyorsa sertifikayı alır ve siteyi https'e geçirir.

Alan adı henüz bu sunucuyu göstermiyorsa 2 dakika arayla üç kez dener. Yine olmazsa kurulumu
bitirir, site http ile açılır. Bundan sonra sunucu sertifikayı her saat kendisi dener. Kayıt
yayıldığı anda sertifikayı alır, https yönlendirmesini açar ve denemeyi bırakır. Senin hiçbir
komut yazman gerekmez.

www kaydı ana alan adından sonra yayılırsa sertifika önce ana alan adı için alınır, www
hazır olunca sertifikaya eklenir.

Beklemek istemezsen radyo-master ssl komutuyla hemen deneyebilirsin. Sertifikanın hâlâ
beklenip beklenmediğini radyo-master durum komutu söyler.

### Kurulum yarıda kalırsa

Betik hangi satırda durduğunu ve kayıt dosyasının yerini yazar. Kayıt dosyası
/var/log/radyo-master-kurulum.log adresindedir. Başarısız kurulumda betik kendini silmez.
Sorunu giderip aynı komutu yeniden çalıştırabilirsin. Yapılmış adımlar bozulmaz, yarım kalan
adım baştan yapılır, ayar dosyasındaki anahtarlar ve şifreler korunur.

Kurulum bittikten sonra bir şey ters giderse ilk iş şu komutu çalıştır:

```
radyo-master onar
```

Ne yaptığı 33. bölümde anlatılıyor.

### Adresler

- Site: doğrudan site adresi
- Panel ve yayıncı girişi: site adresinin sonuna **dj**. Örnek: https://radyom.com/dj

Giriş yapmadan bir panel sayfasını açmaya çalışan kişi "Sayfa bulunamadı" görür. Önce site
adresinin sonuna dj yazıp giriş yapman gerekir.

Panel adresi sitenin hiçbir yerinde görünmez. Menüde, alt bilgide, hata sayfalarında, robots
dosyasında ve site haritasında geçmez. Bu adresi yalnızca senin verdiğin yayıncılar bilir.
Dışarıdan bakan biri /yonetim gibi eski adresleri ya da panelin alt sayfalarını denese de var
olmayan herhangi bir adresle aynı "Sayfa bulunamadı" yanıtını alır. Durum kodu, yazı ve başlıklar
birebir aynıdır, panelin nerede olduğu bu yolla anlaşılamaz.

---

## 5. Kurulumdan sonra ilk ayarlar

Panele gir ve şu sırayla ilerle:

1. **Site ayarları, Yayın sekmesi:** yayın adresini yaz, "Yayın adresini sına" düğmesiyle
   dene, kaydet.
2. **Site ayarları, Genel sekmesi:** logo, favicon ve banner yükle. Saat ayarını kontrol et.
3. **Site ayarları, İletişim sekmesi:** iletişim bilgilerini, sosyal medya adreslerini ve
   e-posta gönderimi için SMTP bilgilerini gir. Deneme e-postası düğmesiyle dene.
4. **Kullanıcılar:** yayıncılarına hesap aç.
5. **Yayın akışı:** programları gir.
6. **Sağlık ve yedek:** her şeyin yolunda olup olmadığına bak.

---

## 6. Ana sayfa

Ana sayfa bilerek sade tutuldu. Üzerinde yalnızca şunlar var:

1. Menü düğmesi
2. Şu an yayında bilgisi
3. Canlı yayın oynatıcısı ve altında çalma listesi indirme düğmeleri
4. Şarkı istek formu. Form kapalıysa yerine tek paragraflık açıklama durur.
5. Bildirimlere abone olma düğmesi. Bildirimler kapalıysa görünmez.

Banner yüklediysen en üstte o da görünür. Yayın akışı ana sayfada görünmez, menüdeki kendi
sayfasındadır.

Şu an yayında bölümü sayfa yenilenmeden kendini tazeler. Yayın başlayınca ya da bitince program
adı, sunan kişi, çalan parça, dinleyici sayısı ve sıradaki program kendiliğinden değişir.
İstek formu da yayın başlayınca açılır, bitince kapanır ve bu ekran okuyucuya söylenir.
Dinleyici formu doldururken yayın biterse form kapanmaz. Gönderince sunucu durumu söyler.

---

## 7. Menü ve gezinme

Menüdeki her hedef gerçek bir düğmedir, bağlantı değildir. Ekran okuyucuda düğme tuşuyla menüde
gezebilirsin. Menü kapalıyken içindeki düğmeler hiçbir şekilde görünmez ve okunmaz.

Menüde ne görüneceği duruma göre değişir. Yalnızca doldurduğun, açtığın ve içi dolu olan
sayfalar listelenir. Hakkımızda metnini yazmadıysan o sayfa menüde hiç olmaz, duyuru yoksa
Duyurular görünmez, kadroda kimse yoksa Yayıncılarımız görünmez.

Aynı düzen panelde de geçerlidir. Panel menüsü de düğmelerden oluşur ve kapalıyken gizlidir.
Her kullanıcı menüde yalnızca girebildiği bölümleri görür.

---

## 8. Oynatıcı

Oynatıcı 7.1'deki oynatıcının aynısıdır. Beş düğme vardır: Oynat, Duraklat, Durdur, Sesi artır,
Sesi azalt. Oynatıcı yalnızca ana sayfada durur.

- Ses onar onar değişir, en düşük yüzde 10'da durur, sıfıra inmez. En yüksek değer yüzde 100.
- Seçtiğin ses seviyesi hatırlanır, sonraki girişinde aynı seviyeden başlar.
- Her işlemin sonucu yazıyla duyurulur: bağlanılıyor, çalıyor, duraklatıldı, durduruldu,
  ses seviyesi kaç.
- Düğmeler durumu bilir. Yayın çalmıyorken Duraklat'a basarsan "Yayın zaten çalmıyor." der,
  zaten durmuşken Durdur'a basarsan "Yayın zaten durdurulmuş." der. Yanlış bilgi vermez.
- Bağlantı koparsa kendiliğinden yeniden bağlanmayı dener. Üç saniye arayla on deneme yapar,
  her denemede kaçıncı deneme olduğunu söyler. On denemede de bağlanamazsa "Yayına
  bağlanılamadı. Oynat düğmesine basarak tekrar dene." der.
- Başka bir sayfaya geçince ses durur. Ana sayfaya döndüğünde, önceden çalıyorduysa yayın
  sessizce kaldığı yerden devam etmeye çalışır. Tarayıcı izin vermezse hiçbir uyarı çıkmaz,
  dinleyici isterse Oynat'a basar.
- Otomatik oynatma yoktur. Ses ancak Oynat düğmesine basılınca başlar.
- Telefonda yayın çalarken kilit ekranında ve bildirim alanında radyonun adı ile çalan parça
  görünür. Oradaki oynat, duraklat ve durdur düğmeleri sitedeki düğmelerle aynı işi yapar.

Oynatıcının altındaki iki düğmeyle PLS ve M3U çalma listesi dosyaları indirilir. Bu dosyalar
panele girdiğin yayın adresinden kendiliğinden üretilir, adresi değiştirdiğinde onlar da değişir.
Dosyanın adı radyonun adından gelir. Kendi oynatıcısında dinleyen kişi site içinde gezinirken
sesi hiç kesilmez.

---

## 9. Yayına çıkmak

1. Kendi bilgisayarındaki yayın programını aç (BUTT, Mixxx, SAM Broadcaster, RadioBOSS gibi)
   ve sunucuya bağlan.
2. Panelde Canlı yayın bölümüne gir. Üstte yayın öncesi kontrol satırı vardır: yayın adresi
   tanımlı mı, sunucuya ulaşılıyor mu, şu an başkası yayında mı, akışa göre programın ne.
3. "Yayına başladım" düğmesine bas.
4. Yayın akışında o saate ait programın varsa adı kendiliğinden gelir. Programına yarım saat
   kala ya da yarım saat geçmiş de olsa aynı program bulunur. Bu esneme payı ayarlardan
   değiştirilir.
5. Akışta programın yoksa senden yayını tanımlayan bir başlık istenir. Bu alan zorunludur, boş
   bırakarak yayına başlayamazsın.
6. Yayın bitince "Yayını bitirdim" düğmesine bas.

Yayına başladığında bildirimlere abone olan herkese "yayın başladı" bildirimi gider. Bildirimde
program adı ve sunan kişi yazar. Sitede sunan kişi olarak sahne adın görünür, sahne adı
yazmadıysan ad soyadın görünür.

Bitirmeyi unutursan yayın kendiliğinden kapanır. Akışta programın varsa o programın bitişinden
çeyrek saat sonra, programın yoksa bir sonraki programın başlangıcında, o da yoksa üç saat sonra
kapanır. Akışta programın yoksa yayın en az yarım saat açık kalır. Hesabı silinen bir yayıncının yayını da
kendiliğinden kapanır.

Yönetici gerekirse başkasının yayınını devralabilir. Bu yetki yalnızca yöneticidedir, hiçbir
DJ'ye verilemez.

Panel ana sayfasındaki "Şu an çalanı hızlı değiştir" kutusu yayın başlatmaz. O kutu yalnızca
sitede görünen yazıyı değiştirir. Yayına çıkmak için mutlaka Canlı yayın bölümü kullanılır.

---

## 10. Yayın ekranı

Yayına başladıktan sonra Canlı yayın bölümü yayın ekranına döner. Yayıncı yayın boyunca başka
hiçbir yere gitmek zorunda kalmaz.

- En üstte yayın durumu üç satır ve "Yayını bitirdim" düğmesi durur.
- Altında istekler listelenir. Her istek kapalı gelen bir başlıktır, üstünde şarkı adı ve
  isteyenin adı yazar. Açınca mesajı, saati ve "Çaldım" düğmesi görünür.
- Çaldım dediğin istek listeden düşer. Kayıt silinmez, panelde Çalınanlar süzgecinde durmaya
  devam eder. İsteği gönderen dinleyici hâlâ sitedeyse ekran okuyucusu ona isteğinin
  çalındığını söyler.
- Yeni istekler listenin en altına eklenir. Okuma sırası bozulmaz, imleç kaymaz.
- Yeni istek anında gelir, kısa bir uyarı sesi çalar ve ekran okuyucuya duyurulur. Sesi üstteki
  kutucuktan kapatabilirsin.
- Sayfanın en başında, yalnızca yayın açıkken görünen bir "İsteklere atla" bağlantısı vardır.
  Klavyeyle ikinci sekmede çıkar, doğrudan istek listesine götürür.
- Yayın kendiliğinden kapanırsa ya da yönetici devralırsa ekran bunu söyler ve birkaç saniye
  sonra kendini yeniler.
- Hiçbir işlem sayfayı yenilemez.

Uyarı sesiyle ilgili bir not: tarayıcılar, sayfada hiçbir yere tıklanmadan ses çalmayı engeller.
Panele girdikten sonra bir kez herhangi bir yere tıkla, ondan sonra her istekte ses çalar.

---

## 11. İstekler

- İstek formu varsayılan olarak yalnızca bir yayıncı yayına başladığında açılır. Auto DJ
  çalarken form yerine senin yazdığın açıklama görünür. Bu davranış ayarlardan değiştirilir.
- Aynı kişiden gelen istekler arasında en az bir dakika olmalıdır. Süre ayarlardan değişir.
  Ayrıca aynı adresten on dakikada en fazla yirmi istek kabul edilir.
- İstekler sitede hiçbir yerde görünmez. Yalnızca panelde, sende ve yayındaki yayıncıda durur.
- Panel ana sayfasındaki canlı akış yeni istekleri sayfa yenilenmeden gösterir.
- Aynı şarkıyı birden çok kişi istediyse panelde tek satırda toplanır. Kaç kişinin istediği ve
  isimleri yan yana yazılır.
- Listeyi süzebilirsin: hepsi, sadece okunmamışlar, sadece mesajlı olanlar, çalınanlar.
- Yayın bittiğinde mesajsız istekler silinir. Mesaj yazılmış istekler kalır ve altlarında tarih
  ile bağlantı adresi görünür.
- Mesajlı istekler varsayılan olarak yedi gün saklanır, sonra kendiliğinden silinir. Gün sayısı
  İstekler sekmesinden değiştirilir.
- İstekler CSV dosyası olarak indirilebilir. Dosya Excel'de Türkçe karakterleri bozmadan açılır.

---

## 12. Yayın akışı

- Program eklerken günleri kutucuklardan seçersin. Birden çok gün işaretlersen her gün için ayrı
  kayıt açılır. Tek hamlede üç güne aynı programı koyabilirsin.
- Sunan kişi elle yazılmaz, kayıtlı hesaplardan seçilir. Böylece Yayıncılarımız sayfasındaki
  eşleştirme yazım hatası yüzünden bozulmaz.
- Gece yarısını aşan saatler çalışır, örneğin 23:00 ile 01:00 arası.
- Başlangıç ve bitiş saati aynı olan program kabul edilmez.
- Üst üste binen bir program eklersen ya da düzenlersen uyarı çıkar ve hangi programla
  çakıştığı söylenir. Kayıt yine de yapılır, kararı sen verirsin.
- Kayıtlı programı düzenlemek için altındaki Düzenle düğmesini kullanırsın.
- Toplu silme vardır. Bir günün bütün programlarını ya da bir programın bütün günlerini tek
  hamlede silebilirsin.
- Listede tablo yoktur. Her gün ayrı başlıktır, o günün programları başlığın altında madde madde
  durur. Bugün hangi günse başlığında bugün yazar.
- DJ yayındayken akışa yalnızca kendi adına program ekler ve kendi programlarını düzenler.
  Bütün akışı düzenleme yetkisi ayrıca verilir.

Sitedeki yayın akışı sayfasında bildirimler açıksa her programın yanında bir Hatırlat düğmesi
vardır. Dinleyici bu düğmeye basarsa program başlamadan önce bildirim alır.

---

## 13. Duyurular

Duyuru eklerken süre seçersin: 5 saat, 10 saat, 1 gün, 2 gün, 1 hafta ya da süresiz. Süre
dolduğunda duyuru kendiliğinden kaybolur, silmen gerekmez. Duyuruyu düzenlerken süresine
dokunmamayı da seçebilirsin, o zaman bitiş zamanı aynı kalır.

Açılır pencere kutucuğu işaretliyse duyuru, siteye giren herkesin karşısına pencere olarak
çıkar. Pencere açıldığında odak içine alınır, ekran okuyucu duyuruyu okur, odak dışarı kaçmaz.
Kapatmak için "Anladım, kapat" düğmesi ya da Escape tuşu kullanılır.

Birden çok açılır duyuru varsa hepsi sırayla çıkar. Biri kapanınca sıradaki açılır. Kapatan kişi
o duyuruyu bir daha görmez. Duyuruyu sonradan düzenlesen bile onu kapatmış olan kişiye yeniden
çıkmaz. Yeni duyuru eklersen o herkese çıkar.

Yayındaki bütün duyurular ayrıca menüdeki Duyurular sayfasında listelenir. Yazım hatası olursa
duyuruyu silmeden düzenleyebilirsin.

---

## 14. Sabit sayfalar ve yayıncı kadrosu

Üç sayfa Sayfalar bölümünde görünmez, silinemez:

- **Hakkımızda:** metni Site ayarları, Yazılar sekmesinden yazılır. Boş bırakırsan menüde hiç
  görünmez. Sayfa içeriğindeki biçimlendirme kuralları burada da geçerlidir.
- **İletişim:** İletişim sekmesinden doldurduğun bilgiler görünür. E-posta yazdıysan "E-posta
  gönder" düğmesi, telefon yazdıysan "Ara" ve "WhatsApp'tan yaz" düğmeleri kendiliğinden çıkar.
  Yazmadığın hiçbir şey görünmez. Form kapalıyken bilgiler yine durur.
- **Yayıncılarımız:** yayıncılar kendi tanıtımlarını Hesabım bölümünden yazar ve kutucuğu
  işaretler. Kimse işaretlemediyse sayfa menüde görünmez. Her yayıncının altında yayın akışından
  çekilen programları listelenir. O an yayında olan yayıncının adının altında "Şu an yayında"
  yazar.

---

## 15. Sayfa eklemek

Sayfalar bölümünden yeni sayfa açarsın. Başlık yazar, içeriği yazar, kaydedersin. Menüde görünsün
kutucuğunu işaretlersen menüye düşer, sıra numarasıyla yerini belirlersin. Adres ekini boş
bırakırsan başlıktan üretilir. Kaydetmeden önce Önizle düğmesiyle sayfanın nasıl görüneceğini
kontrol edebilirsin.

Senin eklediğin sayfalar site adresinin sonuna sayfa ve adres eki yazılarak açılır. Örnek:
https://radyom.com/sayfa/reklam

### İçerik nasıl biçimlendirilir

Kod bilmene gerek yok. Dört kural var:

1. **Paragraf:** iki satır arasında bir boş satır bırak, yeni paragraf açılır.
2. **Ara başlık:** satırın başına iki diyez işareti ve bir boşluk koy.
3. **Liste maddesi:** satırın başına bir tire ve bir boşluk koy. Arka arkaya yazdığın tireli
   satırlar tek bir liste olur.
4. **Kısa kodlar:** tek başına bir satıra köşeli parantez içinde iletisim-formu yazarsan o
   noktaya iletişim formu gelir. Aynı şekilde iletisim-bilgi yazarsan iletişim bilgilerin ve
   sosyal medya hesapların listelenir.

---

## 16. Site ayarları

Ayarlar yedi sekmeye ayrılmıştır. Sekmeler gerçek sekme olarak işaretlidir, sağ ve sol ok
tuşlarıyla da geçilir. Home ilk sekmeye, End son sekmeye götürür. Açık olmayan sekmenin içeriği
hiçbir şekilde görünmez ve okunmaz. Tek Kaydet düğmesi hepsini birden kaydeder. Kaydederken
kapalı bir sekmede boş bırakılmış zorunlu alan varsa o sekme kendiliğinden açılır.

JavaScript kapalıysa bütün bölümler alt alta açık durur, hiçbir ayar kaybolmaz.

### Genel
Site adı, başlık, açıklama, alt bilgi yazısı, DJ başvuru formunun açık olup olmayacağı, bakım
modu, ziyaretçi istatistiği kodu, site görselleri, saat ayarı ve sunucuda kaç yedek saklanacağı.

### Yayın
Yayın adresi ve sınama düğmesi, canlı program yokken gösterilecek ad, akış esneme payı, şu an
yayında bölümü görünsün mü, çalan parça adı görünsün mü, dinleyici sayısı görünsün mü, bu
bilgiler sunucudan çekilsin mi. Altında Kayıt tutma başlığı ve dört kutucuk vardır.

### İstekler
İstek formu açık mı, yalnızca yayındayken mi açık olsun, istekler arası en az kaç saniye geçsin,
mesajlı istekler kaç gün saklansın.

### İletişim
İletişim formu açık mı, e-posta, telefon, adres ve yedi sosyal medya adresi: Facebook,
Instagram, X, TikTok, YouTube, Telegram, WhatsApp. Boş bıraktığın alan sitede hiç görünmez.
Hiçbirini doldurmazsan sosyal medya başlığı bile çıkmaz. Form kapalıyken panelde İletişim
mesajları bölümü de görünmez. Sosyal medya adresleri http ya da https ile başlamalıdır.

Aynı sekmede e-posta gönderimi için SMTP ayarları, deneme e-postası düğmesi ve DJ başvurusu
kabul ya da reddedilince gönderilecek e-postaların yazıları da vardır.

### Yazılar
Hakkımızda içeriği, istek formunun üstündeki yazı, istek kapalıyken görünen yazı, canlı yayın
yokken ana sayfada görünen yazı, programsız günlerde görünen yazı, iletişim sayfasının yazısı,
DJ başvuru davet yazısı, çerez bilgilendirme yazısı ve çerez kutusunun görünüp görünmeyeceği.

### Bildirimler
Bildirimler açık mı, hoş geldin bildirimi, yayın başladı bildirimi ve hatırlatma bildiriminin
başlık ve yazıları, hatırlatmanın programdan kaç dakika önce gideceği, abone sayısı ve kendi
tarayıcına deneme bildirimi gönderme düğmesi.

### Erişilebilirlik
Sitenin altındaki erişilebilirlik araçları menüsünde hangi düğmelerin görüneceği. Varsayılan
olarak hepsi açıktır.

Site adı ve açıklama tek yerden yönetilir. Sekme adında, ana sayfada, panelde, formların
üstünde, arama motoru bilgisinde, bildirimlerde ve çalma listesi dosyasının adında aynı anda
değişir.

---

## 17. Site görselleri

Üç görsel yüklenebilir, hepsi Genel sekmesindedir.

- **Logo:** üst bölümde site adının yanında görünür.
- **Favicon:** tarayıcı sekmesinde ve yer imlerinde çıkan küçük simge.
- **Banner:** ana sayfanın en üstünde durur. İsteğe bağlıdır.

Nasıl çalışır:

- Her görselin kendi yükleme alanı vardır. Dosyayı seçip aşağıdaki Kaydet düğmesine basarsın.
- Yüklü bir görsel varsa yanında kaldırma düğmesi çıkar. Yüklü değilse o düğme hiç görünmez.
- Yüklemediğin bir görsel için sayfada hiçbir şey basılmaz. Boşluk, kırık simge ya da fazladan
  bağlantı oluşmaz.
- Görseller bağlantıya dönüştürülmez, tıklanabilir değildir.
- Logo ve banner dekoratif işaretlenir, alternatif metinleri bilerek boştur. Logo için metin
  konsaydı, yanındaki site adıyla aynı bilgi iki kez okunurdu.
- Bağlantı sosyal medyada paylaşıldığında önizlemede banner, o yoksa logo kullanılır.
- Logo, o yoksa favicon, bildirimlerin ve telefona eklenen uygulamanın simgesi olarak da
  kullanılır.

Güvenlik ve boyut:

- Uzantıya güvenilmez. Dosyanın gerçekten resim olduğu içeriğinden doğrulanır ve resim sunucuda
  yeniden kaydedilir. Resim kılığına sokulmuş kod bu işlemden sağ çıkmaz.
- Dosya adı kullanıcıdan alınmaz, sistem kendi adlandırır.
- Yükleme klasöründen yalnızca resim uzantılı dosyalar verilir, hiçbiri çalıştırılmaz.
- En fazla 2 megabayt. Büyük görseller otomatik küçültülür.
- Kabul edilen biçimler JPG, PNG, WEBP ve GIF. Favicon için ayrıca ICO.

---

## 18. Saat ayarı

Sitedeki bütün saatler Genel sekmesindeki saat ayarına göre gösterilir. İki yöntem vardır:

1. **Saat dilimine göre:** varsayılan. Listeden Europe/Istanbul seçilir.
2. **Elle ayarlanan saate göre:** sunucunun saati yanlışsa yöntemi elle ayarlamaya çevir,
   alanlara şu anki gün, ay, yıl, saat ve dakikayı yaz, kaydet. Sistem farkı kendisi hesaplar.
   Ay listeden seçilir, diğerleri elle yazılır.

Ayarlar ekranında o an hangi farkın kullanıldığı ve sisteme göre şu anki saat yazılıdır. Kendi
sunucunda çoğu zaman birinci yöntem yeterlidir.

---

## 19. Kayıt tutma özellikleri

Dördü de varsayılan olarak kapalıdır. Kapalıyken hiç kayıt tutulmaz, menüde ya da panelde hiçbir
iz görünmez, adresi elle yazsan bile sayfa bulunamadı der. Hepsi yayın sunucusundan bilgi
alınabilmesine bağlıdır.

Bu kayıtlar yalnızca yazıdır. Şarkı adları ve sayılar tutulur, sesin kendisi hiçbir zaman
kaydedilmez.

### Çalınan şarkılar
Sunucudan gelen parça adı değiştiğinde bir satır kaydedilir. Sitede menüden açılan kendi
sayfasında son elli parça listelenir. Her birinin yanında saati ve hangi yayıncının yayınında
çaldığı yazar. Kayıtlar bir ay sonra kendiliğinden silinir.

### En çok çalınanlar
Aynı kayıtlardan sayılır, ayrı veri tutulmaz. Son yedi gün ve son otuz gün için ayrı ayrı ilk on
liste, kaç kez çaldığıyla birlikte. Parça adı farklı büyük küçük harfle ya da fazladan boşlukla
gelse bile aynı sayılır. Yeterli kayıt yoksa liste hiç görünmez.

### Dinleyici sayısı kaydı
Saatte tek satır tutulur: o saatin ortalaması ve en yüksek değeri. Panelde Dinleyici
istatistikleri bölümü açılır. Orada özet, bugünün saat saat dökümü, son on dört günün günlük
dökümü ve rekor görünür. Sitede görünmez, sadece panelde durur. Kayıtlar bir yıl saklanır.

### Yayın sunucusu özeti
Panel ana sayfasında bir bölüm açar: sunucuya ulaşılıyor mu, çalan parça ne, dinleyici kaç.
Ulaşılamıyorsa kaç dakikadır ulaşılamadığını ve olası sebepleri söyleyen bir uyarı çıkar. Bu
uyarı yalnızca panelde görünür, dinleyici hiçbir şey görmez.

---

## 20. Bakım modu

Genel sekmesinden açılır, varsayılan kapalıdır. Açıkken ziyaretçiler yalnızca senin yazdığın
bakım yazısını görür. Sen ve yayıncılar giriş yaptığınız sürece siteyi normal görmeye devam
edersiniz, yani içeride çalışabilirsiniz. Bakım modundayken arama motorlarına sayfanın geçici
olarak kapalı olduğu bildirilir.

---

## 21. Ziyaretçi istatistiği

Genel sekmesinde tek bir alan vardır. Google Analytics gibi bir servisten aldığın takip kodunu
oraya yapıştırırsın. Boş bırakırsan sayfaya hiçbir şey eklenmez. Kod yalnızca dinleyicilerin
gördüğü sayfalara eklenir, panele eklenmez. Kendi panel gezintin sayılara karışmaz.

Bu alan sayfaya doğrudan kod ekler. Yalnızca güvendiğin servisin kodunu yapıştır. Takip kodu
kullanıyorsan çerez bilgilendirme yazısını da güncellemen yerinde olur.

---

## 22. Arama motoru tarafı

- Her sayfa kendi açıklamasını verir. Sabit sayfalarda hazır cümle, Hakkımızda ve senin
  eklediğin sayfalarda içeriğin ilk cümlesi kullanılır. Açıklama 155 karakterde kelime sonundan
  kesilir. İçerik çok kısaysa genel site açıklamasına düşer. Elle açıklama yazman gerekmez.
- Site haritası kendiliğinden üretilir: ana sayfa, yayın akışı, açık olan bütün sayfalar ve senin
  eklediklerin. Sayfa ekleyip sildikçe güncellenir. Kapalı özelliklerin sayfaları haritaya hiç
  girmez. Adresi site adresinin sonuna site-haritasi.xml yazılarak açılır.
- Robots dosyası site haritasının adresini kendisi bildirir. Arama motorlarına ve yapay zekâ
  araçlarına (Google, Bing, Claude, ChatGPT, Gemini, Perplexity, Apple gibi) sitenin herkese açık
  bütün sayfalarını okuma izni verir. Böylece bir yapay zekâya radyonu incelemesini söylediğinde
  siteye girebilir. Yalnızca arka plan uçları kapalıdır.
- Panel adresi robots dosyasında da, site haritasında da, sitenin hiçbir sayfasında da geçmez.
  Panel sayfaları arama motorlarına ayrıca kapalı işaretlenir. Panel adresini yalnızca senin
  verdiğin kişiler bilir.

---

## 23. Roller ve ek yetkiler

İki rol vardır.

- **Yönetici:** her şeyi yapar.
- **DJ:** yayına başladığını bildirene kadar panelde yalnızca Canlı yayın ve Hesabım bölümlerine
  girer. Bildirdikten sonra o yayının isteklerini görür, akışa kendi adına program ekler, kendi
  programlarını düzenler ve şu an çalanı değiştirir. Aynı kural arka plandaki işlem uçları için
  de geçerlidir.

### Ek yetkiler

Kullanıcılar bölümünde her DJ'nin altında ek yetki kutucukları vardır. İşaretlediğin yetkiyi DJ
yayında olmasa da kullanır. Verilebilecek ek yetkiler:

- Yayın akışının tamamını düzenleme (başkalarının programları ve silme dahil)
- Duyurular
- Sayfalar
- DJ başvuruları
- İletişim mesajları (görme, yanıtlama, silme)
- Geçmiş istekleri görme ve CSV olarak indirme
- Dinleyici istatistikleri
- Yayın kayıtları
- Abonelere elle bildirim gönderme

Şunlar hiçbir DJ'ye verilemez, yalnızca yöneticidedir: site ayarları, kullanıcılar ve yetkiler,
sağlık ve yedek, başkasının yayınını devralma.

Her DJ'nin altında yetkilerini düz cümleyle anlatan bir özet durur. Örneğin "Bu kişi yayına
başladığını bildirdikten sonra panele girer, bu yayının isteklerini görür..." diye başlar ve
verdiğin ek yetkileri, erişemediği bölümleri sayar. Yeni açılan DJ hesabının hiç ek yetkisi
yoktur.

Dinleyicilerin üye olmasına gerek yoktur, istek göndermek için hesap istenmez. Son yönetici
hesabı silinemez ve rolü düşürülemez. DJ hesabını Kullanıcılar bölümünden sen açarsın, şifresini
sen belirler ve kişiye kendin iletirsin. Herkes kendi şifresini Hesabım bölümünden değiştirir.

Bir DJ yetkisi olmayan bir panel adresini elle yazarsa yasak sayfası görür.

---

## 24. Panel bölümleri

- **Canlı yayın:** yayına başlama, yayın ekranı, yayın öncesi kontrol.
- **Panel:** yayın durumu, sunucu özeti, özet sayılar, canlı istek akışı, şu an çalanı hızlı
  değiştirme.
- **Yayın akışı:** program ekleme, düzenleme, tekil ve toplu silme.
- **Şarkı istekleri:** liste, süzgeçler, okundu işaretleme, silme, CSV indirme.
- **DJ başvuruları:** başvurular, kabul, red, e-posta ile dönüş, CSV indirme.
- **İletişim mesajları:** yalnızca iletişim formu açıkken görünür. Mesajlara panelden e-postayla
  yanıt yazılır.
- **Duyurular:** ekleme, düzenleme, silme, süre seçimi.
- **Bildirim gönder:** yalnızca bildirimler açıkken görünür. Abonelere elle bildirim gönderilir.
- **Sayfalar:** ekleme, düzenleme, önizleme, silme.
- **Kullanıcılar:** hesap açma, rol değiştirme, ek yetkiler, şifre sıfırlama, son giriş bilgisi.
- **Site ayarları:** yedi sekme.
- **Dinleyici istatistikleri:** yalnızca dinleyici kaydı açıkken görünür.
- **Sağlık ve yedek:** sunucu kontrolleri, yedek indirme, sunucudaki yedekler, son hata kayıtları.
- **Yayın kayıtları:** kim ne zaman yayına girip çıkmış.
- **Hesabım:** kendi şifren, e-posta adresin, yayıncı adın ve tanıtımın.

---

## 25. Tarayıcı bildirimleri

Bildirimler sitenin kendi altyapısıyla gönderilir, dışarıdan bir servise üye olman gerekmez.
Gerekli anahtarları kurulum betiği üretir. Site ayarları, Bildirimler sekmesinden açılır.

Dinleyici tarafında:

- Ana sayfada "Bildirimlere abone ol" düğmesi görünür. Basınca tarayıcı izin ister. İzin verilirse
  hoş geldin bildirimi gelir.
- Aynı düğme abone olunduktan sonra "Bildirim aboneliğini kapat" olur.
- Yayın akışı sayfasında her programın yanında Hatırlat düğmesi çıkar. Basılan program başlamadan
  önce, varsayılan olarak 10 dakika önce, bildirim gelir. Aynı düğme hatırlatmayı kapatır.
- Bildirime dokununca site açılır.

Yönetici tarafında:

- Canlı yayın başlayınca bütün abonelere "yayın başladı" bildirimi kendiliğinden gider. Bildirimde
  program adı ve sunan kişi yazar.
- Bildirim yazıları Bildirimler sekmesinden değiştirilir. Yazılarda {radyo} site adına, {program}
  program adına, {dj} sunan kişiye, {dakika} kalan dakikaya dönüşür.
- Bildirim gönder bölümünden bütün abonelere elle bildirim gönderilir. Göndermeden önce kaç aboneye
  gideceği söylenir ve onay istenir. Gönderilenler aşağıda listelenir. Bir saatte en fazla on elle
  bildirim gönderilebilir.
- Bildirimler sekmesindeki deneme düğmesi yalnızca kendi tarayıcına bildirim gönderir. Bunun için
  önce sitenin ana sayfasından abone olman gerekir.

Telefonda bildirim almak için bazı tarayıcılar sitenin ana ekrana eklenmesini ister. iPhone'da
Safari'de paylaş menüsünden "Ana Ekrana Ekle" seçilir, sonra site ana ekrandaki simgeden açılıp
abone olunur.

---

## 26. E-posta

Site ayarları, İletişim sekmesindeki SMTP alanlarını doldurursan şu e-postalar gönderilir:

- İletişim formundan gelen mesaj yöneticilere gider. Yanıtla dediğinde doğrudan mesajı yazan
  kişiye yanıt yazarsın.
- Panelde İletişim mesajları bölümünden yazdığın yanıt ziyaretçiye gider.
- Yeni DJ başvurusu gelince yöneticilere haber gider.
- Başvuru kabul ya da reddedilince başvurana e-posta gider. Yazıları İletişim sekmesinden
  değiştirebilirsin.
- Bir yönetici hesabına daha önce kullanılmamış bir tarayıcıdan girilirse o yöneticinin e-posta
  adresine uyarı gider.

SMTP tanımlı değilse site çalışmaya devam eder, yalnızca e-posta gönderilmez. Panelde bir kez
bununla ilgili uyarı görürsün.

SMTP bilgilerini e-posta sağlayıcından alırsın. Örnekler:

- Gmail: sunucu smtp.gmail.com, port 587, güvenlik STARTTLS. Şifre olarak Google hesabında
  oluşturduğun uygulama şifresi yazılır, normal şifren çalışmaz.
- Yandex: sunucu smtp.yandex.com, port 465, güvenlik SSL.
- Kendi alan adındaki e-posta: hosting firmanın verdiği sunucu adı ve port.

Kaydettikten sonra "Kayıtlı ayarlarla deneme e-postası gönder" düğmesine bas. Deneme e-postası
Hesabım bölümündeki adresine gider. SMTP şifresi veri tabanında şifrelenmiş olarak saklanır ve
panelde bir daha gösterilmez.

---

## 27. Erişilebilirlik araçları

Her sayfanın en altında, alt bilginin altında "Erişilebilirlik araçları" düğmesi vardır. Basınca
araçlar açılır, odak araçların başlığına gider. Escape tuşu ya da "Erişilebilirlik araçlarını
kapat" düğmesi araçları kapatır ve odağı düğmeye geri verir. Kapalıyken araçlar hiçbir şekilde
görünmez ve okunmaz.

Araçlar:

- Yazıyı büyüt ve Yazıyı küçült
- Yüksek kontrast
- Açık tema, Koyu tema, Sistem teması
- Satır aralığını artır
- Harf aralığını artır
- Belirgin odak çerçevesi
- Bağlantıları vurgula
- Hareketleri durdur
- Disleksi yazı tipi (OpenDyslexic, sitenin içinde gelir, dışarıdan yüklenmez)
- Hepsini sıfırla

Her seçim ekran okuyucuya söylenir ve tarayıcıda hatırlanır. Sayfa değişince de, siteye sonradan
girince de aynı ayarlar uygulanır. Hangi düğmelerin görüneceğini Site ayarları, Erişilebilirlik
sekmesinden seçersin. Araçlar panelde de vardır.

---

## 28. Uygulama gibi kurmak

Site telefonda ana ekrana eklenebilir. Eklenince adı radyonun adı, simgesi logo ya da favicon
olur ve tarayıcı çubuğu olmadan açılır. Android'de Chrome menüsünden "Ana ekrana ekle",
iPhone'da Safari paylaş menüsünden "Ana Ekrana Ekle" seçilir.

---

## 29. Bildirimler ve liste işlemleri

- Form gönderildiğinde sonuç tarayıcının onay kutusuyla bildirilir. Ekran okuyucu kutuyu mutlaka
  okur, kaçırma ihtimali olmaz.
- Eksik alan varsa kutu hangi alanların boş olduğunu söyler. Kapatınca odak ilk eksik alana gider.
  Tarayıcının kendi uyarı baloncuğu kapatıldı, çünkü ekran okuyucular onu çoğu zaman okumuyor.
- Panelde tekil işlemler sayfa yenilenmeden yapılır: istek ve mesaj okundu işaretleme ve silme,
  başvuru kabul, red ve silme, duyuru silme, program silme, sayfa silme. Kayıt listeden düşer,
  odak bir üstteki kayda geçer, sonuç sesli duyurulur. Başvuru kabul ya da red edilince listede
  durumu yerinde değişir.
- Silme işlemlerinde önce onay sorulur.
- JavaScript kapalıyken hepsi sayfa yenilenerek çalışır, hiçbir işlev kaybolmaz.

---

## 30. Erişilebilirlik

- Sayfa dili Türkçe işaretlidir.
- Her sayfanın başında "İçeriğe atla" bağlantısı vardır, klavyeyle ilk sekmede çıkar. Yayın
  ekranında ayrıca "İsteklere atla" bağlantısı olur.
- Her sayfada tek bir birinci seviye başlık, altında düzenli ikinci seviye bölümler vardır.
- Üst bilgi, menü, ana içerik ve alt bilgi landmark olarak işaretlidir.
- Bütün form alanlarının görünür etiketi vardır, etiket alana bağlıdır, zorunlu alanlar yazıyla
  belirtilmiştir. Çoklu seçimler grup başlığı altında toplanmıştır.
- Hiçbir yerde tablo kullanılmaz. Bilgiler başlık ve liste düzeniyle verilir.
- Menü, sekmeler ve sayfa geçişleri bağlantı değil düğmedir.
- Kapalı olan menü, sekme ya da pencere hiçbir şekilde görünmez ve okunmaz.
- Oynatıcı durumu ve şu an yayında bilgisi canlı bölge olarak duyurulur ama yalnızca bilgi
  gerçekten değiştiğinde konuşur. Aynı cümle tekrarlanmaz.
- Silme ve düzenleme düğmeleri tek başına anlaşılır yazılmıştır, örneğin "Sil: Akşam Kuşağı".
- Form gönderildikten sonra sonuç odağı üstüne alır, hatalar uyarı olarak duyurulur.
- Odak halkası kalın ve kontrastlıdır, hiçbir yerde gizlenmemiştir.
- Koyu tema ve hareket azaltma tercihleri karşılanır. Telefon ve tablet düzeni ayrıca ayarlıdır.
- Görseller dekoratif işaretlidir, ekran okuyucuya gereksiz metin okutulmaz.
- Otomatik oynatma yoktur.
- Tasarım Tailwind ile yazılmıştır. Sınıf adları ekranda ne olduğunu anlatır, tasarımı ekran
  okuyucuyla da takip edebilirsin.

---

## 31. Yedek ve geri yükleme

Üç yol var:

1. **Elle indirme:** panelde Sağlık ve yedek bölümündeki "Veri tabanı yedeğini indir" düğmesi
   yedeği doğrudan bilgisayarına indirir. Yedek sunucuda bırakılmaz.
2. **Gece yedeği:** her gece saat 04:00'ten sonra sunucuda kendiliğinden bir yedek alınır. Son 7
   yedek saklanır, eskiler silinir. Sayı Site ayarları, Genel sekmesinden değiştirilir.
3. **Elle sunucu yedeği:** Sağlık ve yedek bölümündeki "Şimdi sunucuda yedek al" düğmesi ya da
   sunucuda radyo-master yedek komutu.

Yedekte neler var: ayarlar, kullanıcılar, yayın akışı, istekler, mesajlar, başvurular, sayfalar,
duyurular, yayın kayıtları, şarkı geçmişi, dinleyici kayıtları, bildirim aboneleri ve yüklediğin
görseller. Yedek dosyası tar.gz biçimindedir ve /var/lib/radyo-master/yedekler klasöründe durur.

Sunucudaki yedekler panelde listelenir. Her yedeğin yanında indirme, silme ve geri yükleme
düğmeleri vardır.

### Geri yükleme

Geri yükle düğmesine basınca önce onay sorulur. Onaylarsan:

1. O anki durumun da bir yedeği alınır. Yanlışlıkla geri yüklersen ondan dönebilirsin.
2. Veri tabanı ve görseller seçtiğin yedekteki hâline döner.
3. Herkesin oturumu kapanır. Yedekteki şifrenle yeniden giriş yaparsın.

### Başka bir sunucuya taşımak

1. Eski sunucuda panelden yedeği indir.
2. Yeni sunucuya kurulumu yap.
3. Yedek dosyasını adını değiştirmeden yeni sunucuda /var/lib/radyo-master/yedekler klasörüne
   yükle, sonra dosyanın sahibini düzelt:

```
chown radyo:radyo /var/lib/radyo-master/yedekler/*.tar.gz
```

4. Panelde Sağlık ve yedek bölümünde yedek görünür, geri yükle düğmesine bas.

---

## 32. Güncelleme

Yeni sürüm çıktığında sunucuda şu komutu çalıştır:

```
radyo-master guncelle
```

Komut sırayla şunları yapar:

1. Yeni sürümü GitHub'dan indirir ya da verdiğin zip dosyasını açar. İndirme olmazsa ya da zip
   bozuksa hiçbir şeye dokunmadan durur.
2. Yedek alır.
3. Eski dosyaları kenara alır, yenilerini yerleştirir. Senin verilerine, görsellerine ve ayar
   dosyana dokunmaz.
4. Python paketlerini günceller.
5. Tabloları ve tasarımı günceller.
6. Servisleri yeniden başlatır ve sitenin yanıt verip vermediğine bakar.

Her adım "Adım 3 / 6" gibi bir satırla başlar. Bir adım başarısız olursa eski sürüme kendiliğinden
döner ve ne olduğunu HATA ile başlayan bir satırla söyler. Güncellemeden
önce alınan yedek panelde durur. Kayıt dosyası /var/log/radyo-master-guncelleme.log adresindedir.

Zip dosyasından güncellemek için zip dosyasını sunucuya yükle ve yolunu yaz:

```
radyo-master guncelle /root/radyo-master-django-1.0.0.zip
```

---

## 33. Sunucu komutları

Kurulumdan sonra sunucuda radyo-master adında bir komut olur. Root olarak çalıştırılır.

- `radyo-master onar`: sık görülen sorunları kendisi bulup düzeltir. Bir şey ters gittiğinde ilk bunu çalıştır.
- `radyo-master sifre KULLANICI_ADI`: bir hesabın şifresini sıfırlar. Yeni şifre iki kez sorulur.
- `radyo-master yedek`: hemen bir yedek alır.
- `radyo-master guncelle`: önce yedek alır, sonra en son sürümü kurar.
- `radyo-master ssl`: SSL sertifikasını hemen almayı dener. Normalde buna gerek yoktur, sunucu sertifikayı alana kadar her saat kendisi dener.
- `radyo-master durum`: servislerin çalışıp çalışmadığını gösterir.
- `radyo-master yeniden-baslat`: bütün servisleri yeniden başlatır.
- `radyo-master kayitlar`: uygulamanın son kayıt satırlarını gösterir.
- `radyo-master yardim`: bu listeyi gösterir.

### radyo-master onar ne yapar

Komut sekiz adımda ilerler, her adımın sonucunu tek satırla yazar:

1. 80 ve 443 portlarını başka bir web sunucusunun tutup tutmadığına bakar. Apache, Lighttpd ya
   da Caddy bulursa kurulumdaki gibi "kaldırılsın mı? (Y/n)" diye sorar. Tanımadığı bir program
   tutuyorsa adını yazar.
2. PostgreSQL ve Redis durmuşsa başlatır.
3. Dosya ve klasör izinlerini olması gerektiği gibi düzeltir.
4. Veri tabanı tablolarını günceller, tasarımı yeniden derler, stil ve betik dosyalarını yerine
   koyar.
5. Servis dosyalarını yeniden yazar, web uygulamasını, arka plan işçisini ve zamanlayıcıyı
   yeniden başlatır, her birinin çalışıp çalışmadığına bakar.
6. Nginx ayarını sınar. Ayar bozuksa ya da silinmişse baştan yazar.
7. Sertifika varsa süresine bakar, gerekiyorsa yeniler ve Nginx'e yeniden bağlar. Yoksa almayı
   dener. Alan adı henüz sunucuyu göstermiyorsa saatlik denemeyi açar.
8. Sitenin yanıt verip vermediğine bakar.

En sonda kaç sorunu düzelttiğini ve kaç sorun kaldığını yazar. Kalan sorunlar HATA sözcüğüyle
başlayan satırlarda anlatılır. Ayrıntılı kayıt /var/log/radyo-master-onarim.log dosyasındadır.
Komutu istediğin kadar çalıştırabilirsin, verilere dokunmaz.

---

## 34. Şifreni unutursan

Panelde şifremi unuttum bağlantısı yoktur. DJ şifresini unutursa yönetici Kullanıcılar
bölümünden yeni şifre verir. Yönetici kendi şifresini unutursa sunucuda şu komutu çalıştırır,
yonetici yerine kendi kullanıcı adını yazar:

```
radyo-master sifre yonetici
```

Yeni şifre iki kez sorulur. Yazarken ekranda bir şey görünmez. Komut, o kullanıcı adına çok fazla
hatalı giriş yüzünden konmuş bekleme süresini de sıfırlar.

Kullanıcı adını da hatırlamıyorsan kullanıcı adı yazmadan çalıştır, yönetici hesapları listelenir:

```
cd /opt/radyo-master/kod && runuser -u radyo -- /opt/radyo-master/venv/bin/python manage.py sifre_sifirla
```

---

## 35. Güvenlik

- Şifreler düz metin tutulmaz, Django'nun kendi şifre özetleme yöntemiyle saklanır.
- Bütün veri tabanı işlemleri Django'nun sorgu katmanından geçer, SQL enjeksiyonuna kapalıdır.
- Her formda oturum anahtarı vardır. Başka bir siteden gelen form gönderimi kabul edilmez.
- Ekrana basılan her veri kaçış işleminden geçer.
- Sayfalar sıkı bir içerik güvenlik politikasıyla gönderilir. Sayfaya dışarıdan kod giremez.
  Ziyaretçi istatistiği kodu yazdıysan ona yalnızca dinleyici sayfalarında izin verilir.
- Giriş sayfasında aynı adresten 15 dakikada 10, aynı kullanıcı adına 15 dakikada 5 hatalı
  denemeden sonra giriş bir süre kapanır.
- Panel çerezleri https üzerinden gönderilir ve JavaScript tarafından okunamaz.
- Yayın adresi sınanırken sunucu yalnızca http ve https adreslerine bağlanır. Bulut sağlayıcının
  iç bilgi servisine ve benzeri yerel adreslere hiçbir zaman bağlanmaz.
- Yükleme klasöründen yalnızca resimler verilir, hiçbir dosya çalıştırılmaz.
- Ayar dosyası /etc/radyo-master/ortam yalnızca root ve uygulamanın kendi kullanıcısı tarafından
  okunabilir.
- Uygulama kendi kullanıcısıyla, sınırlı izinlerle çalışır. Yalnızca veri klasörüne yazabilir.
- Panel sayfaları arama motorlarına kapalı işaretlidir. Panel adresi hiçbir herkese açık sayfada,
  robots dosyasında ya da site haritasında geçmez.
- Hata sayfaları hiçbir iç bilgi göstermez. Hatalar Sağlık ve yedek bölümündeki hata kaydına yazılır.
- İstek, iletişim, başvuru ve bildirim formlarında aynı adresten süre sınırı vardır.
- Bildirim abonelikleri yalnızca bilinen tarayıcı bildirim servislerinden kabul edilir.
- CSV dosyalarında hücre başındaki formül işaretleri etkisiz hâle getirilir. Excel bir istek
  metnini formül olarak çalıştıramaz.

---

## 36. Elle kurulum

Kurulum betiği bir nedenle çalışmazsa her şeyi elle kurabilirsin. Komutları sırayla, root olarak
çalıştır. Komutlardaki radyom.com yerine kendi alan adını yaz.

### 1. Paketler

```
apt-get update && apt-get install -y python3 python3-venv python3-dev build-essential postgresql redis-server nginx certbot python3-certbot-nginx curl ca-certificates tar unzip
```

### 2. Kullanıcı ve klasörler

```
useradd --system --home-dir /var/lib/radyo-master --shell /usr/sbin/nologin --user-group radyo
```

```
usermod -a -G radyo www-data && mkdir -p /opt/radyo-master /var/lib/radyo-master/statik /var/lib/radyo-master/yukleme /var/lib/radyo-master/yedekler /var/lib/radyo-master/kayitlar /etc/radyo-master && chown -R radyo:radyo /var/lib/radyo-master && chmod 750 /var/lib/radyo-master /var/lib/radyo-master/yedekler /var/lib/radyo-master/kayitlar
```

### 3. Dosyalar

Zip dosyası /root klasöründeyse:

```
cd /root && unzip -o radyo-master-django-1.0.0.zip && cp -a radyo-master-django-1.0.0 /opt/radyo-master/kod
```

GitHub'dan indirmek istersen:

```
cd /root && curl -fsSL https://codeload.github.com/semihu35/Radyo-Master-Django/tar.gz/refs/heads/main -o kaynak.tar.gz && mkdir -p kaynak && tar -xzf kaynak.tar.gz -C kaynak && cp -a kaynak/Radyo-Master-Django-main /opt/radyo-master/kod
```

### 4. Python ortamı

```
python3 -m venv /opt/radyo-master/venv && /opt/radyo-master/venv/bin/pip install --upgrade pip wheel && /opt/radyo-master/venv/bin/pip install -r /opt/radyo-master/kod/requirements.txt
```

### 5. Veri tabanı

Önce bir şifre üret ve not al:

```
openssl rand -hex 16
```

Çıkan şifreyi aşağıdaki komutta SIFRE yazan yere yaz:

```
su - postgres -c "psql -c \"CREATE ROLE radyo WITH LOGIN PASSWORD 'SIFRE';\"" && su - postgres -c "createdb -O radyo -E UTF8 -T template0 radyo"
```

### 6. Ayar dosyası

Önce gizli anahtar üret:

```
openssl rand -hex 32
```

Sonra /etc/radyo-master/ortam dosyasını bir metin düzenleyiciyle aç:

```
nano /etc/radyo-master/ortam
```

İçine şunları yaz. GIZLI_ANAHTAR yerine az önce ürettiğin anahtarı, SIFRE yerine veri tabanı
şifresini, radyom.com yerine alan adını yaz:

```
RM_SECRET_KEY=GIZLI_ANAHTAR
RM_DEBUG=0
RM_ALAN_ADLARI=radyom.com,www.radyom.com
RM_HTTPS=0
RM_VERI_KLASORU=/var/lib/radyo-master
RM_DB_AD=radyo
RM_DB_KULLANICI=radyo
RM_DB_SIFRE=SIFRE
RM_DB_SUNUCU=127.0.0.1
RM_DB_PORT=5432
RM_REDIS=redis://127.0.0.1:6379/3
RM_DEPO=semihu35/Radyo-Master-Django
```

Kaydet ve çık (nano'da Ctrl+O, Enter, Ctrl+X). Sonra dosyanın izinlerini ayarla:

```
chown root:radyo /etc/radyo-master/ortam && chmod 640 /etc/radyo-master/ortam
```

Bildirim ve şifreleme anahtarlarını üretip dosyanın sonuna ekle:

```
cd /opt/radyo-master/kod && /opt/radyo-master/venv/bin/python manage.py anahtar_uret >> /etc/radyo-master/ortam
```

### 7. Tasarım

Tailwind'i indir ve tasarımı derle. Sunucun ARM işlemciliyse adresteki x64 yerine arm64 yaz:

```
mkdir -p /opt/radyo-master/araclar && curl -fsSL https://github.com/tailwindlabs/tailwindcss/releases/download/v4.3.5/tailwindcss-linux-x64 -o /opt/radyo-master/araclar/tailwindcss && chmod 755 /opt/radyo-master/araclar/tailwindcss
```

```
cd /opt/radyo-master/kod && /opt/radyo-master/araclar/tailwindcss -i tasarim/stil.css -o varliklar/css/stil.css --minify
```

Bu adım başarısız olursa geç. Paketle hazır derlenmiş stil dosyası gelir, görünüş aynıdır.

### 8. Tablolar ve yönetici hesabı

```
cd /opt/radyo-master/kod && runuser -u radyo -- /opt/radyo-master/venv/bin/python manage.py migrate --noinput && runuser -u radyo -- /opt/radyo-master/venv/bin/python manage.py collectstatic --noinput
```

Yönetici hesabını açmak için aşağıdaki komutta tırnak içindeki bilgileri kendi bilgilerinle
değiştir:

```
cd /opt/radyo-master/kod && RM_KUR_SITE_ADI="Radyom" RM_KUR_AD="Adın Soyadın" RM_KUR_KULLANICI="yonetici" RM_KUR_SIFRE="en-az-8-karakter" RM_KUR_EPOSTA="adresin@ornek.com" runuser -u radyo --preserve-environment -- /opt/radyo-master/venv/bin/python manage.py ilk_kurulum
```

Şifre komut geçmişinde kalmasın istersen sonra şunu çalıştır:

```
history -c
```

### 9. Servisler

```
cd /opt/radyo-master/kod/kurulum/systemd && for d in *; do sed -e "s#__KOD__#/opt/radyo-master/kod#g; s#__SANAL__#/opt/radyo-master/venv#g; s#__VERI__#/var/lib/radyo-master#g; s#__KULLANICI__#radyo#g" "$d" > "/etc/systemd/system/$d"; done && systemctl daemon-reload && systemctl enable --now radyo-master-web.service radyo-master-isci.service radyo-master-zamanlayici.timer
```

```
install -m 755 /opt/radyo-master/kod/kurulum/radyo-master /usr/local/bin/radyo-master
```

### 10. Nginx

Alan adını kendi alan adınla değiştirip çalıştır:

```
sed -e "s#__ALANLAR__#radyom.com www.radyom.com#g; s#__VERI__#/var/lib/radyo-master#g; s#__SOKET__#unix:/run/radyo-master/web.sock#g" /opt/radyo-master/kod/kurulum/nginx.conf.sablon > /etc/nginx/sites-available/radyo-master && ln -sf /etc/nginx/sites-available/radyo-master /etc/nginx/sites-enabled/radyo-master && rm -f /etc/nginx/sites-enabled/default && nginx -t && systemctl reload nginx
```

nginx -t hata verip IPv6 ile ilgili bir şey söylerse sunucunda IPv6 kapalıdır. O satırı silip
tekrar dene:

```
sed -i '/listen \[::\]:80;/d' /etc/nginx/sites-available/radyo-master && nginx -t && systemctl reload nginx
```

### 11. SSL

```
certbot --nginx -d radyom.com -d www.radyom.com --redirect
```

Certbot e-posta adresini sorar ve kullanım koşullarını kabul etmeni ister. Sertifika alındıktan
sonra:

```
sed -i 's/^RM_HTTPS=.*/RM_HTTPS=1/' /etc/radyo-master/ortam && systemctl restart radyo-master-web.service
```

### 12. Kontrol

```
radyo-master durum
```

Hepsi active yazıyorsa site adresini tarayıcıda aç, sonuna dj yazarak panele gir.

---

## 37. Windows Server üzerine kurulum (WSL2)

Radyo Master Django Linux için yazıldı. Windows Server'a doğrudan kurulmaz. Windows Server 2022 ve
üstünde WSL2 ile Windows'un içinde bir Ubuntu çalıştırıp siteyi o Ubuntu'ya kurabilirsin.

Önerilen yol bu değildir. Aynı paraya alınan düz bir Ubuntu sunucu daha az ayar ister, daha az
bellek harcar ve sorun çıkardığında çözümü daha kolay bulunur. Elinde yalnızca Windows Server
varsa ve onu değiştiremiyorsan bu bölümü izle.

### Gerekenler

- Windows Server 2022 ya da 2025
- Sunucu sanal makineyse sağlayıcının iç içe sanallaştırmayı (nested virtualization) açmış olması.
  WSL2 buna ihtiyaç duyar. Açık değilse sağlayıcına sor.
- Yönetici hakları

### 1. WSL2'yi kurmak

PowerShell'i yönetici olarak aç ve şunu çalıştır:

```
wsl --install -d Ubuntu-24.04
```

Komut bitince sunucuyu yeniden başlat. Yeniden açılınca Ubuntu penceresi kendiliğinden gelir ve
senden bir Linux kullanıcı adı ile şifresi ister. Bunlar yalnızca Ubuntu içindir.

Kurulumun WSL2 ile yapıldığını kontrol et:

```
wsl -l -v
```

VERSION sütununda 2 yazmalı. 1 yazıyorsa:

```
wsl --set-version Ubuntu-24.04 2
```

### 2. systemd'yi açmak

Radyo Master servisleri systemd ile çalışır. Ubuntu penceresinde şunu çalıştır:

```
sudo sh -c 'printf "[boot]\nsystemd=true\n" > /etc/wsl.conf'
```

Sonra PowerShell'de Ubuntu'yu kapatıp aç:

```
wsl --shutdown
```

```
wsl -d Ubuntu-24.04
```

Ubuntu içinde systemd'nin çalıştığını kontrol et:

```
systemctl is-system-running
```

running ya da degraded yazmalı.

### 3. Kurulumu yapmak

Ubuntu penceresinde root ol ve bu belgedeki Kurulum bölümünü aynen uygula:

```
sudo -i
```

```
apt-get update && apt-get install -y curl && curl -fsSL https://raw.githubusercontent.com/semihu35/Radyo-Master-Django/main/kurulum/kur.sh -o kur.sh && bash kur.sh
```

SSL adımında sertifika büyük ihtimalle alınamaz, çünkü dış dünya henüz Ubuntu'ya ulaşamıyor.
Kurulum yine de tamamlanır, site http ile açılır. Port yönlendirmesini yaptıktan sonra sunucu
sertifikayı en geç bir saat içinde kendisi alır. Beklemek istemezsen radyo-master ssl komutunu
çalıştırabilirsin. WSL'de bellek ayarını Windows yönettiği için kurulum takas dosyası açmaz.

### 4. Port yönlendirme

WSL2 içindeki Ubuntu'nun kendi iç IP adresi vardır. Dışarıdan gelen 80 ve 443 bağlantılarının
Ubuntu'ya gitmesi gerekir.

Windows Server 2025 ya da güncel bir WSL sürümü kullanıyorsan en kolayı yansıtılmış ağ kipidir.
Windows'ta kullanıcı klasöründe .wslconfig adında bir dosya oluştur (örneğin
C:\Users\Administrator\.wslconfig) ve içine şunu yaz:

```
[wsl2]
networkingMode=mirrored
```

Sonra PowerShell'de wsl --shutdown çalıştırıp Ubuntu'yu yeniden aç. Bu kipte Ubuntu, Windows'un
IP adresini paylaşır ve ayrıca yönlendirme gerekmez.

Yansıtılmış kip çalışmazsa elle yönlendirme yap. PowerShell'i yönetici olarak aç, önce Ubuntu'nun
IP adresini öğren:

```
wsl -d Ubuntu-24.04 hostname -I
```

Çıkan ilk adresi aşağıdaki komutlarda IC_IP yazan yere yaz:

```
netsh interface portproxy add v4tov4 listenport=80 listenaddress=0.0.0.0 connectport=80 connectaddress=IC_IP
```

```
netsh interface portproxy add v4tov4 listenport=443 listenaddress=0.0.0.0 connectport=443 connectaddress=IC_IP
```

Ubuntu'nun iç IP adresi Windows her yeniden başladığında değişebilir. Değişirse eski kuralları
silip yenilerini eklemen gerekir:

```
netsh interface portproxy reset
```

### 5. Windows güvenlik duvarı

PowerShell'de yönetici olarak:

```
New-NetFirewallRule -DisplayName "Radyo Master HTTP" -Direction Inbound -Protocol TCP -LocalPort 80 -Action Allow
```

```
New-NetFirewallRule -DisplayName "Radyo Master HTTPS" -Direction Inbound -Protocol TCP -LocalPort 443 -Action Allow
```

Sunucu sağlayıcının paneli ayrıca bir güvenlik duvarı kullanıyorsa orada da 80 ve 443 portlarını aç.

### 6. SSL

Alan adın Windows sunucunun IP adresini gösteriyorsa ve site http ile dışarıdan açılıyorsa
Ubuntu içinde:

```
radyo-master ssl
```

### 7. Windows açılınca Ubuntu'nun da açılması

WSL kendiliğinden başlamaz. Windows açıldığında Ubuntu'yu başlatan bir zamanlanmış görev ekle.
PowerShell'de yönetici olarak:

```
$eylem = New-ScheduledTaskAction -Execute "wsl.exe" -Argument "-d Ubuntu-24.04 --exec /bin/sh -c 'sleep infinity'"
```

```
$tetik = New-ScheduledTaskTrigger -AtStartup
```

```
Register-ScheduledTask -TaskName "Radyo Master WSL" -Action $eylem -Trigger $tetik -User "SYSTEM" -RunLevel Highest
```

Bu görev Ubuntu'yu açık tutar. Ubuntu açılınca systemd sayesinde PostgreSQL, Redis, Nginx ve
Radyo Master servisleri kendiliğinden başlar.

Elle yönlendirme kullanıyorsan iç IP her açılışta değişebileceği için yönlendirmeyi de açılışta
yenileyen bir betik yazman gerekir. Bu yüzden yansıtılmış kip daha rahattır.

### WSL'de bilinen sorunlar

- **Site dışarıdan açılmıyor:** port yönlendirmesi ya da güvenlik duvarı eksiktir. Windows'un
  içinden http://localhost adresi açılıyor ama dışarıdan açılmıyorsa sorun Windows tarafındadır.
- **Bir süre sonra site kapanıyor:** WSL boşta kalınca Ubuntu'yu kapatabilir. Açılışta çalışan
  zamanlanmış görevi kurduğundan emin ol.
- **systemctl komutu çalışmıyor:** /etc/wsl.conf dosyasındaki systemd satırı eksiktir ya da WSL
  yeniden başlatılmamıştır.
- **Saatler kayıyor:** Windows uykudan kalkınca WSL'nin saati geride kalabilir. Ubuntu içinde
  sudo hwclock -s komutu saati düzeltir.

---

## 38. Sorun giderme

Bir şey ters gittiğinde ilk iş sunucuda şu komutu çalıştır:

```
radyo-master onar
```

Servisleri, izinleri, tasarımı, Nginx ayarını, port çakışmasını ve sertifikayı kendisi denetleyip
düzeltir, her adımda ne yaptığını Türkçe yazar. Aşağıdaki sorunların çoğu bununla geçer. Geçmezse
o sorunun altındaki elle yapılan adımlara bak.

Panelde Sağlık ve yedek bölümü de kontrollerin çoğunu gösterir. Panele giremiyorsan sunucuda
radyo-master durum ve radyo-master kayitlar komutlarıyla başla.

### Kurulum betiği yarıda kaldı

Betik hangi satırda durduğunu ve kayıt dosyasının yerini yazar. Başarısız kurulumda betik kendini
silmez, sorunu giderip aynı komutu yeniden çalıştırman yeter. Son satırlara bakmak için:

```
tail -n 50 /var/log/radyo-master-kurulum.log
```

En sık sebepler:

- **İnternet bağlantısı ya da paket deposu sorunu:** apt-get update hata veriyorsa birkaç dakika
  sonra tekrar dene.
- **Başka bir apt işlemi sürüyor:** sunucu ilk açıldığında otomatik güncellemeler çalışıyor
  olabilir. Birkaç dakika bekleyip betiği tekrar çalıştır.
- **Bellek yetmedi:** betik 2 GB'tan az bellekte takas dosyasını kendisi açar. Sunucu bir
  konteyner ise (bazı ucuz VPS'ler OpenVZ ya da LXC kullanır) takas açılamaz ve kurulum bunu
  UYARI satırıyla söyler. Normal bir sunucuda takası elle açmak istersen:

```
fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile && echo '/swapfile none swap sw 0 0' >> /etc/fstab
```

Sorunu giderip betiği yeniden çalıştır. Yeniden çalıştırmak verileri silmez. Kurulum bir kez
tamamlandıysa betiğin kurulu kopyası /opt/radyo-master/kod/kurulum/kur.sh adresindedir.

### SSL sertifikası alınamadı

Önce bekle. Sunucu sertifikayı alana kadar her saat kendisi dener, alınca https'e kendisi geçer.
Hemen denemek istersen radyo-master onar ya da radyo-master ssl komutunu çalıştır. Hâlâ
alınamıyorsa sebebi büyük ihtimalle şunlardan biridir:

- Alan adının A kaydı sunucunun IP adresini göstermiyor olabilir. Kontrol et:

```
getent hosts radyom.com
```

- Kayıt yeni açıldıysa yayılması bir saati bulabilir. Sunucu bu sırada kendisi denemeye devam eder.
- www için sertifika istedin ama www kaydı yoksa sertifika yalnızca ana alan adı için alınır. www
  kaydını açtığında sunucu onu da sertifikaya kendisi ekler.
- 80 portu sağlayıcının güvenlik duvarında kapalı olabilir. Sağlayıcının panelinden 80 ve 443
  portlarını aç.
- Let's Encrypt aynı alan adı için kısa sürede çok fazla deneme yapılırsa bir süre sertifika
  vermez. Bir saat bekle.

Denemelerin ayrıntısı /var/log/radyo-master-ssl.log dosyasındadır. Sorunu giderdikten sonra
beklemek istemezsen:

```
radyo-master ssl
```

### 80 ya da 443 portu kullanımda

Sunucuda Apache gibi başka bir web sunucusu kuruluysa Nginx açılamaz. radyo-master onar komutu
Apache, Lighttpd ya da Caddy bulursa "kaldırılsın mı? (Y/n)" diye sorar, Enter'a basman yeter.
Portu başka bir program tutuyorsa onar komutu adını yazar. Elle bakmak istersen:

```
ss -ltnp | grep -E ':80 |:443 '
```

Apache'yi elle kapatmak istersen:

```
systemctl disable --now apache2 && systemctl restart nginx
```

### 502 Bad Gateway

Nginx çalışıyor ama uygulamaya ulaşamıyor demektir. Önce radyo-master onar komutunu çalıştır.
Geçmezse kayıtlara bak:

```
systemctl status radyo-master-web.service --no-pager
```

```
journalctl -u radyo-master-web.service -n 50 --no-pager
```

Sık sebepler: ayar dosyasında yazım hatası, veri tabanı şifresinin yanlış olması, PostgreSQL'in
kapalı olması. PostgreSQL kapalıysa:

```
systemctl restart postgresql && systemctl restart radyo-master-web.service
```

### 400 Bad Request

Siteyi ayar dosyasında yazmayan bir adresle açıyorsun. Örneğin www ile açıyorsun ama kurulumda www
istemedin. /etc/radyo-master/ortam dosyasındaki RM_ALAN_ADLARI satırına adresi virgülle ekle, sonra:

```
systemctl restart radyo-master-web.service
```

### Formu gönderince "Oturum doğrulaması başarısız" diyor

Site https ile açılıyorsa ayar dosyasında RM_HTTPS=1 olmalı. http ile açılıyorsa 0 olmalı.
Değiştirdikten sonra web servisini yeniden başlat. Tarayıcının çerezleri engellemediğinden de emin ol.

### Panele giremiyorum, çok fazla deneme diyor

15 dakika bekle. Şifreni hatırlamıyorsan sunucuda sıfırla. Şifre sıfırlama, o kullanıcı adına
konan bekleme süresini de kaldırır:

```
radyo-master sifre yonetici
```

### Canlı ekran bağlanmıyor, istekler geç geliyor

DJ ekranı yeni istekleri anlık bağlantıyla alır. Bu bağlantı kurulamazsa ekran yine çalışır,
yalnızca istekler 12 ile 15 saniye gecikmeyle gelir. Anlık bağlantı için:

- radyo-master onar komutunu çalıştır, Redis'i ve servisleri denetler.
- Redis çalışıyor mu elle bakmak için:

```
redis-cli ping
```

PONG yazmalı.

- Sunucunun önünde Cloudflare gibi bir hizmet varsa WebSocket desteğinin açık olduğundan emin ol.
- Nginx ayarını sonradan elle değiştirdiysen /ws/ bölümünün yerinde olduğunu kontrol et.

### Bildirim gelmiyor

- Sağlık ve yedek bölümünde "Bildirim anahtarları: tanımlı" ve "Arka plan işçisi: çalışıyor"
  yazmalı. İşçi çalışmıyorsa radyo-master onar komutunu çalıştır ya da elle:

```
systemctl restart radyo-master-isci.service
```

- Site https ile açılmalı. Tarayıcılar http sitelerde bildirim izni vermez.
- Bildirimler sekmesinde bildirimler açık olmalı.
- Dinleyici tarayıcı ayarlarından site için bildirimi engellemiş olabilir.
- iPhone'da site ana ekrana eklenip oradan açılmadan bildirim alınmaz.
- Telefon pil tasarrufu ya da rahatsız etmeyin kipinde bildirimleri geciktirebilir.

### E-posta gitmiyor

- Site ayarları, İletişim sekmesindeki deneme düğmesine bas. Hata sebebini söyler.
- "Kullanıcı adı ya da şifre kabul edilmedi" diyorsa Gmail gibi sağlayıcılarda normal şifre yerine
  uygulama şifresi gerekir.
- "Sunucuya bağlanılamadı" ya da "Sunucu yanıt vermedi" diyorsa bazı sunucu sağlayıcıları dışarıya
  giden 25, 465 ve 587 portlarını kapatır. Sağlayıcına sor ya da başka bir port dene.
- Port 465 ise güvenlik SSL, 587 ise STARTTLS olmalı.
- Deneme gidiyor ama başka e-postalar gitmiyorsa arka plan işçisi kapalıdır:

```
systemctl restart radyo-master-isci.service
```

- E-postalar gereksiz klasörüne düşüyorsa alan adın için SPF ve DKIM kayıtlarını e-posta
  sağlayıcının anlattığı şekilde aç.

### Yayın kendiliğinden kapanmıyor, hatırlatmalar gitmiyor, gece yedeği alınmıyor

Bunların hepsini dakikalık zamanlayıcı yapar. Sağlık ve yedek bölümünde "Zamanlayıcı: çalışıyor"
yazmalı. Yazmıyorsa radyo-master onar komutunu çalıştır. Elle açmak istersen:

```
systemctl enable --now radyo-master-zamanlayici.timer
```

```
journalctl -u radyo-master-zamanlayici.service -n 30 --no-pager
```

### Saatler yanlış

Genel sekmesinde saat dilimini kontrol et. Hâlâ yanlışsa elle saat ayarı yöntemine geç. Sunucunun
kendi saatini düzeltmek için:

```
timedatectl set-ntp true
```

### Ses çalmıyor

- Site https ise yayın adresi de https olmalı. Tarayıcı karışık içeriği engeller.
- Yayın adresini Site ayarları, Yayın sekmesindeki sınama düğmesiyle dene.
- Yayın programının sunucuya bağlı olduğundan emin ol.

### Çalan parça adı gelmiyor

Sunucu Icecast ya da Shoutcast'in durum bilgisine ulaşamıyor demektir. Yayın adresini sına. Ses
çalışır, yalnızca parça adı ve dinleyici sayısı gelmez. Bazı yayın sağlayıcıları durum bilgisini
kapatır.

### Görsel yüklenmiyor

- Dosya 2 megabaytı aşmamalı. Büyük dosyada panel bunu söyler.
- Biçim JPG, PNG, WEBP, GIF ya da favicon için ICO olmalı.
- Sağlık ve yedek bölümünde yükleme klasörü yazılabilir görünmeli. Değilse radyo-master onar
  izinleri düzeltir. Elle:

```
chown -R radyo:radyo /var/lib/radyo-master
```

### Disk doldu

Sağlık ve yedek bölümünde boş yer yazar. Yer açmak için eski yedekleri panelden sil ya da saklanan
yedek sayısını azalt. Sistem kayıtlarını küçültmek için:

```
journalctl --vacuum-size=200M
```

### Tasarım bozuk görünüyor

Stil dosyası derlenmemiş ya da toplanmamış olabilir. radyo-master onar tasarımı yeniden derler.
Elle yapmak istersen:

```
cd /opt/radyo-master/kod && runuser -u radyo -- /opt/radyo-master/venv/bin/python manage.py collectstatic --noinput && systemctl restart radyo-master-web.service
```

Tarayıcının önbelleğini temizleyip sayfayı yenile.

### Güncelleme yarıda kaldı

Güncelleme betiği hata olursa eski sürüme kendiliğinden döner. Ne olduğunu görmek için:

```
tail -n 50 /var/log/radyo-master-guncelleme.log
```

Veri tabanı yeni sürüme geçip sonra hata olduysa, güncellemeden önce alınan yedek panelde Sağlık ve
yedek bölümünde durur. O yedeği geri yükleyebilirsin.

### Uyarı sesi gelmiyor

Panelde bir kez herhangi bir yere tıkla. Tarayıcılar sayfayla etkileşim olmadan ses çalmaz.

### DJ panele giremiyorum diyor

DJ yayına başladığını bildirmediyse yalnızca Canlı yayın ve Hesabım bölümlerine girer. Başka bir
bölüme girmesi gerekiyorsa Kullanıcılar bölümünden ona ek yetki ver.

---

## 39. Dosya düzeni

- radyomaster: projenin ana ayarları ve adresler
- cekirdek: veri tabanı tabloları, ayarlar, saat, yayın, sunucu bilgisi, şarkı geçmişi, görsel,
  bildirim, e-posta, yedek, sağlık kontrolü ve sunucu komutları
- onyuz: ziyaretçinin gördüğü sayfalar
- panel: /dj altındaki yönetim paneli
- api: sayfa yenilenmeden çalışan uçlar
- canli: DJ ekranına yeni isteği anında getiren bağlantı
- sablonlar: sayfaların görünüşü (onyuz, panel ve ortak klasörleri)
- varliklar: tarayıcıya giden dosyalar (stil, betikler, disleksi yazı tipi)
- tasarim: Tailwind ile yazılmış stilin kaynağı
- kurulum: kurulum ve güncelleme betikleri, sunucu komutu, Nginx ayarı, servis dosyaları

Sunucuda:

- /opt/radyo-master/kod: uygulamanın dosyaları
- /opt/radyo-master/venv: Python ortamı
- /var/lib/radyo-master: veriler (yüklenen görseller, yedekler, hata kaydı, derlenmiş stil)
- /etc/radyo-master/ortam: ayar dosyası

---

## 40. Geliştirme notları

- Yeni ayar eklemek için cekirdek/ayarlar.py içindeki varsayılanlara ekle, panelde alanını koy,
  ayarlari_kaydet ile kaydet, göstereceğin yerde ayar işleviyle oku. Tabloya sütun eklemen gerekmez.
- Yeni sayfa türü için onyuz/goruntuler.py içine görünümü, radyomaster/urls.py içine adresi,
  sablonlar/onyuz içine şablonu ekle. Gerekiyorsa menüye koşullu olarak ekle.
- Stili değiştirdikten sonra tasarımı yeniden derle:

```
/opt/radyo-master/araclar/tailwindcss -i tasarim/stil.css -o varliklar/css/stil.css --minify
```

- Yerelde denemek için bir ortam dosyası yazıp yolunu RM_ORTAM_DOSYASI değişkeniyle ver,
  RM_DEBUG=1 yaz ve manage.py runserver ya da uvicorn ile çalıştır.
- Yedek alırken hem veri tabanını hem yüklenen görselleri al. Panelin yedeği ikisini birlikte alır.
