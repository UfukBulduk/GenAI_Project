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

PowerShell'de repo dosyasını kendi Windows kullanıcı klasörünüzün masaüstüne klonlayıp sunucuyu başlatın:

```powershell
cd "$env:USERPROFILE\Desktop"
git clone --branch main https://github.com/UfukBulduk/GenAI_Project.git GenAI_Project
Set-Location "$env:USERPROFILE\Desktop\GenAI_Project"
python python/earthquake_server.py
```

repo dosyasını ZIP olarak indirdiyseniz veya önceden klonladıysanız, `cd` yolunu indirdiğiniz klasöre göre ayarlayın:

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

## Docker ile masaüstü ve mobil kullanım

Docker Desktop kurulu Windows bilgisayarda git klasöründe şu komutla en son imajı indirip uygulamayı başlatın; varsayılan tarayıcı otomatik açılır:

```powershell
powershell -ExecutionPolicy Bypass -File .\desktop\start.ps1
```

Masaüstü adresi `http://localhost:3000`'dir. Telefon ve bilgisayar aynı Wi-Fi'dayken bilgisayardaki `ipconfig` çıktısından Wi-Fi **IPv4 Address** adresini bulun ve telefonda `http://<IPv4>:3000` adresini açın. Örneğin bilgisayarın IPv4 adresi `192.168.1.25` ise `http://192.168.1.25:3000` kullanın. Windows Güvenlik Duvarı sorarsa yalnızca **özel ağlarda** erişime izin verin; bu bağlantı internet üzerinden herkese açık değildir.

Uygulamayı durdurmak için:

```powershell
powershell -ExecutionPolicy Bypass -File .\desktop\stop.ps1
```

Docker Hub'da herkese açık imaj: [`ufukb1903/earthquake_observation_center`](https://hub.docker.com/r/ufukb1903/earthquake_observation_center). `latest` etiketi `amd64` ve `arm64` mimarilerinde indirilebilir. Önce indirmek için:

```bash
docker pull ufukb1903/earthquake_observation_center:latest
```

Docker kurulu diğer bilgisayarlarda şu komut imajı indirip çalıştırır; ardından tarayıcıdan `http://localhost:3000` açın:

```bash
docker run -d --name turkiye-deprem-gozlem --restart unless-stopped -p 3000:8080 ufukb1903/earthquake_observation_center:latest
```

Container imajı tek başına bilgisayarın tarayıcısını açamaz; Windows başlatıcı betiği bu adımı yapar. Mobil erişim için telefon ve bilgisayar aynı yerel ağa bağlı olmalıdır.

### Docker Hub imajını yayımlama ve güncelleme

Docker Hub image: [ufukb1903/earthquake_observation_center](https://hub.docker.com/r/ufukb1903/earthquake_observation_center). Kendi bilgisayarınızda `docker login -u ufukb1903` komutuyla oturum açın; parolayı kaynak koda veya sohbete koymayın. İlk sürüm, `tagname` ve `latest` etiketleriyle çoklu mimari (`amd64` ve `arm64`) yayımlandı. Yeni sürümleri göndermek için:

```powershell
docker buildx build --platform linux/amd64,linux/arm64 --tag ufukb1903/earthquake_observation_center:tagname --tag ufukb1903/earthquake_observation_center:latest --push .
```

Sonraki güncellemelerde bir sürüm etiketi oluşturmak ve `latest` etiketini yenilemek için Windows'tan `powershell -ExecutionPolicy Bypass -File .\desktop\publish.ps1 -Version 1.0.1` komutunu kullanın; sürüm numarasını artırın. Başlatıcı her çalıştırıldığında `latest` imajını Docker Hub'dan yeniler. Herkese açık image içindeki kod ve statik dosyalar indirilebilir imajdan çıkarılabilir; bu dağıtımda gizli kod veya parola bulunmaz.

## Herkese açık dağıtım paketi

İleride VPS ile internete açma seçeneği için [deploy/README.md](deploy/README.md) kılavuzuna bakın. Şu anki Docker masaüstü kullanımı uygulamayı buluta dağıtmaz; yalnızca yerel bilgisayarda ve aynı ağdaki cihazlarda erişime açar.

## Proje yapısı

```text
GenAI_Project/
├── public/                 # Web/mobil arayüz ve PWA dosyaları
├── deploy/                 # VPS için Docker Compose, Caddy ve dağıtım kılavuzu
├── desktop/                # Yerel Docker başlatıcıları ve Docker Hub yayınlama betiği
├── Dockerfile
├── python/
│   ├── earthquake_server.py
│   ├── test_earthquake_server.py
│   └── README-PYTHON.md
├── docs/screenshots/       # README'deki gerçek masaüstü/mobil ekran görüntüleri
└── README.md
```
