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

1. Bilgisayarda `python python/earthquake_server.py` komutunu çalıştırın ve bu pencereyi açık bırakın.
2. Bilgisayarda yeni bir PowerShell penceresi açıp `ipconfig` yazın.
3. Aktif **Wi-Fi** bölümünde **IPv4 Address (IPv4 Adresi)** satırını bulun. Örnek adres: `192.168.1.88`. **Default Gateway** veya **IPv6 Address** satırını kullanmayın.
4. Telefonu bilgisayarla aynı Wi-Fi ağına bağlayın.
5. iPhone/iPad Safari'de veya Android Chrome'da `http://192.168.1.88:3001` adresini açın. `192.168.1.88` yerine bilgisayarınızın IPv4 adresini yazın. Örneğin adresiniz `192.168.1.25` ise `http://192.168.1.25:3001` kullanın.

Sayfa açılmazsa sunucu penceresinin açık olduğunu, telefon ve bilgisayarın aynı Wi-Fi'da olduğunu ve Windows Güvenlik Duvarı'nın 3001 portuna izin verdiğini kontrol edin. iPhone/iPad'de ana ekrana eklemek için Safari'de **Paylaş → Ana Ekrana Ekle**'yi seçin. Masaüstü web ekranı bilgisayarda `http://localhost:3000` adresindedir.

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
