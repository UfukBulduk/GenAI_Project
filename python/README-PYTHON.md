# Türkiye Deprem Gözlem Merkezi - Python sürümü

Bu sürüm mevcut Node.js sunucusunun yerini almadan, aynı canlı deprem ekranını Python backend ile sunar.

## Fark

- HTTP sunucusu `python/earthquake_server.py` içindedir.
- Harici Python bağımlılığı gerektirmez; `http.server`, `urllib` ve `json` standart kütüphanelerini kullanır.
- Mevcut `public/` arayüzünü aynı adreste sunar.
- Kandilli ve USGS verileri Python tarafında normalize edilir.
- Telefona ve iOS ana ekranına uyumlu web uygulaması, PWA manifesti ve uygulama simgesi içerir.
- Türkiye veya dünyada kullanıcı eşiğini aşan yeni depremler için SMTP ile e-posta uyarısı gönderir.
- Ana `main` dalındaki Node.js sürümü değiştirilmez.

## Ekran görüntüleri

Python sürümünün çalışan masaüstü ve mobil ekranları:

<p align="center">
  <img src="../docs/screenshots/python-web-desktop.png" alt="Deprem Gözlem Merkezi masaüstü web ekranı" width="900">
</p>
<p align="center">
  <img src="../docs/screenshots/python-mobile.png" alt="Deprem Gözlem Merkezi mobil ekranı" width="320">
</p>

## Kurulum

Python 3.9 veya üzeri gereklidir.

GitHub'dan Python sürümünü masaüstünüze indirmek için Windows PowerShell'de:

```powershell
cd "$env:USERPROFILE\Desktop"
git clone --branch python-version https://github.com/UfukBulduk/GenAI_Project.git GenAI_Project
Set-Location "$env:USERPROFILE\Desktop\GenAI_Project"
python python/earthquake_server.py
```

Depoyu önceden indirdiyseniz:

<span style="color:#d1242f"><strong>Not: Aşağıdaki yoldaki username bölümünü kendi Windows kullanıcı adınızla değiştirin. Örneğin kullanıcı adınız Ayşe ise C:\Users\Ayşe\Desktop\GenAI_Project yazın.</strong></span>

```powershell
cd C:\Users\username\Desktop\GenAI_Project
python python/earthquake_server.py
```

PowerShell'de `$env:USERPROFILE` kullanmak kullanıcı klasörünüzü otomatik bulur; bu nedenle yukarıdaki `git clone` adımları için kullanıcı adını değiştirmeniz gerekmez.

Ekran:

```text
http://localhost:3000
```

API:

```text
http://localhost:3000/api/earthquakes
```

Farklı port:

```powershell
$env:PORT=8080
python python/earthquake_server.py
```

## iPhone veya iPad'de kullanma

1. Bilgisayar ve iPhone/iPad'i aynı Wi-Fi ağına bağlayın.
2. Sunucuyu bilgisayarınızda başlatın. Port 3000 doluysa örneğin 3001 kullanın:

   ```powershell
   $env:PORT=3001
   python python/earthquake_server.py
   ```

3. Windows'ta `ipconfig` komutuyla Wi-Fi adaptörünün IPv4 adresini bulun.
4. iPhone/iPad'deki Safari'de `http://BILGISAYAR-IP-ADRESI:3001` adresini açın. Örnek: `http://192.168.1.25:3001`.
5. Ana ekrana eklemek için Safari'nin Paylaş menüsünden **Ana Ekrana Ekle**'yi seçin.

Sunucu çalıştığı sürece site iOS cihazında erişilebilir olur. Bilgisayarın güvenlik duvarı yerel ağdan seçilen porta erişime izin vermelidir. İnternetten herkese açık erişim için bu geliştirme sunucusunu doğrudan yayımlamayın; HTTPS ve uygun bir production sunucusu kullanın.

## E-posta uyarıları

Ekrandaki zarf düğmesinden alıcı adresini, uyarı eşiğini (M3+, M4+ veya M5+) seçin ve uyarıları açıp kapatın. Varsayılan alıcı `buldukufuk@gmail.com`, eşik M5.0'dır. Seçilen eşik ve gönderilmiş olay kimlikleri Git dışında tutulan `.local-data/alert-settings.json` dosyasına yazılır.

Gönderim için SMTP sağlayıcısının bilgileri Python sunucusu başlatılmadan önce ortam değişkenleri olarak tanımlanmalıdır. Örnek Gmail SMTP yapılandırması:

```powershell
$env:SMTP_HOST="smtp.gmail.com"
$env:SMTP_PORT="587"
$env:SMTP_USERNAME="gonderen@gmail.com"
$env:SMTP_PASSWORD="GMAIL_UYGULAMA_SIFRESI"
$env:SMTP_FROM="gonderen@gmail.com"
$env:PORT="3001"
python python/earthquake_server.py
```

Gmail için normal hesap parolası yerine Google hesabından oluşturulan uygulama şifresi kullanılmalıdır. SMTP parolasını kaynak koduna, README'ye veya Git deposuna eklemeyin. Bu bilgiler yalnızca sunucuyu çalıştıran bilgisayardaki ortam değişkenlerinde tutulmalıdır.

Sunucu çalışırken deprem akışı dakikada bir kontrol edilir. Yeni ve son 15 dakika içinde gerçekleşmiş, kullanıcının seçtiği eşiğe (M3+, M4+ veya M5+) ulaşan olaylar Türkiye ve dünya için e-posta ile gönderilir. Sunucunun sürekli çalışması gerekir; SMTP bilgileri eksik veya hatalıysa uyarı durumu ekranda gösterilir ve gönderim sunucu günlüğüne yazılır. Sunucu kapalıyken yeni olaylar için e-posta kontrolü yapılamaz.

## Test

```powershell
python -m unittest discover -s python -p "test_*.py"
```

## Dosyalar

```text
python/
├── earthquake_server.py
├── test_earthquake_server.py
└── README-PYTHON.md
public/
├── index.html
├── app.js
├── styles.css
├── manifest.webmanifest
├── icon.svg
├── icon-180.png
├── icon-192.png
├── icon-512.png
└── sw.js
```
