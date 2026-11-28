# Türkiye Deprem Gözlem Merkezi - Python sürümü

Bu sürüm mevcut Node.js sunucusunun yerini almadan, aynı canlı deprem ekranını Python backend ile sunar.

## Fark

- HTTP sunucusu `python/earthquake_server.py` içindedir.
- Harici Python bağımlılığı gerektirmez; `http.server`, `urllib` ve `json` standart kütüphanelerini kullanır.
- Mevcut `public/` arayüzünü aynı adreste sunar.
- Kandilli ve USGS verileri Python tarafında normalize edilir.
- Ana `main` dalındaki Node.js sürümü değiştirilmez.

## Kurulum

Python 3.9 veya üzeri gereklidir.

```powershell
cd C:\Users\Ufuk\Desktop\GenAI_Project
python python/earthquake_server.py
```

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
└── styles.css
```
