# Python web ve mobil uygulaması

Bu depoda yalnızca Python sunucusu ve onun web/mobil arayüzü bulunur. Masaüstü web ve mobil ekran aynı Python uygulamasıyla iki sabit porttan sunulur:

| Ekran | Adres |
|---|---|
| Web | `http://localhost:3000` |
| Mobil | `http://localhost:3001` |

## Kurulum

Python 3.9 veya üzeri gerekir. Python bağımlılıklarını ayrıca kurmanız gerekmez.

Windows PowerShell'de GitHub deposunu masaüstünüze klonlayıp sunucuyu başlatın:

```powershell
cd "$env:USERPROFILE\Desktop"
git clone --branch main https://github.com/UfukBulduk/GenAI_Project.git GenAI_Project
Set-Location "$env:USERPROFILE\Desktop\GenAI_Project"
python python/earthquake_server.py
```

Depoyu önceden indirdiyseniz klasör yolunu kullanın:

<span style="color:#d1242f"><strong>Not: Aşağıdaki yoldaki username bölümünü kendi Windows kullanıcı adınızla değiştirin. Örneğin kullanıcı adınız Ayşe ise C:\Users\Ayşe\Desktop\GenAI_Project yazın.</strong></span>

```powershell
cd C:\Users\username\Desktop\GenAI_Project
python python/earthquake_server.py
```

PowerShell'deki `$env:USERPROFILE` değişkeni kullanıcı klasörünüzü otomatik bulur; GitHub'dan klonlama adımlarında username değişikliği gerekmez.

## iPhone veya iPad'de açma

1. Bilgisayar ve telefonun aynı Wi-Fi ağına bağlı olduğundan emin olun.
2. Sunucuyu bilgisayarda çalışır durumda bırakın.
3. Windows'ta `ipconfig` komutuyla bilgisayarın yerel IPv4 adresini bulun.
4. iPhone/iPad Safari'de `http://BILGISAYAR-IP-ADRESI:3001` adresini açın. Örnek: `http://192.168.1.25:3001`.
5. Ana ekrana eklemek için Safari'de **Paylaş → Ana Ekrana Ekle**'yi seçin.

Bilgisayarın güvenlik duvarı yerel ağdan 3001 portuna erişime izin vermelidir. Web ekranı bilgisayarda 3000 portunda çalışır; mobil arayüz için farklı bir sunucu kurulumu gerekmez.

## E-posta uyarıları

Web ve mobil ekrandaki **Uyarı Al** düğmesinden alıcı adresini ve M3+, M4+ veya M5+ eşiğini seçin. “+” işareti seçilen büyüklük ve üzerindeki depremleri kapsar.

E-posta teslimi için sunucuyu başlatmadan önce SMTP ortam değişkenlerini tanımlayın:

```powershell
$env:SMTP_HOST="smtp.gmail.com"
$env:SMTP_PORT="587"
$env:SMTP_USERNAME="gonderen@gmail.com"
$env:SMTP_PASSWORD="GMAIL_UYGULAMA_SIFRESI"
$env:SMTP_FROM="gonderen@gmail.com"
python python/earthquake_server.py
```

Gmail'de normal parola yerine uygulama şifresi kullanın. SMTP parolasını kaynak koda veya GitHub'a eklemeyin. SMTP yapılandırması yoksa tercihler kaydedilebilir ancak e-posta gönderilemez. Alıcı ve eşik `.local-data/alert-settings.json` dosyasında Git dışında saklanır.

## Testler

```powershell
python -m unittest discover -s python -p "test_*.py"
```
