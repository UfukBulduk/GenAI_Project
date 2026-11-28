# Türkiye Deprem Gözlem Merkezi

Kandilli ve USGS canlı deprem verilerini birleştiren, Python ile çalışan masaüstü web ve mobil deprem gözlem uygulaması.

## Ekran görüntüleri

Uygulamanın masaüstü ve mobil görünümleri ile mobil bildirim ayarları:

<p align="center">
  <img src="docs/screenshots/python-web-desktop.png" alt="Masaüstünde Türkiye Deprem Gözlem Merkezi" width="900">
</p>
<p align="center">
  <img src="docs/screenshots/python-mobile.png" alt="Mobilde Türkiye Deprem Gözlem Merkezi" width="320">
</p>
<p align="center">
  <img src="docs/screenshots/python-mobile-alert.png" alt="Mobilde deprem e-posta uyarısı ayarları" width="320">
</p>

## Özellikler

- Türkiye ve dünya için canlı deprem akışı (Kandilli ve USGS).
- Büyüklüğe göre renkli harita işaretçileri ve filtreler.
- Web ve mobil ekranlarda çalışan uyumlu arayüz; iOS'ta ana ekrana eklenebilir.
- Web ve mobil ekranda **Uyarı Al** düğmesi.
- E-posta uyarısı için M3+, M4+ veya M5+ eşiği seçimi.
- Deprem verilerinin yaklaşık dakikada bir yenilenmesi.
- Python 3.9+ standart kütüphaneleriyle çalışan sunucu; Python bağımlılıklarını ayrıca kurmak gerekmez.

## Gereksinimler

- Windows, macOS veya Linux
- Python 3.9 veya üzeri
- İnternet bağlantısı
- Modern web tarayıcısı

## Kurulum ve çalıştırma

### GitHub'dan Windows masaüstüne indirme

PowerShell'de depoyu kendi Windows kullanıcı klasörünüzün masaüstüne klonlayıp sunucuyu başlatın:

```powershell
cd "$env:USERPROFILE\Desktop"
git clone --branch main https://github.com/UfukBulduk/GenAI_Project.git GenAI_Project
Set-Location "$env:USERPROFILE\Desktop\GenAI_Project"
python python/earthquake_server.py
```

Depoyu ZIP olarak indirdiyseniz veya önceden klonladıysanız, `cd` yolunu indirdiğiniz klasöre göre ayarlayın:

<span style="color:#d1242f"><strong>Not: Aşağıdaki yoldaki username bölümünü kendi Windows kullanıcı adınızla değiştirin. Örneğin kullanıcı adınız Ayşe ise C:\Users\Ayşe\Desktop\GenAI_Project yolunu kullanın.</strong></span>

```powershell
cd C:\Users\username\Desktop\GenAI_Project
python python/earthquake_server.py
```

PowerShell'deki `$env:USERPROFILE` değişkeni kullanıcı klasörünüzü otomatik bulur; GitHub'dan klonlama adımlarında kullanıcı adını değiştirmeniz gerekmez.

## Ekran adresleri

Sunucu tek komutla başlar ve aynı Python uygulamasını iki sabit portta sunar:

| Kullanım | Adres |
|---|---|
| Masaüstü web | `http://localhost:3000` |
| Mobil web | `http://localhost:3001` |

### Telefonda mobil ekranı açma

1. Bilgisayarda `python python/earthquake_server.py` komutunu çalıştırın. Sunucu penceresini açık bırakın.
2. Bilgisayarda yeni bir PowerShell penceresi açıp `ipconfig` yazın. Aktif **Wi-Fi** bölümündeki **IPv4 Address (IPv4 Adresi)** satırını bulun. Örneğin `192.168.1.88`. **Default Gateway** veya **IPv6 Address** satırını kullanmayın.
3. Telefonu bilgisayarla aynı Wi-Fi ağına bağlayın.
4. Telefonda Safari veya Chrome'u açıp şu adresi yazın: `http://192.168.1.88:3001`. Örnekteki `192.168.1.88` yerine bilgisayarınızda bulduğunuz IPv4 adresini yazın.

Örnek: IPv4 adresiniz `192.168.1.25` ise telefonda `http://192.168.1.25:3001` adresini açın. Sayfa açılmazsa sunucu penceresinin hâlâ açık olduğunu, telefon ve bilgisayarın aynı Wi-Fi'da olduğunu ve Windows Güvenlik Duvarı'nın 3001 portuna izin verdiğini kontrol edin. iPhone/iPad'de uygulamayı ana ekrana eklemek için Safari'de **Paylaş → Ana Ekrana Ekle**'yi seçin.

## E-posta deprem uyarıları

Web ve mobil ekrandaki **Uyarı Al** düğmesinden alıcı e-posta adresini, uyarı eşiğini ve bildirimleri etkinleştirme tercihini seçin. `M3+`, `M4+` ve `M5+` seçenekleri, seçilen büyüklük ve üzerindeki depremleri kapsar. Tercihler Git dışında `.local-data/alert-settings.json` dosyasında tutulur.

Gerçek e-posta gönderimi için SMTP bilgilerinin sunucu başlatılmadan önce ortam değişkenleri olarak tanımlanması gerekir. Gmail örneği:

```powershell
$env:SMTP_HOST="smtp.gmail.com"
$env:SMTP_PORT="587"
$env:SMTP_USERNAME="gonderen@gmail.com"
$env:SMTP_PASSWORD="GMAIL_UYGULAMA_SIFRESI"
$env:SMTP_FROM="gonderen@gmail.com"
python python/earthquake_server.py
```

SMTP parolasını kaynak koda veya GitHub'a eklemeyin. SMTP yapılandırması yoksa uyarı tercihleri kaydedilebilir ancak e-posta teslim edilemez. Sunucu açıkken deprem akışı dakikada bir kontrol edilir; son 15 dakika içinde gerçekleşen uygun yeni depremler bildirilir.

## Testler

```powershell
python -m unittest discover -s python -p "test_*.py"
```

## Proje yapısı

```text
GenAI_Project/
├── public/                 # Web/mobil arayüz ve PWA dosyaları
├── python/
│   ├── earthquake_server.py
│   ├── test_earthquake_server.py
│   └── README-PYTHON.md
├── docs/screenshots/       # README'deki gerçek masaüstü/mobil ekran görüntüleri
└── README.md
```
