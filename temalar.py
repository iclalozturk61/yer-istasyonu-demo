"""Arayüz temaları.
Her tema üç şeyden oluşur:
  - "renkler": tema.qss şablonundaki $yer_tutucuların değerleri (butonlar, yazılar, kutular)
  - "arka_plan": pencerenin zemini (resim ya da düz renk) ve panellerin üstündeki örtü
  - "ufuk": yapay ufuk çerçevesinin renkleri (QSS özel çizimlere uygulanmadığı için ayrı)
İsteğe bağlı:
  - "harita": (enlem, boylam, yakınlık, başlık) — temaya geçilince haritanın gideceği yer
  - "muzik": kaynaklar/ içindeki bir ses dosyası — temaya geçilince çalar
"""
from pathlib import Path
from string import Template

from PySide6.QtGui import QColor

SABLON_DOSYASI = Path(__file__).parent / "tema.qss"
KAYNAK_KLASORU = Path(__file__).parent / "kaynaklar"
VARSAYILAN_TEMA = "geleneksel"


# ---------- Renk paletleri ----------
GELENEKSEL = {
    "metin": "#F3E6C8", "metin_soluk": "rgba(243, 230, 200, 215)", "deger": "#FFF4DA",
    "vurgu": "#E8C277", "baslik": "#E8C277", "baslik_yazi_tipi": '"DejaVu Serif", serif',
    "kenar": "rgba(212, 168, 87, 160)",
    "rozet_ust": "#8E2433", "rozet_alt": "#5E1220", "rozet_kenar": "#D4A857", "rozet_metin": "#F3E6C8",
    "giris_zemin": "rgba(20, 5, 8, 170)", "giris_kenar": "rgba(212, 168, 87, 150)", "odak": "#E8C277",
    "buton_ust": "#8E2433", "buton_alt": "#5E1220", "buton_ust_h": "#A62C3D", "buton_alt_h": "#6E1626",
    "buton_basili": "#4A0E17", "buton_metin": "#F3E6C8", "buton_kenar": "#D4A857",
    "secili_ust": "#EED08A", "secili_alt": "#C39237", "secili_metin": "#2A0A10", "secili_kenar": "#F3E6C8",
    "arm_ust": "#34497A", "arm_alt": "#1F2C4A", "arm_ust_h": "#405A93", "arm_alt_h": "#26385C",
    "arm_metin": "#F3E6C8",
    "pasif_zemin": "rgba(50, 30, 32, 170)", "pasif_metin": "rgba(243, 230, 200, 80)",
    "pasif_kenar": "rgba(212, 168, 87, 50)",
    "armed_evet": "#FF7A66", "armed_hayir": "#8FD19E",
    "durum_yok": "#BFAF9A", "durum_bekliyor": "#E8C277", "durum_bagli": "#8FD19E",
    "durum_zemin": "rgba(0, 0, 0, 90)",
    "log_zemin": "rgba(12, 4, 6, 150)", "kaydirma": "rgba(212, 168, 87, 150)",
    "acilir_zemin": "#2A0A10", "acilir_metin": "#F3E6C8", "acilir_secili": "#7B1E2B",
    "ipucu_zemin": "#F3E6C8", "ipucu_metin": "#2A0A10",
    "kilit_zemin": "rgba(0, 0, 0, 90)", "kilit_isaretli": "#FF7A66",
    "secim_zemin": "#D4A857", "secim_metin": "#2A0A10",
}

KOYU = {
    "metin": "#E6E8EC", "metin_soluk": "rgba(230, 232, 236, 170)", "deger": "#FFFFFF",
    "vurgu": "#8AB4F8", "baslik": "#E6E8EC", "baslik_yazi_tipi": '"Ubuntu", "DejaVu Sans"',
    "kenar": "rgba(255, 255, 255, 30)",
    "rozet_ust": "#3A3F4B", "rozet_alt": "#2C3039", "rozet_kenar": "rgba(255, 255, 255, 45)",
    "rozet_metin": "#E6E8EC",
    "giris_zemin": "#1E2026", "giris_kenar": "rgba(255, 255, 255, 40)", "odak": "#8AB4F8",
    "buton_ust": "#3A3F4B", "buton_alt": "#30343E", "buton_ust_h": "#454B59", "buton_alt_h": "#393E49",
    "buton_basili": "#262A32", "buton_metin": "#E6E8EC", "buton_kenar": "rgba(255, 255, 255, 45)",
    "secili_ust": "#6EA2F7", "secili_alt": "#4C86E8", "secili_metin": "#0E1420", "secili_kenar": "#A9C8FB",
    "arm_ust": "#2F5FB8", "arm_alt": "#234A92", "arm_ust_h": "#3A6DCB", "arm_alt_h": "#2A55A4",
    "arm_metin": "#FFFFFF",
    "pasif_zemin": "#2A2D34", "pasif_metin": "rgba(230, 232, 236, 70)",
    "pasif_kenar": "rgba(255, 255, 255, 18)",
    "armed_evet": "#FF7A6E", "armed_hayir": "#7DD69A",
    "durum_yok": "#9AA0AA", "durum_bekliyor": "#F2C56B", "durum_bagli": "#7DD69A",
    "durum_zemin": "rgba(0, 0, 0, 70)",
    "log_zemin": "#1B1D22", "kaydirma": "rgba(255, 255, 255, 70)",
    "acilir_zemin": "#26292F", "acilir_metin": "#E6E8EC", "acilir_secili": "#3A4F75",
    "ipucu_zemin": "#E6E8EC", "ipucu_metin": "#15171B",
    "kilit_zemin": "#1E2026", "kilit_isaretli": "#FF7A6E",
    "secim_zemin": "#4C86E8", "secim_metin": "#FFFFFF",
}

ACIK = {
    "metin": "#1E2430", "metin_soluk": "#5A6475", "deger": "#0F172A",
    "vurgu": "#2563EB", "baslik": "#1E2430", "baslik_yazi_tipi": '"Ubuntu", "DejaVu Sans"',
    "kenar": "rgba(30, 36, 48, 45)",
    "rozet_ust": "#FFFFFF", "rozet_alt": "#EEF1F6", "rozet_kenar": "rgba(30, 36, 48, 60)",
    "rozet_metin": "#1E2430",
    "giris_zemin": "#FFFFFF", "giris_kenar": "#C9CFD8", "odak": "#2563EB",
    "buton_ust": "#FFFFFF", "buton_alt": "#EEF1F5", "buton_ust_h": "#F7F9FC", "buton_alt_h": "#E6EAF0",
    "buton_basili": "#DCE1E8", "buton_metin": "#1E2430", "buton_kenar": "#C3CAD5",
    "secili_ust": "#3B82F6", "secili_alt": "#2563EB", "secili_metin": "#FFFFFF", "secili_kenar": "#1D4ED8",
    "arm_ust": "#1E3A8A", "arm_alt": "#172E6E", "arm_ust_h": "#2541A0", "arm_alt_h": "#1C367F",
    "arm_metin": "#FFFFFF",
    "pasif_zemin": "#F1F3F6", "pasif_metin": "#A4ABB7", "pasif_kenar": "#E1E5EB",
    "armed_evet": "#DC2626", "armed_hayir": "#15803D",
    "durum_yok": "#6B7280", "durum_bekliyor": "#B45309", "durum_bagli": "#15803D",
    "durum_zemin": "rgba(30, 36, 48, 18)",
    "log_zemin": "#F6F7F9", "kaydirma": "rgba(30, 36, 48, 80)",
    "acilir_zemin": "#FFFFFF", "acilir_metin": "#1E2430", "acilir_secili": "#DBEAFE",
    "ipucu_zemin": "#1E2430", "ipucu_metin": "#FFFFFF",
    "kilit_zemin": "#FFFFFF", "kilit_isaretli": "#DC2626",
    "secim_zemin": "#2563EB", "secim_metin": "#FFFFFF",
}

DENIZ = {
    "metin": "#EEF3F6", "metin_soluk": "rgba(238, 243, 246, 190)", "deger": "#FFFFFF",
    "vurgu": "#E3C9A0", "baslik": "#F4E7D2", "baslik_yazi_tipi": '"DejaVu Serif", serif',
    "kenar": "rgba(227, 201, 160, 120)",
    "rozet_ust": "#2B5674", "rozet_alt": "#1B3A52", "rozet_kenar": "#E3C9A0", "rozet_metin": "#EEF3F6",
    "giris_zemin": "rgba(6, 16, 26, 160)", "giris_kenar": "rgba(227, 201, 160, 120)", "odak": "#F4E7D2",
    "buton_ust": "#2E5B7B", "buton_alt": "#1C3D57", "buton_ust_h": "#376A8E", "buton_alt_h": "#224864",
    "buton_basili": "#132C40", "buton_metin": "#EEF3F6", "buton_kenar": "rgba(227, 201, 160, 170)",
    "secili_ust": "#F1DDBA", "secili_alt": "#CFA772", "secili_metin": "#10202E", "secili_kenar": "#FFFFFF",
    "arm_ust": "#8A5A2E", "arm_alt": "#6A4220", "arm_ust_h": "#9C6836", "arm_alt_h": "#7A4C26",
    "arm_metin": "#FFF6E8",
    "pasif_zemin": "rgba(20, 35, 48, 160)", "pasif_metin": "rgba(238, 243, 246, 80)",
    "pasif_kenar": "rgba(227, 201, 160, 45)",
    "armed_evet": "#FF8A7A", "armed_hayir": "#9BE0B0",
    "durum_yok": "#A9B7C2", "durum_bekliyor": "#F1DDBA", "durum_bagli": "#9BE0B0",
    "durum_zemin": "rgba(0, 0, 0, 80)",
    "log_zemin": "rgba(4, 12, 20, 140)", "kaydirma": "rgba(227, 201, 160, 140)",
    "acilir_zemin": "#13283A", "acilir_metin": "#EEF3F6", "acilir_secili": "#2E5B7B",
    "ipucu_zemin": "#F4E7D2", "ipucu_metin": "#10202E",
    "kilit_zemin": "rgba(0, 0, 0, 80)", "kilit_isaretli": "#FF8A7A",
    "secim_zemin": "#CFA772", "secim_metin": "#10202E",
}

TS = {
    "metin": "#F2ECE4", "metin_soluk": "rgba(242, 236, 228, 200)", "deger": "#FFFFFF",
    "vurgu": "#D9B260", "baslik": "#D9B260", "baslik_yazi_tipi": '"Ubuntu", "DejaVu Sans"',
    "kenar": "rgba(217, 178, 96, 150)",
    "rozet_ust": "#7A1E3E", "rozet_alt": "#55122A", "rozet_kenar": "#D9B260", "rozet_metin": "#F2ECE4",
    "giris_zemin": "rgba(10, 14, 28, 170)", "giris_kenar": "rgba(217, 178, 96, 140)", "odak": "#EBCB80",
    "buton_ust": "#7A1E3E", "buton_alt": "#55122A", "buton_ust_h": "#8E2749", "buton_alt_h": "#651733",
    "buton_basili": "#3E0C1F", "buton_metin": "#F2ECE4", "buton_kenar": "#D9B260",
    "secili_ust": "#EBCB80", "secili_alt": "#C49A3E", "secili_metin": "#1C0A12", "secili_kenar": "#F2ECE4",
    "arm_ust": "#3E7BB8", "arm_alt": "#2A5A8C", "arm_ust_h": "#4A8BCB", "arm_alt_h": "#326AA2",
    "arm_metin": "#FFFFFF",
    "pasif_zemin": "rgba(34, 22, 34, 170)", "pasif_metin": "rgba(242, 236, 228, 80)",
    "pasif_kenar": "rgba(217, 178, 96, 50)",
    "armed_evet": "#FF7A6E", "armed_hayir": "#8FD3F0",
    "durum_yok": "#B9AFB6", "durum_bekliyor": "#EBCB80", "durum_bagli": "#8FD3F0",
    "durum_zemin": "rgba(0, 0, 0, 90)",
    "log_zemin": "rgba(10, 8, 16, 150)", "kaydirma": "rgba(217, 178, 96, 150)",
    "acilir_zemin": "#241020", "acilir_metin": "#F2ECE4", "acilir_secili": "#7A1E3E",
    "ipucu_zemin": "#F2ECE4", "ipucu_metin": "#1C0A12",
    "kilit_zemin": "rgba(0, 0, 0, 90)", "kilit_isaretli": "#FF7A6E",
    "secim_zemin": "#D9B260", "secim_metin": "#1C0A12",
}


# ---------- Temalar (açılır listedeki sırayla) ----------
TEMALAR = {
    "koyu": {
        "ad": "Klasik koyu",
        "renkler": KOYU,
        "arka_plan": {"net": None, "bulanik": None,
                      "zemin": (QColor("#1B1D22"), QColor("#26292F")),
                      "ortu": QColor(36, 39, 46, 235),
                      "daire_kenari": QColor(255, 255, 255, 30)},
        "ufuk": (QColor("#141519"), QColor("#30343D"), QColor("#8AB4F8")),
    },
    "acik": {
        "ad": "Klasik açık",
        "renkler": ACIK,
        "arka_plan": {"net": None, "bulanik": None,
                      "zemin": (QColor("#E9EDF2"), QColor("#D8DEE7")),
                      "ortu": QColor(255, 255, 255, 230),
                      "daire_kenari": QColor(30, 36, 48, 45)},
        "ufuk": (QColor("#AEB7C4"), QColor("#E4E8EE"), QColor("#2563EB")),
    },
    "geleneksel": {
        "ad": "Geleneksel",
        "renkler": GELENEKSEL,
        "arka_plan": {"net": "arka_plan.jpg", "bulanik": "arka_plan_bulanik.jpg",
                      "zemin": (QColor("#4A0E17"), QColor("#2A0A10")),
                      "ortu": QColor(42, 11, 17, 182),
                      "daire_kenari": QColor(212, 168, 87, 160)},
        "ufuk": (QColor("#1A080C"), QColor("#461820"), QColor("#E8C277")),
        # Temaya geçince çalar (dosyayı kendin koymalısın, bkz. README)
        "muzik": "geleneksel_muzik.mp3",
        # Sol üstte "Kün fe yekûn" hat levhası
        "levha": True,
    },
    "deniz": {
        "ad": "Deniz",
        "renkler": DENIZ,
        "arka_plan": {"net": "deniz.jpg", "bulanik": "deniz_bulanik.jpg",
                      "zemin": (QColor("#1B3A52"), QColor("#0B1A26")),
                      "ortu": QColor(10, 26, 40, 175),
                      "daire_kenari": QColor(227, 201, 160, 120)},
        "ufuk": (QColor("#0B1A26"), QColor("#23415A"), QColor("#E3C9A0")),
    },
    "ts": {
        "ad": "TS",
        "renkler": TS,
        "arka_plan": {"net": "ts.jpg", "bulanik": "ts_bulanik.jpg",
                      "zemin": (QColor("#55122A"), QColor("#1C2A44")),
                      "ortu": QColor(24, 14, 26, 178),
                      "daire_kenari": QColor(217, 178, 96, 150)},
        "ufuk": (QColor("#1B0B14"), QColor("#5A1630"), QColor("#D9B260")),
        # Temaya geçince: harita Papara Park'a (Şenol Güneş Spor Kompleksi) gider, marş çalar
        "harita": (40.9987, 39.6458, 16, "Papara Park<br>Şenol Güneş Spor Kompleksi"),
        "muzik": "ts_marsi.mp3",
    },
}


def qss_olustur(tema):
    """tema.qss şablonundaki $yer_tutucuları temanın renkleriyle doldurur."""
    degerler = dict(tema["renkler"])
    # Açılır listenin ok resmi: açık temada koyu ok, diğerlerinde açık renk ok
    ok_dosyasi = "ok_koyu_renk.png" if tema is TEMALAR["acik"] else "ok_acik_renk.png"
    degerler["ok_resmi"] = (KAYNAK_KLASORU / ok_dosyasi).as_posix()
    sablon = Template(SABLON_DOSYASI.read_text(encoding="utf-8"))
    return sablon.substitute(degerler)
