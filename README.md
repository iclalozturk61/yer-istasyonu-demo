# Yer İstasyonu Demo

Simülasyondaki ArduPlane İHA'sına MAVLink ile bağlanan, **PySide6** ile yazılmış basit bir yer kontrol istasyonu.
Canlı telemetriyi gösterir, uçuş modunu değiştirir, ARM/DISARM yapar, kalkış noktasına otomatik iniş (AUTOLAND)
yaptırır, kamera görüntüsünü ve uydu haritasını gösterir.

Bağlantı kodu (`baglanti.py`) arayüzden tamamen ayrıdır; başka bir arayüzde olduğu gibi kullanılabilir.

## Ekran görüntüleri

**Geleneksel tema:** halı deseni, buzlu cam paneller, "Kün fe yekûn" hat levhası

![Geleneksel tema](ekran_goruntuleri/geleneksel.jpg)

**Deniz teması**

![Deniz teması](ekran_goruntuleri/deniz.jpg)

**TS teması:** seçilince harita Papara Park'a uçar

![TS teması](ekran_goruntuleri/ts.jpg)

Bunların yanında **Klasik koyu** ve **Klasik açık** temalar da var.

---

## İçindekiler

1. [Özellikler](#özellikler)
2. [Dosya yapısı](#dosya-yapısı)
3. [Kurulum](#kurulum)
4. [Simülasyonu hazırlama](#simülasyonu-hazırlama)
5. [Çalıştırma ve kullanım](#çalıştırma-ve-kullanım)
6. [Nasıl çalışıyor? (mimari)](#nasıl-çalışıyor-mimari)
7. [Temalar ve müzik dosyaları](#temalar-ve-müzik-dosyaları)
8. [Sık karşılaşılan sorunlar](#sık-karşılaşılan-sorunlar)
9. [Kaynaklar ve teşekkür](#kaynaklar-ve-teşekkür)

---

## Özellikler

### Ödevde istenenler

| İstenen | Karşılığı |
|---|---|
| Bağlantı adresi (varsayılan `udp:127.0.0.1:14550`), Bağlan/Kes butonu, durum etiketi | Üst bar: adres kutusu, tek buton (Bağlan ↔ Kes), renkli durum rozeti (bağlı / bekliyor / bağlı değil) |
| Canlı telemetri: irtifa, hız, batarya, roll/pitch/yaw, GPS, aktif mod | Telemetri kutusu, saniyede 10 güncelleme; veri yoksa `—` gösterir (asla yanıltıcı `0` göstermez) |
| En az 3 mod butonu ve ARM/DISARM | MANUAL, LOITER, RTL, TAKEOFF + AUTOLAND; ARM, DISARM |
| Olayları saatle yazan log | Olay günlüğü: `[saat] olay`, uçağın cevapları (COMMAND_ACK) ve mesajları (STATUSTEXT) dahil |
| Boyut değişince bozulmayan layout | Tamamen HBox/VBox/Grid; sabit piksel konumu yok |
| MAVLink QThread'de okunsun, Signal ile aktarılsın, arayüz donmasın | `MavlinkThread` (QThread) + sinyaller + komut kuyruğu; tüm beklemeler en fazla 0,1–0,2 sn'lik parçalar halinde |

### Ekler

- **Yapay ufuk:** QPainter ile çizilmiş gösterge (pitch merdiveni, roll ölçeği, sabit uçak sembolü).
- **Uydu haritası:** Leaflet; uçağın konumu, yönü ve izi. Sağ üstteki ✈ düğmesi haritayı uçağa döndürür.
- **Kamera:** Simülasyondaki kameradan gelen H.264 video (GStreamer), oranı korunarak gösterilir; port arayüzden değiştirilebilir.
- **AUTOLAND:** İniş görevini kendisi hesaplayıp yükler; uçak kalktığı yere, kalkış yönünde iner.
- **Güvenlik kilitleri:** Butonlar uçağın durumuna göre açılıp kapanır (ör. TAKEOFF ve AUTOLAND yalnızca ARMED iken);
  havada motoru kesen **ZORLA DISARM** kilit + onay penceresi arkasında.
- **5 tema:** Klasik koyu, Klasik açık, Geleneksel, Deniz, TS. Seçim hatırlanır.

---

## Dosya yapısı

```
yer-istasyonu-demo/
├── main.py              Programın başlangıç noktası
├── arayuz.py            Ana pencere: yerleşim, butonlar, telemetri gösterimi, tema seçimi
├── baglanti.py          MAVLink: bağlantı, telemetri okuma, komutlar, AUTOLAND (QThread) — arayüz kodu YOK
├── video.py             Kamera görüntüsünü okuyan thread (GStreamer)
├── kamera_gorunumu.py   Kamera görüntüsünü gösteren widget
├── yapay_ufuk.py        Yapay ufuk göstergesi (kendi başına da çalıştırılabilir)
├── levha.py             Geleneksel temadaki hat levhası ("Kün fe yekûn")
├── harita.py            Haritayı gösteren gömülü tarayıcı (QWebEngineView)
├── harita.html          Harita sayfası (Leaflet + JavaScript)
├── arka_plan.py         Pencere zemini ve panellerin "buzlu cam" etkisi
├── temalar.py           Tema renkleri, zeminleri ve müzikleri
├── tema.qss             Görünüş şablonu (QSS); renkleri temalar.py doldurur
├── requirements.txt     pip paketleri (sürümleri sabit)
├── ekran_goruntuleri/   README'deki ekran görüntüleri
└── kaynaklar/           Tema resimleri (+ kendi eklediğin müzik dosyaları)
```

---

## Kurulum

Ubuntu 24.04 ve Python 3.12 üzerinde denendi.

### 1. Sistem paketleri (kamera için)

Kamera görüntüsü H.264 olarak sıkıştırılmış geldiği için onu çözen **GStreamer** ve onun Python bağlantısı gerekir.
pip ile kurulan paketlerde bu destek yok, bu yüzden sistemden kurulur:

```bash
sudo apt install python3-gi gir1.2-gstreamer-1.0 gir1.2-gst-plugins-base-1.0 \
                 gstreamer1.0-plugins-good gstreamer1.0-libav
```

Kontrol:

```bash
gst-inspect-1.0 rtph264depay | head -3
gst-inspect-1.0 avdec_h264 | head -3
```

### 2. Projeyi indir

```bash
git clone git@github.com:iclalozturk61/yer-istasyonu-demo.git
cd yer-istasyonu-demo
```

### 3. Sanal ortam (venv) ve paketler

venv'i **`--system-site-packages`** ile kur: böylece venv'de olmayan GStreamer bağlantısı (`gi`) sistemden alınır,
PySide6 ve pymavlink ise venv'den gelir.

```bash
python3 -m venv --system-site-packages venv
source venv/bin/activate
pip install -r requirements.txt
```

Her yeni terminalde projeyi çalıştırmadan önce `source venv/bin/activate` gerekir.

---

## Simülasyonu hazırlama

Program ArduPlane SITL (Gazebo ve MAVProxy ile) üzerinde geliştirildi ve test edildi.

1. **SITL'i MAVProxy ile başlat.**
2. **MAVLink'i 14550'ye yönlendir.** MAVProxy penceresinde `output add 127.0.0.1:14550` yaz.
   Her açılışta elle yazmamak için ev klasöründe `~/.mavinit.scr` dosyası oluştur ve içine şu satırı yaz:

   ```
   output add 127.0.0.1:14550
   ```

   MAVProxy her açılışta bu komutu kendisi çalıştırır. Kontrol için MAVProxy penceresinde `output` yaz.
3. **Kamera (isteğe bağlı):** Gazebo'daki kamera eklentisi görüntüyü H.264/RTP olarak UDP **4000** portuna
   göndermelidir. Kamera yoksa kamera kutusunda "Görüntü yok" yazar, programın geri kalanı normal çalışır.

> Adres kutusuna MAVProxy'siz, doğrudan SITL'in TCP portu da yazılabilir (ör. `tcp:127.0.0.1:5762`).
> Aynı UDP portunu iki program aynı anda dinleyemez; başka bir yer istasyonu 14550'yi kullanıyorsa farklı bir port seç.

---

## Çalıştırma ve kullanım

```bash
source venv/bin/activate
python3 main.py
```

| Ne yapmak istiyorum | Nasıl |
|---|---|
| Bağlanmak | Adresi kontrol et → **Bağlan**. Durum rozeti yeşil "Bağlı" olur. |
| Kalkış | **ARM** → **TAKEOFF**. (Bu ArduPlane sürümünde sıra önemli: önce ARM.) |
| Mod değiştirmek | MANUAL / LOITER / RTL. Aktif mod butonu vurgulanır. |
| Kalktığı yere iniş | Havadayken **AUTOLAND** (aşağıya bkz.). |
| Acil motor kesme | "Kilidi aç" → **ZORLA DISARM** → onay. Havada motor durur, uçak düşebilir! |
| Kamera portunu değiştirmek | Üst bardaki "Video portu" → **Uygula** (varsayılan 4000). |
| Tema değiştirmek | Üst barın sağındaki **Tema** listesi. |

### AUTOLAND nasıl çalışır?

ArduPlane'de Copter'daki gibi bir LAND modu yoktur; sabit kanatlı uçak bir görev (mission) üzerinden, pistin
gerisinden gelip alçalarak iner. AUTOLAND'e basınca program:

1. Uçaktan ev konumunu (ARM edildiği yer) ister.
2. İniş yönünü belirler: ARM anında uçağın baktığı yön (pist yönü). Bilinmiyorsa uçağın bulunduğu yerden eve doğru.
3. Görevi hesaplar: evin **600 m** gerisinde 50 m → **300 m** gerisinde 20 m → evde iniş.
4. Görevi uçağa yükler ve iniş sırasını başlatır (`MAV_CMD_DO_LAND_START`); uçak AUTO moda geçer.

Mesafeler `baglanti.py`'nin başındaki `INIS_...` sabitleriyle ayarlanır (süzülme açısı ≈ irtifa / mesafe; 3–5° iyi).
ARM'a her basışta önceki iniş görevi temizlenir; böylece inişten sonra yeniden ARM edilebilir.

### Yalnızca yapay ufku denemek

```bash
python3 yapay_ufuk.py
```

Kaydırıcılarla roll ve pitch verilerek gösterge sim olmadan denenebilir.

---

## Nasıl çalışıyor? (mimari)

```
                       ┌──────────────── arayüz (ana thread) ────────────────┐
 Uçak (SITL)           │                                                     │
   │ MAVLink           │  AnaPencere ──► telemetri kutusu, yapay ufuk, harita │
   ▼                   │      ▲  ▲                                           │
 MavlinkThread ── Signal ─────┘  │ Signal                                    │
 (QThread)    ◄─ komut kuyruğu ──┘ (buton → mod_degistir / arm / ...)         │
                       │                                                     │
 VideoThread  ── Signal(QImage) ──► kamera görünümü                          │
 (QThread)             └─────────────────────────────────────────────────────┘
```

- **Neden thread:** Qt penceresi bir olay döngüsünde (event loop) çalışır. MAVLink okuma döngüsü ana thread'de
  dönseydi pencere donardı. Okuma ve video ayrı `QThread`'lerde çalışır.
- **Thread → arayüz:** Widget'lara yalnızca ana thread dokunur. Thread'ler veriyi **Signal** ile yollar
  (`telemetri(dict)`, `log(str)`, `baglandi()`, `baglanti_kesildi(str)`, `yeni_kare(QImage)`); Qt bunları
  ana thread'de çalıştırır.
- **Arayüz → thread:** Butonlar komutu bir `queue.Queue`'ya bırakır; thread her turda kuyruğu boşaltıp komutu
  kendisi gönderir. Böylece aynı bağlantıyı iki thread aynı anda kullanmaz.
- **Donmama:** Thread'lerdeki tüm beklemeler kısa (0,1–0,2 sn) parçalardır; Kes ve pencereyi kapatma anında
  karşılık bulur. 3 sn heartbeat gelmezse bağlantı koptu sayılır.

### Kullanılan MAVLink mesajları

| Mesaj | Ne için |
|---|---|
| `HEARTBEAT` | Aktif mod, ARM durumu, bağlantı canlı mı |
| `GLOBAL_POSITION_INT` | Enlem, boylam, kalkış noktasına göre irtifa |
| `VFR_HUD` | Hava hızı, yer hızı |
| `ATTITUDE` | Roll, pitch, yaw (radyan → derece) |
| `SYS_STATUS` | Batarya voltajı ve yüzdesi (bilinmiyorsa gösterilmez) |
| `COMMAND_ACK`, `STATUSTEXT` | Komutların sonucu ve uçağın mesajları → log |
| `HOME_POSITION`, `MISSION_*` | AUTOLAND için ev konumu ve görev yükleme |

Program MAVLink'te **254** kimliğiyle konuşur (MAVProxy 255 kullanır; görev yüklerken cevaplar karışmasın diye).

---

## Temalar ve müzik dosyaları

| Tema | Zemin | Seçilince |
|---|---|---|
| Klasik koyu | Koyu gri | — |
| Klasik açık | Açık gri | — |
| Geleneksel | Halı deseni | Sol üstte "Kün fe yekûn" hat levhası; müzik çalar (dosya varsa) |
| Deniz | Dağlar ve göl | — |
| TS | Bordo-mavi şeritler, 61 | Harita Papara Park'a uçar, marş çalar (dosya varsa) |

Tema görünüşü `tema.qss` şablonundan üretilir; renkler `temalar.py`'dedir. Yeni bir tema eklemek için
`temalar.py`'deki `TEMALAR` sözlüğüne bir kayıt eklemek yeterlidir (isteğe bağlı `"muzik"` ve `"harita"` anahtarlarıyla).

### Müzik dosyaları repoda yok

Şarkılar telif hakkıyla korunduğu için repoya **eklenmez** (`.gitignore`'da). Kendi edindiğin dosyaları şu adlarla koy:

```
kaynaklar/geleneksel_muzik.mp3
kaynaklar/ts_marsi.mp3
```

Dosya yoksa program çalışmaya devam eder, log'a "Müzik dosyası bulunamadı" yazar. Müzik yalnızca tema listeden
**seçildiğinde** çalar; program açılırken çalmaz. Başka temaya geçince durur.

---

## Sık karşılaşılan sorunlar

| Belirti | Sebep / çözüm |
|---|---|
| "5 sn içinde heartbeat gelmedi" | Sim açık mı? MAVProxy'de `output` ile 14550 çıkışını kontrol et. Menüdeki MAVProxy kısayolu da 14550'yi dinler; açıksa kapat. |
| MAVProxy'de `port must be 0-65535` ve sonra veri gelmiyor | `output add` komutunda port yanlış yazılmış; MAVProxy'nin iç döngüsü çöker. Simülasyonu kapatıp yeniden başlat. |
| Log satırları çift geliyor | 14550 çıkışı iki kez eklenmiş (`.mavinit.scr` + elle). Elle eklemeye gerek yok. |
| `Arm: DO_LAND_START set and RTL_AUTOLAND disabled` | MAVProxy'de `param set RTL_AUTOLAND 2` |
| `Arm: In landing sequence` | Normalde ARM butonu bunu kendisi temizler. Devam ederse MAVProxy'de `wp clear`. |
| Havada DISARM reddediliyor | Normal: ArduPlane'in güvenlik önlemi. Gerekirse ZORLA DISARM. |
| Kamera: "port açılamadı" | Aynı portu başka bir program dinliyor; video portunu değiştir. |
| Harita gri | İnternet bağlantısı yok (uydu görüntüleri internetten gelir). |
| Harita siyah/beyaz, terminalde GPU hataları | `QTWEBENGINE_CHROMIUM_FLAGS="--disable-gpu" python3 main.py` |
| Gazebo'da reset/pause sonrası "no link" | Gazebo reset SITL eşzamanlamasını bozar; simülasyonu kapatıp yeniden başlat. |

---

## Kaynaklar ve teşekkür

- [PySide6 / Qt for Python](https://doc.qt.io/qtforpython-6/) — arayüz, thread'ler, QSS, Qt Multimedia
- [pymavlink](https://github.com/ArduPilot/pymavlink) ve [MAVLink](https://mavlink.io/) — uçakla iletişim
- [ArduPilot](https://ardupilot.org/plane/) — ArduPlane SITL
- [Leaflet](https://leafletjs.com/) — harita; uydu görüntüleri © Esri
- [GStreamer](https://gstreamer.freedesktop.org/) — kamera görüntüsünü çözme
- [Aref Ruqaa](https://github.com/alif-type/aref-ruqaa) — hat levhasındaki yazı tipi (SIL Open Font License, `kaynaklar/ArefRuqaa-OFL.txt`)
