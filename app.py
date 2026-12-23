import streamlit as st
import requests
import math
import json
import re
import hashlib
import unicodedata
import urllib.parse
import io
import zipfile
from decimal import Decimal, InvalidOperation
from difflib import SequenceMatcher
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
import pandas as pd

st.set_page_config(
    page_title="Spor Toto AI Pro v27.6.2 — Adaptive Historical Training",
    page_icon="🏆",
    layout="wide"
)

# --- KOMPAKT VE MODERN ARAYÜZ CSS ---
st.markdown("""
    <style>
        .block-container {
            padding-top: 2.8rem !important;
            padding-bottom: 1rem !important;
            padding-left: 1.5rem !important;
            padding-right: 1.5rem !important;
        }
        button[data-baseweb="tab"] {
            font-size: 1rem !important;
            font-weight: 700 !important;
            padding-top: 10px !important;
            padding-bottom: 10px !important;
        }
        div[data-testid="stMetric"] {
            background-color: #f8fafc;
            border: 1px solid #cbd5e1;
            padding: 8px 12px;
            border-radius: 10px;
            box-shadow: 0 1px 2px rgba(0,0,0,0.04);
        }
        div[data-testid="stMetricValue"] {
            font-size: 1.15rem !important;
            font-weight: 700 !important;
            color: #0f172a;
        }
        .step-card {
            background: #f8fafc;
            border: 1px solid #cbd5e1;
            border-left: 4px solid #2563eb;
            border-radius: 8px;
            padding: 12px 14px;
            margin-bottom: 10px;
        }
        .safe-badge {
            background: #dcfce7;
            color: #166534;
            padding: 4px 10px;
            border-radius: 999px;
            font-weight: 700;
            font-size: 0.82rem;
            display: inline-block;
        }
    </style>
""", unsafe_allow_html=True)

# --- HTML KULLANIM KILAVUZU ---
KULLANIM_KILAVUZU_HTML = "<!doctype html><html lang='tr'><head><meta charset='utf-8'><title>Spor Toto AI Pro v22.2</title><style>body{max-width:760px;margin:48px auto;font:17px/1.65 system-ui,Arial;color:#243044;padding:0 20px}h1{color:#14375b}li{margin-bottom:10px}.note{padding:12px 16px;border-left:4px solid #2563eb;background:#f5f8ff}</style></head><body><h1>SPOR TOTO AI PRO v22.2 — EXACT MINIMUM COST &amp; BANKO RISK CONTROL</h1><p>v22.2: Bağımsız Hamming sayımı, eski hedefin yeniden oluşturulması, yerel maç öncesi performans kaydı ve tarihsel rapor. Otopilot 14G/13G/12G için gerçek banko tavanı 4/3/3; sabit hedefte minimum kolon araması, ham ve filtreli kapsama ayrı raporlanır; bütçe doldurma varsayılan kapalı. Uzman modu önceki motoru kullanır. Önceki v21.4 yükseltmeleri: (1) <b>Keskin Büro Oranı Önceliği</b> (3+ Avrupa bürosu varsa kaba API tahminini karıştırmaz; bürosu eksik maçı anında alarm verir), (2) <b>Dinamik Favori-Duyarlı Tuzak &amp; Tek Maçlık Ters Favori Alarmı</b> (gerçek kırılgan tuzaklarla doğal popüler favorileri ayırır, 1 maçlık ev/deplasman kaymasını bile yakalar), (3) <b>Kolon Yoğunluğu &amp; 14+ Dengeli Otopilot Puanlama</b> (aşırı seyrek 12G yanlılığını giderir), (4) <b>Banko Korumalı Akıllı Takas</b> (ham tavan engeline takılmadan riskli bankoyu çifteye çevirir) ve (5) <b>Tutarlı Efektif Çekirdek Riski Göstergesi</b>.</p><ol><li>Sol menüde <b>🟢 Otopilot</b> modunu, API anahtarınızı ve bütçenizi belirleyin.</li><li><b>ADIM 1:</b> Bülten günlerini yükleyip resmî 15 maçı seçin ve sırayı onaylayın.</li><li><b>ADIM 2 (İsteğe Bağlı):</b> Halk yüzdesi ve İddaa oranlarını satır–maç önizlemesiyle doğrulayın; büro oranı eksik uyarısı çıkan maçlara İddaa oranı girin.</li><li><b>ADIM 3:</b> <b>🚀 TEK TIKLA 3'LÜ OTOPİLOTU BAŞLAT</b> düğmesine basın; 14/13/12 Garanti kartlarında Kolon Yoğunluğu ve Efektif Çekirdek Riskini görerek seçin.</li><li><b>ADIM 4</b>'te A01–A10 denetimli TXT/ZIP dosyalarınızı indirin.</li></ol><p class='note'><b>Önemli:</b> Kapsama, simülasyon ve sigorta hesapları tanımlı varsayımlara dayalı analiz araçlarıdır; gerçek maç sonucu veya kazanç garantisi yoktur.</p></body></html>"

# --- SESSION STATE BAŞLATMA ---
varsayilan_state = {
    "mac_listesi": [],
    "secilen_15_mac": [],
    "eslesmeyen_satirlar": [],
    "analiz_verisi": None,
    "tablo_baz_df": None,      # st.data_editor için sabit referans (zıplamayı önler)
    "tablo_df": None,          # Kullanıcının anlık düzenlediği güncel tablo
    "tablo_versiyon": 0,
    "secilen_mac_idleri": [],
    "uretilen_kuponlar": None,
    "son_uretim_ozeti": None,
    "son_param_imzasi": None,
    "son_sol_menu_imzasi": None,
    "v19_oto_sablon_raporu": None,
    "v19_oto_sablon_imzasi": None,
    "v19_sablon_koru_bir_tur": False,
    "v19_ilk_uretim_yapildi": False,
    "v19_paket_cache": {},
    "v19_exact_audit_cache": {},
    "v19_kabul_zip_cache": {},
    "canli_sonuclar": ["⏳ Bekliyor"] * 15,
    "canli_sonuclar_baz": ["⏳ Bekliyor"] * 15,
    "canli_skor_metni": ["-"] * 15,
    "kalan_kota": "Bilinmiyor",
    "sema_versiyonu": "22.2",
    "v211_ham_analiz_verisi": None,
    "v212_yedek_takip_modu": False,
    "v213_kilit_versiyon": 0,
    "v213_kilit_kalkani_aktif": True,
    "v213_saf_sonuc": None,
    "v213_delta_raporu": None,
    "v20_otopilot_aktif_ayar": None,
    "v20_otopilot_raporu": None,
    "v20_otopilot_paketler": None,
    "v20_otopilot_secili_garanti": None,
    "v20_otopilot_halk_raw": "",
    "v21_iddaa_oran_raw": "",
    "v21_iddaa_oran_mod": "Yalnızca eksik (VERİ YOK) maçları doldur",
    "v21_mac_kilitleri_map": {},
    "v171_api_proof": None,
    "v17_receipts": {},
    "v17_official_user_csv": None,
    "v17_official_hash": None
}
for anahtar, deger in varsayilan_state.items():
    if anahtar not in st.session_state:
        st.session_state[anahtar] = deger

if st.session_state.get("sema_versiyonu") != "22.2":
    st.session_state.uretilen_kuponlar = None
    st.session_state.son_uretim_ozeti = None
    st.session_state.son_param_imzasi = None
    st.session_state.son_sol_menu_imzasi = None
    st.session_state.v19_paket_cache = {}
    st.session_state.v19_exact_audit_cache = {}
    st.session_state.v19_kabul_zip_cache = {}
    # Eski sürüm tahminleri yeni güvenlik rejimine veri kaynağı olarak aktarılmaz.
    st.session_state.analiz_verisi = None
    st.session_state.tablo_df = None
    st.session_state.tablo_baz_df = None
    st.session_state.v17_receipts = {}
    st.session_state.v17_official_user_csv = None
    st.session_state.v17_official_hash = None
    st.session_state.v171_api_proof = None
    st.session_state.v20_otopilot_aktif_ayar = None
    st.session_state.v20_otopilot_raporu = None
    st.session_state.v20_otopilot_paketler = None
    st.session_state.v20_otopilot_secili_garanti = None
    st.session_state.v21_mac_kilitleri_map = {}
    st.session_state.v211_ham_analiz_verisi = None
    st.session_state.v212_yedek_takip_modu = False
    st.session_state.v213_kilit_versiyon = 0
    st.session_state.v213_kilit_kalkani_aktif = True
    st.session_state.v213_saf_sonuc = None
    st.session_state.v213_delta_raporu = None
    st.session_state.sema_versiyonu = "22.2"

DESTEKLENEN_LIGLER = {
    203: "🇹🇷 Süper Lig", 204: "🇹🇷 1. Lig", 205: "🇹🇷 Türkiye Kupası",
    39: "🏴󠁧󠁢󠁥󠁮󠁧󠁿 Premier League", 40: "🏴󠁧󠁢󠁥󠁮󠁧󠁿 Championship",
    140: "🇪🇸 La Liga", 135: "🇮🇹 Serie A", 78: "🇩🇪 Bundesliga", 61: "🇫🇷 Ligue 1",
    2: "⭐ Şampiyonlar Ligi", 3: "⭐ Avrupa Ligi", 848: "⭐ Konferans Ligi", 5: "⭐ Uluslar Ligi",
    88: "🇳🇱 Eredivisie", 94: "🇵🇹 Primeira Liga", 144: "🇧🇪 Pro League",
    103: "🇨🇭 Super League", 218: "🇦🇹 Bundesliga", 179: "🏴󠁧󠁢󠁳󠁣󠁴󠁿 Premiership",
    197: "🇬🇷 Super League", 119: "🇩🇰 Superliga", 106: "🇵🇱 Ekstraklasa",
    71: "🇧🇷 Série A", 128: "🇦🇷 Liga Prof.", 253: "🇺🇸 MLS", 307: "🇸🇦 Pro League"
}

V19_API_MAX_AGE_MINUTES = 360

# ==============================================================================
# SOL MENÜ: SİSTEM, BÜTÇE VE AKILLI TASARRUF PARAMETRELERİ
# ==============================================================================
V191_PROFILLER = {
    "🎯 Sürpriz & İkramiye Avcısı (13 Hedef • Filtreli Evren)": {
        "garanti_secimi": "13 hedef (2 hata)",
        "kapsama_evreni_modu": "📐 Filtreli & Şartlı Evren (yalnız kalan senaryolar)",
        "max_banko_aktif": True,
        "max_banko_tavani": 3,
        "surpriz_kapatma_odakli": True,
        "ikramiye_filtre_aktif": True,
        "ikramiye_max_fav": 10,
        "ikramiye_min_fav_disi": 4,
        "ikramiye_min_agir_surp": 1,
        "ikramiye_z_ust_tavan": 0.90,
        "ikramiye_populer_ele_yuzde": 15,
    },
    "⚖️ Dengeli Sendika (14 Hedef • Filtreli Evren)": {
        "garanti_secimi": "14 hedef (1 hata)",
        "kapsama_evreni_modu": "📐 Filtreli & Şartlı Evren (yalnız kalan senaryolar)",
        "max_banko_aktif": True,
        "max_banko_tavani": 4,
        "surpriz_kapatma_odakli": True,
        "ikramiye_filtre_aktif": True,
        "ikramiye_max_fav": 11,
        "ikramiye_min_fav_disi": 3,
        "ikramiye_min_agir_surp": 1,
        "ikramiye_z_ust_tavan": 1.15,
        "ikramiye_populer_ele_yuzde": 10,
    },
    "🛡️ Klasik v19.0 (15 Hedef • Kesin Şablon)": {
        "garanti_secimi": "15 hedef (tam eşleşme)",
        "kapsama_evreni_modu": "🛡️ Kesin Şablon Evreni (tam kapsama hedefi)",
        "max_banko_aktif": False,
        "max_banko_tavani": 8,
        "surpriz_kapatma_odakli": False,
        "ikramiye_filtre_aktif": False,
        "ikramiye_max_fav": 15,
        "ikramiye_min_fav_disi": 0,
        "ikramiye_min_agir_surp": 0,
        "ikramiye_z_ust_tavan": 2.25,
        "ikramiye_populer_ele_yuzde": 0,
    },
}

def _v191_profil_uygula(profil_adi=None):
    secili = profil_adi or st.session_state.get("v191_oyun_profili")
    ayar = V191_PROFILLER.get(secili)
    if not ayar:
        return
    st.session_state["v191_garanti_secimi"] = ayar["garanti_secimi"]
    st.session_state["v191_kapsama_evreni_modu"] = ayar["kapsama_evreni_modu"]
    st.session_state["v191_max_banko_aktif"] = ayar["max_banko_aktif"]
    st.session_state["v191_max_banko_tavani"] = ayar["max_banko_tavani"]
    st.session_state["v191_surpriz_kapatma_odakli"] = ayar["surpriz_kapatma_odakli"]
    st.session_state["v191_ikramiye_filtre_aktif"] = ayar["ikramiye_filtre_aktif"]
    st.session_state["v191_ikramiye_max_fav"] = ayar["ikramiye_max_fav"]
    st.session_state["v191_ikramiye_min_fav_disi"] = ayar["ikramiye_min_fav_disi"]
    st.session_state["v191_ikramiye_min_agir_surp"] = ayar["ikramiye_min_agir_surp"]
    st.session_state["v191_ikramiye_z_ust_tavan"] = ayar["ikramiye_z_ust_tavan"]
    st.session_state["v191_ikramiye_populer_ele_yuzde"] = ayar["ikramiye_populer_ele_yuzde"]

if "v191_profil_baslatildi" not in st.session_state:
    st.session_state["v191_oyun_profili"] = "🎯 Sürpriz & İkramiye Avcısı (13 Hedef • Filtreli Evren)"
    _v191_profil_uygula("🎯 Sürpriz & İkramiye Avcısı (13 Hedef • Filtreli Evren)")
    st.session_state["v191_profil_baslatildi"] = True

def _v201_paket_aktive_et(g_sec, rerun_safe=False):
    """Seçilen garanti paketini (14, 13 veya 12) tüm oturum durumuna anında uygular."""
    paketler = st.session_state.get("v20_otopilot_paketler")
    if not isinstance(paketler, dict) or g_sec not in paketler:
        return
    p = paketler[g_sec]
    st.session_state.v20_otopilot_secili_garanti = int(g_sec)
    st.session_state.v20_otopilot_aktif_ayar = dict(p["aktif_ayar"])
    st.session_state.tablo_baz_df = p["df"].copy()
    st.session_state.tablo_df = p["df"].copy()
    st.session_state.tablo_versiyon += 1
    st.session_state.uretilen_kuponlar = p["garanti"]
    st.session_state.son_uretim_ozeti = p["ozet"]
    st.session_state.son_sol_menu_imzasi = p["sol_imza"]
    st.session_state.son_param_imzasi = p["param_imza"]
    st.session_state.v19_ilk_uretim_yapildi = True
    st.session_state.v19_sablon_koru_bir_tur = True
    rep = st.session_state.get("v20_otopilot_raporu")
    if isinstance(rep, dict):
        rep["kazanan_ad"] = p["aday_ad"]
        rep["kazanan_sablon_str"] = p["sablon_str"]
        rep["neden_secildi"] = p["neden_secildi"]
        rep["aktif_garanti"] = int(g_sec)


def _v201_radio_degisti():
    sec = st.session_state.get("v201_garanti_secici_radio")
    if sec is not None:
        _v201_paket_aktive_et(int(sec))


V20_VARSAYILAN_OTOPILOT_AYAR = {
    "garanti_derecesi": 13,
    "mutlak_sablon_garantisi": False,
    "hibrit_ekonomi_modu": False,
    "ortogonal_anahtar_aktif": False,
    "kati_filtre_kilidi": True,
    "hedef_kapsama_orani": 100.0,
    "v173_opt_in": False,
    "v173_weight": 0.12,
    "strateji_modu": "⚖️ Dengeli (Log-Olasılık)",
    "benzerlik_elemesi": 1,
    "akilli_merkez": True,
    "arama_derinligi": "Dengeli",
    "log_zarf_aktif": True,
    "kademe_filtre_aktif": True,
    "homojen_bulten": False,
    "entropi_filtresi": False,
    "tuzak_koruma": True,
    "ai_filtre_modu": True,
    "grup_guvence_aktif": True,
    "otonom_grup_limiti": True,
    "ikramiye_filtre_aktif": True,
    "ikramiye_max_fav": 10,
    "ikramiye_min_fav_disi": 4,
    "ikramiye_min_agir_surp": 1,
    "ikramiye_z_ust_tavan": 0.90,
    "ikramiye_populer_ele_yuzde": 15,
    "max_banko_tavani": 3,
    "surpriz_kapatma_odakli": True,
    "risk_banko_p": 65,
    "risk_gap": 12,
    "risk_spread": 2.5,
    "g0_aktif": True,
    "g0_max_hata": 1,
    "butce_yukselt_aktif": False,
}

def _v221_restore_widgets_early(d):
    budget = float(d.get("hedef_butce_tl", 500))
    unit = float(d.get("kolon_fiyati", 10))
    if not (math.isfinite(budget) and 0 <= budget <= 500000 and math.isfinite(unit) and unit >= 1):
        raise ValueError("Yedek bütçe/fiyat sınır dışında.")
    mode = "🔧 Uzman Modu (Tüm İnce Ayarlar)" if str(d.get("calisma_modu", "")).startswith("🔧") else "🟢 Otopilot (Denetimli)"
    style = d.get("otopilot_tarz", "🎯 Yüksek İkramiye / Sürpriz (Önerilen)")
    if style not in ("🎯 Yüksek İkramiye / Sürpriz (Önerilen)", "⚖️ Dengeli Sendika (14 Hedef Öncelikli)"):
        raise ValueError("Yedek strateji tanınmıyor.")
    return {"v221_budget": budget, "v221_unit_price": unit, "v20_calisma_modu": mode,
            "v20_otopilot_tarz": style, "v21_oto_g0_toggle": bool(d.get("g0_aktif", True)),
            "v21_oto_boost_toggle": bool(d.get("butce_yukselt_aktif", False)),
            "v213_oto_kilit_kalkan_toggle": bool(d.get("kilit_kalkani_aktif", True))}

# Apply restore values before widgets are instantiated (Streamlit state rules).
_v221_pending = st.session_state.pop("v221_pending_widgets", None)
if isinstance(_v221_pending, dict):
    for _key, _val in _v221_pending.items():
        st.session_state[_key] = _val
v231_mode = st.sidebar.radio("İşlem türü", ["Normal kullanım", "Tarihsel test (yalnız analiz)", "Serbest veri denetimi (v26.0)", "Maç öncesi araştırma / arşiv (v27.0)"], key="v221_mode")
v221_historical = v231_mode == "Tarihsel test (yalnız analiz)"
v27_mode = v231_mode == "Maç öncesi araştırma / arşiv (v27.0)"
v231_audit = v231_mode == "Serbest veri denetimi (v26.0)" or v27_mode

# v22.2: Historical replay does not instantiate the normal sidebar.
# Initialize the same risk thresholds used by the normal Otopilot, without
# consulting any stale live widgets or calling the API.
if v221_historical:
    risk_banko_p = int(V20_VARSAYILAN_OTOPILOT_AYAR["risk_banko_p"])
    risk_gap = int(V20_VARSAYILAN_OTOPILOT_AYAR["risk_gap"])
    risk_spread = float(V20_VARSAYILAN_OTOPILOT_AYAR["risk_spread"])

if not v221_historical and not v231_audit:
    with st.sidebar:
        st.markdown("## 🏆 Spor Toto AI v27.6.2")
        st.caption("Sabit hedef • Minimum maliyet • Kesin banko tavanı")
        st.caption("Denetimli analiz • Canlı otomatik oynama kapalı • Kazanç garantisi yoktur")

        st.download_button(
            label="📄 Kullanım Kılavuzunu İndir (HTML)",
            data=KULLANIM_KILAVUZU_HTML.encode("utf-8"),
            file_name="Spor_Toto_AI_v22_0_Kilavuzu.html",
            mime="text/html",
            use_container_width=True
        )

        st.markdown("---")
        calisma_modu = st.radio(
            "🧭 Çalışma Modu:",
            [
                "🟢 Otopilot (Denetimli)",
                "🔧 Uzman Modu (Tüm İnce Ayarlar)"
            ],
            index=0,
            key="v20_calisma_modu",
            help="Otopilot modu: Yalnız bütçe ve tarz seçersiniz; sistem garanti derecesi, banko tavanı, tuzak koruması ve ikramiye filtresini kendi yarıştırıp en iyisini seçer. Uzman modu: Tüm v19.1 ince ayarlarını açar."
        )
        otopilot_modu = calisma_modu.startswith("🟢")

        st.markdown("---")
        st.markdown("### 1) API anahtarınızı girin")
        api_key = st.text_input("🔑 API-Football Anahtarı:", type="password")
        if api_key:
            st.caption(f"📊 Kalan Günlük API Kotası: **{st.session_state.kalan_kota}**")

        st.markdown("---")
        st.markdown("### 2) Bütçenizi belirleyin")
        kolon_fiyati = st.number_input("Kolon Birim Fiyatı (TL):", min_value=1.0, value=10.0, step=1.0, key="v221_unit_price")
        hedef_butce_tl = st.number_input(
            "Toplam Bütçem / Üst Sınır (TL):",
            min_value=0.0, max_value=500000.0, value=500.0, step=100.0, key="v221_budget",
            help="Üst sınırdır; harcama hedefi değildir. Varsayılan 500 TL."
        )
        hedef_kolon_sayisi = int(Decimal(str(hedef_butce_tl)) // Decimal(str(kolon_fiyati)))
        st.caption(f"Bu bütçeyle en fazla **{hedef_kolon_sayisi:,} adet nihai kolon** oluşturulabilir.")
        _butce_kilit_uyarisi = st.empty()

        if otopilot_modu:
            st.markdown("---")
            st.markdown("### 3) 🚀 Otopilot Hedef Tarzı")
            otopilot_tarz = st.radio(
                "Haftalık Strateji Tarzı:",
                [
                    "🎯 Yüksek İkramiye / Sürpriz (Önerilen)",
                    "⚖️ Dengeli Sendika (14 Hedef Öncelikli)"
                ],
                index=0,
                key="v20_otopilot_tarz",
                help="Yüksek İkramiye: 13 hedef + dar banko + geniş sürpriz kuşatması + ucuz kolon elemesi. Dengeli Sendika: 14 hedef öncelikli daha temkinli kapsama."
            )
            v21_g0_aktif = st.toggle(
                "🛡️ 1 Hata Toleranslı Çekirdek (G0) Kullan",
                value=True, key="v21_oto_g0_toggle",
                help="Katı bankoları tek işarette bırakmak yerine 4–5 sağlam favoriyi çifte açıp 'en fazla 1 hata' şartıyla korur; bir ağır favori patlasa bile 15 şansı yaşar."
            )
            v21_butce_yukselt = st.toggle(
                "📈 İsteğe bağlı üst kademe yoğunlaştırma (tasarrufu azaltabilir)",
                value=False, key="v21_oto_boost_toggle",
                help="Kapalıysa aynı hedefi sağlayan daha ucuz çözüm korunur. Açılırsa yalnız mevcut sabit hedef üzerinde ek kolon eklenebilir."
            )
            v213_kilit_kalkani_aktif = st.toggle(
                "🛡️ Kilit Kalkanı (Riskli Bankoları G0 Çifteye Çevir)",
                value=bool(st.session_state.get("v213_kilit_kalkani_aktif", True)),
                key="v213_oto_kilit_kalkan_toggle",
                help="Model %62 altı veya +12p halk tuzaklı bir maçı elinizle Banko kilitlediğinizde, kuponun tek maçtan patlamasını önlemek için o maçı otomatik olarak G0 Çekirdek (Oto Çifte) korumasına alır."
            )
            st.session_state.v213_kilit_kalkani_aktif = bool(v213_kilit_kalkani_aktif)
            st.caption("🛡️ Otopilot; bütçe kilidini, katı filtreyi, G0 çekirdeği, Kilit Kalkanını, 2./3. geçiş yükselticiyi, halk tuzak korumasını ve ikramiye bandını **otomatik yönetir**.")

            # Otopilot aktif ayarını session_state'den bağla (imza tutarlılığı garantisi)
            _oto_cfg = dict(V20_VARSAYILAN_OTOPILOT_AYAR)
            if isinstance(st.session_state.get("v20_otopilot_aktif_ayar"), dict):
                _oto_cfg.update(st.session_state["v20_otopilot_aktif_ayar"])
            uretim_modu = "Bütçe kontrollü"
            butce_kilidi_aktif = True
            max_kolon_limiti = hedef_kolon_sayisi
            limit_metni = f"En fazla {max_kolon_limiti:,} nihai kolon"
            butce_dinamik_modu = True
            butce_sablon_auto = False
            risk_politikasi = "butce_uyumlu"
            oyun_profili = otopilot_tarz
            garanti_derecesi = int(_oto_cfg["garanti_derecesi"])
            mutlak_sablon_garantisi = bool(_oto_cfg["mutlak_sablon_garantisi"])
            hibrit_ekonomi_modu = bool(_oto_cfg["hibrit_ekonomi_modu"])
            hedef_kapsama_orani = float(_oto_cfg["hedef_kapsama_orani"])
            arsiv_upload = None
            aninda_otomatik_hesapla = False
            strateji_modu = str(_oto_cfg["strateji_modu"])
            v173_opt_in = bool(_oto_cfg["v173_opt_in"])
            v173_weight = float(_oto_cfg["v173_weight"])
            risk_banko_p = int(_oto_cfg["risk_banko_p"])
            risk_gap = int(_oto_cfg["risk_gap"])
            risk_spread = float(_oto_cfg["risk_spread"])
            grup_guvence_aktif = bool(_oto_cfg["grup_guvence_aktif"])
            otonom_grup_limiti = bool(_oto_cfg["otonom_grup_limiti"])
            g1_manuel, g2_manuel = None, None
            ortogonal_anahtar_aktif = bool(_oto_cfg["ortogonal_anahtar_aktif"])
            akilli_merkez = bool(_oto_cfg["akilli_merkez"])
            arama_derinligi = str(_oto_cfg["arama_derinligi"])
            log_zarf_aktif = bool(_oto_cfg["log_zarf_aktif"])
            kademe_filtre_aktif = bool(_oto_cfg["kademe_filtre_aktif"])
            kati_filtre_kilidi = bool(_oto_cfg["kati_filtre_kilidi"])
            homojen_bulten = bool(_oto_cfg["homojen_bulten"])
            entropi_filtresi = bool(_oto_cfg["entropi_filtresi"])
            tuzak_koruma = bool(_oto_cfg["tuzak_koruma"])
            benzerlik_elemesi = int(_oto_cfg["benzerlik_elemesi"])
            ai_filtre_modu = bool(_oto_cfg["ai_filtre_modu"])
            max_banko_aktif = True
            max_banko_tavani = _oto_cfg["max_banko_tavani"]
            surpriz_kapatma_odakli = bool(_oto_cfg["surpriz_kapatma_odakli"])
            ikramiye_filtre_aktif = bool(_oto_cfg["ikramiye_filtre_aktif"])
            ikramiye_max_fav = int(_oto_cfg["ikramiye_max_fav"])
            ikramiye_min_fav_disi = int(_oto_cfg["ikramiye_min_fav_disi"])
            ikramiye_min_agir_surp = int(_oto_cfg["ikramiye_min_agir_surp"])
            ikramiye_z_ust_tavan = float(_oto_cfg["ikramiye_z_ust_tavan"])
            ikramiye_populer_ele_yuzde = int(_oto_cfg["ikramiye_populer_ele_yuzde"])
            range_1, range_x, range_2 = (3, 10), (1, 7), (1, 8)
            range_fav, range_plase, range_surpriz = (5, 13), (1, 8), (0, 5)
            max_ardisik_1, max_ardisik_x, max_ardisik_2 = 6, 4, 4
            banko_siniri, cifte_sans_siniri = 58, 42
        else:
            otopilot_tarz = "🎯 Yüksek İkramiye / Sürpriz (Önerilen)"
            v21_g0_aktif = False
            v21_butce_yukselt = False
            v213_kilit_kalkani_aktif = False
            butce_dinamik_modu = st.toggle(
                "🎯 Dinamik bütçe şablonu (risk uyarılı bankoya izin verir)",
                value=True, key="v19_dinamik_butce_modu",
                help="Açıksa ham şablon bütçe sınırına göre yeniden optimize edilir; modelin uyardığı bankolar da açıkça bildirilerek seçilebilir. Kapalıysa katı banko vetosu geçerlidir; örneğin 13 riskli maçta 8.192 altı ham şablon mümkün değildir."
            )
            butce_sablon_auto = st.toggle(
                "🔄 Bütçe / fiyat değişince şablonu otomatik yenile",
                value=True, key="v19_oto_sablon_senkronize",
                help="Etkin olduğunda bütçe, fiyat veya risk yaklaşımı değiştiğinde şablon yeniden kurulur; önceki hesaplanan kuponlar geçersiz sayılır."
            )
            risk_politikasi = "butce_uyumlu" if butce_dinamik_modu else "kati"
            if butce_dinamik_modu:
                st.caption("Riskli bankolar **yasaklanmaz**, teşhis alanında uyarılır. Daha temkinli seçim için kapatın.")

            st.markdown("---")
            st.markdown("### 3) 🎯 Sürpriz & İkramiye Stratejisi (Uzman)")
            oyun_profili = st.selectbox(
                "Hızlı Oyun Profili:",
                list(V191_PROFILLER.keys()),
                key="v191_oyun_profili",
                on_change=_v191_profil_uygula,
                help="Tek tıkla 13/14/15 hedef, evren tipi, banko tavanı ve ikramiye filtresini dengeler. Alttaki kontrollerden ince ayar yapabilirsiniz."
            )
            max_banko_aktif = st.toggle(
                "🧱 Banko Sayısı Tavanı (aşırı bankoyu engelle)",
                key="v191_max_banko_aktif",
                help="Otomatik şablon kurucunun 6-8 banko yığmasını engeller; kalan bütçeyi sürprizli maçları kapatmaya ayırır."
            )
            if max_banko_aktif:
                max_banko_tavani = st.slider(
                    "Maksimum Banko Adedi:",
                    0, 8,
                    key="v191_max_banko_tavani",
                    help="Öneri: 13-14 hedefte 2-4 banko. Daha az banko = sürprizli haftalarda şablonun içinde kalma şansının artması."
                )
            else:
                max_banko_tavani = None
            surpriz_kapatma_odakli = st.toggle(
                "🌪️ Sürpriz Potansiyelli Maçları Otomatik Kapat",
                key="v191_surpriz_kapatma_odakli",
                help="Entropisi, beraberlik gücü, piyasa sapması ve (varsa) halk tuzak farkı yüksek maçlara otomatik 1-X-2 önceliği verir."
            )
            ikramiye_filtre_aktif = st.toggle(
                "💎 İkramiye Bandı Filtresi (ucuz/kolay kolonları ele)",
                key="v191_ikramiye_filtre_aktif",
                help="Herkesin bildiği 0 sürprizli/aşırı favorili ucuz kolonları çöpe atar; bütçeyi para veren sürpriz bandına odaklar. Filtreli Evren'de etkilidir."
            )
            if ikramiye_filtre_aktif:
                with st.expander("💎 İkramiye Bandı İnce Ayarları", expanded=False):
                    ikramiye_max_fav = st.slider(
                        "Maks. 1. Tercih (Favori) Tavanı:", 5, 15,
                        key="v191_ikramiye_max_fav",
                        help="Örn. 10 seçilirse 11+ favorili ucuz kolonlar elenir."
                    )
                    ikramiye_min_fav_disi = st.slider(
                        "Min. Favori Dışı (Plase + Sürpriz):", 0, 10,
                        key="v191_ikramiye_min_fav_disi",
                        help="En az bu kadar maçta favori dışı sonuç gelsin."
                    )
                    ikramiye_min_agir_surp = st.slider(
                        "Min. 3. Tercih (Ağır Sürpriz):", 0, 5,
                        key="v191_ikramiye_min_agir_surp",
                        help="En az bu kadar 3. ihtimal ağır sürpriz (şablonda kapalı maç sayısı kadar uygulanır)."
                    )
                    ikramiye_z_ust_tavan = st.slider(
                        "Asimetrik Kolaylık Tavanı (Üst Z-Skoru):", 0.20, 2.25, step=0.05,
                        key="v191_ikramiye_z_ust_tavan",
                        help="Düşük değer (0.75-1.00) çok kolay/yüksek olasılıklı ucuz kolonları sert biçimde keser."
                    )
                    ikramiye_populer_ele_yuzde = st.slider(
                        "En Popüler Halk Kolonlarını Ele (%):", 0, 40, step=5,
                        key="v191_ikramiye_populer_ele_yuzde",
                        help="15 maçın halk yüzdesi girildiyse, kalabalığın en çok oynadığı en popüler üst %X kolonu çöpe atar."
                    )
            else:
                ikramiye_max_fav = 15
                ikramiye_min_fav_disi = 0
                ikramiye_min_agir_surp = 0
                ikramiye_z_ust_tavan = 2.25
                ikramiye_populer_ele_yuzde = 0

            with st.expander("⚙️ GELİŞMİŞ AYARLAR — isteğe bağlı", expanded=False):
                st.markdown("### 🔬 Gelişmiş / bütçesiz analiz modu")
                _butcesiz_mod_izin = st.toggle(
                    "⚠️ Bütçesiz analiz modlarını ayrıca aç (normalde KAPALI)",
                    value=False, key="v19_kolay_butcesiz_analiz_izin",
                    help="Yalnız teorik kıyaslama içindir. Açıp bütçesiz analiz seçerseniz bütçeniz artık üretimi sınırlamaz; kabul/TXT paketleri yine bütçe denetimi uygular."
                )
                if _butcesiz_mod_izin:
                    uretim_modu = st.radio(
                        "Deneysel üretim / inceleme modu",
                        ["Bütçe kontrollü", "Matematiksel minimum (analiz)", "12–15 karşılaştırma (analiz)"],
                        index=0, key="v19_kolay_uretim_modu_ileri",
                        help="Matematiksel minimum ve 12–15 karşılaştırma, belirlenen bütçeden bağımsız analiz yapar."
                    )
                else:
                    uretim_modu = "Bütçe kontrollü"
                butce_kilidi_aktif = (uretim_modu == "Bütçe kontrollü")
                max_kolon_limiti = hedef_kolon_sayisi if butce_kilidi_aktif else None
                limit_metni = (f"En fazla {max_kolon_limiti:,} nihai kolon"
                               if max_kolon_limiti is not None else "BÜTÇESİZ analiz — tutar üst sınır değildir")

                st.markdown("---")
                st.markdown("### 🎯 1. Senaryo Kapsama & Ekonomik Daraltma Motoru")
                garanti_secimi = st.selectbox(
                    "Senaryo içi isabet / kapsama hedefi:",
                    [
                        "15 hedef (tam eşleşme)",
                        "14 hedef (1 hata)",
                        "13 hedef (2 hata)",
                        "12 hedef (3 hata)"
                    ],
                    key="v191_garanti_secimi"
                )
                garanti_derecesi = int(garanti_secimi.split()[0])

                kapsama_evreni_modu = st.radio(
                    "🔒 Senaryo Kapsama Evreni:",
                    [
                        "🛡️ Kesin Şablon Evreni (tam kapsama hedefi)",
                        "🧬 Hibrit Ekonomi (G2 koşullu evren)",
                        "📐 Filtreli & Şartlı Evren (yalnız kalan senaryolar)"
                    ],
                    key="v191_kapsama_evreni_modu",
                    help="Kesin şablon: ham senaryolar. Hibrit: yalnız G2 koşullu evren. Filtreli: kalan senaryolar (İkramiye Bandı ve tüm filtreler burada aktiftir)."
                )
                mutlak_sablon_garantisi = ("Kesin Şablon" in kapsama_evreni_modu)
                hibrit_ekonomi_modu = ("Hibrit Ekonomi" in kapsama_evreni_modu)

                if garanti_derecesi == 15 and mutlak_sablon_garantisi:
                    hedef_kapsama_orani = 100.0
                    st.caption("🛡️ **15/15 Şablon Kapsama Koruması:** Kesin Şablon modunda kapsama oranı otomatik olarak **%100 Tam Kapsama**'ya kilitlenmiştir.")
                else:
                    tasarruf_profili = st.select_slider(
                        "🌱 Akıllı Tasarruf Modu (Kapsama Oranı):",
                        options=[
                            "🔥 %85 koşullu olasılık kütlesi hedefi",
                            "⚖️ %93 koşullu olasılık kütlesi hedefi",
                            "🛡️ Tam Kapsama (%100 hedef)"
                        ],
                        value="🛡️ Tam Kapsama (%100 hedef)",
                        help="%85/%93: model altında koşullu olasılık kütlesi. %100: evrendeki tüm senaryolar. Bütçe hedefi engelleyebilir."
                    )
                    if "85" in tasarruf_profili:
                        hedef_kapsama_orani = 85.0
                    elif "93" in tasarruf_profili:
                        hedef_kapsama_orani = 93.0
                    else:
                        hedef_kapsama_orani = 100.0

                arsiv_upload = st.file_uploader("İsteğe bağlı geçmiş maç arşivi (CSV)", type=["csv"], key="history14", help="date,home,away,hg,ag; yalnız tamamlanmış maçlar, takım adları API ile aynı olmalıdır.")
                st.caption("Kolon fiyatı ve oynanma oranları otomatik doğrulanmaz. Arşiv yoksa piyasa/API; arşiv varsa DC/Elo deneysel model.")

                aninda_otomatik_hesapla = st.toggle(
                    "⚡ Tablo & Menü Değişikliklerinde Anında Senkronize Et (<= 4.000 Ham Kolon)",
                    value=False
                )

                st.markdown("---")
                st.markdown("### 🧠 2. Sendika & Çift Kademeli Şart Motoru")
                strateji_modu = st.radio(
                    "Yapay Zeka Oyun Stili:",
                    [
                        "⚖️ Dengeli (Log-Olasılık)",
                        "🛡️ Favori Ağırlıklı (model senaryosu)",
                        "🔍 Belirsizlik incelemesi (sıkı banko eşiği)"
                    ]
                )

                st.caption("v20.0: Halk oranları model olasılığından AYRIDIR. Tablodan doğrudan 15 maç girerek veya CSV yükleyerek etkinleştirebilirsiniz.")
                v173_opt_in = st.checkbox("🔍 Anti-Public deneysel puanlamayı etkinleştir (15 maç tablo girişi veya CSV)",value=False,key='v173_enable')
                v173_weight = st.slider('Kalabalıktan ayrışma puanı ağırlığı (deneysel)',0.00,0.25,0.12,0.01,key='v173_weight')
                risk_banko_p = st.slider("Banko inceleme eşiği (%)", 40, 90, 65, key="banko16_p")
                risk_gap = st.slider("Halk-model tuzak farkı uyarısı (puan)", 5, 30, 12, key="banko16_gap")
                risk_spread = st.slider("Piyasa sapması uyarısı (puan)", 1.0, 10.0, 2.5, 0.5, key="banko16_spread")

                grup_guvence_aktif = st.toggle("🌟 Çift Kademeli Güvence (G1 & G2) Filtresi", value=True)
                if grup_guvence_aktif:
                    otonom_grup_limiti = st.checkbox("🤖 G1/G2 Sınırlarını Otomatik Ölçekle", value=True)
                    if not otonom_grup_limiti:
                        g1_manuel = st.slider("🌟 G1 (Ağır Favoriler) Min-Maks Sürpriz:", 0, 10, (0, 3))
                        g2_manuel = st.slider("🔥 G2 (Plase/Ortada) Min-Maks Sürpriz:", 0, 12, (0, 5))
                    else:
                        g1_manuel, g2_manuel = None, None
                else:
                    otonom_grup_limiti = False
                    g1_manuel, g2_manuel = (0, 15), (0, 15)

                st.markdown("---")
                st.markdown("### 🔬 3. Matematiksel Optimizasyon ve Yapısal Filtreler")
                ortogonal_anahtar_aktif = st.toggle("🔑 Karma örtme (GF(2)/GF(3)) + kaynak sınırlı yedek", value=True)
                akilli_merkez = st.toggle("🧮 MILP (küçük evren) + karma örtme / yerel arama", value=True)
                arama_derinligi = st.radio("Matematiksel arama profili", ["Dengeli", "Derin"], index=0)
                log_zarf_aktif = st.toggle("📐 Normalize Shannon Log-Olasılık (Altın Koridor) Zarfı", value=True)
                kademe_filtre_aktif = st.toggle("📊 3 Kademeli (Favori/Plase/Sürpriz) Bütçesi", value=True)
                kati_filtre_kilidi = st.toggle("🔒 Katı Filtre Kilidi (esnetme yok)", value=True)
                homojen_bulten = st.toggle("⚖️ Alt/Üst Bülten Homojenlik Filtresi", value=False)
                entropi_filtresi = st.toggle("🌀 Yapay/Simetrik Dizilim Elemesi", value=False)
                tuzak_koruma = st.toggle("🚨 Kırılgan Halk Tuzaklarını & Kararsızları Çifteye Al", value=True)

                if garanti_derecesi == 15:
                    benzerlik_elemesi = 1
                    st.caption("🔒 15 hedefinde Hamming alt sınırı 1; gerçek sonuç için garanti değildir.")
                else:
                    benzerlik_elemesi = st.select_slider(
                        "🔍 Kuponlar Arası Min. Farklı Maç (Hamming):",
                        options=[1, 2, 3, 4],
                        value=1
                    )

                ai_filtre_modu = st.toggle("🤖 Şablon-Duyarlı Otonom İstatistik Sınırları", value=True)

                range_1, range_x, range_2 = (3, 10), (1, 7), (1, 8)
                range_fav, range_plase, range_surpriz = (5, 13), (1, 8), (0, 5)
                max_ardisik_1, max_ardisik_x, max_ardisik_2 = 6, 4, 4
                banko_siniri, cifte_sans_siniri = 58, 42

                if not ai_filtre_modu:
                    with st.expander("⚙️ Manuel Filtre Ayarları", expanded=True):
                        range_1 = st.slider("Ev Sahibi (1) Adedi", 0, 15, (3, 10))
                        range_x = st.slider("Beraberlik (X) Adedi", 0, 15, (1, 7))
                        range_2 = st.slider("Deplasman (2) Adedi", 0, 15, (1, 8))
                        range_fav = st.slider("1. Tercih (Favori) Adedi", 0, 15, (5, 13))
                        range_plase = st.slider("2. Tercih (Plase) Adedi", 0, 15, (1, 8))
                        range_surpriz = st.slider("3. Tercih (Ağır Sürpriz) Adedi", 0, 10, (0, 5))
                        max_ardisik_1 = st.slider("Üst Üste Maks. '1'", 2, 15, 6)
                        max_ardisik_x = st.slider("Üst Üste Maks. 'X'", 2, 15, 4)
                        max_ardisik_2 = st.slider("Üst Üste Maks. '2'", 2, 15, 4)
                        banko_siniri = st.number_input("Banko Sınırı (%)", 35, 95, 58)
                        cifte_sans_siniri = st.number_input("Çifte Şans Sınırı (%)", 30, 80, 42)

        if butce_kilidi_aktif:
            _butce_kilit_uyarisi.success(
                f"🔒 BÜTÇE KİLİDİ AÇIK: Üretim üst sınırı **{hedef_butce_tl:,.0f} TL** / "
                f"**{hedef_kolon_sayisi:,} kolon**."
            )
        else:
            _butce_kilit_uyarisi.error(
                "🚨 BÜTÇESİZ ANALİZ AÇIK! Girdiğiniz tutar şu an bir üretim limiti değildir. "
                "Bütçe koruması için gelişmiş ayarlardaki analiz iznini kapatın."
            )

        with st.expander("💾 Oturumu kaydet / geri yükle (v22.2 Tam Yedek)", expanded=False):
            st.markdown("---")
            st.markdown("### 💾 4. Haftalık Bülten & Otopilot Tam Yedeği")
            if st.session_state.analiz_verisi is not None:
                _ser_paketler = None
                _ham_pk = st.session_state.get("v20_otopilot_paketler")
                if isinstance(_ham_pk, dict):
                    _ser_paketler = {}
                    for _gk, _pv in _ham_pk.items():
                        _p_copy = dict(_pv)
                        if isinstance(_p_copy.get("df"), pd.DataFrame):
                            _p_copy["df"] = _p_copy["df"].to_dict(orient="records")
                        if isinstance(_p_copy.get("garanti"), np.ndarray):
                            _p_copy["garanti"] = _p_copy["garanti"].tolist()
                        _ser_paketler[str(_gk)] = _p_copy
                yedek_paket = {
                    "versiyon": "22.2",
                    "uygulama_versiyonu": "27.1",
                    "uretim_motoru_versiyonu": "22.2",
                    "arastirma_protokolu": "27.0-shadow",
                    "kayit_zamani_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                    "hedef_butce_tl": float(hedef_butce_tl),
                    "kolon_fiyati": float(kolon_fiyati),
                    "calisma_modu": str(calisma_modu),
                    "otopilot_tarz": str(otopilot_tarz),
                    "g0_aktif": bool(v21_g0_aktif),
                    "butce_yukselt_aktif": bool(v21_butce_yukselt),
                    "kilit_kalkani_aktif": bool(v213_kilit_kalkani_aktif),
                    "secilen_15_mac": st.session_state.secilen_15_mac,
                    "secilen_mac_idleri": st.session_state.secilen_mac_idleri,
                    "analiz_verisi": st.session_state.analiz_verisi,
                    "v211_ham_analiz_verisi": st.session_state.get("v211_ham_analiz_verisi"),
                    "tablo_df": st.session_state.tablo_df.to_dict(orient="records") if st.session_state.tablo_df is not None else None,
                    "uretilen_kuponlar": st.session_state.uretilen_kuponlar.tolist() if st.session_state.uretilen_kuponlar is not None else None,
                    "son_uretim_ozeti": st.session_state.son_uretim_ozeti,
                    "son_param_imzasi": st.session_state.son_param_imzasi,
                    "son_sol_menu_imzasi": st.session_state.son_sol_menu_imzasi,
                    "v20_otopilot_aktif_ayar": st.session_state.get("v20_otopilot_aktif_ayar"),
                    "v20_otopilot_raporu": st.session_state.get("v20_otopilot_raporu"),
                    "v20_otopilot_secili_garanti": st.session_state.get("v20_otopilot_secili_garanti"),
                    "v20_otopilot_paketler": _ser_paketler,
                    "v20_otopilot_halk_raw": st.session_state.get("v20_otopilot_halk_raw", ""),
                    "v21_iddaa_oran_raw": st.session_state.get("v21_iddaa_oran_raw", ""),
                    "v21_iddaa_oran_mod": st.session_state.get("v21_iddaa_oran_mod", "Yalnızca eksik (VERİ YOK) maçları doldur"),
                    "v21_mac_kilitleri_map": {str(k): str(v) for k, v in (st.session_state.get("v21_mac_kilitleri_map") or {}).items()},
                    "canli_sonuclar": st.session_state.canli_sonuclar,
                    "canli_skor_metni": st.session_state.canli_skor_metni,
                }
                st.download_button(
                    "📥 Haftalık Oturumu Kaydet (.JSON)",
                    data=json.dumps(
                        yedek_paket,
                        ensure_ascii=False,
                        indent=2,
                        default=lambda x: int(x) if isinstance(x, np.integer) else (float(x) if isinstance(x, np.floating) else str(x))
                    ).encode("utf-8"),
                    file_name=f"spor_toto_v27_3_oturum_{datetime.now().strftime('%Y%m%d_%H%M')}.json",
                    mime="application/json",
                    use_container_width=True
                )

            if st.session_state.get('v172_restore_notice'):
                st.info(st.session_state.v172_restore_notice)
            yuklenen_oturum = st.file_uploader("📂 Kayıtlı Oturumu Yükle (.JSON — v22.2 / v22.1.1 / v22.1 / v22.0 / v21.4 / v21.3 / v21.2 / v19.0 uyumlu):", type=["json"])
            if yuklenen_oturum is not None:
                if st.button("♻️ Oturumu Geri Yükle", use_container_width=True):
                    try:
                        veri_json = json.loads(yuklenen_oturum.getvalue().decode("utf-8"))
                        ids = [int(x) for x in (veri_json.get('secilen_mac_idleri') or [])]
                        av = veri_json.get('analiz_verisi') or []
                        if len(ids) != 15 or len(set(ids)) != 15 or len(av) != 15 or set(ids) != {int(v['id']) for v in av}:
                            raise ValueError('Bülten kimlikleri geçersiz.')
                        _v221_restore_widgets_early(veri_json)  # validate before mutating session
                        kupon_arr = None
                        if veri_json.get('uretilen_kuponlar'):
                            arr = np.asarray(veri_json['uretilen_kuponlar'])
                            if arr.ndim != 2 or arr.shape[1] != 15 or not np.isin(arr, ['1', 'X', '2']).all():
                                raise ValueError('Geçersiz kolon kaydı')
                            kupon_arr = arr

                        st.session_state.tablo_df = None
                        st.session_state.tablo_baz_df = None
                        st.session_state.secilen_mac_idleri = ids
                        yeniden_secim = veri_json.get('secilen_15_mac')
                        if isinstance(yeniden_secim, list) and len(yeniden_secim) == 15:
                            if [int(x['id']) for x in yeniden_secim] != ids or any(
                                not all(str(x.get(k, '')).strip() for k in ('ev', 'dep', 'tarih', 'saat')) for x in yeniden_secim
                            ):
                                raise ValueError('Yedek 15 maç ayrıntıları eksik veya sırası farklı.')
                            restored = []
                            for m in yeniden_secim:
                                mm = dict(m)
                                mm['karsilasma'] = f"{mm['ev']} - {mm['dep']}"
                                mm['label'] = mm.get('label') or mm['karsilasma']
                                restored.append(mm)
                            st.session_state.secilen_15_mac = restored
                            st.session_state.mac_listesi = list(restored)
                            st.session_state["bulten_onay14"] = True
                        else:
                            in_session = st.session_state.get('secilen_15_mac', [])
                            if len(in_session) != 15 or [int(m['id']) for m in in_session] != ids:
                                st.session_state.secilen_15_mac = []
                                st.session_state.mac_listesi = []
                        st.session_state.v171_api_proof = None
                        st.session_state.analiz_verisi = av
                        ham_av = veri_json.get("v211_ham_analiz_verisi")
                        st.session_state.v211_ham_analiz_verisi = ham_av if (isinstance(ham_av, list) and len(ham_av) == 15) else [dict(v) for v in av]

                        yuklenen_df = None
                        if veri_json.get("tablo_df"):
                            yuklenen_df = pd.DataFrame(veri_json["tablo_df"])
                            for _hc_r in ("Halk 1 (%)", "Halk X (%)", "Halk 2 (%)"):
                                if _hc_r not in yuklenen_df.columns:
                                    yuklenen_df[_hc_r] = np.nan
                            st.session_state.tablo_baz_df = yuklenen_df.copy()
                            st.session_state.tablo_df = yuklenen_df.copy()
                            st.session_state.tablo_versiyon += 1
                            st.session_state.v19_sablon_koru_bir_tur = True

                        # Halk metni & Kilit haritası (v21.2'den doğrudan, eski v19.0 yedeklerinden tablo_df üzerinden kurtarılır)
                        _halk_raw_rec = veri_json.get("v20_otopilot_halk_raw")
                        if not _halk_raw_rec and yuklenen_df is not None and all(c in yuklenen_df.columns for c in ("Halk 1 (%)", "Halk X (%)", "Halk 2 (%)")):
                            _sdf_h = yuklenen_df.sort_values("Sıra", kind="stable") if "Sıra" in yuklenen_df.columns else yuklenen_df
                            _h_lines = []
                            for _, _hr in _sdf_h.iterrows():
                                if pd.notna(_hr["Halk 1 (%)"]) and pd.notna(_hr["Halk X (%)"]) and pd.notna(_hr["Halk 2 (%)"]):
                                    _h_lines.append(f"{float(_hr['Halk 1 (%)']):g} {float(_hr['Halk X (%)']):g} {float(_hr['Halk 2 (%)']):g}")
                            if len(_h_lines) == 15:
                                _halk_raw_rec = "\n".join(_h_lines)
                        st.session_state.v20_otopilot_halk_raw = str(_halk_raw_rec or "")
                        st.session_state.v21_iddaa_oran_raw = str(veri_json.get("v21_iddaa_oran_raw") or "")
                        if veri_json.get("v21_iddaa_oran_mod"):
                            st.session_state.v21_iddaa_oran_mod = str(veri_json["v21_iddaa_oran_mod"])

                        _kilit_rec = {}
                        if isinstance(veri_json.get("v21_mac_kilitleri_map"), dict):
                            for _kk, _kv in veri_json["v21_mac_kilitleri_map"].items():
                                try:
                                    _kilit_rec[int(_kk)] = str(_kv)
                                except (ValueError, TypeError):
                                    pass
                        elif yuklenen_df is not None and "Analiz" in yuklenen_df.columns and "ID" in yuklenen_df.columns:
                            _ter_map = {
                                "1": "🔒 Banko 1", "X": "🔒 Banko X", "2": "🔒 Banko 2",
                                "1-X": "✌️ Çifte 1-X", "1-2": "✌️ Çifte 1-2", "X-2": "✌️ Çifte X-2",
                                "1-X-2": "🛡️ Kapalı (1-X-2)",
                            }
                            for _, _kr in yuklenen_df.iterrows():
                                _an_s = str(_kr.get("Analiz", ""))
                                if "🔒 KİLİTLİ (" in _an_s:
                                    _kod = _an_s.split("🔒 KİLİTLİ (", 1)[1].split(")", 1)[0].strip()
                                    if _kod in _ter_map:
                                        _kilit_rec[int(_kr["ID"])] = _ter_map[_kod]
                        st.session_state.v21_mac_kilitleri_map = _kilit_rec
                        st.session_state.v213_kilit_versiyon = int(st.session_state.get("v213_kilit_versiyon", 0)) + 1
                        if "kilit_kalkani_aktif" in veri_json:
                            st.session_state.v213_kilit_kalkani_aktif = bool(veri_json["kilit_kalkani_aktif"])
                        st.session_state.v213_saf_sonuc = None
                        st.session_state.v213_delta_raporu = None

                        # v21.2 Otopilot paketlerini ve oynanan kuponları (canlı takip için) koruyarak geri yükle
                        _rest_pk = None
                        if isinstance(veri_json.get("v20_otopilot_paketler"), dict):
                            _rest_pk = {}
                            for _gk, _pv in veri_json["v20_otopilot_paketler"].items():
                                _pc = dict(_pv)
                                if isinstance(_pc.get("df"), list):
                                    _pc["df"] = pd.DataFrame(_pc["df"])
                                if isinstance(_pc.get("garanti"), list):
                                    _pc["garanti"] = np.asarray(_pc["garanti"])
                                _rest_pk[int(_gk)] = _pc
                        st.session_state.v20_otopilot_paketler = _rest_pk
                        st.session_state.v20_otopilot_raporu = veri_json.get("v20_otopilot_raporu")
                        st.session_state.v20_otopilot_aktif_ayar = veri_json.get("v20_otopilot_aktif_ayar")
                        _sec_g_rec = veri_json.get("v20_otopilot_secili_garanti")
                        st.session_state.v20_otopilot_secili_garanti = int(_sec_g_rec) if _sec_g_rec is not None else None
                        if _sec_g_rec is not None:
                            st.session_state["v201_garanti_secici_radio"] = int(_sec_g_rec)

                        st.session_state.uretilen_kuponlar = kupon_arr
                        st.session_state.son_uretim_ozeti = veri_json.get("son_uretim_ozeti") if kupon_arr is not None else None
                        st.session_state.v212_yedek_takip_modu = bool(kupon_arr is not None)
                        st.session_state.canli_sonuclar = list(veri_json.get("canli_sonuclar", ["⏳ Bekliyor"] * 15))
                        st.session_state.canli_sonuclar_baz = list(st.session_state.canli_sonuclar)
                        st.session_state.canli_skor_metni = list(veri_json.get("canli_skor_metni", ["-"] * 15))
                        st.session_state["skor_revision14"] = st.session_state.get("skor_revision14", 0) + 1
                        st.session_state.son_param_imzasi = veri_json.get("son_param_imzasi")
                        st.session_state.son_sol_menu_imzasi = veri_json.get("son_sol_menu_imzasi")
                        st.session_state.v19_ilk_uretim_yapildi = True
                        _kupon_not = (
                            f"{len(kupon_arr):,} oynanan kolon 3. sekmede (Sonuç Takibi) anında takip edilmeye hazır!"
                            if kupon_arr is not None else
                            "Kupon üretmek için Otopilotu Başlat / KAPSAMA HESAPLA düğmesine basın."
                        )
                        st.session_state.v172_restore_notice = (
                            f"♻️ Oturum yedekten geri yüklendi ({len(_kilit_rec)} kilitli maç"
                            + (", 15 halk yüzdesi" if st.session_state.v20_otopilot_halk_raw else "")
                            + f"). {_kupon_not} Yeni denetimli ZIP/TXT dışa aktarımı için taze analiz önerilir."
                        )
                        # Restore saved inputs on next rerun, not after widget creation.
                        st.session_state["v221_pending_widgets"] = _v221_restore_widgets_early(veri_json)
                        st.toast(f"✅ Oturum geri yüklendi! {_kupon_not}")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Yedek dosyası okunamadı: {e}")


# ==============================================================================
# API, DIXON-COLES / SHIN KALİBRASYONU VE PİYASA KARARSIZLIĞI MOTORU
# ==============================================================================
def api_istegi_at(url, api_key, timeout=8, return_quota=False):
    headers = {"x-apisports-key": api_key}
    res = requests.get(url, headers=headers, timeout=timeout)
    res.raise_for_status()
    kalan = res.headers.get("x-ratelimit-requests-remaining")
    payload = res.json()
    if payload.get("errors"):
        raise RuntimeError(f"API hatası: {payload['errors']}")
    if return_quota:
        return payload, kalan
    if kalan is not None:
        st.session_state.kalan_kota = kalan
    return payload


@st.cache_data(ttl=600, show_spinner=False)
def gunluk_bulten_cek_cacheli(tarih_str, api_key, sadece_toto_ligleri=True, sadece_baslamamis=True):
    url = f"https://v3.football.api-sports.io/fixtures?date={tarih_str}&timezone=Europe/Istanbul"
    gunun_maclari = []
    kalan_kota = None
    try:
        data, kalan_kota = api_istegi_at(url, api_key, timeout=10, return_quota=True)
        for item in data.get("response", []):
            lig_id = item["league"]["id"]
            if sadece_toto_ligleri and lig_id not in DESTEKLENEN_LIGLER:
                continue
            durum = str((item.get("fixture", {}).get("status") or {}).get("short") or "NS").strip().upper()
            if sadece_baslamamis and durum not in ("NS", "TBD"):
                continue
            f_id = item["fixture"]["id"]
            ev = item["teams"]["home"]["name"]
            dep = item["teams"]["away"]["name"]
            # API yanıtındaki TZ offsetini koruyarak Türkiye saatine dönüştür.
            api_tarihi = datetime.fromisoformat(item["fixture"]["date"].replace("Z", "+00:00"))
            if api_tarihi.tzinfo is None:
                api_tarihi = api_tarihi.replace(tzinfo=ZoneInfo("Europe/Istanbul"))
            saat = api_tarihi.astimezone(ZoneInfo("Europe/Istanbul")).strftime("%H:%M")
            lig_etiket = DESTEKLENEN_LIGLER.get(lig_id, f"{item['league']['country']} - {item['league']['name']}")
            durum_onek = f"⚠️ [{durum}] " if durum not in ("NS", "TBD") else ""
            gunun_maclari.append({
                "id": f_id,
                "lig_id": lig_id,
                "lig": lig_etiket,
                "tarih": tarih_str,
                "saat": saat,
                "durum": durum,
                "ev": ev,
                "dep": dep,
                "karsilasma": f"{ev} - {dep}",
                "label": f"{durum_onek}[{lig_etiket}] {ev} - {dep} ({tarih_str} {saat})"
            })
    except Exception as exc:
        # Hata durumunda boş sonucu önbelleğe alma.
        raise RuntimeError(f"{tarih_str}: {exc}") from exc
    return gunun_maclari, kalan_kota


def tarih_araligi_maclarini_getir(bas_tarih, bit_tarih, api_key, sadece_toto_ligleri=True, sadece_baslamamis=True):
    gun_sayisi = (bit_tarih - bas_tarih).days + 1
    if not 1 <= gun_sayisi <= 14:
        raise ValueError("Bülten taraması 1–14 gün aralığında olmalıdır (API kotası koruması).")
    tum_maclar, hatalar = [], []
    progress = st.progress(0, text="Bülten günleri taranıyor (Önbellek destekli)...")
    try:
        for i in range(gun_sayisi):
            g_str = (bas_tarih + timedelta(days=i)).strftime("%Y-%m-%d")
            try:
                gun_mac, son_kota = gunluk_bulten_cek_cacheli(g_str, api_key, sadece_toto_ligleri, sadece_baslamamis)
                tum_maclar.extend(gun_mac)
                if son_kota is not None:
                    st.session_state.kalan_kota = son_kota
            except (requests.RequestException, RuntimeError, ValueError) as exc:
                hatalar.append(str(exc))
            progress.progress((i + 1) / gun_sayisi)
    finally:
        progress.empty()
    if hatalar:
        st.warning(f"{len(hatalar)} günün verisi alınamadı. Eksik bülten olabilir: " + " | ".join(hatalar[:3]))
    # Aynı fikstür birden fazla kaynaktan/kayıttan gelirse ID bazında tekilleştir.
    tekil = {int(m["id"]): m for m in tum_maclar}
    sirali = list(tekil.values())
    sirali.sort(key=lambda x: (0 if x["lig_id"] in [203, 204] else 1, x["tarih"], x["saat"], x["id"]))
    return sirali


def olasilik_yumusat(p1, px_val, p2):
    p1, px_val, p2 = max(1.0, float(p1)), max(1.0, float(px_val)), max(1.0, float(p2))
    toplam = p1 + px_val + p2
    y1 = int(round(p1 * 100.0 / toplam))
    yx = int(round(px_val * 100.0 / toplam))
    y2 = max(1, 100 - y1 - yx)
    fark = 100 - (y1 + yx + y2)
    if fark != 0:
        if y1 >= y2 and y1 >= yx:
            y1 += fark
        elif y2 >= y1 and y2 >= yx:
            y2 += fark
        else:
            yx += fark
    return y1, yx, y2


def marj_arindir(odd_1, odd_x, odd_2):
    odds=np.array([odd_1,odd_x,odd_2],float)
    if not np.isfinite(odds).all() or np.any(odds<=1): raise ValueError('Geçersiz oran')
    inv=1/odds
    return 100*inv/inv.sum()


def _model_birlestir(market, api, model=None, bureau=0, spread=0.):
    # v21.4: 3+ Avrupa bürosu varsa keskin piyasa medyanı kaba API-Football /predictions ile sulandırılmaz.
    src=[]; w=[]; etiketler=[]
    buro_n = int(bureau or 0)
    if market is not None:
        m_w = max(0.65, min(0.92, 0.72 + 0.025 * buro_n - 0.015 * float(spread or 0.0)))
        src.append(np.asarray(market, float)); w.append(m_w); etiketler.append("Piyasa")
        # Yalnız 1-2 büro varsa küçük dengeleyici olarak API tahminini %8 ekle; 3+ büroda saf piyasa kullan.
        if api is not None and buro_n < 3:
            src.append(np.asarray(api, float)); w.append(0.08); etiketler.append("API (Az Büro)")
        if model is not None:
            src.append(np.asarray(model, float)); w.append(0.20); etiketler.append("DC/Elo")
    else:
        if api is not None:
            src.append(np.asarray(api, float)); w.append(0.75); etiketler.append("API Tahmini (Büro Oranı Eksik!)")
        if model is not None:
            src.append(np.asarray(model, float)); w.append(0.25); etiketler.append("DC/Elo")
    if not w:
        return np.array([38., 30., 32.]), "VERİ YOK / varsayım"
    p = np.average([x / x.sum() for x in src], axis=0, weights=w) * 100.0
    return p, " + ".join(etiketler)


def _dc_elo_tahmin(arsiv, home, away, cutoff):
    # Arşiv yalnızca maç öncesinde bitmiş kayıtları içermelidir.
    from scipy.optimize import minimize
    from scipy.stats import poisson
    end=pd.to_datetime(cutoff,utc=True)
    df=arsiv[arsiv['date']<end].sort_values('date').tail(2500).copy()
    names=sorted(set(df.home)|set(df.away)); idx={t:i for i,t in enumerate(names)}
    if len(df)<80 or home not in idx or away not in idx or len(names)>180: return None
    if min(sum((df.home==t)|(df.away==t)) for t in [home,away])<5: return None
    h=df.home.map(idx).to_numpy(); a=df.away.map(idx).to_numpy(); hg=df.hg.to_numpy(int); ag=df.ag.to_numpy(int); n=len(names)
    weight=np.exp(-np.log(2)*(end-df.date).dt.total_seconds().to_numpy()/86400/180)
    def unpack(z):
        return z[0],z[1],z[2],z[3:3+n],z[3+n:]
    def obj(z):
        base,adv,rho,attack,defense=unpack(z)
        lh=np.exp(np.clip(base+adv+attack[h]+defense[a],-3,3)); la=np.exp(np.clip(base+attack[a]+defense[h],-3,3))
        tau=np.ones(len(h)); m=(hg==0)&(ag==0);tau[m]=1-lh[m]*la[m]*rho
        m=(hg==0)&(ag==1);tau[m]=1+lh[m]*rho
        m=(hg==1)&(ag==0);tau[m]=1+la[m]*rho
        m=(hg==1)&(ag==1);tau[m]=1-rho
        if np.any(tau<=0): return 1e8+1e6*np.sum(np.minimum(tau,0)**2)
        ll=hg*np.log(lh)-lh+ag*np.log(la)-la+np.log(tau)
        return -float(weight@ll)+3*(np.sum(attack**2)+np.sum(defense**2))
    z=np.zeros(3+2*n); z[0]=.2;z[1]=.2
    res=minimize(obj,z,method='L-BFGS-B',bounds=[(-1,1),(-.3,.7),(-.15,.15)]+[(-1.4,1.4)]*(2*n),options={'maxiter':100})
    if not res.success or not np.isfinite(res.fun): return None
    base,adv,rho,at,de=unpack(res.x); i,j=idx[home],idx[away]
    lh=np.exp(np.clip(base+adv+at[i]+de[j],-3,3));la=np.exp(np.clip(base+at[j]+de[i],-3,3))
    elo={t:1500. for t in names}
    for hh,aa,gg,ga in zip(df.home,df.away,hg,ag):
        e=1/(1+10**(-(elo[hh]+65-elo[aa])/400));s=1 if gg>ga else .5 if gg==ga else 0
        delta=20*(s-e);elo[hh]+=delta;elo[aa]-=delta
    # Küçük ve sınırlı Elo düzeltmesi; arşivde ayrıca kalibre edilmelidir.
    shift=np.clip((elo[home]-elo[away])/1600,-.15,.15);lh*=np.exp(shift);la*=np.exp(-shift)
    x=np.arange(16);mat=np.outer(poisson.pmf(x,lh),poisson.pmf(x,la))
    for ii,jj,tau in [(0,0,1-lh*la*rho),(0,1,1+lh*rho),(1,0,1+la*rho),(1,1,1-rho)]:
        if tau<=0: return None
        mat[ii,jj]*=tau
    mat/=mat.sum()
    return np.array([np.tril(mat,-1).sum(),np.trace(mat),np.triu(mat,1).sum()])*100


def _csv_tamponu(file):
    if isinstance(file, (bytes, bytearray)):
        return io.BytesIO(file)
    if hasattr(file, "getvalue"):
        raw = file.getvalue()
        return io.BytesIO(raw.encode("utf-8") if isinstance(raw, str) else raw)
    if hasattr(file, "seek"):
        file.seek(0)
    return file


def _arsiv_oku(file):
    df=pd.read_csv(_csv_tamponu(file)); required={'date','home','away','hg','ag'}
    if not required<=set(df): raise ValueError('Gerekli alanlar: date,home,away,hg,ag')
    df=df[list(required)].copy();df.date=pd.to_datetime(df.date,utc=True,errors='raise')
    for c in ['hg','ag']:
        df[c]=pd.to_numeric(df[c],errors='raise')
        if not np.isfinite(df[c]).all() or (df[c]<0).any() or (df[c]%1!=0).any(): raise ValueError('Gol değerleri geçersiz.')
    if df[['home','away']].isna().any().any(): raise ValueError('Takım adı boş.')
    df.home=df.home.astype(str).str.strip();df.away=df.away.astype(str).str.strip()
    return df.drop_duplicates(['date','home','away']).sort_values('date')


@st.cache_data(ttl=900, show_spinner=False)
def tek_mac_analiz_cek(f_id, api_key, lig_id=203):
    ai_1, ai_x, ai_2 = 38.0, 30.0, 32.0
    hatalar=[]
    pred_geldi = False
    odds_list_1, odds_list_x, odds_list_2 = [], [], []
    son_kota = None

    try:
        res_pred, k_p = api_istegi_at(f"https://v3.football.api-sports.io/predictions?fixture={f_id}", api_key, timeout=6, return_quota=True)
        if k_p is not None:
            son_kota = k_p
        if res_pred.get("response") and res_pred["response"][0].get("predictions"):
            t = res_pred["response"][0]["predictions"].get("percent") or {}
            p1_raw = float(str(t.get("home", "")).replace("%", "").strip())
            px_raw = float(str(t.get("draw", "")).replace("%", "").strip())
            p2_raw = float(str(t.get("away", "")).replace("%", "").strip())
            if all(math.isfinite(x) and x >= 0 for x in (p1_raw, px_raw, p2_raw)) and (p1_raw + px_raw + p2_raw) > 0:
                ai_1 = p1_raw * 0.85 + 38.0 * 0.15
                ai_x = px_raw * 0.85 + 30.0 * 0.15
                ai_2 = p2_raw * 0.85 + 32.0 * 0.15
                pred_geldi = True
    except Exception as exc:
        hatalar.append(str(exc))

    try:
        res_odds, k_o = api_istegi_at(f"https://v3.football.api-sports.io/odds?fixture={f_id}", api_key, timeout=6, return_quota=True)
        if k_o is not None:
            son_kota = k_o
        if res_odds.get("response") and res_odds["response"][0].get("bookmakers"):
            for buro in res_odds["response"][0]["bookmakers"]:
                for bahis in buro.get("bets", []):
                    if bahis.get("id") == 1 or bahis.get("name") == "Match Winner":
                        degerler = {}
                        for val_item in bahis.get("values", []):
                            try:
                                odd_f = float(val_item.get("odd"))
                            except (TypeError, ValueError):
                                continue
                            if math.isfinite(odd_f) and odd_f > 1.0 and val_item.get("value") is not None:
                                degerler[val_item["value"]] = odd_f
                        if "Home" in degerler and "Draw" in degerler and "Away" in degerler:
                            try:
                                p1_c, px_c, p2_c = marj_arindir(
                                    degerler["Home"], degerler["Draw"], degerler["Away"]
                                )
                            except ValueError:
                                break
                            odds_list_1.append(p1_c)
                            odds_list_x.append(px_c)
                            odds_list_2.append(p2_c)
                        break
                if len(odds_list_1) >= 10:
                    break
    except Exception as exc:
        hatalar.append(str(exc))

    market=np.median(np.array([odds_list_1,odds_list_x,odds_list_2]),axis=1) if odds_list_1 else None
    spread=float(max(np.std(x) for x in [odds_list_1,odds_list_x,odds_list_2])) if odds_list_1 else 0.
    api=np.array([ai_1,ai_x,ai_2]) if pred_geldi else None
    # Bu fonksiyon cache icinde calistigi icin gercek FETCH zamani cache ile korunur.
    fetched_at = datetime.now(timezone.utc).isoformat().replace('+00:00','Z')
    return market,api,spread,len(odds_list_1),hatalar,fetched_at,son_kota


def hibrit_tahminleri_al(secilen_maclar, api_key):
    sonuclar = []
    history=None
    if arsiv_upload is not None:
        try: history=_arsiv_oku(arsiv_upload)
        except Exception as exc: st.warning(f"Arşiv kullanılmadı: {exc}")
    progress = st.progress(0, text="Kaynaklar ve model tahminleri hesaplanıyor...")
    for i, mac in enumerate(secilen_maclar):
        f_id = mac["id"]
        lig_id = mac.get("lig_id", 203)
        market,api,piyasa_std,bureau,hatalar,remote_fetched_at,son_kota = tek_mac_analiz_cek(f_id, api_key, lig_id=lig_id)
        if son_kota is not None:
            st.session_state.kalan_kota = son_kota
        model=None
        if history is not None:
            try:
                cutoff=min(pd.to_datetime(mac['tarih'],utc=True),pd.Timestamp.now(tz='UTC').normalize())
                model=_dc_elo_tahmin(history,mac['ev'],mac['dep'],cutoff)
            except Exception as exc: hatalar.append(f"Arşiv modeli: {exc}")
        p,kaynak=_model_birlestir(market,api,model,bureau,piyasa_std)
        g1,gx,g2=olasilik_yumusat(*p)
        h1, hx, h2 = g1, gx, g2
        sonuclar.append({
            "bulten_no": i + 1,
            "id": f_id,
            "mac": mac["karsilasma"],
            "lig": mac.get("lig", "-"),
            "tarih": mac.get("tarih", "-"),
            "saat": mac.get("saat", "-"),
            "1": g1,
            "X": gx,
            "2": g2,
            "h1": h1,
            "hX": hx,
            "h2": h2,
            "halk_favori": max(h1, hx, h2),
            "tuzak_farki": max(h1, hx, h2) - max(g1, gx, g2),
            "piyasa_std": piyasa_std,
            "kaynak":kaynak,"buro_sayisi":bureau,"veri_uyarilari":hatalar,
            "source_fetched_at":remote_fetched_at,
            "source_provenance":"API_REQUEST_AT" if (market is not None or api is not None) else "NO_API_PREDICTION",
            "snapshot_utc":datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        })
        progress.progress((i + 1) / len(secilen_maclar))
    progress.empty()
    return sonuclar


def metin_temizle(s):
    tr_harita = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    s = s.translate(tr_harita).lower()
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("utf-8")
    kisaltmalar = {
        "f.bahce": "fenerbahce", "g.saray": "galatasaray", "b.sehir": "basaksehir",
        "karagumruk": "fatih karagumruk", "m.united": "manchester united",
        "m.city": "manchester city", "b.munchen": "bayern munich", "b.dortmund": "borussia dortmund",
        "c.rizespor": "rizespor", "g.antep": "gaziantep", "k.pasa": "kasimpasa",
        "a.gucu": "ankaragucu", "d.bakir": "diyarbakir"
    }
    for k, u in kisaltmalar.items():
        s = s.replace(k, u)
    s = re.sub(
        r"\b(fk|sk|as|fc|ac|sc|cf|cd|ud|rc|rcd|sv|vfb|vfl|tsg|1899|1907|spor|belediyespor|club|caykur|atakas|rams|bellona|iklimlendirme|corendon)\b",
        " ",
        s
    )
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    return " ".join(s.split())


def bulten_metni_eslestir(yapistirilan_metin, havuz_maclari):
    satirlar = [s.strip() for s in yapistirilan_metin.splitlines() if len(s.strip()) > 2]
    eslesen_maclar = []
    eslesmeyen_satirlar = []
    kullanilan_idler = set()

    for idx_s, satir in enumerate(satirlar):
        temiz_satir = re.sub(r"^\d+[\.\-\)\s]+", "", satir).strip()
        parcalar = re.split(r"\s+[-–—]\s+|\s+[vV][sS]?\.?\s+", temiz_satir, maxsplit=1)
        metin_adayi = metin_temizle(temiz_satir)
        if len(metin_adayi) < 3:
            continue

        ev_aday = metin_temizle(parcalar[0]) if len(parcalar) == 2 else ""
        dep_aday = metin_temizle(parcalar[1]) if len(parcalar) == 2 else ""

        en_iyi_skor = 0.0
        ikinci_skor = 0.0
        en_iyi_mac = None

        for m in havuz_maclari:
            if m["id"] in kullanilan_idler:
                continue
            ev_temiz = metin_temizle(m["ev"])
            dep_temiz = metin_temizle(m["dep"])
            mac_birlesik = f"{ev_temiz} {dep_temiz}"

            if ev_aday and dep_aday:
                skor_ev = SequenceMatcher(None, ev_aday, ev_temiz).ratio()
                skor_dep = SequenceMatcher(None, dep_aday, dep_temiz).ratio()
                skor_genel = (skor_ev * 0.52) + (skor_dep * 0.48)
            else:
                skor_genel = SequenceMatcher(None, metin_adayi, mac_birlesik).ratio()

            ev_var = 0.25 if (ev_temiz and ev_temiz.split()[0] in metin_adayi) else 0.0
            dep_var = 0.25 if (dep_temiz and dep_temiz.split()[0] in metin_adayi) else 0.0
            toplam_skor = skor_genel + ev_var + dep_var

            if toplam_skor > en_iyi_skor:
                ikinci_skor = en_iyi_skor
                en_iyi_skor = toplam_skor
                en_iyi_mac = m
            elif toplam_skor > ikinci_skor:
                ikinci_skor = toplam_skor

        if en_iyi_mac and en_iyi_skor >= 0.85 and en_iyi_skor-ikinci_skor >= 0.10:
            eslesen_maclar.append(en_iyi_mac)
            kullanilan_idler.add(en_iyi_mac["id"])
            if len(eslesen_maclar) == 15:
                break
        else:
            eslesmeyen_satirlar.append(f"Satır {idx_s + 1}: {satir}")

    return eslesen_maclar, eslesmeyen_satirlar


def mac_secimi_senkronize_v161():
    """Havuz güncellendiğinde mevcut 15'li listede yalnızca geçerli tekil ID'ler kalsın."""
    lookup = {int(m["id"]): m for m in st.session_state.mac_listesi}
    kullanilan = set()
    temiz = []
    for eski in st.session_state.secilen_15_mac:
        mid = int(eski["id"])
        if mid in lookup and mid not in kullanilan and len(temiz) < 15:
            temiz.append(lookup[mid]); kullanilan.add(mid)
    st.session_state.secilen_15_mac = temiz


def mac_ekle_v161(fixture_id):
    mac_secimi_senkronize_v161()
    fid = int(fixture_id)
    ids = {int(m["id"]) for m in st.session_state.secilen_15_mac}
    if fid in ids or len(ids) >= 15:
        return False
    lookup = {int(m["id"]): m for m in st.session_state.mac_listesi}
    if fid not in lookup:
        return False
    st.session_state.secilen_15_mac.append(lookup[fid])
    st.session_state["bulten_onay14"] = False
    return True


def mac_cikar_v161(fixture_id):
    fid = int(fixture_id)
    st.session_state.secilen_15_mac = [m for m in st.session_state.secilen_15_mac if int(m["id"]) != fid]
    st.session_state["bulten_onay14"] = False


def mac_tasi_v161(idx, delta):
    liste = list(st.session_state.secilen_15_mac)
    yeni_idx = int(idx) + int(delta)
    if 0 <= int(idx) < len(liste) and 0 <= yeni_idx < len(liste):
        liste[int(idx)], liste[yeni_idx] = liste[yeni_idx], liste[int(idx)]
        st.session_state.secilen_15_mac = liste
        st.session_state["bulten_onay14"] = False


def canli_skorlari_cek(fixture_id_listesi, api_key):
    ids_str = "-".join(str(fid) for fid in fixture_id_listesi)
    url = f"https://v3.football.api-sports.io/fixtures?ids={ids_str}"
    yeni_sonuclar, skor_metinleri = ["⏳ Bekliyor"] * 15, ["-"] * 15
    try:
        res = api_istegi_at(url, api_key, timeout=10)
        if res.get("response"):
            id_haritasi = {item["fixture"]["id"]: item for item in res["response"]}
            for idx, fid in enumerate(fixture_id_listesi):
                if fid in id_haritasi:
                    md = id_haritasi[fid]
                    durum = md["fixture"]["status"]["short"]
                    dakika = md["fixture"]["status"].get("elapsed")
                    ft_skor = md.get("score", {}).get("fulltime", {})

                    if durum in ["FT", "AET", "PEN"]:
                        if ft_skor.get("home") is not None and ft_skor.get("away") is not None:
                            eg, dg = ft_skor["home"], ft_skor["away"]
                        elif durum == "FT":
                            eg, dg = md["goals"]["home"], md["goals"]["away"]
                        else:
                            eg,dg=None,None
                        if eg is not None and dg is not None:
                            ek_bilgi = " (90' MS)" if durum in ["AET", "PEN"] else " (✅ MS)"
                            skor_metinleri[idx] = f"{eg} - {dg}{ek_bilgi}"
                            yeni_sonuclar[idx] = "1" if eg > dg else ("X" if eg == dg else "2")
                    elif durum in ["1H", "HT", "2H", "ET", "BT", "LIVE"] and md["goals"]["home"] is not None:
                        eg, dg = md["goals"]["home"], md["goals"]["away"]
                        dk_str = f" {dakika}'" if dakika else ""
                        skor_metinleri[idx] = f"{eg} - {dg} (🔴 {durum}{dk_str})"
                        yeni_sonuclar[idx] = "⏳ Bekliyor"
                    elif durum in ["PST", "CANC", "ABD", "SUSP", "INT"]:
                        skor_metinleri[idx] = f"⚠️ Özel durum ({durum}) — resmî Spor Toto hükmünü kontrol edin"
                        # Fikstür API statüsü, Spor Toto'nun resmî kura/sonuç kararı değildir.
                        yeni_sonuclar[idx] = "⏳ Bekliyor"
    except Exception as exc:
        st.warning(f"Skor güncellenmedi: {exc}")
        return st.session_state.canli_sonuclar,st.session_state.canli_skor_metni
    return yeni_sonuclar, skor_metinleri


# ==============================================================================
# v15.1 ULTRA HIZLI ŞABLON KURUCU, TEK GEÇİŞLİ ORTOGONAL & 2-OPT MOTORU
# ==============================================================================
def _mac_kademe_sirala_v212(v):
    """Eşit olasılıklarda tüm modüllerin aynı deterministik sırayı (1 -> X -> 2) üretmesini sağlar."""
    keys = ("1", "X", "2")
    vals = [float(v[k]) for k in keys]
    order = sorted(range(3), key=lambda idx: (-vals[idx], idx))
    return [keys[i] for i in order]


def akilli_cifte_sec(v):
    return _mac_kademe_sirala_v212(v)[:2]


def _hamming_kure_boyutu(n2, n3, r):
    ball = 0
    ust = min(int(r), int(n2) + int(n3))
    for j in range(ust + 1):
        for a in range(min(j, int(n2)) + 1):
            b = j - a
            if 0 <= b <= int(n3):
                ball += math.comb(int(n2), a) * math.comb(int(n3), b) * (2 ** b)
    return max(1, ball)


def _tahmini_nihai_kolon(n2, n3, garanti_derecesi, mutlak_mod=True, hibrit_mod=False, ikramiye_filtre_aktif=False):
    raw = (2 ** int(n2)) * (3 ** int(n3))
    r = max(0, min(3, 15 - int(garanti_derecesi)))
    if mutlak_mod:
        evren_carpani = 1.0
        overhead_map = {1: 1.45, 2: 1.85, 3: 2.35}
    elif hibrit_mod:
        evren_carpani = 0.75
        overhead_map = {1: 1.65, 2: 2.25, 3: 2.85}
    else:
        # Filtreli evrende Hamming kürelerinde boşluklar oluştuğu için örtme katsayısı daha yüksektir.
        evren_carpani = 0.54 if ikramiye_filtre_aktif else 0.68
        overhead_map = {1: 1.95, 2: 2.95, 3: 3.75}
    etkin_evren = max(1.0, raw * evren_carpani)
    if r == 0:
        return int(math.ceil(etkin_evren))
    ball = _hamming_kure_boyutu(n2, n3, r)
    return max(1, int(math.ceil((etkin_evren / ball) * overhead_map[r])))


def _mac_surpriz_potansiyeli_v191(v, halk_row=None):
    """Bir maçın sürpriz/kapatma öncelik puanını (0..1.5) hesaplar."""
    keys = ("1", "X", "2")
    p = np.asarray([max(1.0, float(v[k])) for k in keys], dtype=float)
    p /= p.sum()
    entropi = float(-np.sum(p * np.log(np.maximum(p, 1e-12))) / np.log(3.0))
    px = float(p[1])
    p_min = float(np.min(p))
    spread = float(v.get("piyasa_std", 0.0) or 0.0)
    tuzak_fark = 0.0
    if halk_row is not None and "q" in halk_row:
        q = np.asarray(halk_row["q"], dtype=float)
        if q.shape == (3,) and np.isfinite(q).all() and q.sum() > 0:
            q = q / q.sum()
            pub_fav = int(np.argmax(q))
            tuzak_fark = max(0.0, float((q[pub_fav] - p[pub_fav]) * 100.0))
    skor = (
        0.42 * entropi
        + 0.22 * min(1.0, px / 0.34)
        + 0.16 * min(1.0, p_min / 0.24)
        + 0.15 * min(1.0, spread / 4.0)
        + 0.40 * min(1.0, tuzak_fark / 18.0)
    )
    return float(skor), float(tuzak_fark), float(entropi)


def tuzak_tespit_et_v191(v, halk_row=None, gap_esik=12.0):
    """v21.4: Favori gücüne duyarlı dinamik tuzak tespiti.
    Gerçek kırılgan tuzaklarla (%62 altı şişirilmiş favori) doğal olarak popüler olan güçlü favorileri (%65+) ayırır.
    """
    if halk_row is None or "q" not in halk_row:
        return None
    keys = ("1", "X", "2")
    p = np.asarray([max(1.0, float(v[k])) for k in keys], dtype=float)
    p /= p.sum()
    q = np.asarray(halk_row["q"], dtype=float)
    if q.shape != (3,) or not np.isfinite(q).all() or q.sum() <= 0:
        return None
    q = q / q.sum()
    pub_idx = int(np.argmax(q))
    mod_idx = int(np.argmax(p))
    model_pub_p = float(p[pub_idx] * 100.0)
    halk_pub_p = float(q[pub_idx] * 100.0)
    gap = float(halk_pub_p - model_pub_p)
    base_esik = float(gap_esik)
    if model_pub_p >= 68.0:
        etkin_esik = max(base_esik + 12.0, 24.0)
    elif model_pub_p >= 63.0:
        etkin_esik = max(base_esik + 8.0, 20.0)
    else:
        etkin_esik = base_esik
    ters_favori = bool(
        pub_idx != mod_idx
        and float(p[mod_idx] * 100.0) >= 42.0
        and halk_pub_p >= 38.0
        and gap >= 12.0
    )
    kritik_tuzak = bool(gap >= etkin_esik or ters_favori)
    populer_favori = bool((not kritik_tuzak) and gap >= base_esik)
    uyari_tuzak = bool((not kritik_tuzak) and (not populer_favori) and gap >= max(7.0, base_esik * 0.65))
    return {
        "halk_tercihi": keys[pub_idx],
        "model_favori": keys[mod_idx],
        "halk_yuzde": round(halk_pub_p, 1),
        "model_yuzde": round(model_pub_p, 1),
        "fark_puan": round(gap, 1),
        "etkin_esik": round(etkin_esik, 1),
        "ters_favori": ters_favori,
        "populer_favori": populer_favori,
        "kritik_tuzak": kritik_tuzak,
        "uyari_tuzak": uyari_tuzak,
    }


def halk_metni_coz_v191(metin):
    """Nesine/İddaa'dan kopyalanan 15 satırlık halk oynanma yüzdelerini ayrıştırır.
    Örnek satırlar: '68 19 13', '1. 68% 19% 13%', '68 - 19 - 13', '68;19;13'
    """
    satirlar = [s.strip() for s in str(metin or "").splitlines() if s.strip()]
    if len(satirlar) != 15:
        raise ValueError(f"Tam 15 satır bekleniyor, {len(satirlar)} satır bulundu.")
    sonuc = []
    for idx, satir in enumerate(satirlar, 1):
        temiz = re.sub(r"^\s*\d{1,2}\s*[.)\-:]\s*", "", satir)
        temiz = temiz.replace(",", ".")
        sayilar = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", temiz)]
        if len(sayilar) < 3:
            raise ValueError(f"Satır {idx}: 3 adet yüzde (1, X, 2) bulunamadı -> '{satir}'")
        vals = sayilar[-3:]
        toplam = sum(vals)
        if any(x < 0 or x > 100 for x in vals) or not (95.0 <= toplam <= 105.0):
            raise ValueError(f"Satır {idx}: yüzdeler geçersiz ({vals}, toplam={toplam:.1f}).")
        norm = [round(x * 100.0 / toplam, 1) for x in vals]
        norm[2] = round(max(0.0, 100.0 - norm[0] - norm[1]), 1)
        sonuc.append(tuple(norm))
    return sonuc


def tablo_halk_verisi_derle_v191(sirali_df):
    """Ana tablodaki Halk 1/X/2 sütunlarından geçerli halk haritasını ve (15/15 ise) deterministik SHA-256 bağlamını üretir."""
    halk_map = {}
    gecersiz_satirlar = []
    for _, row in sirali_df.iterrows():
        raw_vals = [row.get("Halk 1 (%)"), row.get("Halk X (%)"), row.get("Halk 2 (%)")]
        dolu = [pd.notna(x) and str(x).strip() != "" for x in raw_vals]
        if not any(dolu):
            continue
        if not all(dolu):
            gecersiz_satirlar.append(f"#{int(row['Sıra'])} (eksik)")
            continue
        try:
            vals = [float(x) for x in raw_vals]
        except (ValueError, TypeError):
            gecersiz_satirlar.append(f"#{int(row['Sıra'])} (sayı değil)")
            continue
        toplam = sum(vals)
        if not np.isfinite(vals).all() or any(x < 0.0 or x > 100.0 for x in vals) or not (97.0 <= toplam <= 103.0):
            gecersiz_satirlar.append(f"#{int(row['Sıra'])} (toplam {toplam:.1f})")
            continue
        q = [float(x / toplam) for x in vals]
        mid = int(row["ID"])
        halk_map[mid] = {
            "q": q,
            "h1": round(q[0] * 100.0, 1),
            "hx": round(q[1] * 100.0, 1),
            "h2": round(q[2] * 100.0, 1),
            "source": "Tablo Girişi (Kullanıcı)",
            "snapshot": "Tablo (doğrulanmamış)"
        }
    tam_ctx = None
    if len(halk_map) == 15 and not gecersiz_satirlar:
        ids = [int(x) for x in sirali_df["ID"].tolist()]
        kanonik = [[mid, [round(v, 6) for v in halk_map[mid]["q"]]] for mid in ids]
        sha = hashlib.sha256(json.dumps(kanonik, separators=(",", ":")).encode("utf-8")).hexdigest()
        tam_ctx = {
            "ok": True,
            "data": halk_map,
            "sha256": sha,
            "max_age_hours": 0.0,
            "source_count": 1,
            "provenance": "USER_TABLE_DIRECT_ENTRY_UNVERIFIED",
            "match_ids": ids,
        }
    return halk_map, gecersiz_satirlar, tam_ctx


V21_KILIT_SECENEKLERI = {
    "🤖 Otopilot": None,
    "🛡️ G0 Çekirdek (Oto Çifte)": "G0_AUTO",
    "🔒 Banko 1": ["1"],
    "🔒 Banko X": ["X"],
    "🔒 Banko 2": ["2"],
    "✌️ Çifte 1-X": ["1", "X"],
    "✌️ Çifte 1-2": ["1", "2"],
    "✌️ Çifte X-2": ["X", "2"],
    "🛡️ Kapalı (1-X-2)": ["1", "X", "2"],
}


def kilit_ham_normalize_v213(kilit_map_raw, secilen_maclar):
    """Seçili 15 maç için etkin kilit etiketlerini {fixture_id: etiket_str} biçiminde döndürür."""
    out = {}
    if not isinstance(kilit_map_raw, dict) or not secilen_maclar:
        return out
    gecerli_idler = {int(m["id"]) for m in secilen_maclar}
    for k_id, etiket in kilit_map_raw.items():
        try:
            mid = int(k_id)
        except (ValueError, TypeError):
            continue
        e_str = str(etiket)
        if mid in gecerli_idler and e_str in V21_KILIT_SECENEKLERI and V21_KILIT_SECENEKLERI[e_str] is not None:
            out[mid] = e_str
    return out


def kilit_haritasi_coz_v21(kilit_map_raw, secilen_maclar, veriler=None):
    """Kullanıcının kilitlediği maçları {fixture_id: ['1', ...]} biçimine dönüştürür."""
    out = {}
    if not isinstance(kilit_map_raw, dict) or not secilen_maclar:
        return out
    gecerli_idler = {int(m["id"]) for m in secilen_maclar}
    v_map = {int(v["id"]): v for v in (veriler or []) if isinstance(v, dict) and "id" in v}
    for k_id, etiket in kilit_map_raw.items():
        try:
            mid = int(k_id)
        except (ValueError, TypeError):
            continue
        if mid not in gecerli_idler:
            continue
        sec = V21_KILIT_SECENEKLERI.get(str(etiket))
        if sec == "G0_AUTO":
            out[mid] = akilli_cifte_sec(v_map[mid]) if mid in v_map else ["1", "X"]
        elif sec:
            out[mid] = list(sec)
    return out


def kilit_coz_detayli_v213(
    kilit_map_raw, secilen_maclar, veriler=None, halk_map=None,
    kilit_kalkani_aktif=False, banko_esik=62.0, tuzak_esik=12.0, hedef_kolon=500
):
    """v21.3 Kilit Çözücü + Tuzak & Düşük Olasılık Kilit Kalkanı.
    - '🛡️ G0 Çekirdek (Oto Çifte)' kilitlerini top-2 çifteye çözer ve zorunlu_g0_ids'e ekler.
    - Riskli Banko kilitlerini (Model < %62, favori dışı, +12p halk tuzağı, yüksek piyasa sapması veya VERİ YOK) tespit eder.
    - kilit_kalkani_aktif=True ise riskli banko kilitlerini otomatik olarak G0 Çekirdek (Oto Çifte) korumasına dönüştürür.
    """
    norm_map = kilit_ham_normalize_v213(kilit_map_raw, secilen_maclar)
    v_map = {int(v["id"]): v for v in (veriler or []) if isinstance(v, dict) and "id" in v}
    sira_map = {int(m["id"]): (i + 1, m.get("karsilasma", f"Maç {i + 1}")) for i, m in enumerate(secilen_maclar or [])}

    kilitli_secimler = {}
    zorunlu_g0_ids = set()
    risk_raporu = []
    kalkan_donusenler = []
    genel_uyarilar = []

    banko_kilit_say = 0
    kapali_kilit_say = 0

    for mid, etiket in norm_map.items():
        sira_no, mac_ad = sira_map.get(mid, (0, str(mid)))
        sec_ham = V21_KILIT_SECENEKLERI.get(etiket)
        v_row = v_map.get(mid)
        h_row = (halk_map or {}).get(mid)

        if sec_ham == "G0_AUTO":
            sec_coz = akilli_cifte_sec(v_row) if v_row is not None else ["1", "X"]
            kilitli_secimler[mid] = list(sec_coz)
            zorunlu_g0_ids.add(mid)
            continue

        sec_coz = list(sec_ham)
        if len(sec_coz) == 3:
            kapali_kilit_say += 1
            kilitli_secimler[mid] = sec_coz
            continue
        if len(sec_coz) == 2:
            kilitli_secimler[mid] = sec_coz
            continue

        # Tek işaret (Banko) kilidi risk denetimi
        banko_kilit_say += 1
        nedenler = []
        sec_harf = sec_coz[0]
        p_sec = None
        fav_harf = None
        tuzak_fark = 0.0
        if v_row is not None:
            kademe = _mac_kademe_sirala_v212(v_row)
            fav_harf = kademe[0]
            p_sec = float(v_row[sec_harf])
            kaynak_s = str(v_row.get("kaynak", ""))
            if not kaynak_s or "VERİ YOK" in kaynak_s or "varsayım" in kaynak_s.lower():
                nedenler.append("Güvenilir piyasa/oran verisi yok")
            if p_sec < float(banko_esik):
                nedenler.append(f"Model olasılığı düşük (%{p_sec:.0f} < %{banko_esik:.0f})")
            if sec_harf != fav_harf:
                nedenler.append(f"Model favorisi değil (favori: {fav_harf} %{v_row[fav_harf]})")
            if float(v_row.get("piyasa_std", 0.0) or 0.0) >= 2.5:
                nedenler.append(f"Yüksek piyasa kararsızlığı (±{float(v_row.get('piyasa_std', 0.0)):.1f})")
            t_inf = tuzak_tespit_et_v191(v_row, h_row, gap_esik=tuzak_esik)
            if t_inf and t_inf["halk_tercihi"] == sec_harf and t_inf["kritik_tuzak"]:
                tuzak_fark = float(t_inf["fark_puan"])
                nedenler.append(f"Kritik halk tuzağı (Halk %{t_inf['halk_yuzde']:.0f} vs Model %{t_inf['model_yuzde']:.0f}, +{tuzak_fark:.0f}p)")

        if nedenler:
            oto_cifte = akilli_cifte_sec(v_row) if v_row is not None else [sec_harf, "X" if sec_harf != "X" else "1"]
            if sec_harf not in oto_cifte:
                oto_cifte = [sec_harf, oto_cifte[0]]
            risk_raporu.append({
                "id": mid,
                "sira": sira_no,
                "mac": mac_ad,
                "kilit": etiket,
                "model_yuzde": p_sec,
                "tuzak_fark": tuzak_fark,
                "nedenler": nedenler,
                "oneri": f"🛡️ G0 Çekirdek ({'-'.join(oto_cifte)})"
            })
            if kilit_kalkani_aktif:
                kilitli_secimler[mid] = list(oto_cifte)
                zorunlu_g0_ids.add(mid)
                kalkan_donusenler.append(
                    f"#{sira_no} {mac_ad}: {etiket} → 🛡️ G0 Çekirdek ({'-'.join(oto_cifte)}) [{'; '.join(nedenler[:2])}]"
                )
            else:
                kilitli_secimler[mid] = sec_coz
        else:
            kilitli_secimler[mid] = sec_coz

    if banko_kilit_say >= 4 and not kilit_kalkani_aktif:
        genel_uyarilar.append(
            f"⚠️ {banko_kilit_say} adet katı Banko kilitlediniz. 4+ katı bankonun tamamının aynı hafta gelme ihtimali çok düşüktür; en az 2 tanesini '🛡️ G0 Çekirdek (Oto Çifte)' yapmanız önerilir."
        )
    if kapali_kilit_say >= 4 and int(hedef_kolon or 0) <= 150:
        genel_uyarilar.append(
            f"⚠️ Küçük bütçede ({hedef_kolon} kolon) {kapali_kilit_say} maçı Kapalı (1-X-2) kilitlemek, Otopilotun kalan maçları riskli bankolara sıkıştırmasına yol açabilir."
        )

    return {
        "kilitli_secimler": kilitli_secimler,
        "zorunlu_g0_ids": zorunlu_g0_ids,
        "risk_raporu": risk_raporu,
        "kalkan_donusenler": kalkan_donusenler,
        "genel_uyarilar": genel_uyarilar,
        "norm_map": norm_map,
    }


def satir_kaymasi_denetle_v213(secilen_maclar, veriler=None, halk_tuples=None, iddaa_listesi=None):
    """Yapıştırılan 15 satırlık Halk Yüzdesi veya İddaa Oranının seçili 15 maçla satır kayması olup olmadığını denetler."""
    v_map = {int(v["id"]): v for v in (veriler or []) if isinstance(v, dict) and "id" in v}
    satirlar = []
    ters_maclar = []

    if halk_tuples is not None and len(halk_tuples) == 15 and len(secilen_maclar or []) == 15:
        keys = ("1", "X", "2")
        for i, (m, ht) in enumerate(zip(secilen_maclar, halk_tuples), 1):
            v = v_map.get(int(m["id"]))
            h_arr = np.array([float(ht[0]), float(ht[1]), float(ht[2])], dtype=float)
            h_fav = int(np.argmax(h_arr))
            model_str = "— (Otopilotta çekilir)"
            durum = "✅ Hazır"
            if v is not None:
                m_arr = np.array([float(v["1"]), float(v["X"]), float(v["2"])], dtype=float)
                m_fav = int(np.argmax(m_arr))
                model_str = f"%{int(v['1'])} / %{int(v['X'])} / %{int(v['2'])}"
                max_fark = float(np.max(np.abs(h_arr - m_arr)))
                t_gap = float(h_arr[h_fav] - m_arr[h_fav])
                _ti_sk = tuzak_tespit_et_v191(v, {"q": (h_arr / max(1e-6, h_arr.sum())).tolist()}, gap_esik=12.0)
                _ters_fav = bool(
                    (m_fav != h_fav and m_arr[m_fav] >= 42.0 and h_arr[h_fav] >= 38.0 and (h_arr[h_fav] - m_arr[h_fav]) >= 12.0)
                    or max_fark >= 28.0
                )
                if _ters_fav:
                    ters_maclar.append(f"#{i} {m['karsilasma']} (Model {keys[m_fav]} %{m_arr[m_fav]:.0f} ↔ Halk {keys[h_fav]} %{h_arr[h_fav]:.0f})")
                    durum = f"🚨 TERS/KAYMA? ({keys[h_fav]} %{h_arr[h_fav]:.0f})"
                elif _ti_sk and _ti_sk["kritik_tuzak"]:
                    durum = f"🚨 Tuzak ({keys[h_fav]} +{t_gap:.0f}p)"
                elif _ti_sk and _ti_sk["populer_favori"]:
                    durum = f"🔥 Popüler Favori ({keys[h_fav]} +{t_gap:.0f}p)"
                elif t_gap >= 8.0:
                    durum = f"⚠️ Şişkin ({keys[h_fav]} +{t_gap:.0f}p)"
                else:
                    durum = "✅ Uyumlu"
            satirlar.append({
                "No": i,
                "Bülten Maçı": m["karsilasma"],
                "Halk (1 / X / 2)": f"%{ht[0]:g} / %{ht[1]:g} / %{ht[2]:g}",
                "Model (1 / X / 2)": model_str,
                "Kontrol": durum,
            })

    elif iddaa_listesi is not None and len(iddaa_listesi) == 15 and len(secilen_maclar or []) == 15:
        for i, (m, item) in enumerate(zip(secilen_maclar, iddaa_listesi), 1):
            v = v_map.get(int(m["id"]))
            if item is None:
                satirlar.append({
                    "No": i,
                    "Bülten Maçı": m["karsilasma"],
                    "İddaa Oran": "— (Atlandı)",
                    "Zımni %": "—",
                    "API Model %": f"%{int(v['1'])} / %{int(v['X'])} / %{int(v['2'])}" if v is not None else "—",
                    "Kontrol": "⏭️ Atlandı",
                })
                continue
            o1, ox, o2 = item["odds"]
            i1, ix, i2 = item["probs"]
            api_str = "— (Otopilotta çekilir)"
            durum = "✅ Okundu"
            if v is not None:
                api_str = f"%{int(v['1'])} / %{int(v['X'])} / %{int(v['2'])}"
                kaynak_s = str(v.get("kaynak", ""))
                eksik_mi = (not kaynak_s) or ("VERİ YOK" in kaynak_s) or (int(v.get("buro_sayisi", 0) or 0) == 0)
                if eksik_mi:
                    durum = "🆕 Eksik Doldurulacak"
                else:
                    fark = max(abs(i1 - float(v["1"])), abs(ix - float(v["X"])), abs(i2 - float(v["2"])))
                    if fark >= 22.0:
                        ters_maclar.append(f"#{i} {m['karsilasma']} (API %{int(v['1'])}/{int(v['X'])}/{int(v['2'])} ↔ İddaa %{i1}/{ix}/{i2})")
                        durum = f"🚨 BÜYÜK FARK ({fark:.0f}p — Kayma?)"
                    elif fark >= 12.0:
                        durum = f"⚠️ Fark ({fark:.0f}p)"
                    else:
                        durum = "✅ Uyumlu"
            satirlar.append({
                "No": i,
                "Bülten Maçı": m["karsilasma"],
                "İddaa Oran": f"{o1:.2f} / {ox:.2f} / {o2:.2f}",
                "Zımni %": f"%{i1} / %{ix} / %{i2}",
                "API Model %": api_str,
                "Kontrol": durum,
            })

    return {
        "satirlar": satirlar,
        "ters_maclar": ters_maclar,
        "tek_ters_uyari": len(ters_maclar) == 1,
        "kayma_riski": len(ters_maclar) >= 2,
    }


def v213_delta_karsilastir(kilitli_sonuc, saf_sonuc, secili_garanti=None):
    """Kullanıcı kilitli Otopilot ile Saf Otopilot (0 Kilit) sonuçlarını kıyaslar."""
    if not isinstance(kilitli_sonuc, dict) or not isinstance(saf_sonuc, dict):
        return None
    kp_dict = kilitli_sonuc.get("paketler") or {}
    sp_dict = saf_sonuc.get("paketler") or {}
    if not kp_dict or not sp_dict:
        return None

    g_k = int(secili_garanti) if (secili_garanti in kp_dict) else int(kilitli_sonuc["onerilen_garanti"])
    g_s = g_k if (g_k in sp_dict) else int(saf_sonuc["onerilen_garanti"])
    kp = kp_dict[g_k]
    sp = sp_dict[g_s]

    d_risk = round(float(kp["efektif_cekirdek_riski"]) - float(sp["efektif_cekirdek_riski"]), 1)
    d_13 = round(float(kp["ideal_13p"]) - float(sp["ideal_13p"]), 1)
    d_14 = round(float(kp["ideal_14p"]) - float(sp["ideal_14p"]), 2)
    d_e15 = round(float(kp["hedef_evren_15"]) - float(sp["hedef_evren_15"]), 2)
    d_skor = round(float(kp["puan_oto"]) - float(sp["puan_oto"]), 1)
    d_kapali = int(kp["kapali_say"]) - int(sp["kapali_say"])
    d_banko = int(kp["banko_say"]) - int(sp["banko_say"])

    zararli = bool(
        (not kp["hedef_tam"] and sp["hedef_tam"])
        or (d_skor <= -10.0)
        or (d_risk >= 6.0 and d_13 <= 0.5)
        or (d_13 <= -2.5 and d_14 <= 0.0)
    )
    faydali = bool(
        (not zararli)
        and (d_skor >= 8.0 or (d_risk <= -4.0 and d_13 >= 0.0) or d_13 >= 1.5)
    )

    tablo = [
        {
            "Metrik": "Şablon (B-G0-Ç-K)",
            "Saf Otopilot (0 Kilit)": f"{sp['sablon_str']} ({g_s}G)",
            "Benim Kilitlerim": f"{kp['sablon_str']} ({g_k}G)",
            "Etki (Δ)": f"Banko {d_banko:+d} | Kapalı {d_kapali:+d}",
        },
        {
            "Metrik": "Kapsama / Kolon",
            "Saf Otopilot (0 Kilit)": f"%{sp['kapsama_yuzde']:.1f} ({sp['kolon_say']:,}K)",
            "Benim Kilitlerim": f"%{kp['kapsama_yuzde']:.1f} ({kp['kolon_say']:,}K)",
            "Etki (Δ)": "✅ Tam" if kp["hedef_tam"] else "⚠️ Kapsama Düştü",
        },
        {
            "Metrik": "Efektif Çekirdek Riski (Düşük iyi)",
            "Saf Otopilot (0 Kilit)": f"%{sp['efektif_cekirdek_riski']:.1f}",
            "Benim Kilitlerim": f"%{kp['efektif_cekirdek_riski']:.1f}",
            "Etki (Δ)": f"{d_risk:+.1f}p {'🚨 Risk Arttı' if d_risk >= 5.0 else ('✅ Risk Düştü' if d_risk <= -3.0 else '⚖️ Benzer')}",
        },
        {
            "Metrik": "Hedef Evren 15 İhtimali",
            "Saf Otopilot (0 Kilit)": f"%{sp['hedef_evren_15']:.2f}",
            "Benim Kilitlerim": f"%{kp['hedef_evren_15']:.2f}",
            "Etki (Δ)": f"{d_e15:+.2f}p",
        },
        {
            "Metrik": "İdeal Haftada 13+ / 14+",
            "Saf Otopilot (0 Kilit)": f"%{sp['ideal_13p']:.1f} / %{sp['ideal_14p']:.2f}",
            "Benim Kilitlerim": f"%{kp['ideal_13p']:.1f} / %{kp['ideal_14p']:.2f}",
            "Etki (Δ)": f"13+: {d_13:+.1f}p | 14+: {d_14:+.2f}p",
        },
        {
            "Metrik": "Otopilot Toplam Skoru",
            "Saf Otopilot (0 Kilit)": f"{sp['puan_oto']:.1f}",
            "Benim Kilitlerim": f"{kp['puan_oto']:.1f}",
            "Etki (Δ)": f"{d_skor:+.1f}",
        },
    ]

    return {
        "g_k": g_k, "g_s": g_s,
        "d_risk": d_risk, "d_13": d_13, "d_14": d_14, "d_e15": d_e15,
        "d_skor": d_skor, "d_kapali": d_kapali, "d_banko": d_banko,
        "zararli": zararli, "faydali": faydali,
        "saf_risk": float(sp["efektif_cekirdek_riski"]),
        "kilitli_risk": float(kp["efektif_cekirdek_riski"]),
        "tablo": tablo,
    }


def iddaa_oran_metni_coz_v21(metin):
    """15 satırlık İddaa 1-X-2 oranlarını ayrıştırır; boş/'-' satırları atlar (None döner).
    Örnek: '1.45 3.60 4.80', '1. 1,45 - 3,60 - 4,80', '-' (atla).
    """
    satirlar = [s.strip() for s in str(metin or "").splitlines() if s.strip()]
    if len(satirlar) != 15:
        raise ValueError(f"Tam 15 satır bekleniyor (atlamak istediğiniz maçlara '-' yazabilirsiniz), {len(satirlar)} satır bulundu.")
    sonuc = []
    dolu_say = 0
    for idx, satir in enumerate(satirlar, 1):
        temiz = re.sub(r"^\s*\d{1,2}\s*[.)\-:]\s*", "", satir).strip()
        if not temiz or temiz.lower() in ("-", "—", "yok", "bos", "boş", "skip", "gec", "geç", "0", "0 0 0"):
            sonuc.append(None)
            continue
        temiz_num = temiz.replace(",", ".")
        sayilar = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", temiz_num)]
        if len(sayilar) < 3:
            raise ValueError(f"Satır {idx}: 3 adet ondalıklı oran (1, X, 2) bulunamadı -> '{satir}'")
        o1, ox, o2 = sayilar[-3:]
        if not all(math.isfinite(v) and 1.01 <= v <= 100.0 for v in (o1, ox, o2)):
            raise ValueError(f"Satır {idx}: oranlar 1.01–100.00 aralığında olmalıdır ({o1}, {ox}, {o2}).")
        p1, px, p2 = marj_arindir(o1, ox, o2)
        y1, yx, y2 = olasilik_yumusat(p1, px, p2)
        sonuc.append({"odds": (o1, ox, o2), "probs": (y1, yx, y2)})
        dolu_say += 1
    if dolu_say == 0:
        raise ValueError("Hiç geçerli İddaa oranı satırı bulunamadı.")
    return sonuc, dolu_say


def iddaa_oranlarini_uygula_v21(veriler, oran_listesi, mod="eksik"):
    """Ayrıştırılmış İddaa oranlarını 15 maçlık analiz_verisi listesine şeffaf biçimde uygular."""
    if not isinstance(veriler, list) or len(veriler) != 15 or len(oran_listesi) != 15:
        raise ValueError("İddaa oran uygulaması için tam 15 maç ve 15 satır gereklidir.")
    guncel = []
    uygulanan = 0
    for v, item in zip(veriler, oran_listesi):
        nv = dict(v)
        if item is not None:
            kaynak_str = str(nv.get("kaynak", ""))
            eksik_mi = (not kaynak_str) or ("VERİ YOK" in kaynak_str) or ("Büro Oranı Eksik" in kaynak_str) or ("varsayım" in kaynak_str.lower()) or (int(nv.get("buro_sayisi", 0) or 0) == 0)
            i1, ix, i2 = item["probs"]
            if mod == "eksik":
                if eksik_mi:
                    nv["1"], nv["X"], nv["2"] = i1, ix, i2
                    nv["kaynak"] = "İddaa Oranı (Kullanıcı)"
                    nv["buro_sayisi"] = max(1, int(nv.get("buro_sayisi", 0) or 0))
                    nv["snapshot_utc"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
                    uygulanan += 1
            elif mod == "harman":
                if eksik_mi:
                    nv["1"], nv["X"], nv["2"] = i1, ix, i2
                    nv["kaynak"] = "İddaa Oranı (Kullanıcı)"
                else:
                    y1, yx, y2 = olasilik_yumusat(0.5 * nv["1"] + 0.5 * i1, 0.5 * nv["X"] + 0.5 * ix, 0.5 * nv["2"] + 0.5 * i2)
                    nv["1"], nv["X"], nv["2"] = y1, yx, y2
                    if "İddaa" not in kaynak_str:
                        nv["kaynak"] = f"{kaynak_str} + İddaa"
                nv["buro_sayisi"] = max(1, int(nv.get("buro_sayisi", 0) or 0))
                nv["snapshot_utc"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
                uygulanan += 1
            else:  # "iddaa"
                nv["1"], nv["X"], nv["2"] = i1, ix, i2
                nv["kaynak"] = "İddaa Oranı (Kullanıcı)"
                nv["buro_sayisi"] = max(1, int(nv.get("buro_sayisi", 0) or 0))
                nv["snapshot_utc"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
                uygulanan += 1
        guncel.append(nv)
    return guncel, uygulanan


def sigorta_hedge_hesapla_v21(tahmini_ikramiye, kupon_maliyeti, acik_oranlar):
    """Son maçlarda açıkta kalan sonuç(lar) için Eşit Net Kâr (Dutching) ve Sıfır Zarar (Break-Even) sigorta hesabı.
    acik_oranlar: [(etiket, oran), ...] örn. [('X', 3.40), ('2', 4.50)].
    """
    P = float(tahmini_ikramiye)
    C = float(kupon_maliyeti)
    if not (math.isfinite(P) and P > 0 and math.isfinite(C) and C >= 0):
        raise ValueError("Tahmini ikramiye pozitif, kupon maliyeti negatif olmayan bir sayı olmalıdır.")
    if not acik_oranlar:
        raise ValueError("En az 1 açık sonuç ve oranı girilmelidir.")
    temiz = []
    for etiket, oran in acik_oranlar:
        o = float(oran)
        if not (math.isfinite(o) and o > 1.01):
            raise ValueError(f"'{etiket}' için geçerli bir oran (> 1.01) giriniz.")
        temiz.append((str(etiket), o))

    S = sum(1.0 / o for _, o in temiz)
    if S >= 0.9999:
        return {
            "mumkun": False,
            "S": S,
            "neden": f"Girilen açık oranların zımni olasılık toplamı %{S * 100:.1f} (>= %100); matematiksel sigorta kârı/dengelemesi mümkün değil."
        }

    # Mod A: Eşit Net Kâr (Dutching)
    esit_bahisler = []
    for etiket, o in temiz:
        b = P / o
        esit_bahisler.append({"Sonuç": etiket, "Oran": round(o, 2), "Yatırılacak Tutar (TL)": round(b, 2), "Olası Ödeme (TL)": round(b * o, 2)})
    esit_toplam_sigorta = sum(P / o for _, o in temiz)
    esit_net_kar = P - esit_toplam_sigorta - C
    esit_roi = (esit_net_kar / max(1.0, C + esit_toplam_sigorta)) * 100.0

    # Mod B: Sıfır Zarar / Maliyet Kurtarma (Break-Even)
    kurtar_toplam_sigorta = (C * S) / (1.0 - S)
    kurtar_hedef_odeme = C + kurtar_toplam_sigorta
    kurtar_bahisler = []
    for etiket, o in temiz:
        b = kurtar_hedef_odeme / o
        kurtar_bahisler.append({"Sonuç": etiket, "Oran": round(o, 2), "Yatırılacak Tutar (TL)": round(b, 2), "Olası Ödeme (TL)": round(b * o, 2)})
    kurtar_toto_net = P - C - kurtar_toplam_sigorta

    return {
        "mumkun": True,
        "S": S,
        "esit_kar": {
            "bahisler": esit_bahisler,
            "toplam_sigorta": round(esit_toplam_sigorta, 2),
            "toplam_sermaye": round(C + esit_toplam_sigorta, 2),
            "garanti_net_kar": round(esit_net_kar, 2),
            "roi_yuzde": round(esit_roi, 1),
        },
        "maliyet_kurtarma": {
            "bahisler": kurtar_bahisler,
            "toplam_sigorta": round(kurtar_toplam_sigorta, 2),
            "acik_gelirse_net": 0.0,
            "toto_gelirse_net": round(kurtar_toto_net, 2),
        }
    }


def butceye_gore_sablon_optimize_et(
    veriler, hedef_kolon, garanti_derecesi,
    mutlak_mod=True, hibrit_mod=False, tuzak_aktif=True, risk_politikasi="kati",
    max_banko=None, surpriz_kapatma_odakli=False, ikramiye_filtre_aktif=False, halk_map=None,
    min_kapali=None, raw_cap_override=None, kilitli_secimler=None
):
    """Garanti derecesi (12-15), evren modu, banko tavanı, minimum kapalı maç (min_kapali) ve sürpriz kapatma
    önceliğine duyarlı 15 maçlık şablon kurar.
    """
    if risk_politikasi not in ("kati", "butce_uyumlu"):
        raise ValueError("Gecersiz banko risk politikasi")
    r = max(0, min(3, 15 - int(garanti_derecesi)))
    limit = max(0, min(160000, int(hedef_kolon)))
    if raw_cap_override is not None:
        raw_cap = max(1, min(250000, int(raw_cap_override)))
    elif r == 0 and mutlak_mod:
        raw_cap = limit
    elif not mutlak_mod and r >= 1:
        r_default_cap = {1: 60000, 2: 95000, 3: 165000}.get(r, 95000)
        raw_cap = min(220000, max(limit * 5, r_default_cap))
    else:
        raw_cap = min(60000 if r >= 1 else 160000, max(limit, 60000 if r >= 1 else limit * 2))

    riskler = []
    surpriz_bilgileri = []
    for v in veriler:
        en_b_secim = max(("1", "X", "2"), key=lambda k: v[k])
        h_row = (halk_map or {}).get(int(v["id"]))
        riskler.append(banko_risk16(
            v, [en_b_secim], public=h_row,
            p_threshold=risk_banko_p,
            gap_threshold=risk_gap,
            spread_threshold=risk_spread
        )["reasons"])
        surpriz_bilgileri.append(_mac_surpriz_potansiyeli_v191(v, h_row))

    kilit_dict = kilitli_secimler or {}
    sabit_k = [
        len(kilit_dict[int(v["id"])]) if int(v["id"]) in kilit_dict else None
        for v in veriler
    ]
    kati_min_k = [
        sabit_k[i] if sabit_k[i] is not None else (2 if riskler[i] else 1)
        for i in range(len(veriler))
    ]
    kati_n2 = sum(1 for k in kati_min_k if k == 2)
    kati_n3 = sum(1 for k in kati_min_k if k == 3)
    _mk_kati = int(min_kapali) if (min_kapali is not None and int(min_kapali) > 0) else 0
    _ek_n3 = max(0, _mk_kati - kati_n3)
    _kati_n3_req = kati_n3 + min(_ek_n3, kati_n2)
    _kati_n2_rem = kati_n2 - min(_ek_n3, kati_n2)
    kati_asgari_ham = (2 ** _kati_n2_rem) * (3 ** _kati_n3_req)
    kati_asgari_tahmini = _tahmini_nihai_kolon(_kati_n2_rem, _kati_n3_req, garanti_derecesi, mutlak_mod, hibrit_mod, ikramiye_filtre_aktif)
    kati_korunabilir = (kati_asgari_tahmini <= limit) and (kati_asgari_ham <= raw_cap)
    tuzak_info_list = [
        tuzak_tespit_et_v191(veriler[i], (halk_map or {}).get(int(veriler[i]["id"])), gap_esik=risk_gap)
        for i in range(len(veriler))
    ]
    tuzak_min_k = [
        sabit_k[i] if sabit_k[i] is not None else (
            2 if (tuzak_aktif and tuzak_info_list[i] and tuzak_info_list[i]["kritik_tuzak"]) else 1
        )
        for i in range(len(veriler))
    ]
    _tz_n2 = sum(1 for k in tuzak_min_k if k == 2)
    _tz_n3 = sum(1 for k in tuzak_min_k if k == 3)
    _tz_ek3 = max(0, _mk_kati - _tz_n3)
    _tz_n3_req = _tz_n3 + min(_tz_ek3, _tz_n2)
    _tz_n2_rem = _tz_n2 - min(_tz_ek3, _tz_n2)
    _tz_ham = (2 ** _tz_n2_rem) * (3 ** _tz_n3_req)
    _tz_tah = _tahmini_nihai_kolon(_tz_n2_rem, _tz_n3_req, garanti_derecesi, mutlak_mod, hibrit_mod, ikramiye_filtre_aktif)
    tuzak_korunabilir = tuzak_aktif and (_tz_tah <= limit) and (_tz_ham <= raw_cap)
    if risk_politikasi == "kati" or kati_korunabilir:
        min_k = kati_min_k
    elif tuzak_korunabilir:
        min_k = tuzak_min_k
    else:
        min_k = [sabit_k[i] if sabit_k[i] is not None else 1 for i in range(len(veriler))]
    min_n2 = sum(1 for k in min_k if k == 2)
    min_n3 = sum(1 for k in min_k if k == 3)
    min_ham = (2 ** min_n2) * (3 ** min_n3)
    min_tahmini = _tahmini_nihai_kolon(min_n2, min_n3, garanti_derecesi, mutlak_mod, hibrit_mod, ikramiye_filtre_aktif)

    if limit == 0 or min_tahmini > limit or min_ham > raw_cap:
        secim = min_k
        butceye_gore_sablon_optimize_et.meta = {
            "uygun": False, "minimum_ham": min_ham,
            "minimum_kati_ham": kati_asgari_ham,
            "minimum_tahmini_nihai": min_tahmini,
            "hedef_ham": limit, "hedef_garanti": int(garanti_derecesi),
            "tahmini_nihai": min_tahmini,
            "riskli_banko": sum(bool(r_i) for r_i in riskler),
            "secim_ham": min_ham, "neden": "sifir_butce" if limit == 0 else "risk_banko_vetosu",
            "risk_politikasi": risk_politikasi, "uyarili_bankolar": [],
            "max_banko": max_banko, "banko_tavani_esnetildi": False,
            "surpriz_kapatma_odakli": bool(surpriz_kapatma_odakli),
        }
        return secim

    # (ikili_sayisi, uclu_sayisi) durum uzayinda DP: en fazla 136 durum -> milisaniye duzeyinde kesin cozum.
    dp = {(0, 0): (0.0, ())}
    for i, v in enumerate(veriler):
        probs = sorted((max(0., float(v[k])) for k in ("1", "X", "2")), reverse=True)
        den = max(1e-12, sum(probs))
        surp_skor, tuzak_fark, _ = surpriz_bilgileri[i]
        kararsiz_ceza = 0.02 if (tuzak_aktif and float(v.get("piyasa_std", 0.0) or 0.0) >= 2.2) else 0.0
        _ti_dp = tuzak_info_list[i]
        tuzak_ceza = (0.35 + 0.015 * max(0.0, tuzak_fark - 12.0)) if (tuzak_aktif and _ti_dp and _ti_dp["kritik_tuzak"]) else (0.06 if (tuzak_aktif and _ti_dp and (_ti_dp["populer_favori"] or _ti_dp["uyari_tuzak"])) else 0.0)
        new = {}
        k_secenekler = (sabit_k[i],) if sabit_k[i] is not None else tuple(range(min_k[i], 4))
        for (n2, n3), (score, path) in dp.items():
            for k in k_secenekler:
                nn2 = n2 + (1 if k == 2 else 0)
                nn3 = n3 + (1 if k == 3 else 0)
                raw = (2 ** nn2) * (3 ** nn3)
                if raw > raw_cap:
                    continue
                penalty = (0.035 * len(riskler[i]) + kararsiz_ceza + tuzak_ceza) if (risk_politikasi == "butce_uyumlu" and k == 1) else ((kararsiz_ceza + tuzak_ceza) if k == 1 else 0.0)
                surp_bonus = 0.0
                if surpriz_kapatma_odakli:
                    if k == 3:
                        surp_bonus = 0.145 * surp_skor
                    elif k == 2:
                        surp_bonus = 0.025 * surp_skor
                    elif k == 1 and (probs[0] / den < 0.64 or tuzak_fark >= 10.0):
                        surp_bonus = -0.075 * surp_skor
                val = score + math.log(max(1e-12, sum(probs[:k]) / den)) - penalty + surp_bonus
                st_key = (nn2, nn3)
                if st_key not in new or val > new[st_key][0]:
                    new[st_key] = (val, path + (k,))
        dp = new
        if not dp:
            raise RuntimeError("Butce/Banko DP durumu beklenmedik bicimde bosaldi.")

    gecerli_tumu = []
    gecerli_tam_uyumlu = []
    gecerli_kapali_uyumlu = []
    gecerli_banko_uyumlu = []
    n_mac = len(veriler)
    mk_hedef = int(min_kapali) if (min_kapali is not None and int(min_kapali) > 0) else 0
    for (n2, n3), (score, path) in dp.items():
        est = _tahmini_nihai_kolon(n2, n3, garanti_derecesi, mutlak_mod, hibrit_mod, ikramiye_filtre_aktif)
        if est <= limit:
            raw = (2 ** n2) * (3 ** n3)
            n1 = n_mac - n2 - n3
            aday = (score, raw, est, n1, n3, path)
            gecerli_tumu.append(aday)
            b_ok = (max_banko is None or n1 <= int(max_banko))
            k_ok = (n3 >= mk_hedef)
            if b_ok and k_ok:
                gecerli_tam_uyumlu.append(aday)
            if k_ok:
                gecerli_kapali_uyumlu.append(aday)
            if b_ok:
                gecerli_banko_uyumlu.append(aday)

    if not gecerli_tumu:
        secim = min_k
        butceye_gore_sablon_optimize_et.meta = {
            "uygun": False, "minimum_ham": min_ham,
            "minimum_kati_ham": kati_asgari_ham,
            "minimum_tahmini_nihai": min_tahmini,
            "hedef_ham": limit, "hedef_garanti": int(garanti_derecesi),
            "tahmini_nihai": min_tahmini,
            "riskli_banko": sum(bool(r_i) for r_i in riskler),
            "secim_ham": min_ham, "neden": "butce_yetersiz",
            "risk_politikasi": risk_politikasi, "uyarili_bankolar": [],
            "max_banko": max_banko, "min_kapali": min_kapali,
            "banko_tavani_esnetildi": False,
            "surpriz_kapatma_odakli": bool(surpriz_kapatma_odakli),
        }
        return secim

    banko_tavani_esnetildi = False
    if gecerli_tam_uyumlu:
        score, ham, est_nihai, n1_sec, n3_sec, path = max(gecerli_tam_uyumlu, key=lambda x: (x[0], x[4], x[1]))
    elif mk_hedef > 0 and gecerli_kapali_uyumlu:
        # Kapalı maç koruması (sürpriz gücü) önceliklidir; en az bankolu kapalı-uyumlu şablon seçilir.
        banko_tavani_esnetildi = (max_banko is not None)
        min_n1_k = min(x[3] for x in gecerli_kapali_uyumlu)
        aday_k = [x for x in gecerli_kapali_uyumlu if x[3] == min_n1_k]
        score, ham, est_nihai, n1_sec, n3_sec, path = max(aday_k, key=lambda x: (x[0], x[4], x[1]))
    elif gecerli_banko_uyumlu:
        if mk_hedef > 0:
            max_n3_b = max(x[4] for x in gecerli_banko_uyumlu)
            aday_b = [x for x in gecerli_banko_uyumlu if x[4] == max_n3_b]
            score, ham, est_nihai, n1_sec, n3_sec, path = max(aday_b, key=lambda x: (x[0], x[1]))
        else:
            score, ham, est_nihai, n1_sec, n3_sec, path = max(gecerli_banko_uyumlu, key=lambda x: (x[0], x[1]))
    else:
        banko_tavani_esnetildi = True
        min_n1_mumkun = min(x[3] for x in gecerli_tumu)
        en_az_bankolular = [x for x in gecerli_tumu if x[3] == min_n1_mumkun]
        score, ham, est_nihai, n1_sec, n3_sec, path = max(en_az_bankolular, key=lambda x: (x[4], x[0], x[1]))

    uyarili = [
        {"sira": i + 1, "mac": str(v.get("mac", i + 1)), "nedenler": list(riskler[i])}
        for i, (v, k) in enumerate(zip(veriler, path)) if k == 1 and riskler[i]
    ]
    butceye_gore_sablon_optimize_et.meta = {
        "uygun": True, "minimum_ham": min_ham,
        "minimum_kati_ham": kati_asgari_ham,
        "minimum_tahmini_nihai": min_tahmini,
        "hedef_ham": limit, "hedef_garanti": int(garanti_derecesi),
        "tahmini_nihai": est_nihai,
        "riskli_banko": sum(bool(r_i) for r_i in riskler),
        "secim_ham": ham, "neden": None, "risk_politikasi": risk_politikasi,
        "uyarili_bankolar": uyarili,
        "max_banko": max_banko, "secilen_banko": int(n1_sec),
        "banko_tavani_esnetildi": banko_tavani_esnetildi,
        "surpriz_kapatma_odakli": bool(surpriz_kapatma_odakli),
    }
    return list(path)


def tam_otonom_analiz(mac_verileri, strateji, aktif_sablon=None):
    en_yuksek = [max(v["1"], v["X"], v["2"]) for v in mac_verileri]
    hz = float(np.mean(en_yuksek))

    if "Favori" in strateji:
        ai_banko, ai_cifte = max(50, int(hz + 2)), max(35, int(hz - 9))
    elif "Belirsizlik" in strateji:
        ai_banko, ai_cifte = max(58, int(hz + 8)), max(40, int(hz - 4))
    else:
        ai_banko, ai_cifte = max(54, int(hz + 5)), max(37, int(hz - 7))

    if aktif_sablon is None:
        aktif_sablon = [["1", "X", "2"]] * 15

    banko_1 = sum(1 for s in aktif_sablon if s == ["1"])
    acik_1 = sum(1 for s in aktif_sablon if "1" in s)
    banko_x = sum(1 for s in aktif_sablon if s == ["X"])
    acik_x = sum(1 for s in aktif_sablon if "X" in s)
    banko_2 = sum(1 for s in aktif_sablon if s == ["2"])
    acik_2 = sum(1 for s in aktif_sablon if "2" in s)

    exp_1 = sum((v["1"] / sum(v[k] for k in s)) for v, s in zip(mac_verileri, aktif_sablon) if "1" in s)
    exp_x = sum((v["X"] / sum(v[k] for k in s)) for v, s in zip(mac_verileri, aktif_sablon) if "X" in s)
    exp_2 = sum((v["2"] / sum(v[k] for k in s)) for v, s in zip(mac_verileri, aktif_sablon) if "2" in s)

    aralik_1 = (max(banko_1, int(round(exp_1)) - 3), min(acik_1, int(round(exp_1)) + 3))
    aralik_x = (max(banko_x, max(0, int(round(exp_x)) - 3)), min(acik_x, int(round(exp_x)) + 3))
    aralik_2 = (max(banko_2, int(round(exp_2)) - 3), min(acik_2, int(round(exp_2)) + 3))

    zorunlu_fav, acik_fav, exp_fav = 0, 0, 0.0
    zorunlu_plase, acik_plase, exp_plase = 0, 0, 0.0
    zorunlu_surp, acik_surp, exp_surp = 0, 0, 0.0

    for v, s in zip(mac_verileri, aktif_sablon):
        sirali_tercihler = _mac_kademe_sirala_v212(v)
        f_harf, p_harf, u_harf = sirali_tercihler[0], sirali_tercihler[1], sirali_tercihler[2]
        toplam_s = max(1.0, float(sum(v[k] for k in s)))

        if s == [f_harf]:
            zorunlu_fav += 1
        if f_harf in s:
            acik_fav += 1
            exp_fav += v[f_harf] / toplam_s

        if s == [p_harf]:
            zorunlu_plase += 1
        if p_harf in s:
            acik_plase += 1
            exp_plase += v[p_harf] / toplam_s

        if s == [u_harf]:
            zorunlu_surp += 1
        if u_harf in s:
            acik_surp += 1
            exp_surp += v[u_harf] / toplam_s

    if "Favori" in strateji:
        fav_aralik = (max(zorunlu_fav, int(round(exp_fav)) - 2), min(acik_fav, int(round(exp_fav)) + 3))
        plase_aralik = (max(zorunlu_plase, int(round(exp_plase)) - 3), min(acik_plase, int(round(exp_plase)) + 2))
        surpriz_aralik = (zorunlu_surp, min(acik_surp, max(zorunlu_surp + 2, int(math.ceil(exp_surp)) + 2)))
        z_zarf = (-1.65, 2.50)
    elif "Belirsizlik" in strateji:
        fav_aralik = (max(zorunlu_fav, int(round(exp_fav)) - 4), min(acik_fav, max(zorunlu_fav + 2, int(round(exp_fav)) + 2)))
        plase_aralik = (max(zorunlu_plase, int(round(exp_plase)) - 2), min(acik_plase, int(round(exp_plase)) + 3))
        surpriz_aralik = (max(zorunlu_surp, int(round(exp_surp)) - 2), min(acik_surp, max(zorunlu_surp + 3, int(math.ceil(exp_surp)) + 3)))
        z_zarf = (-2.35, 1.85)
    else:
        fav_aralik = (max(zorunlu_fav, int(round(exp_fav)) - 3), min(acik_fav, int(round(exp_fav)) + 3))
        plase_aralik = (max(zorunlu_plase, int(round(exp_plase)) - 3), min(acik_plase, int(round(exp_plase)) + 3))
        surpriz_aralik = (zorunlu_surp, min(acik_surp, max(zorunlu_surp + 2, int(math.ceil(exp_surp)) + 2)))
        z_zarf = (-1.95, 2.25)

    return {
        "1": aralik_1,
        "X": aralik_x,
        "2": aralik_2,
        "fav": fav_aralik,
        "plase": plase_aralik,
        "surpriz": surpriz_aralik,
        "z_zarf": z_zarf,
        "ardisik_1": 15,
        "ardisik_x": 15,
        "ardisik_2": 15,
        "banko_siniri": ai_banko,
        "cifte_siniri": ai_cifte,
        "zorluk_skoru": hz
    }


def halk_verisi_oku16(file, expected_ids):
    """User supplied marginal percentages. No inference of provenance."""
    d = pd.read_csv(_csv_tamponu(file), dtype={"fixture_id":"string"})
    required = {"fixture_id", "h1", "hx", "h2", "source", "snapshot"}
    if not required <= set(d.columns):
        raise ValueError("Gerekli sütunlar: fixture_id,h1,hx,h2,source,snapshot")
    if d.fixture_id.isna().any() or d.fixture_id.duplicated().any():
        raise ValueError("Boş veya mükerrer maç ID'si.")
    if any(not str(x).isdigit() for x in d.fixture_id):
        raise ValueError("Maç ID sayısal olmalı.")
    ids = [int(x) for x in d.fixture_id]
    if len(ids)!=len(set(ids)) or not set(ids) <= set(map(int, expected_ids)):
        raise ValueError("Dosya bu bültene ait olmayan veya tekrarlı maç içeriyor.")
    q = d[["h1","hx","h2"]].apply(pd.to_numeric, errors="raise").to_numpy(float)
    if not np.isfinite(q).all() or (q<0).any() or (q>100).any() or (abs(q.sum(axis=1)-100)>0.2).any():
        raise ValueError("Halk oranları 0–100 olmalı ve her satır yaklaşık 100 etmelidir.")
    if d.source.isna().any() or d.source.astype(str).str.strip().eq("").any():
        raise ValueError("Kaynak bilgisi boş olamaz.")
    if not d.snapshot.astype(str).str.contains(r"(?:Z|[+-]\d{2}:?\d{2})$",regex=True).all():
        raise ValueError("Snapshot ISO 8601 saat dilimi içermeli.")
    times=pd.to_datetime(d.snapshot,utc=True,errors="raise")
    if (times>pd.Timestamp.now(tz="UTC")).any():
        raise ValueError("Gelecek tarihli snapshot olamaz.")
    return {i:{"q":(row/row.sum()).tolist(),"source":str(src),"snapshot":str(t)} for i,row,src,t in zip(ids,q,d.source,times)}


def banko_risk16(v, selected, public=None, p_threshold=65, gap_threshold=15, spread_threshold=2.5):
    keys=("1","X","2")
    p=np.asarray([v[k] for k in keys],float)
    if not np.isfinite(p).all() or (p<0).any() or p.sum()<=0:
        raise ValueError("Geçersiz model olasılığı")
    p=p/p.sum(); order=np.argsort(-p,kind="stable"); fav=int(order[0]); second=int(order[1])
    entropy=float(-np.sum(p*np.log(np.maximum(p,1e-15)))/np.log(3))
    ix=keys.index(selected[0]) if len(selected)==1 else fav
    source=str(v.get("kaynak", "")); missing=not source or "VERİ YOK" in source
    spread=float(v.get("piyasa_std",0) or 0); bureau=int(v.get("buro_sayisi",0) or 0)
    data_limited=missing or bureau<2
    q=np.asarray(public["q"],float) if public is not None else None
    gap=None if q is None else float((q[ix]-p[ix])*100)
    reasons=[]
    if data_limited: reasons.append("Sınırlı kaynak")
    if spread>=spread_threshold: reasons.append("Piyasa sapması")
    if p[ix]*100<p_threshold: reasons.append("Olasılık eşiği altında")
    if gap is not None and gap>=gap_threshold: reasons.append("Halk-model farkı yüksek")
    if ix!=fav: reasons.append("Model favorisi dışında")
    if entropy>=.9: reasons.append("Yüksek belirsizlik")
    return {"favori":keys[fav],"incelenen":keys[ix],"p":float(p[ix]),"entropy":entropy,
            "margin":float((p[fav]-p[second])*100),"gap":gap,"reasons":reasons,
            "halk":None if q is None else float(q[ix]),"covered":float(sum(p[keys.index(k)] for k in selected)),
            "p_all":p}


def banko_hata_dagilimi16(probabilities):
    # Independent Bernoulli error count, descriptive scenario analysis only.
    out=np.array([1.0])
    for p in probabilities:
        if not np.isfinite(p) or not 0<=p<=1: raise ValueError("Geçersiz olasılık")
        out=np.convolve(out,[p,1-p])
    return out


def tablo_verisi_olustur(veriler, limitler, tuzak_aktif=True, mod="ai", ozel_durumlar=None, risk_politikasi="kati", halk_map=None, kilitli_secimler=None, g0_indeksleri=None):
    satirlar = []
    tum_sirali = sorted(
        [m["id"] for m in veriler],
        key=lambda x: max(
            next(item for item in veriler if item["id"] == x)["1"],
            next(item for item in veriler if item["id"] == x)["X"],
            next(item for item in veriler if item["id"] == x)["2"]
        ),
        reverse=True
    )

    for idx_v, v in enumerate(veriler):
        s = sorted([(v["1"], "1"), (v["X"], "X"), (v["2"], "2")], reverse=True)
        en_b_oran, en_b_secim = s[0][0], s[0][1]
        cifte_secim = akilli_cifte_sec(v)
        sira_idx = tum_sirali.index(v["id"])
        h_row = (halk_map or {}).get(int(v["id"]))
        tuzak_info = tuzak_tespit_et_v191(v, h_row, gap_esik=risk_gap)

        kirilgan_tuzak_mi = bool(tuzak_info and tuzak_info["kritik_tuzak"])
        kararsiz_mi = v.get("piyasa_std", 0.0) >= 2.2

        _kilit_sec = (kilitli_secimler or {}).get(int(v["id"]))
        _g0_set = set(g0_indeksleri or [])
        if _kilit_sec is not None:
            secim = list(_kilit_sec)
            g1 = (len(secim) == 2 and en_b_oran >= 44 and idx_v not in _g0_set)
            g2 = (len(secim) == 3 or (len(secim) == 2 and en_b_oran < 44)) and (idx_v not in _g0_set)
        elif mod == "butce_oto" and ozel_durumlar is not None:
            k_tip = ozel_durumlar[idx_v]
            if k_tip == 1:
                secim = [en_b_secim]
                g1, g2 = False, False
            elif k_tip == 2:
                secim = cifte_secim
                g1 = True if en_b_oran >= 44 else False
                g2 = True if en_b_oran < 44 else False
            else:
                secim = ["1", "X", "2"]
                g1, g2 = False, True
        elif mod == "15_banko":
            secim = [en_b_secim]
            g1, g2 = False, False
        elif mod == "super_eko_5b_6c_4k":
            if sira_idx < 5:
                secim = [en_b_secim]
                g1, g2 = False, False
            elif sira_idx < 11:
                secim = cifte_secim
                g1 = True if sira_idx < 8 else False
                g2 = True if sira_idx >= 8 else False
            else:
                secim = ["1", "X", "2"]
                g1, g2 = False, True
        elif mod == "sendika_3b_6c_6k":
            if sira_idx < 3:
                secim = [en_b_secim]
                g1, g2 = False, False
            elif sira_idx < 9:
                secim = cifte_secim
                g1 = True if sira_idx < 6 else False
                g2 = True if sira_idx >= 6 else False
            else:
                secim = ["1", "X", "2"]
                g1, g2 = False, True
        else:
            if en_b_oran >= max(limitler["banko_siniri"], risk_banko_p) and not banko_risk16(v, [en_b_secim], p_threshold=risk_banko_p, gap_threshold=risk_gap, spread_threshold=risk_spread)["reasons"]:
                secim = [en_b_secim]
                g1, g2 = False, False
            elif (en_b_oran >= limitler["cifte_siniri"] or sira_idx < 11) and not (tuzak_aktif and kirilgan_tuzak_mi and sira_idx >= 11):
                secim = cifte_secim
                g1 = True if en_b_oran >= 45 else False
                g2 = True if en_b_oran < 45 else False
            else:
                secim = ["1", "X", "2"]
                g1, g2 = False, True

        # Katı politika: mevcut v17 banko vetosu aynen korunur.
        # Dinamik bütçe modunda veto yerine görünür teşhis uygulanır; bu seçim
        # yalnız "butce_oto" için geçerlidir, diğer hazır şablonlar korunur.
        if _kilit_sec is None and len(secim)==1 and not (mod == "butce_oto" and risk_politikasi == "butce_uyumlu") :
            risk=banko_risk16(v,secim,p_threshold=risk_banko_p,gap_threshold=risk_gap,spread_threshold=risk_spread)
            if risk['reasons']:
                secim=akilli_cifte_sec(v)  # riskli banko iki işaretle korunur; kaynak yoksa analiz uyarısı vardır.
                g1, g2 = True, False
        teshis_list = banko_risk16(v,[en_b_secim],public=h_row,p_threshold=risk_banko_p,gap_threshold=risk_gap,spread_threshold=risk_spread)["reasons"]
        if tuzak_info and tuzak_info["kritik_tuzak"]:
            teshis_list = [f"🚨 TUZAK ({tuzak_info['halk_tercihi']} +{tuzak_info['fark_puan']:.0f}p)"] + [x for x in teshis_list if "Halk-model" not in x]
        elif tuzak_info and tuzak_info["uyari_tuzak"]:
            teshis_list = [f"⚠️ Şişkin ({tuzak_info['halk_tercihi']} +{tuzak_info['fark_puan']:.0f}p)"] + teshis_list
        if idx_v in _g0_set:
            g1, g2 = False, False
            teshis_list = ["🛡️ G0 Çekirdek (Maks 1 Hata)"] + teshis_list
        if _kilit_sec is not None:
            teshis_list = [f"🔒 KİLİTLİ ({'-'.join(_kilit_sec)})"] + teshis_list
        teshis = "; ".join(teshis_list) or "Eşik uyarısı yok"

        satirlar.append({
            "Sıra": v["bulten_no"],
            "ID": v["id"],
            "Lig": v.get("lig", "-"),
            "Karşılaşma": v["mac"],
            "1 (%)": v["1"],
            "X (%)": v["X"],
            "2 (%)": v["2"],
            "Halk 1 (%)": h_row["h1"] if h_row else np.nan,
            "Halk X (%)": h_row["hx"] if h_row else np.nan,
            "Halk 2 (%)": h_row["h2"] if h_row else np.nan,
            "Halk (%)": None,
            "Analiz": teshis,
            "1": "1" in secim,
            "X": "X" in secim,
            "2": "2" in secim,
            "🌟 G1": g1,
            "🔥 G2": g2
        })
    return pd.DataFrame(satirlar)


def analitik_shannon_parametreleri(sablon, mac_verileri):
    toplam_mu = 0.0
    toplam_var = 0.0
    norm_log_mat = np.zeros((15, 3), dtype=np.float32)
    harita = {"1": 0, "X": 1, "2": 2}

    for m_i, (v, s) in enumerate(zip(mac_verileri, sablon)):
        if len(s) <= 1:
            sec_kod = harita[s[0]]
            norm_log_mat[m_i, sec_kod] = 0.0
            continue
        p_ham = np.array([max(1.0, float(v[k])) for k in s], dtype=float)
        p_norm = p_ham / np.sum(p_ham)
        log_p = np.log(np.maximum(p_norm, 1e-4))
        for idx_k, k in enumerate(s):
            norm_log_mat[m_i, harita[k]] = float(log_p[idx_k])

        beklenen_log = float(np.sum(p_norm * log_p))
        beklenen_kare = float(np.sum(p_norm * (log_p ** 2)))
        toplam_mu += beklenen_log
        toplam_var += max(0.0, beklenen_kare - (beklenen_log ** 2))

    return toplam_mu, math.sqrt(max(1e-6, toplam_var)), norm_log_mat


def vektorel_filtrele(
    sablon, mac_verileri, limitler,
    g1_indeksleri, g1_aralik,
    g2_indeksleri, g2_aralik,
    log_zarf_aktif=True,
    kademe_aktif=True,
    entropi_aktif=False,
    homojen_aktif=False,
    kati_filtre=False,
    public_prob=None,
    crowd_strength=0.0,
    ikramiye_filtre_aktif=False,
    ikramiye_max_fav=10,
    ikramiye_min_fav_disi=4,
    ikramiye_min_agir_surp=1,
    ikramiye_z_ust_tavan=0.90,
    ikramiye_populer_ele_yuzde=0,
    g0_indeksleri=None,
    g0_max_hata=1
):
    harita = {"1": 0, "X": 1, "2": 2}
    ters = np.array(["1", "X", "2"])
    grids = np.meshgrid(*[[harita[s] for s in m] for m in sablon], indexing="ij")
    ham_matris = np.stack(grids, axis=-1).reshape(-1, 15).astype(np.int8)
    matris = ham_matris
    esnetilenler = []

    min_kabul_edilebilir = 1 if kati_filtre else max(1, min(8, len(ham_matris) // 20))

    oran_mat = np.array([[v["1"], v["X"], v["2"]] for v in mac_verileri], dtype=np.float32)
    # Model olasiliklarini halk tercihi sanmak yasak: bos veri = yalniz model skoru.

    sira_mat = np.argsort(-oran_mat, axis=1, kind="stable")
    kademe_haritasi = np.zeros((15, 3), dtype=np.int8)
    for m_i in range(15):
        kademe_haritasi[m_i, sira_mat[m_i, 0]] = 0
        kademe_haritasi[m_i, sira_mat[m_i, 1]] = 1
        kademe_haritasi[m_i, sira_mat[m_i, 2]] = 2

    def filtre_uygula(mevcut_mat, maske, etiket):
        kalan = int(np.sum(maske))
        if kati_filtre:
            return mevcut_mat[maske]
        if kalan >= min_kabul_edilebilir or (kalan > 0 and len(mevcut_mat) < min_kabul_edilebilir):
            return mevcut_mat[maske]
        esnetilenler.append(etiket)
        return mevcut_mat

    c1 = np.sum(matris == 0, axis=1)
    cx = np.sum(matris == 1, axis=1)
    c2 = np.sum(matris == 2, axis=1)
    maske_1x2 = (
        (c1 >= limitler["1"][0]) & (c1 <= limitler["1"][1]) &
        (cx >= limitler["X"][0]) & (cx <= limitler["X"][1]) &
        (c2 >= limitler["2"][0]) & (c2 <= limitler["2"][1])
    )
    matris = filtre_uygula(matris, maske_1x2, "1-X-2 Adet Sınırı")

    if g0_indeksleri and len(g0_indeksleri) > 0 and len(matris) > 0:
        g0_idx = np.array(g0_indeksleri, dtype=int)
        g0_kademeler = kademe_haritasi[g0_idx[None, :], matris[:, g0_idx]]
        g0_hatalar = np.sum(g0_kademeler > 0, axis=1)
        m_g0 = (g0_hatalar <= int(g0_max_hata))
        matris = filtre_uygula(matris, m_g0, f"G0 Çekirdek (Maks {int(g0_max_hata)} Hata)")

    if len(g1_indeksleri) > 0 and len(matris) > 0:
        g1_idx = np.array(g1_indeksleri, dtype=int)
        g1_kademeler = kademe_haritasi[g1_idx[None, :], matris[:, g1_idx]]
        g1_hatalar = np.sum(g1_kademeler > 0, axis=1)
        m_g1 = (g1_hatalar >= g1_aralik[0]) & (g1_hatalar <= g1_aralik[1])
        matris = filtre_uygula(matris, m_g1, "G1 Favori Güvencesi")

    if len(g2_indeksleri) > 0 and len(matris) > 0:
        g2_idx = np.array(g2_indeksleri, dtype=int)
        g2_kademeler = kademe_haritasi[g2_idx[None, :], matris[:, g2_idx]]
        g2_surprizler = np.sum(g2_kademeler > 0, axis=1)
        m_g2 = (g2_surprizler >= g2_aralik[0]) & (g2_surprizler <= g2_aralik[1])
        matris = filtre_uygula(matris, m_g2, "G2 Plase/Sürpriz Filtresi")

    if kademe_aktif and len(matris) > 0:
        sec_kademe = kademe_haritasi[np.arange(15), matris]
        fav_say = np.sum(sec_kademe == 0, axis=1)
        plase_say = np.sum(sec_kademe == 1, axis=1)
        surp_say = np.sum(sec_kademe == 2, axis=1)
        maske_kademe = (
            (fav_say >= limitler["fav"][0]) & (fav_say <= limitler["fav"][1]) &
            (plase_say >= limitler["plase"][0]) & (plase_say <= limitler["plase"][1]) &
            (surp_say >= limitler["surpriz"][0]) & (surp_say <= limitler["surpriz"][1])
        )
        matris = filtre_uygula(matris, maske_kademe, "Favori/Plase/Sürpriz Bütçesi")

    if log_zarf_aktif and len(matris) > 0:
        teo_mu, teo_sigma, norm_log_mat = analitik_shannon_parametreleri(sablon, mac_verileri)
        if teo_sigma > 1e-4:
            log_l = np.sum(norm_log_mat[np.arange(15), matris], axis=1)
            z_skor = (log_l - teo_mu) / teo_sigma
            z_alt, z_ust = limitler.get("z_zarf", (-1.95, 2.25))
            maske_log = (z_skor >= z_alt) & (z_skor <= z_ust)
            matris = filtre_uygula(matris, maske_log, "Shannon Log-Olasılık Zarfı")

    for deger, anahtar, etiket in [(0, "ardisik_1", "Ardışık 1"), (1, "ardisik_x", "Ardışık X"), (2, "ardisik_2", "Ardışık 2")]:
        max_ard = int(limitler[anahtar])
        if 1 <= max_ard < 15 and len(matris) > 0:
            pencereler = sliding_window_view(matris == deger, window_shape=max_ard + 1, axis=1)
            ardisik_ihlal = np.any(np.all(pencereler, axis=2), axis=1)
            matris = filtre_uygula(matris, ~ardisik_ihlal, etiket)

    if homojen_aktif and len(matris) > 0:
        sec_kademe_h = kademe_haritasi[np.arange(15), matris]
        ilk_yari_surpriz = np.sum(sec_kademe_h[:, :7] == 2, axis=1)
        son_yari_surpriz = np.sum(sec_kademe_h[:, 7:] == 2, axis=1)
        homojen_maske = (ilk_yari_surpriz <= 3) & (son_yari_surpriz <= 3)
        matris = filtre_uygula(matris, homojen_maske, "Alt/Üst Homojenlik")

    if entropi_aktif and len(matris) > 0:
        gecis_sayisi = np.sum(matris[:, 1:] != matris[:, :-1], axis=1)
        periyot_3 = np.sum(matris[:, 3:] == matris[:, :-3], axis=1)
        entropi_maske = (gecis_sayisi >= 4) & (gecis_sayisi <= 14) & (periyot_3 <= 10)
        matris = filtre_uygula(matris, entropi_maske, "Simetrik Dizilim (Entropi)")

    ikramiye_meta = {
        "aktif": bool(ikramiye_filtre_aktif),
        "elenen_ucuz_kolon": 0,
        "eff_max_fav": None,
        "eff_min_fav_disi": None,
        "eff_min_agir_surp": None,
        "populer_elenen": 0,
        "sablon_kisit_uyari": []
    }
    if ikramiye_filtre_aktif and len(matris) > 0:
        onceki_adet = len(matris)
        # Şablon kapasitesine duyarlı sınırlar: örn. şablonda 0 kapalı maç varsa 3. tercih imkânsız olduğu için 0'a çekilir ve uyarılır.
        zorunlu_fav_say = 0
        acik_fav_disi_say = 0
        acik_agir_surp_say = 0
        for m_i, s_mac in enumerate(sablon):
            s_kodlar = [harita[ch] for ch in s_mac]
            f_kod = int(sira_mat[m_i, 0])
            u_kod = int(sira_mat[m_i, 2])
            if s_kodlar == [f_kod]:
                zorunlu_fav_say += 1
            if any(k != f_kod for k in s_kodlar):
                acik_fav_disi_say += 1
            if u_kod in s_kodlar:
                acik_agir_surp_say += 1

        eff_max_fav = max(zorunlu_fav_say, int(ikramiye_max_fav))
        eff_min_fav_disi = min(acik_fav_disi_say, int(ikramiye_min_fav_disi))
        eff_min_agir_surp = min(acik_agir_surp_say, int(ikramiye_min_agir_surp))
        if eff_max_fav > int(ikramiye_max_fav):
            ikramiye_meta["sablon_kisit_uyari"].append(f"Şablonda {zorunlu_fav_say} favori banko var; favori tavanı {eff_max_fav}'e çekildi.")
        if eff_min_fav_disi < int(ikramiye_min_fav_disi):
            ikramiye_meta["sablon_kisit_uyari"].append(f"Şablonda favori dışı açık maç {acik_fav_disi_say}; alt sınır {eff_min_fav_disi}'e çekildi.")
        if eff_min_agir_surp < int(ikramiye_min_agir_surp):
            ikramiye_meta["sablon_kisit_uyari"].append(f"Şablonda 3. tercih (kapalı) maç {acik_agir_surp_say}; ağır sürpriz alt sınırı {eff_min_agir_surp}'e çekildi.")

        sec_k_ikr = kademe_haritasi[np.arange(15), matris]
        fav_say_ikr = np.sum(sec_k_ikr == 0, axis=1)
        fav_disi_ikr = 15 - fav_say_ikr
        agir_surp_ikr = np.sum(sec_k_ikr == 2, axis=1)
        maske_ikr_band = (
            (fav_say_ikr <= eff_max_fav) &
            (fav_disi_ikr >= eff_min_fav_disi) &
            (agir_surp_ikr >= eff_min_agir_surp)
        )
        matris = filtre_uygula(matris, maske_ikr_band, "İkramiye Bandı (Favori/Sürpriz)")

        if len(matris) > 0 and float(ikramiye_z_ust_tavan) < 2.24:
            teo_mu_i, teo_sigma_i, norm_log_mat_i = analitik_shannon_parametreleri(sablon, mac_verileri)
            if teo_sigma_i > 1e-4:
                log_l_i = np.sum(norm_log_mat_i[np.arange(15), matris], axis=1)
                z_skor_i = (log_l_i - teo_mu_i) / teo_sigma_i
                matris = filtre_uygula(matris, z_skor_i <= float(ikramiye_z_ust_tavan), "İkramiye Bandı (Üst Kolaylık Tavanı)")

        if len(matris) > 10 and public_prob is not None and int(ikramiye_populer_ele_yuzde) > 0:
            q_arr = np.asarray(public_prob, dtype=float)
            if q_arr.shape == (15, 3) and np.isfinite(q_arr).all():
                halk_log = np.sum(np.log(np.clip(q_arr[np.arange(15), matris], 0.01, 1.0)), axis=1)
                esik_pop = float(np.percentile(halk_log, 100.0 - float(ikramiye_populer_ele_yuzde)))
                once_pop = len(matris)
                matris = filtre_uygula(matris, halk_log <= esik_pop, "İkramiye Bandı (Popüler Halk Elemesi)")
                ikramiye_meta["populer_elenen"] = max(0, once_pop - len(matris))

        ikramiye_meta["elenen_ucuz_kolon"] = max(0, onceki_adet - len(matris))
        ikramiye_meta["eff_max_fav"] = eff_max_fav
        ikramiye_meta["eff_min_fav_disi"] = eff_min_fav_disi
        ikramiye_meta["eff_min_agir_surp"] = eff_min_agir_surp
    vektorel_filtrele.meta = ikramiye_meta

    hibrit_maske = np.ones(len(ham_matris), dtype=bool)
    ham_kademeler = kademe_haritasi[np.arange(15), ham_matris]

    if len(g2_indeksleri) >= 1:
        g2_idx_h = np.array(g2_indeksleri, dtype=int)
        g2_surp_h = np.sum(ham_kademeler[:, g2_idx_h] > 0, axis=1)
        g2_agir_h = np.sum(ham_kademeler[:, g2_idx_h] == 2, axis=1)
        hibrit_maske &= (
            (g2_surp_h >= g2_aralik[0]) &
            (g2_surp_h <= g2_aralik[1]) &
            (g2_agir_h <= max(1, int(math.ceil(g2_aralik[1] * 0.65))))
        )
    if not kati_filtre and int(np.sum(hibrit_maske)) < 4:
        esnetilenler.append("Hibrit G2 (çok dar)")
        hibrit_matris = ham_matris
    else:
        hibrit_matris = ham_matris[hibrit_maske]

    secilen_oranlar = oran_mat[np.arange(15), matris]
    puanlar = np.sum(secilen_oranlar, axis=1)
    kompozit_skor = v173_skor_olustur(matris, oran_mat, public_prob, crowd_strength)

    ham_oranlar = oran_mat[np.arange(15), ham_matris]
    ham_puanlar = np.sum(ham_oranlar, axis=1)
    ham_kompozit = v173_skor_olustur(ham_matris, oran_mat, public_prob, crowd_strength)
    ham_idx = np.argsort(ham_kompozit,kind='stable')[::-1]

    hib_oranlar = oran_mat[np.arange(15), hibrit_matris]
    hib_puanlar = np.sum(hib_oranlar, axis=1)
    hib_kompozit = v173_skor_olustur(hibrit_matris, oran_mat, public_prob, crowd_strength)
    hib_idx = np.argsort(hib_kompozit,kind='stable')[::-1]

    idx = np.argsort(kompozit_skor)[::-1]
    return (
        ters[matris[idx]], puanlar[idx], kompozit_skor[idx], esnetilenler,
        ters[ham_matris[ham_idx]], ham_puanlar[ham_idx], ham_kompozit[ham_idx],
        ters[hibrit_matris[hib_idx]], hib_puanlar[hib_idx], hib_kompozit[hib_idx]
    )


def _kodla(a):
    a = np.asarray(a)
    if a.ndim != 2 or a.shape[1] != 15 or not np.all(np.isin(a,['1','X','2'])):
        raise ValueError('15 sütunlu 1/X/2 dizisi gerekli.')
    return np.where(a=='X',1,np.where(a=='2',2,0)).astype(np.int8)


def _en_yakin_isabet(secilen, evren):
    a, b = _kodla(secilen), _kodla(evren)
    if not len(a):
        return np.full(len(b), -1, dtype=np.int8)
    if not len(b):
        return np.empty(0, dtype=np.int8)
    if len(a) * len(b) <= 2_000_000:
        sonuc = []
        for i in range(0, len(b), 256):
            x = b[i:i + 256]
            best = np.zeros(len(x), dtype=np.int8)
            for j in range(0, len(a), 512):
                best = np.maximum(best, (x[:, None, :] == a[None, j:j + 512, :]).sum(axis=2).max(axis=1))
            sonuc.extend(best)
        return np.asarray(sonuc, dtype=np.int8)

    # Karışık tabanlı min-plus Hamming uzaklık dönüşümü:
    # Sabit sütunlar doğrudan sayılır; değişken sütunlarda yalnızca gerçek alfabe boyutu (2 veya 3) kullanılır.
    deg_cols, dims, a_coords, b_coords = [], [], [], []
    sabit_hata = np.zeros(len(b), dtype=np.int16)
    for c in range(15):
        a_col, b_col = a[:, c], b[:, c]
        if np.all(a_col == a_col[0]):
            sabit_hata += (b_col != a_col[0])
            continue
        present = np.union1d(np.unique(a_col), np.unique(b_col))
        lut = np.empty(3, dtype=np.intp)
        for idx_v, val in enumerate(present):
            lut[int(val)] = idx_v
        deg_cols.append(c)
        dims.append(len(present))
        a_coords.append(lut[a_col])
        b_coords.append(lut[b_col])

    if not deg_cols:
        return (15 - sabit_hata).astype(np.int8)

    d = np.full(tuple(dims), 16, dtype=np.uint8)
    d[tuple(a_coords)] = 0
    for ax in range(len(dims)):
        min_z = d.min(axis=ax, keepdims=True)
        np.minimum(d, min_z + np.uint8(1), out=d)
    return (15 - sabit_hata - d[tuple(b_coords)].astype(np.int16)).astype(np.int8)


def deterministik_garanti_denetle(secilen_kolonlar, hedef_evren):
    if not len(hedef_evren) or not len(secilen_kolonlar):
        return dict.fromkeys(['tam_15','en_az_14','en_az_13','en_az_12'],0.0)
    h=_en_yakin_isabet(secilen_kolonlar,hedef_evren)
    return {k:float(100*np.mean(h>=t)) for k,t in [('tam_15',15),('en_az_14',14),('en_az_13',13),('en_az_12',12)]}


def _kutle(kolonlar, veriler):
    kod=_kodla(kolonlar)
    p=np.array([[v[k] for k in ('1','X','2')] for v in veriler],dtype=float)
    p=np.maximum(p,1e-12); p/=p.sum(axis=1,keepdims=True)
    return np.prod(p[np.arange(15),kod],axis=1)


def _kure_siniri(code, r):
    coeff=[1]+[0]*r
    for col in code.T:
        t=len(np.unique(col))-1
        for j in range(r,0,-1): coeff[j]+=t*coeff[j-1]
    return sum(coeff)


def _komsuluk_grafigi(code,r,limit=8_000_000):
    """Hamming komşuluklarını yoğun N x N matris olmadan oluşturur."""
    from scipy import sparse
    from itertools import combinations, product
    n=len(code); dims=[i for i in range(15) if len(np.unique(code[:,i]))>1]
    ball=_kure_siniri(code,r)
    if n*ball>limit: return None
    digits=np.zeros((n,len(dims)),np.int64); qs=[]
    for j,i in enumerate(dims):
        vals=np.unique(code[:,i]); qs.append(len(vals)); digits[:,j]=np.searchsorted(vals,code[:,i])
    radix=np.cumprod([1]+qs[:-1],dtype=np.int64) if dims else np.array([],np.int64)
    keys=digits@radix; order=np.argsort(keys); sortedkeys=keys[order]
    idx=np.arange(n,dtype=np.int32); rows=[idx]; cols=[idx]
    for size in range(1,min(r,len(dims))+1):
        for chosen in combinations(range(len(dims)),size):
            for shifts in product(*(range(1,qs[j]) for j in chosen)):
                key=keys.copy()
                for j,shift in zip(chosen,shifts):
                    key+=(((digits[:,j]+shift)%qs[j])-digits[:,j])*radix[j]
                pos=np.searchsorted(sortedkeys,key); valid=pos<n
                valid &= sortedkeys[np.minimum(pos,n-1)]==key
                if valid.any(): rows.append(idx[valid]);cols.append(order[pos[valid]].astype(np.int32))
    rr=np.concatenate(rows);cc=np.concatenate(cols)
    graph=sparse.csr_matrix((np.ones(len(rr),dtype=np.uint8),(rr,cc)),shape=(n,n))
    return graph


def _eski_kapsama_motoru(kolonlar,puanlar,kompozit_skor,hedef,
    max_k=None,akilli_merkez=True,min_fark=1,hedef_kapsama=100.0,
    tam_evren_kolonlar=None,tam_evren_puanlar=None,tam_evren_kompozit=None,
    sablon=None,ortogonal_aktif=True,veriler=None):
    from itertools import combinations
    import heapq
    if tam_evren_kolonlar is not None:
        kolonlar,puanlar,kompozit_skor=tam_evren_kolonlar,tam_evren_puanlar,tam_evren_kompozit
    a=np.asarray(kolonlar).reshape(-1,15);p=np.asarray(puanlar);s=np.asarray(kompozit_skor)
    n=len(a); hedef=int(hedef);r=15-hedef;k=n if max_k is None else min(n,max(0,int(max_k)))
    target=float(hedef_kapsama)/100; min_fark=1 if r==0 else int(min_fark)
    if not 0<=r<=3 or not 0<target<=1:raise ValueError('Geçersiz kapsama hedefi')
    meta=dict(durum='BOŞ',alt_sinir=None,optimal=False,kapsama_adet=0.,kapsama_kutle=0.,hedef_tam=False,yontem='',sinir_evrende=n,bütçe_limiti=max_k)
    _eski_kapsama_motoru.meta=meta
    if not n:return a[:0],p[:0],0.,0,0
    code=_kodla(a);order=np.argsort(-s,kind='stable');rank=np.empty(n,int);rank[order]=np.arange(n)
    w=_kutle(a,veriler) if veriler is not None else np.ones(n);w=w/w.sum()
    alt=math.ceil(n/_kure_siniri(code,r)) if target==1 else None
    meta['alt_sinir']=alt
    if not k: meta['durum']='SIFIR BÜTÇE'; return a[:0],p[:0],0.,0,0
    sel=[];budanan=0;graph=None
    if r==0:
        o=np.argsort(-w,kind='stable'); need=n if target==1 else int(np.searchsorted(np.cumsum(w[o]),target-1e-12)+1)
        sel=o[:min(k,need)].tolist();meta.update(yontem='Tam eşleşme / minimum',alt_sinir=need,optimal=len(sel)==need)
    else:
        try: graph=_komsuluk_grafigi(code,r)
        except ImportError: graph=None
        if graph is not None:
            degree=np.diff(graph.indptr)
            if target==1:alt=math.ceil(n/int(degree.max()));meta['alt_sinir']=alt
            meta['yontem']='Seyrek Hamming + dinamik greedy + ters budama'
            weights=np.ones(n) if target==1 else w
            goal=float(n) if target==1 else target
            def nbr(j):return graph.indices[graph.indptr[j]:graph.indptr[j+1]]
            initial=graph@weights;heap=[(-float(initial[j]),int(rank[j]),j) for j in range(n)];heapq.heapify(heap)
            uncovered=np.ones(n,bool);covered=0.;eligible=np.ones(n,bool)
            while heap and len(sel)<k and covered<goal-1e-10:
                old,rr,j=heapq.heappop(heap)
                if not eligible[j]:continue
                ids=nbr(j);gain=float(weights[ids[uncovered[ids]]].sum())
                if gain<=0:continue
                if gain < -old-1e-12:heapq.heappush(heap,(-gain,rr,j));continue
                sel.append(j);uncovered[ids]=False;covered+=gain;eligible[j]=False
                if min_fark>1:eligible &= (code!=code[j]).sum(axis=1)>=min_fark
            counts=np.zeros(n,np.int32)
            for j in sel:counts[nbr(j)]+=1
            if akilli_merkez:
                keep=[]
                for j in reversed(sel):
                    ids=nbr(j);lost=ids[counts[ids]==1];loss=float(weights[lost].sum())
                    if covered-loss>=goal-1e-10:
                        counts[ids]-=1;covered-=loss;budanan+=1
                    else:keep.append(j)
                sel=list(reversed(keep))
            if target==1 and min_fark==1 and akilli_merkez and n<=900 and len(sel)!=alt:
                try:
                    from scipy.optimize import milp,Bounds,LinearConstraint
                    from scipy.sparse import vstack,csr_matrix
                    upper=min(k,len(sel)-1) if np.all(counts>0) else k
                    if upper>=alt:
                        mat=vstack([graph.astype(float),csr_matrix(np.ones((1,n)))],format='csr')
                        res=milp(np.ones(n),integrality=np.ones(n),bounds=Bounds(0,1),constraints=LinearConstraint(mat,np.r_[np.ones(n),0],np.r_[np.full(n,np.inf),upper]),options={'time_limit':15.,'mip_rel_gap':0.})
                        if res.x is not None:
                            trial=np.flatnonzero(res.x>.5)
                            if len(trial)<=upper and np.all(np.asarray(graph[:,trial].sum(axis=1)).ravel()>0):
                                sel=trial.tolist();meta.update(yontem='MILP / HiGHS',optimal=res.status==0)
                        elif res.status==2 and np.all(counts>0) and upper==len(sel)-1:
                            meta.update(yontem='Greedy + MILP daha küçük çözüm yok',optimal=True)
                        bound=getattr(res,'mip_dual_bound',None)
                        if bound is not None and np.isfinite(bound):meta['alt_sinir']=max(alt,int(math.ceil(bound-1e-7)))
                except (ImportError,ValueError,RuntimeError):pass
        else:
            varying=np.flatnonzero(np.any(code!=code[0],axis=0));free=min(r,len(varying));radix=3**np.arange(15,dtype=np.int64);allkey=code@radix
            best=None;best_n=n+1;opts=list(combinations(varying.tolist(),free))
            if not ortogonal_aktif:opts=opts[:1]
            if len(opts)>24:opts=[opts[i] for i in np.linspace(0,len(opts)-1,24,dtype=int)]
            for dims in opts:
                keys=allkey-(code[:,dims]@radix[list(dims)] if dims else 0)
                _,inv=np.unique(keys,return_inverse=True);inv=inv.ravel();cnt=int(inv.max())+1
                if cnt<best_n:best_n=cnt;best=inv
            inv=best;masses=np.bincount(inv,weights=w,minlength=best_n);rep=np.full(best_n,n,int);np.minimum.at(rep,inv[order],np.arange(n));reps=order[rep]
            total=0.;meta['yontem']='Büyük evren: Hamming bölümleme (yaklaşık)'
            for g in np.argsort(-masses,kind='stable'):
                if len(sel)>=k or (target<1 and total>=target-1e-12):break
                j=int(reps[g])
                if min_fark>1 and (len(sel)>=2000 or (sel and np.any((code[sel]!=code[j]).sum(axis=1)<min_fark))):continue
                sel.append(j);total+=masses[g]
    out=a[sel];hits=_en_yakin_isabet(out,a);mask=hits>=hedef;adet=float(mask.mean()*100);mass=float(w[mask].sum()*100)
    ok=bool(mask.all()) if target==1 else mass>=hedef_kapsama-1e-8
    if ok and target==1 and meta['alt_sinir']==len(sel):meta['optimal']=True
    meta.update(durum='HEDEF DOĞRULANDI' if ok else 'HEDEF SAĞLANAMADI',hedef_tam=ok,kapsama_adet=adet,kapsama_kutle=mass,optimal=bool(meta['optimal'] and ok))
    return out,p[sel],adet if target==1 else mass,budanan,0


class _OrtukKomsuluk143:
    """Karışık taban Hamming komşulukları, bloklar halinde; N×N matris yok."""
    def __init__(self, code, r):
        from itertools import combinations, product
        self.n=len(code); self.code=code; self.r=r
        self.dims=[i for i in range(15) if len(np.unique(code[:,i]))>1]
        self.vals=[np.unique(code[:,i]) for i in self.dims]
        self.q=[len(v) for v in self.vals]; self.radix=np.cumprod([1]+self.q[:-1],dtype=np.int64) if self.q else np.empty(0,np.int64)
        self.digits=np.column_stack([np.searchsorted(v,code[:,i]) for i,v in zip(self.dims,self.vals)]).astype(np.int32) if self.q else np.empty((self.n,0),np.int32)
        self.keys=(self.digits@self.radix).astype(np.int32)
        self.size=math.prod(self.q); self.ball=_kure_siniri(code,r)
        if self.size>3_000_000 or self.n*self.ball>125_000_000: raise OverflowError('Kaynak sınırı')
        self.lookup=np.full(self.size,-1,np.int32); self.lookup[self.keys]=np.arange(self.n,dtype=np.int32)
        if len(np.unique(self.keys))!=self.n: raise ValueError('Tekrarlı evren')
        patterns=[np.zeros(len(self.q),np.int8)]
        for k in range(1,min(r,len(self.q))+1):
            for chosen in combinations(range(len(self.q)),k):
                for shifts in product(*(range(1,self.q[j]) for j in chosen)):
                    a=np.zeros(len(self.q),np.int8); a[list(chosen)]=shifts;patterns.append(a)
        patterns=np.array(patterns); self.delta=[]
        for j,q in enumerate(self.q):
            d=np.arange(q)[:,None];self.delta.append(((((d+patterns[:,j])%q)-d)*self.radix[j]).astype(np.int32))
        self.full=self.n==self.size
        self.block=max(1,min(256,262144//max(1,self.ball)))
    def neighbors(self, ids):
        ids=np.asarray(ids,dtype=np.int32).reshape(-1)
        keys=np.broadcast_to(self.keys[ids,None],(len(ids),self.ball)).copy()
        for j,d in enumerate(self.delta): keys+=d[self.digits[ids,j]]
        return self.lookup[keys]
    def initial(self, weights):
        if self.full and np.all(weights==weights[0]): return np.full(self.n,self.ball*weights[0],float),self.ball
        out=np.empty(self.n,float);degree=0
        extended=np.r_[weights,0.]
        for i in range(0,self.n,self.block):
            ids=np.arange(i,min(i+self.block,self.n)); nb=self.neighbors(ids)
            out[ids]=extended[nb].sum(axis=1);degree=max(degree,int((nb>=0).sum(axis=1).max()))
        return out,degree
    def update(self,gains, ids, weights):
        for i in range(0,len(ids),self.block):
            sub=ids[i:i+self.block]; nb=self.neighbors(sub); valid=nb>=0
            if np.all(weights[sub]==1): dec=np.bincount(nb[valid],minlength=self.n)
            else: dec=np.bincount(nb[valid],weights=np.broadcast_to(weights[sub,None],nb.shape)[valid],minlength=self.n)
            gains-=dec
    def prune(self, selected, weights, goal):
        counts=np.zeros(self.n,np.int32)
        for j in selected:
            nb=self.neighbors([j]).ravel(); nb=nb[nb>=0]; counts[nb]+=1
        covered=float(weights[counts>0].sum()); keep=[]
        if covered<goal-1e-10: return list(selected),covered
        for j in reversed(selected):
            nb=self.neighbors([j]).ravel(); nb=nb[nb>=0]; loss=float(weights[nb[counts[nb]==1]].sum())
            if covered-loss>=goal-1e-10: counts[nb]-=1; covered-=loss
            else: keep.append(int(j))
        return list(reversed(keep)),covered
    def two_to_one(self, selected, priority, rounds=3):
        from itertools import combinations
        sel=list(selected); swapped=0
        if len(sel)<2 or len(sel)>6000:return sel,swapped
        counts=np.zeros(self.n,np.int32); rank=np.empty(self.n,np.int32);rank[priority]=np.arange(self.n)
        for j in sel:
            nb=self.neighbors([j]).ravel();nb=nb[nb>=0];counts[nb]+=1
        if not np.all(counts>0):return sel,swapped
        for _ in range(rounds):
            lists=[]; burdens=[]
            for j in sel:
                nb=self.neighbors([j]).ravel();nb=nb[nb>=0];lists.append(nb);burdens.append(int((counts[nb]==1).sum()))
            choices=np.argsort(burdens)[:min(18,len(sel))];changed=False; used=set(sel)
            for i,j in combinations(choices,2):
                x,y=lists[i],lists[j]
                unique=np.r_[x[counts[x]==1],y[counts[y]==1]]
                shared=np.intersect1d(x[counts[x]==2],y[counts[y]==2],assume_unique=True)
                gap=np.r_[unique,shared]
                if not len(gap) or len(gap)>self.ball:continue
                opts=self.neighbors([gap[0]]).ravel();opts=opts[opts>=0]
                if not len(opts):continue
                for gen in gap[1:]:
                    opts=opts[(self.code[opts]!=self.code[gen]).sum(axis=1)<=self.r]
                    if not len(opts):break
                opts=[int(a) for a in opts if int(a) not in used]
                if opts:
                    k=min(opts,key=lambda a:rank[a]);counts[x]-=1;counts[y]-=1;nb=self.neighbors([k]).ravel();counts[nb[nb>=0]]+=1
                    if not np.all(counts>0):raise RuntimeError('Yerel örtü doğrulaması başarısız')
                    for idx in sorted((i,j),reverse=True):sel.pop(int(idx))
                    sel.append(k);swapped+=1;changed=True;break
            if not changed:break
        return sel,swapped
    def greedy(self, weights, initial, goal, cap, priority, min_fark, seed=None):
        gains=initial.copy(); eligible=np.ones(self.n,bool); uncovered=np.ones(self.n,bool); sel=[]; total=0.
        rank=np.empty(self.n,np.int32);rank[priority]=np.arange(self.n)
        def add(j):
            nonlocal total
            sel.append(int(j)); eligible[j]=False
            nb=self.neighbors([j]).ravel(); nb=nb[nb>=0]; ids=nb[uncovered[nb]]; uncovered[ids]=False
            total+=float(weights[ids].sum()); self.update(gains,ids,weights)
            if min_fark>1: eligible[:] &= (self.code!=self.code[j]).sum(axis=1)>=min_fark
        for j in ([] if seed is None else seed):
            if len(sel)>=cap or total>=goal-1e-10: break
            if eligible[j]:add(j)
        while len(sel)<cap and total<goal-1e-10:
            g=np.where(eligible,gains,-np.inf); best=float(g.max())
            if best<=1e-12:break
            ties=np.flatnonzero(g>=best-1e-11);j=int(ties[np.argmin(rank[ties])]);add(j)
        return sel,total


def _karma_koset_adayi(engine, limit, tries=400, seconds=12.):
    """Tam çarpım uzayında GF(2)/GF(3) doğrusal bölüm örtüsü."""
    import time
    from itertools import combinations, product
    if not engine.full or not 1<=engine.r<=3 or engine.n>60000:return None,0
    n=engine.n; qs=np.array(engine.q); b=np.flatnonzero(qs==2); t=np.flatnonzero(qs==3)
    rng=np.random.default_rng(143+engine.r); started=time.monotonic(); best=None; tried=0
    shapes=[]
    for i in range(len(b)+1):
        for j in range(len(t)+1):
            m=2**i*3**j; k=n//m
            if 12<=m<=2592 and k*math.ceil(m/min(m,engine.ball))<limit:shapes.append((i,j,m,k))
    shapes.sort(key=lambda x:(x[3]*math.ceil(x[2]/min(x[2],engine.ball)), -x[2]))
    if not shapes:return None,0
    def matrix(d,l,p):
        if d==0:return np.empty((l,0),np.int32)
        z=rng.integers(0,p,size=(l,d),dtype=np.int32);z[:d]=np.eye(d,dtype=np.int32)
        return z[rng.permutation(l)]
    for attempt in range(tries):
        if time.monotonic()-started>seconds:break
        i,j,m,k=shapes[attempt%len(shapes)]
        if k>=limit:continue
        q=np.array([2]*i+[3]*j,np.int32);rad=np.cumprod(np.r_[1,q[:-1]],dtype=np.int32)
        h=np.zeros((len(qs),len(q)),np.int32);h[b,:i]=matrix(i,len(b),2);h[t,i:]=matrix(j,len(t),3)
        pat=[np.zeros(len(q),np.int32)]
        for z in range(1,min(engine.r,len(qs))+1):
            for ix in combinations(range(len(qs)),z):
                for v in product(*(range(1,qs[a]) for a in ix)):
                    pat.append((np.array(v,dtype=np.int32)@h[list(ix)])%q)
        shifts=np.unique(np.asarray(pat)@rad);ball=len(shifts);tried+=1
        if k*math.ceil(m/ball)>=limit:continue
        digits=(np.arange(m,dtype=np.int32)[:,None]//rad)%q
        ids=np.arange(m,dtype=np.int32);adj=np.zeros((m,m),bool)
        for g in shifts:adj[ids,((digits+digits[g])%q)@rad]=True
        for rep in range(5):
            uncovered=np.ones(m,bool);gains=np.full(m,ball,np.int32);sel=[]
            for step in range((limit-1)//k):
                if not uncovered.any():break
                mx=gains.max();ties=np.flatnonzero(gains==mx)
                if mx<=0:break
                a=0 if step==0 else int(rng.choice(ties));sel.append(a)
                new=adj[a]&uncovered;uncovered[new]=False
                gains-=adj[:,new].sum(axis=1,dtype=np.int32)
            if uncovered.any():continue
            counts=adj[sel].sum(axis=0,dtype=np.int32);keep=[]
            for a in reversed(sel):
                if np.all(counts[adj[a]]>1):counts[adj[a]]-=1
                else:keep.append(a)
            if len(keep)*k>=limit:continue
            syn=((engine.digits@h)%q)@rad;trial=np.flatnonzero(np.isin(syn,keep)).tolist()
            if len(trial)!=len(keep)*k:continue
            best=trial;limit=len(best)
    return best,tried


def _genis_komsuluk_adayi(engine, selected, priority, rounds=120, seconds=5.):
    """Sınırlı destroy/repair LNS; sadece daha küçük doğrulanabilir örtü döner."""
    import time
    if not engine.full or len(selected)<3 or len(selected)>1200 or engine.n>60000:return list(selected),0
    rng=np.random.default_rng(145+engine.r);started=time.monotonic();n=engine.n
    rank=np.empty(n,np.int32);rank[priority]=np.arange(n)
    cache={}
    def nb(j):
        j=int(j)
        if j not in cache:
            a=engine.neighbors([j]).ravel();cache[j]=a[a>=0]
        return cache[j]
    def counts_for(sel):
        c=np.zeros(n,np.int16)
        for j in sel:c[nb(j)]+=1
        return c
    best=list(selected);cur=list(selected);accepted=0
    for step in range(rounds):
        if time.monotonic()-started>=seconds:break
        if step%20==0:cur=list(best)
        c=counts_for(cur);burden=np.array([(c[nb(j)]==1).sum() for j in cur]);order=np.argsort(burden)
        drop=min(len(cur)-1,int(rng.integers(2, min(9,len(cur))+1)))
        pool=order[:min(len(cur),max(drop,drop*5))] if step%3 else np.arange(len(cur))
        ix=set(rng.choice(pool,size=drop,replace=False).tolist());trial=[j for i,j in enumerate(cur) if i not in ix]
        for i in ix:c[nb(cur[i])]-=1
        used=set(trial);cap=len(best) if step%4 else len(best)-1
        while len(trial)<cap:
            gap=np.flatnonzero(c==0)
            if not len(gap):break
            gain=np.zeros(n,np.int32)
            for i in range(0,len(gap),engine.block):
                near=engine.neighbors(gap[i:i+engine.block]);gain+=np.bincount(near[near>=0],minlength=n).astype(np.int32)
            if used:gain[list(used)]=0
            mx=int(gain.max())
            if mx<=0:break
            choices=np.flatnonzero(gain>=mx)
            j=int(rng.choice(choices)) if step%2 else int(choices[np.argmin(rank[choices])]);trial.append(j);used.add(j);c[nb(j)]+=1
        if not np.all(c>0):continue
        for j in list(reversed(trial)):
            a=nb(j)
            if np.all(c[a]>1):c[a]-=1;trial.remove(j)
        if len(trial)<len(best):best=list(trial);accepted+=1
        if len(trial)<=len(best):cur=list(trial)
        if len(cache)*engine.ball>4_000_000:cache.clear()
    return best,accepted


def gelismis_garanti_ve_budama_uygula(kolonlar,puanlar,kompozit_skor,hedef,
    max_k=None,akilli_merkez=True,min_fark=1,hedef_kapsama=100.0,
    tam_evren_kolonlar=None,tam_evren_puanlar=None,tam_evren_kompozit=None,
    sablon=None,ortogonal_aktif=True,veriler=None,baslangic=None,arama_derinligi="Dengeli"):
    a=np.asarray(tam_evren_kolonlar if tam_evren_kolonlar is not None else kolonlar).reshape(-1,15)
    p=np.asarray(tam_evren_puanlar if tam_evren_kolonlar is not None else puanlar)
    s=np.asarray(tam_evren_kompozit if tam_evren_kolonlar is not None else kompozit_skor)
    n=len(a);r=15-int(hedef);target=float(hedef_kapsama)/100;cap=n if max_k is None else min(n,max(0,int(max_k)))
    if not 0<=r<=3 or not 0<target<=1:raise ValueError('Geçersiz hedef')
    def fallback():
        out=_eski_kapsama_motoru(a,p,s,hedef,max_k,akilli_merkez,min_fark,hedef_kapsama,sablon=sablon,ortogonal_aktif=ortogonal_aktif,veriler=veriler)
        gelismis_garanti_ve_budama_uygula.meta=dict(_eski_kapsama_motoru.meta)
        return out
    if n<=900 or r==0 or not cap: return fallback()
    code=_kodla(a)
    try: engine=_OrtukKomsuluk143(code,r)
    except (OverflowError,MemoryError): return fallback()
    w=_kutle(a,veriler) if veriler is not None else np.ones(n);w=w/w.sum()
    weights=np.ones(n) if target==1 else w; goal=float(n) if target==1 else target
    initial,degree=engine.initial(weights);alt=math.ceil(n/degree) if target==1 else None
    order=np.argsort(-s,kind='stable');rng=np.random.default_rng(142)
    seed=None
    if baslangic is not None and len(baslangic):
        lookup={tuple(c):j for j,c in enumerate(a)};seed=[lookup[tuple(c)] for c in baslangic if tuple(c) in lookup]
    best=None;best_value=-1.;attempts=0;budanan=0
    candidates=[(order,None)]
    if seed and len(seed)<min(cap, max(100, 8*math.ceil(n/degree))): candidates.append((order,seed))
    if akilli_merkez and n<=60000 and n*engine.ball<=65_000_000: candidates.append((rng.permutation(n),None))
    for priority,start in candidates:
        if best is not None and alt==len(best) and best_value>=goal-1e-10:break
        trial,total=engine.greedy(weights,initial,goal,cap,priority,min_fark,start);attempts+=1
        before=len(trial)
        if akilli_merkez:trial,total=engine.prune(trial,weights,goal)
        if best is None or (total>=goal-1e-10 and best_value<goal-1e-10) or (total>=goal-1e-10 and best_value>=goal-1e-10 and len(trial)<len(best)) or (best_value<goal-1e-10 and total>best_value+1e-10):
            best=trial;best_value=total;budanan=before-len(trial)
    swaps=0
    if akilli_merkez and min_fark==1 and target==1 and best_value>=goal-1e-10 and n<=60000:
        best,swaps=engine.two_to_one(best,order)
    karma_deneme=lns_kazanc=0
    karma_kolon=None
    yontem='Örtük Hamming + marjinal kazanç + çoklu başlangıç / budama / 2→1'
    if akilli_merkez and ortogonal_aktif and target==1 and min_fark==1 and engine.full and best_value>=goal-1e-10 and len(best)>alt and n<=60000:
        derin=arama_derinligi=='Derin'
        tries=(800 if derin else 400) if r==3 else (160 if derin else 60)
        seconds=(22. if derin else 12.) if r==3 else (8. if derin else 3.)
        try:
            trial,karma_deneme=_karma_koset_adayi(engine,len(best),tries=tries,seconds=seconds)
            if trial is not None and len(trial)<len(best) and len(trial)<=cap and np.all(_en_yakin_isabet(a[trial],a)>=hedef):
                best=trial;karma_kolon=len(best);yontem+=' + GF(2)/GF(3) karma koset'
            trial,lns_kazanc=_genis_komsuluk_adayi(engine,best,order,rounds=400 if derin else 120,seconds=12. if derin else 5.)
            if len(trial)<len(best) and len(trial)<=cap and np.all(_en_yakin_isabet(a[trial],a)>=hedef):
                best=trial;yontem+=' + geniş komşuluk araması'
            else:lns_kazanc=0
        except (MemoryError,OverflowError):
            yontem+=' (kaynak sınırı; son geçerli çözüm korundu)'
    out=a[best];hits=_en_yakin_isabet(out,a);mask=hits>=hedef
    adet=float(mask.mean()*100);mass=float(w[mask].sum()*100);ok=bool(mask.all()) if target==1 else mass>=hedef_kapsama-1e-8
    meta=dict(durum='HEDEF DOĞRULANDI' if ok else 'HEDEF SAĞLANAMADI',alt_sinir=alt,optimal=bool(ok and target==1 and len(best)==alt),kapsama_adet=adet,kapsama_kutle=mass,hedef_tam=ok,yontem=yontem,sinir_evrende=n,bütçe_limiti=max_k,deneme=attempts,kure_boyutu=engine.ball,karma_deneme=karma_deneme,karma_kolon=karma_kolon,lns_iyilesme=lns_kazanc,arama_profili=arama_derinligi)
    gelismis_garanti_ve_budama_uygula.meta=meta
    return out,p[best],adet if target==1 else mass,budanan,swaps


def _en_iyi_isabet_bloklu_v191(kuponlar, senaryolar):
    """3^15 bellek patlaması riski olmadan her senaryo için en yakın kupon isabetini (0..15) hesaplar."""
    a = _kodla(kuponlar)
    b = _kodla(senaryolar)
    if not len(a):
        return np.full(len(b), -1, dtype=np.int8)
    if not len(b):
        return np.empty(0, dtype=np.int8)
    out = np.empty(len(b), dtype=np.int8)
    for i in range(0, len(b), 256):
        x = b[i:i + 256]
        best = np.zeros(len(x), dtype=np.int8)
        for j in range(0, len(a), 512):
            m = (x[:, None, :] == a[None, j:j + 512, :]).sum(axis=2, dtype=np.int8).max(axis=1)
            np.maximum(best, m, out=best)
        out[i:i + 256] = best
    return out


def monte_carlo_simule_et(kuponlar,veriler,sablon):
    if not len(kuponlar): return dict(sablon_14_arti=0.,sablon_15=0.,genel_12_arti=0.,ikramiye_endeksi=0.,sablon_kutlesi=0.)
    rng=np.random.default_rng(42); n=4000; labels=np.array(['1','X','2']); geral=[]; cond=[]; mass=1.
    for v,s in zip(veriler,sablon):
        p=np.array([v[k] for k in labels],float); p/=p.sum(); q=np.where(np.isin(labels,s),p,0); mass*=q.sum(); q/=q.sum()
        geral.append(rng.choice(labels,n,p=p)); cond.append(rng.choice(labels,n,p=q))
    both=np.vstack([np.array(geral).T,np.array(cond).T]); h=_en_iyi_isabet_bloklu_v191(kuponlar,both); g,c=h[:n],h[n:]
    return dict(sablon_15=float(100*np.mean(c==15)),sablon_14_arti=float(100*np.mean(c>=14)),genel_12_arti=float(100*np.mean(g>=12)),ikramiye_endeksi=0.,sablon_kutlesi=float(100*mass))


def surpriz_stres_testi_simule_et_v191(kuponlar, veriler, sablon, hedef_evren=None, n_sim=4000):
    """Farklı sürpriz yoğunluklarında (0-1 / 2-3 / 4-5 / 6+ ağır sürpriz) şablon dışı kalma ve isabet stres testi.
    Bağımsız model olasılıkları varsayımı altında betimleyici senaryo simülasyonudur; gerçek kazanç garantisi değildir.
    """
    if not len(kuponlar):
        return None
    rng = np.random.default_rng(191)
    labels = np.array(["1", "X", "2"])
    p_mat = np.zeros((15, 3), dtype=float)
    sablon_maske = np.zeros((15, 3), dtype=bool)
    banko_probs = []
    sablon_mass = 1.0
    for i, (v, s) in enumerate(zip(veriler, sablon)):
        p = np.array([max(1e-6, float(v[k])) for k in labels], dtype=float)
        p /= p.sum()
        p_mat[i] = p
        for k_idx, k_lbl in enumerate(labels):
            if k_lbl in s:
                sablon_maske[i, k_idx] = True
        sablon_mass *= float(p[sablon_maske[i]].sum())
        if len(s) == 1:
            banko_probs.append(float(p[list(labels).index(s[0])]))

    hedef_evren_mass = float(np.sum(_kutle(hedef_evren, veriler))) if (hedef_evren is not None and len(hedef_evren) > 0) else sablon_mass
    banko_hata_riski = float(100.0 * (1.0 - banko_hata_dagilimi16(banko_probs)[0])) if banko_probs else 0.0

    # Kademe haritası: 0=favori, 1=plase, 2=3. tercih (ağır sürpriz)
    sira_mat = np.argsort(-p_mat, axis=1, kind="stable")
    kademe_mat = np.zeros((15, 3), dtype=np.int8)
    for i in range(15):
        kademe_mat[i, sira_mat[i, 0]] = 0
        kademe_mat[i, sira_mat[i, 1]] = 1
        kademe_mat[i, sira_mat[i, 2]] = 2

    sim_codes = np.empty((n_sim, 15), dtype=np.int8)
    for i in range(15):
        sim_codes[:, i] = rng.choice(3, size=n_sim, p=p_mat[i])
    sim_chars = labels[sim_codes]

    sim_kademe = kademe_mat[np.arange(15), sim_codes]
    agir_surp_say = np.sum(sim_kademe == 2, axis=1)
    fav_disi_say = np.sum(sim_kademe > 0, axis=1)
    sablon_ici_mask = np.all(sablon_maske[np.arange(15), sim_codes], axis=1)
    en_iyi_isabet = _en_iyi_isabet_bloklu_v191(kuponlar, sim_chars)

    gruplar = [
        ("🟢 Normal / Kolay (0–1 Ağır Sürpriz)", (agir_surp_say <= 1)),
        ("🟡 İdeal İkramiye (2–3 Ağır Sürpriz)", (agir_surp_say >= 2) & (agir_surp_say <= 3)),
        ("🟠 Sert Sürpriz (4–5 Ağır Sürpriz)", (agir_surp_say >= 4) & (agir_surp_say <= 5)),
        ("🔴 Devir / Kaos (6+ Ağır Sürpriz)", (agir_surp_say >= 6)),
    ]
    satirlar = []
    ideal_ikramiye_sablon = 0.0
    ideal_ikramiye_ort = 0.0
    for ad, m in gruplar:
        cnt = int(np.sum(m))
        if cnt == 0:
            satirlar.append({
                "Hafta Senaryosu": ad,
                "Görülme (%)": 0.0,
                "Şablon 15'i Kapsar (%)": 0.0,
                "Ort. En İyi İsabet": "—",
                "12+ (%)": 0.0,
                "13+ (%)": 0.0,
                "14+ (%)": 0.0,
                "15/15 (%)": 0.0,
            })
            continue
        h_g = en_iyi_isabet[m]
        s_ici = float(100.0 * np.mean(sablon_ici_mask[m]))
        ort_h = float(np.mean(h_g))
        if "İdeal" in ad:
            ideal_ikramiye_sablon = s_ici
            ideal_ikramiye_ort = ort_h
        satirlar.append({
            "Hafta Senaryosu": ad,
            "Görülme (%)": round(100.0 * cnt / n_sim, 1),
            "Şablon 15'i Kapsar (%)": round(s_ici, 2),
            "Ort. En İyi İsabet": f"{ort_h:.2f} / 15",
            "12+ (%)": round(float(100.0 * np.mean(h_g >= 12)), 1),
            "13+ (%)": round(float(100.0 * np.mean(h_g >= 13)), 1),
            "14+ (%)": round(float(100.0 * np.mean(h_g >= 14)), 2),
            "15/15 (%)": round(float(100.0 * np.mean(h_g == 15)), 3),
        })

    uyarilar = []
    banko_say = len(banko_probs)
    kapali_say = sum(1 for s in sablon if len(s) == 3)
    if banko_say >= 5 and banko_hata_riski >= 70.0:
        uyarilar.append(
            f"⚠️ Yüksek banko riski: {banko_say} bankodan en az birinin patlama ihtimali model altında %{banko_hata_riski:.1f}. "
            "13 veya 14 hedef + Filtreli Evren ile banko sayısını 2–4 bandına çekmeniz önerilir."
        )
    if kapali_say <= 2:
        uyarilar.append(
            f"⚠️ Düşük sürpriz koruması: Yalnızca {kapali_say} maç kapalı (1-X-2). 2–3 ağır sürprizli ikramiye haftalarında şablon dışı kalma riski yüksek."
        )
    if ideal_ikramiye_sablon < 5.0:
        uyarilar.append(
            f"⚠️ İdeal İkramiye Haftasında (2–3 ağır sürpriz) ham şablonun 15'i kapsama ihtimali %{ideal_ikramiye_sablon:.2f} "
            f"(ortalama en iyi isabet {ideal_ikramiye_ort:.2f}/15). Daha fazla maçı çifte/kapalı yapmayı değerlendirin."
        )
    if not uyarilar:
        uyarilar.append(
            f"✅ Dengeli sürpriz yapısı: {banko_say} banko, {kapali_say} kapalı maç ile İdeal İkramiye Haftasında ortalama en iyi isabet {ideal_ikramiye_ort:.2f}/15."
        )

    return {
        "n_sim": int(n_sim),
        "ham_sablon_15_yuzde": float(100.0 * sablon_mass),
        "hedef_evren_15_yuzde": float(100.0 * hedef_evren_mass),
        "banko_hata_riski_yuzde": banko_hata_riski,
        "ort_en_iyi_isabet": float(np.mean(en_iyi_isabet)),
        "ort_fav_disi": float(np.mean(fav_disi_say)),
        "genel_12_arti": float(100.0 * np.mean(en_iyi_isabet >= 12)),
        "genel_13_arti": float(100.0 * np.mean(en_iyi_isabet >= 13)),
        "genel_14_arti": float(100.0 * np.mean(en_iyi_isabet >= 14)),
        "genel_15": float(100.0 * np.mean(en_iyi_isabet == 15)),
        "satirlar": satirlar,
        "uyarilar": uyarilar,
    }


# ==============================================================================
# v20.0 OTOPİLOT MOTORU — KENDİ KENDİNİ AYARLAYAN ADAY YARIŞI & İMZA YARDIMCISI
# ==============================================================================
def _v20_imza_hesapla(
    g_sablon, s_veriler, g1_indeksleri, g2_indeksleri,
    garanti_derecesi, mutlak_sablon_garantisi, hibrit_ekonomi_modu,
    ortogonal_anahtar_aktif, kati_filtre_kilidi, hedef_kapsama_orani,
    max_kolon_limiti, uretim_modu, kolon_fiyati,
    public173_ctx, v173_opt_in, v173_weight, v173_active_weight,
    strateji_modu, benzerlik_elemesi, akilli_merkez, arama_derinligi,
    log_zarf_aktif, kademe_filtre_aktif, homojen_bulten, entropi_filtresi,
    ikramiye_filtre_aktif, ikramiye_max_fav, ikramiye_min_fav_disi,
    ikramiye_min_agir_surp, ikramiye_z_ust_tavan, ikramiye_populer_ele_yuzde,
    ai_filtre_modu, manuel_filtreler, grup_guvence_aktif, g1_aralik, g2_aralik,
    g0_indeksleri=None, g0_max_hata=1
):
    sol_menu_imza_ham = json.dumps({
        "garanti": int(garanti_derecesi),
        "mutlak_sablon": bool(mutlak_sablon_garantisi),
        "hibrit_mod": bool(hibrit_ekonomi_modu),
        "ortogonal": bool(ortogonal_anahtar_aktif),
        "kati_filtre": bool(kati_filtre_kilidi),
        "kapsama": float(hedef_kapsama_orani),
        "max_k": max_kolon_limiti,
        "uretim_modu": str(uretim_modu), "kolon_fiyati": float(kolon_fiyati),
        "v173_public_sha": (public173_ctx or {}).get("sha256"),
        "v173_opt_in": bool(v173_opt_in), "v173_weight": float(v173_weight),
        "strateji": str(strateji_modu),
        "hamming": int(benzerlik_elemesi),
        "akilli_merkez": bool(akilli_merkez), "arama_derinligi": str(arama_derinligi),
        "log_zarf": bool(log_zarf_aktif),
        "kademe": bool(kademe_filtre_aktif),
        "homojen": bool(homojen_bulten),
        "entropi": bool(entropi_filtresi),
        "ikramiye_filtre_aktif": bool(ikramiye_filtre_aktif),
        "ikramiye_max_fav": int(ikramiye_max_fav),
        "ikramiye_min_fav_disi": int(ikramiye_min_fav_disi),
        "ikramiye_min_agir_surp": int(ikramiye_min_agir_surp),
        "ikramiye_z_ust_tavan": float(ikramiye_z_ust_tavan),
        "ikramiye_populer_ele_yuzde": int(ikramiye_populer_ele_yuzde),
        "ai_filtre": bool(ai_filtre_modu),
        "manuel_filtreler": None if ai_filtre_modu else manuel_filtreler,
        "grup_guvence": bool(grup_guvence_aktif),
        "g1_aralik": list(g1_aralik),
        "g2_aralik": list(g2_aralik)
    }, sort_keys=True)
    sol_menu_imzasi = hashlib.md5(sol_menu_imza_ham.encode("utf-8")).hexdigest()
    imza_ham = json.dumps({
        "sablon": g_sablon,
        "mac_ids": [v["id"] for v in s_veriler],
        "oranlar": [(v["1"], v["X"], v["2"], v["h1"], v["hX"], v["h2"]) for v in s_veriler],
        "g0_idx": list(g0_indeksleri or []),
        "g0_max_hata": int(g0_max_hata) if g0_indeksleri else None,
        "g1_idx": list(g1_indeksleri),
        "g2_idx": list(g2_indeksleri),
        "sol_menu_imzasi": sol_menu_imzasi,
        "v173_public_sha": (public173_ctx or {}).get("sha256"),
        "v173_active_weight": float(v173_active_weight)
    }, sort_keys=True)
    param_imzasi = hashlib.md5(imza_ham.encode("utf-8")).hexdigest()
    return sol_menu_imzasi, param_imzasi


def v20_bulten_teshis(veriler, halk_map=None):
    """v21.4: 15 maçlık bültenin zorluğunu, sürpriz yoğunluğunu, gerçek halk tuzaklarını,
    eksik büro oranlarını ve tek maçlık ters favori anomalilerini özetler."""
    fav_oranlar = [max(v["1"], v["X"], v["2"]) for v in veriler]
    ort_fav = float(np.mean(fav_oranlar))
    net_fav = sum(1 for x in fav_oranlar if x >= 62)
    ortada = sum(1 for x in fav_oranlar if x <= 46)
    kararsiz = sum(1 for v in veriler if float(v.get("piyasa_std", 0.0) or 0.0) >= 2.2)
    tuzaklar = []
    ters_favoriler = []
    eksik_buro_maclar = []
    for idx, v in enumerate(veriler, 1):
        kaynak_s = str(v.get("kaynak", ""))
        buro_n = int(v.get("buro_sayisi", 0) or 0)
        if ("İddaa" not in kaynak_s) and (buro_n == 0 or "VERİ YOK" in kaynak_s or "Büro Oranı Eksik" in kaynak_s):
            eksik_buro_maclar.append(f"#{idx} {v['mac']} ({kaynak_s or 'Büro yok'})")
        if halk_map:
            t_inf = tuzak_tespit_et_v191(v, halk_map.get(int(v["id"])), gap_esik=12.0)
            if t_inf and t_inf.get("ters_favori"):
                ters_favoriler.append(
                    f"#{idx} {v['mac']} (Model {t_inf['model_favori']} %{max(v['1'], v['X'], v['2'])} ↔ Halk {t_inf['halk_tercihi']} %{t_inf['halk_yuzde']:.0f})"
                )
            elif t_inf and t_inf["kritik_tuzak"]:
                tuzaklar.append(f"{idx}. {v['mac']} ({t_inf['halk_tercihi']} +{t_inf['fark_puan']:.0f}p)")
    if ort_fav >= 57.5 and ortada <= 3:
        sinif = "🟢 Favori Ağırlıklı Bülten (Ucuz kolon riski yüksek — İkramiye filtresi kritik)"
    elif ort_fav <= 49.0 or ortada >= 7:
        sinif = "🌪️ Sert / Yüksek Sürprizli Bülten (Dar banko + geniş kapatma şart)"
    else:
        sinif = "🟡 Dengeli Bülten (2–4 ağır sürpriz bandına odaklanılmalı)"
    return {
        "sinif": sinif,
        "ort_fav": round(ort_fav, 1),
        "net_fav": int(net_fav),
        "ortada": int(ortada),
        "kararsiz": int(kararsiz),
        "tuzak_sayisi": len(tuzaklar),
        "tuzaklar": tuzaklar,
        "ters_favoriler": ters_favoriler,
        "eksik_buro_maclar": eksik_buro_maclar,
    }


def _v211_metin_sha256(metin):
    """Boşluk/satır sonu gürültüsünden arındırılmış deterministik metin özeti."""
    temiz = "\n".join(s.strip() for s in str(metin or "").splitlines() if s.strip())
    return hashlib.sha256(temiz.encode("utf-8")).hexdigest()


def _cekirdek_hata_riski_hesapla_v211(veriler, sablon, g0_idx_list=None, g0_max_hata=1):
    """Çıplak bankolar + G0 Çekirdek (maks. g0_max_hata) için birleşik kesin patlama riskini (%) hesaplar."""
    labels = ("1", "X", "2")
    g0_set = set(int(x) for x in (g0_idx_list or []))
    max_h = max(0, int(g0_max_hata))

    banko_saglam = 1.0
    banko_say = 0
    dp_g0 = np.zeros(max_h + 1, dtype=float)
    dp_g0[0] = 1.0
    g0_say = 0

    for i, (v, s) in enumerate(zip(veriler, sablon)):
        p = np.array([max(1e-6, float(v[k])) for k in labels], dtype=float)
        p /= p.sum()
        if i in g0_set:
            g0_say += 1
            fav_idx = int(np.argmax(p))
            fav_ch = labels[fav_idx]
            p_0 = float(p[fav_idx]) if fav_ch in s else 0.0
            p_1 = float(sum(p[labels.index(ch)] for ch in s if ch != fav_ch))
            yeni_dp = np.zeros(max_h + 1, dtype=float)
            yeni_dp += dp_g0 * p_0
            if max_h >= 1:
                yeni_dp[1:] += dp_g0[:-1] * p_1
            dp_g0 = yeni_dp
        elif len(s) == 1:
            banko_say += 1
            banko_saglam *= float(p[labels.index(s[0])])

    g0_saglam = float(dp_g0.sum()) if g0_say > 0 else 1.0
    efektif_saglam = banko_saglam * g0_saglam
    return {
        "banko_riski": round(100.0 * (1.0 - banko_saglam), 1) if banko_say > 0 else 0.0,
        "g0_riski": round(100.0 * (1.0 - g0_saglam), 1) if g0_say > 0 else 0.0,
        "efektif_riski": round(100.0 * (1.0 - efektif_saglam), 1) if (banko_say + g0_say) > 0 else 0.0,
    }


# ==============================================================================
# v22.2 — Sabit hedef evreni / minimum maliyet denetimi
# ==============================================================================
V22_BANKO_TAVAN = {14: 4, 13: 3, 12: 3}


def v22_banko_denetimi(kolonlar, sablon, veriler):
    a = np.asarray(kolonlar).reshape(-1, 15)
    if not len(a):
        raise ValueError("Boş kolon kümesi denetlenemez.")
    sabit = [i for i in range(15) if len(np.unique(a[:, i])) == 1]
    gizli = [i for i in sabit if len(sablon[i]) > 1]
    p = np.array([float(veriler[i][str(a[0, i])]) / max(1e-12, sum(float(veriler[i][k]) for k in ("1", "X", "2"))) for i in sabit])
    return {"gercek_banko": len(sabit), "gizli_banko": [i + 1 for i in gizli],
            "bankolar": [i + 1 for i in sabit],
            "zayif_bankolar": [i + 1 for i, q in zip(sabit, p) if q < .65],
            "banko_riski": float(100 * (1 - np.prod(p)))}


def v22_hedef_ozeti(hedef):
    a = np.asarray(hedef).reshape(-1, 15)
    return hashlib.sha256("\n".join(sorted("".join(row) for row in a.tolist())).encode("ascii")).hexdigest()


def v22_sabit_hedef_minimum(hedef, adaylar, mevcut, derece, banko_tavan=15, sure=3.0):
    """Aday ve hedef ayrı; hedef hiçbir zaman filtrelenmez. Yalnız tam kapsama doğrulanırsa azaltır.
    MILP küçük/orta evrende; kaynak sınırında mevcut çözümü korur. Optimum kanıtı yalnız geçerli alt sınırla.
    """
    t = np.asarray(hedef).reshape(-1, 15)
    c = np.unique(np.asarray(adaylar).reshape(-1, 15), axis=0)
    old = np.unique(np.asarray(mevcut).reshape(-1, 15), axis=0)
    g = int(derece)
    if not 12 <= g <= 15 or not len(t) or not len(c):
        raise ValueError("Geçersiz sabit hedef veya aday evreni.")
    tc, cc = _kodla(t), _kodla(c)
    def uygun(x):
        return (len(x) > 0 and sum(len(np.unique(x[:, i])) == 1 for i in range(15)) <= banko_tavan
                and bool(np.all(_en_yakin_isabet(x, t) >= g)))
    if not set(map(tuple, old.tolist())).issubset(set(map(tuple, c.tolist()))):
        raise ValueError("Başlangıç kolonları aday evreninde bulunmalıdır.")
    if not uygun(old):
        return old, {"durum": "Başlangıç tam kapsam/banko sınırını sağlamıyor", "optimal": False, "alt_sinir": None, "ilk_kolon": len(old), "son_kolon": len(old)}
    best = old.copy()
    report = {"ilk_kolon": len(old), "son_kolon": len(old), "alt_sinir": None, "optimal": False, "durum": "Geçerli başlangıç korundu", "hedef_sha256": v22_hedef_ozeti(t), "hedef_adet": len(t), "aday_adet": len(c)}
    # Mevcut kolonların gereksiz olanlarını hedef kapsaması ve banko tavanı korunarak kaldır.
    if len(t) * len(best) <= 10_000_000:
        oc = _kodla(best)
        hit = np.empty((len(t), len(best)), dtype=bool)
        for j in range(0, len(best), 128):
            hit[:, j:j+128] = (tc[:, None, :] == oc[None, j:j+128, :]).sum(axis=2) >= g
        counts = hit.sum(axis=1)
        active = list(range(len(best)))
        for j in list(active)[::-1]:
            if len(active) <= 1 or np.any(hit[:, j] & (counts == 1)):
                continue
            trial = [k for k in active if k != j]
            if sum(len(np.unique(best[trial, i])) == 1 for i in range(15)) <= banko_tavan:
                active = trial; counts -= hit[:, j]
        best = best[active]
    same_set = len(t) == len(c) and np.array_equal(np.unique(t, axis=0), c)
    if len(t) * len(c) <= 9_000_000 or (same_set and len(c) <= 20000):
        try:
            from scipy import sparse
            from scipy.optimize import milp, Bounds, LinearConstraint
            if same_set and len(t)*len(c) > 9_000_000:
                # Sıralanmış aday kümesinde örtük Hamming komşuluğu; aynı hedef kümesi korunur.
                graph = _komsuluk_grafigi(cc, 15-g, limit=8_000_000)
                if graph is None:
                    raise MemoryError("Komşuluk kaynak sınırı")
                lookup = {tuple(row): i for i, row in enumerate(c.tolist())}
                A = graph[[lookup[tuple(row)] for row in t.tolist()], :].tocsc()
            else:
                blocks = []
                for j in range(0, len(c), 128):
                    hit = (tc[:, None, :] == cc[None, j:j+128, :]).sum(axis=2) >= g
                    blocks.append(sparse.csc_matrix(hit.astype(np.int8)))
                A = sparse.hstack(blocks, format="csc")
            degree = np.asarray(A.sum(axis=0)).ravel()
            lower = int(math.ceil(len(t) / max(1, int(degree.max()))))
            report["alt_sinir"] = lower
            # Dört deterministik açgözlü başlangıç; hedef aynı, çözüm mutlaka tekrar doğrulanır.
            rng = np.random.default_rng(220)
            for attempt in range(4):
                uncovered = np.ones(len(t), dtype=bool); ids = []
                priority = rng.random(len(c)) if attempt else np.linspace(1, 0, len(c))
                while uncovered.any() and len(ids) < len(best):
                    gain = np.asarray(A.T @ uncovered.astype(np.int32)).ravel()
                    k = int(np.argmax(gain + priority * .1))
                    if gain[k] <= 0: break
                    ids.append(k)
                    uncovered[A.indices[A.indptr[k]:A.indptr[k+1]]] = False
                if not uncovered.any() and len(ids) < len(best) and uygun(c[ids]):
                    best = c[ids]; report["durum"] = "Sabit hedefte çoklu başlangıç ile azaltıldı"
            if len(best) > lower and len(c) <= 1500 and A.nnz <= 250_000:
                # Sadece daha küçük çözüm arar. Başlangıç çözümü daima emniyet yedeğidir.
                cons = [LinearConstraint(A, np.ones(len(t)), np.inf),
                        LinearConstraint(sparse.csr_matrix(np.ones((1, len(c)))), 0, len(best)-1)]
                res = milp(np.ones(len(c)), integrality=np.ones(len(c)), bounds=Bounds(0, 1), constraints=cons,
                           options={"time_limit": float(sure), "mip_rel_gap": 0.0})
                report["milp_durum"] = int(res.status)
                if res.status == 2:
                    report["alt_sinir"] = len(best)
                if res.x is not None:
                    ids = np.flatnonzero(res.x > .5)
                    if len(ids) < len(best) and uygun(c[ids]):
                        best = c[ids]; report["durum"] = "MILP ile azaltıldı"
                        if res.status == 0: report["alt_sinir"] = len(best)
        except (ImportError, MemoryError, ValueError, RuntimeError) as e:
            report["sinir"] = type(e).__name__
    if not uygun(best) or len(best) > len(old):
        best = old; report["alt_sinir"] = None
    report["son_kolon"] = len(best)
    report["optimal"] = report["alt_sinir"] == len(best)
    if report["optimal"]: report["durum"] = "Minimum kanıtlandı (sabit hedef ve aday evreni)"
    elif len(best) < len(old): report["durum"] = "Doğrulanmış daha küçük çözüm; minimum kanıtlanmadı"
    else: report["durum"] = "Mevcut en iyi çözüm; minimum kanıtlanmadı"
    return best, report


def v22_dis_hata_denetimi(kolonlar, sablon, derece):
    """Tüm 3^15 sonuçlarda 0,1,2,3 şablon dışı sonuç sınıflarını tam sayar."""
    a = _kodla(kolonlar)
    if not len(a): return []
    shape = (3,)*15
    d = np.full(shape, 16, dtype=np.uint8)
    d[tuple(a.T)] = 0
    for ax in range(15):
        np.minimum(d, d.min(axis=ax, keepdims=True)+np.uint8(1), out=d)
    external = np.zeros(shape, dtype=np.uint8)
    for ax, sec in enumerate(sablon):
        dims = [1]*15; dims[ax] = 3
        external += np.array([k not in sec for k in ("1","X","2")], dtype=np.uint8).reshape(dims)
    totals = np.bincount(external.ravel(), minlength=16)
    passed = np.bincount(external.ravel()[d.ravel() <= 15-int(derece)], minlength=16)
    return [{"dis_hata": i, "senaryo": int(totals[i]), "kapsanan": int(passed[i]),
             "kapsama": float(100*passed[i]/totals[i]) if totals[i] else None} for i in range(4)]


def v22_kapsam_raporu(kolonlar, hedef, ham, sablon, veriler, derece):
    g = int(derece)
    hh = _en_yakin_isabet(kolonlar, ham)
    th = _en_yakin_isabet(kolonlar, hedef)
    hw, tw = _kutle(ham, veriler), _kutle(hedef, veriler)
    banko = v22_banko_denetimi(kolonlar, sablon, veriler)
    return {**banko, "hedef_sha256": v22_hedef_ozeti(hedef), "hedef_adet": len(hedef),
            "ham_adet": len(ham), "filtreli_kapsama": float(100*np.mean(th>=g)),
            "ham_kapsama": float(100*np.mean(hh>=g)), "ham_min_isabet": int(hh.min()),
            "hedef_kutle": float(100*tw.sum()), "ham_kutle": float(100*hw.sum()),
            "korunan_kutle": float(100*tw.sum()/max(hw.sum(), 1e-30)),
            "ham_kapsanan_kutle": float(100*hw[hh>=g].sum()/max(hw.sum(), 1e-30)),
            "garanti_kapsami": "Ham şablon" if np.all(hh>=g) else "Yalnız sabit filtreli hedef",
            "hedef_tam": bool(np.all(th>=g)), "ham_tam": bool(np.all(hh>=g))}


def v20_otopilot_calistir(
    veriler, hedef_kolon, tarz, halk_map=None, halk_ctx=None, kolon_fiyati=10.0,
    kilitli_secimler=None, g0_aktif=True, butce_yukselt_aktif=True, zorunlu_g0_ids=None
):
    """v21.0 Ultimate 3'lü Otopilot:
    - 14 / 13 / 12 Garanti sistemlerinin üçünü birden hazırlar.
    - Kilitli Maçlarım (kilitli_secimler) tercihlerine tam sadık kalır.
    - 1 Hata Toleranslı Çekirdek (G0) adaylarını katı bankolu adaylarla yarıştırır.
    - Boşta kalan bütçe (< %65 kullanım) için 2. Geçiş Bütçe Yükseltici uygular.
    """
    hedef_k = int(hedef_kolon)
    if hedef_k <= 0:
        raise ValueError("Otopilot için bütçe en az 1 kolon karşılamalıdır.")
    if not isinstance(veriler, list) or len(veriler) != 15:
        raise ValueError("Otopilot tam 15 maçlık analiz verisi gerektirir.")

    kilit_dict = dict(kilitli_secimler or {})
    kilitli_idx_set = {i for i, v in enumerate(veriler) if int(v["id"]) in kilit_dict}
    zorunlu_g0_id_set = {int(x) for x in (zorunlu_g0_ids or [])}
    zorunlu_g0_idx = sorted(i for i, v in enumerate(veriler) if int(v["id"]) in zorunlu_g0_id_set)
    teshis = v20_bulten_teshis(veriler, halk_map=halk_map)
    halk_tam = bool(halk_ctx and halk_ctx.get("ok"))
    pub_arr = (
        np.array([halk_ctx["data"][int(v["id"])]["q"] for v in veriler], dtype=float)
        if halk_tam else None
    )
    crowd_w = 0.12 if halk_tam else 0.0
    surpriz_tarzi = ("Yüksek İkramiye" in str(tarz)) or ("Sürpriz" in str(tarz))
    strateji_etiket = "⚖️ Dengeli (Log-Olasılık)"
    on_lim = tam_otonom_analiz(veriler, strateji_etiket)

    def _v214_otopilot_puanla(
        gar_d, hedef_tam, butce_uygun, kapsama_adet, kolon_say, filtreli_say,
        hedef_evren_15, kutle_koruma, ideal_12p, ideal_13p, ideal_14p, ideal_15p,
        genel_13_arti, genel_14_arti, genel_15, efektif_risk, banko_say
    ):
        """v21.4 Dengeli Otopilot Puanlama:
        Kolon yoğunluğunu (seyrek 12G evren cezası), 14+/15 ikramiye şansını ve çekirdek riskini birlikte dengeler.
        """
        garanti_bonus = (
            {14: 44.0, 13: 34.0, 12: 10.0}.get(gar_d, 0.0)
            if not surpriz_tarzi else
            {13: 36.0, 14: 30.0, 12: 14.0}.get(gar_d, 0.0)
        )
        butce_oran = min(1.0, float(kolon_say) / max(1, hedef_k))
        verim_bonus = -24.0 * butce_oran
        yogunluk_pct = 100.0 * float(kolon_say) / max(1, int(filtreli_say))
        # Çok seyrek evrenlerde (< %2.5 yoğunluk, örn. 500 / 51.000) yüksek ikramiye dağıldığı için kademeli ceza
        seyreklik_cezasi = max(0.0, 2.5 - yogunluk_pct) * 14.0
        kutle_kaybi_cezasi = max(0.0, 0.35 - float(kutle_koruma)) * 140.0
        yuksek_risk_cezasi = max(0.0, float(efektif_risk) - 70.0) * 1.75
        evren15_katki = (
            min(float(hedef_evren_15), 5.0) * (4.5 if surpriz_tarzi else 3.5)
            + max(0.0, float(hedef_evren_15) - 5.0) * 1.2
        )
        return (
            (1000.0 if (hedef_tam and butce_uygun) else 0.0)
            + float(kapsama_adet) * 3.5
            + garanti_bonus
            + verim_bonus
            + evren15_katki
            + (float(ideal_13p) * (4.2 if surpriz_tarzi else 3.4))
            + (float(ideal_14p) * (13.0 if surpriz_tarzi else 16.0))
            + (float(ideal_15p) * 25.0)
            + (float(genel_13_arti) * (2.8 if surpriz_tarzi else 3.0))
            + (float(genel_14_arti) * (8.5 if surpriz_tarzi else 10.5))
            + (float(genel_15) * 16.0)
            + (float(ideal_12p) * (0.25 if surpriz_tarzi else 0.15))
            - seyreklik_cezasi
            - kutle_kaybi_cezasi
            - (float(efektif_risk) * 0.45)
            - yuksek_risk_cezasi
            - (int(banko_say) * 12.0)
        )

    def _df_ve_sablon_hazirla(oto_durum, g0_idx_list=None):
        g0_list = sorted(set(int(x) for x in (g0_idx_list or [])))
        df_c = tablo_verisi_olustur(
            veriler, on_lim, tuzak_aktif=True, mod="butce_oto",
            ozel_durumlar=oto_durum, risk_politikasi="butce_uyumlu",
            halk_map=halk_map, kilitli_secimler=kilit_dict, g0_indeksleri=g0_list
        )
        sablon_c, s_ver_c, g1_idx, g2_idx = [], [], [], []
        for idx_r, r in df_c.iterrows():
            sec = [k for k in ("1", "X", "2") if bool(r[k])]
            if not sec:
                sec = ["1"]
            if idx_r not in g0_list:
                if bool(r["🌟 G1"]) and len(sec) > 1:
                    g1_idx.append(idx_r)
                if bool(r["🔥 G2"]) and len(sec) > 1:
                    g2_idx.append(idx_r)
            src_v = veriler[idx_r]
            h_r = (halk_map or {}).get(int(src_v["id"]))
            t_inf = tuzak_tespit_et_v191(src_v, h_r, gap_esik=12.0)
            sablon_c.append(sec)
            s_ver_c.append({
                "id": int(src_v["id"]),
                "mac": src_v["mac"],
                "tarih": src_v.get("tarih"), "saat": src_v.get("saat"),
                "1": int(src_v["1"]), "X": int(src_v["X"]), "2": int(src_v["2"]),
                "h1": h_r["h1"] if h_r else int(src_v["1"]),
                "hX": h_r["hx"] if h_r else int(src_v["X"]),
                "h2": h_r["h2"] if h_r else int(src_v["2"]),
                "tuzak_farki": t_inf["fark_puan"] if t_inf else 0.0,
                "piyasa_std": float(src_v.get("piyasa_std", 0.0) or 0.0)
            })
        g1_ar = (0, max(1, int(math.ceil(len(g1_idx) * 0.65)))) if g1_idx else (0, 15)
        g2_ar = (0, max(2, int(math.ceil(len(g2_idx) * 0.80)))) if g2_idx else (0, 15)
        return df_c, sablon_c, s_ver_c, g0_list, g1_idx, g2_idx, g1_ar, g2_ar

    def _g0_uygula_oto_durum(oto_durum, hedef_g0_say=4, raw_limit=240000):
        """Kilitsiz bankoları ve kullanıcı G0 kilitlerini birleştirip G0 (Maks 1 Hata) çekirdeğine dönüştürür."""
        durum = list(oto_durum)
        g0_secilen = [i for i in zorunlu_g0_idx if durum[i] == 2]
        mevcut_raw = math.prod(durum)
        hedef_say = max(int(hedef_g0_say), len(g0_secilen))
        banko_adaylar = [
            i for i, k in enumerate(durum)
            if k == 1 and i not in kilitli_idx_set and i not in g0_secilen
        ]
        # En riskli / en düşük favori oranlı bankolardan başla (en çok koruma ihtiyacı olanlar)
        banko_adaylar.sort(key=lambda i: max(veriler[i]["1"], veriler[i]["X"], veriler[i]["2"]))
        for idx_b in banko_adaylar:
            if len(g0_secilen) >= hedef_say:
                break
            if mevcut_raw * 2 <= raw_limit:
                durum[idx_b] = 2
                mevcut_raw *= 2
                g0_secilen.append(idx_b)
        # Eğer çok az maç G0'daysa, çekirdek gücü için en yüksek favorili kilitsiz çifteleri de G0'a ekle
        if 1 <= len(g0_secilen) < 3:
            cifte_adaylar = [
                i for i, k in enumerate(durum)
                if k == 2 and i not in kilitli_idx_set and i not in g0_secilen
            ]
            cifte_adaylar.sort(key=lambda i: max(veriler[i]["1"], veriler[i]["X"], veriler[i]["2"]), reverse=True)
            for idx_c in cifte_adaylar:
                if len(g0_secilen) >= 4:
                    break
                if max(veriler[idx_c]["1"], veriler[idx_c]["X"], veriler[idx_c]["2"]) >= 48 or len(g0_secilen) < 2:
                    g0_secilen.append(idx_c)
        if len(g0_secilen) < 2:
            if zorunlu_g0_idx:
                return durum, sorted(g0_secilen)
            return list(oto_durum), []
        return durum, sorted(g0_secilen)

    def _tek_aday_hesapla(oto_durum, gar_d, aday, g0_idx_list=None, allow_scale_down=True):
        df_c, sablon_c, s_ver_c, g0_list, g1_idx, g2_idx, g1_ar, g2_ar = _df_ve_sablon_hazirla(oto_durum, g0_idx_list)
        lim_c = tam_otonom_analiz(s_ver_c, strateji_etiket, aktif_sablon=sablon_c)
        g0_max_h = 1 if g0_list else 0
        if sum(len(x) == 1 for x in sablon_c) > V22_BANKO_TAVAN[gar_d]:
            return None
        if any(i not in g0_list for i in zorunlu_g0_idx):
            return None
        if math.prod(map(len, sablon_c)) > 265000:
            return None
        allow_scale_down = False  # Hedefi daraltarak başarı etiketi verme.

        ikr_aktif_c = True
        max_f_c, min_fd_c, min_ag_c, z_ust_c, pop_c = (
            aday["max_fav"], aday["min_fav_disi"], aday["min_agir"], aday["z_ust"], aday["pop"]
        )
        self_heal_notu = ""
        mat_c = np.empty((0, 15))
        puan_c = np.empty(0)
        komp_c = np.empty(0)
        ham_ev_c = np.empty((0, 15))
        ikr_meta_c = {}
        for deneme_no in range(1):
            (
                mat_c, puan_c, komp_c, _,
                ham_ev_c, _, _, _, _, _
            ) = vektorel_filtrele(
                sablon_c, s_ver_c, lim_c,
                g1_indeksleri=g1_idx, g1_aralik=g1_ar,
                g2_indeksleri=g2_idx, g2_aralik=g2_ar,
                log_zarf_aktif=True, kademe_aktif=True,
                entropi_aktif=False, homojen_aktif=False,
                kati_filtre=True,
                public_prob=pub_arr, crowd_strength=crowd_w,
                ikramiye_filtre_aktif=ikr_aktif_c,
                ikramiye_max_fav=max_f_c, ikramiye_min_fav_disi=min_fd_c,
                ikramiye_min_agir_surp=min_ag_c, ikramiye_z_ust_tavan=z_ust_c,
                ikramiye_populer_ele_yuzde=pop_c,
                g0_indeksleri=g0_list, g0_max_hata=g0_max_h
            )
            ikr_meta_c = dict(getattr(vektorel_filtrele, "meta", {}))
            if len(mat_c) >= 1:
                break
            if len(mat_c) == 0:
                return None
            if deneme_no == 0:
                min_ag_c = 0
                min_fd_c = max(0, min_fd_c - 2)
                max_f_c = min(14, max_f_c + 2)
                z_ust_c = 1.65
                pop_c = 0
                self_heal_notu = "İkramiye filtresi boş evreni önlemek için otomatik yumuşatıldı."
            else:
                ikr_aktif_c = False
                self_heal_notu = "İkramiye filtresi bu adayda otomatik kapatıldı."

        if len(mat_c) == 0 or len(mat_c) > 58000:
            if not allow_scale_down or len(mat_c) == 0:
                return None
            # Filtreli evren CPU koruma sınırını aştıysa 1 kademe daralt
            oto_kucuk = butceye_gore_sablon_optimize_et(
                veriler, max(1, int(hedef_k * 0.68)), gar_d,
                mutlak_mod=False, hibrit_mod=False, tuzak_aktif=True, risk_politikasi="butce_uyumlu",
                max_banko=min(8, aday["max_banko"] + 1), surpriz_kapatma_odakli=True,
                ikramiye_filtre_aktif=True, halk_map=halk_map,
                min_kapali=max(2, aday["min_kapali"] - 1), raw_cap_override=min(90000, aday["raw_cap"]),
                kilitli_secimler=kilit_dict
            )
            return _tek_aday_hesapla(oto_kucuk, gar_d, aday, g0_idx_list=None, allow_scale_down=False)

        garanti_c, g_puan_c, kapsama_c, bud_c, swp_c = gelismis_garanti_ve_budama_uygula(
            mat_c, puan_c, komp_c, gar_d,
            max_k=hedef_k, akilli_merkez=True, min_fark=1, hedef_kapsama=100.0,
            sablon=sablon_c, ortogonal_aktif=False, veriler=s_ver_c, arama_derinligi="Dengeli"
        )
        meta_c = dict(gelismis_garanti_ve_budama_uygula.meta)

        if allow_scale_down and (not meta_c.get("hedef_tam", False)) and hedef_k >= 20:
            for carpan in (0.62, 0.42):
                oto_dar = butceye_gore_sablon_optimize_et(
                    veriler, max(1, int(hedef_k * carpan)), gar_d,
                    mutlak_mod=False, hibrit_mod=False, tuzak_aktif=True, risk_politikasi="butce_uyumlu",
                    max_banko=min(8, aday["max_banko"] + 1), surpriz_kapatma_odakli=True,
                    ikramiye_filtre_aktif=True, halk_map=halk_map,
                    min_kapali=max(2, aday["min_kapali"] - 1), raw_cap_override=aday["raw_cap"],
                    kilitli_secimler=kilit_dict
                )
                g0_dar = []
                if aday.get("g0_modu") or zorunlu_g0_idx:
                    oto_dar, g0_dar = _g0_uygula_oto_durum(
                        oto_dar,
                        hedef_g0_say=aday.get("g0_hedef_say", 4) if aday.get("g0_modu") else max(2, len(zorunlu_g0_idx)),
                        raw_limit=230000
                    )
                if tuple(oto_dar) == tuple(oto_durum) and g0_dar == g0_list:
                    continue
                res_d = _tek_aday_hesapla(oto_dar, gar_d, aday, g0_idx_list=g0_dar, allow_scale_down=False)
                if res_d is not None and (res_d["hedef_tam"] or res_d["meta"].get("kapsama_adet", 0.0) > meta_c.get("kapsama_adet", 0.0) + 3.0):
                    res_d["self_heal_notu"] = (res_d["self_heal_notu"] + " " if res_d["self_heal_notu"] else "") + "Şablon bütçe içinde %100 kapsama için otomatik ölçeklendi."
                    if res_d["hedef_tam"]:
                        return res_d
                    return res_d

        if len(garanti_c) == 0:
            return None
        if not np.all(_en_yakin_isabet(garanti_c, mat_c) >= gar_d):
            return None
        if v22_banko_denetimi(garanti_c, sablon_c, s_ver_c)["gercek_banko"] > V22_BANKO_TAVAN[gar_d]:
            return None
        meta_c["hedef_tam"] = True
        meta_c["kapsama_adet"] = 100.0

        stres_c = surpriz_stres_testi_simule_et_v191(garanti_c, s_ver_c, sablon_c, hedef_evren=mat_c, n_sim=2500)
        ideal_satir = next((x for x in stres_c["satirlar"] if "İdeal" in x["Hafta Senaryosu"]), {})
        ideal_s15 = float(ideal_satir.get("Şablon 15'i Kapsar (%)", 0.0))
        ideal_12p = float(ideal_satir.get("12+ (%)", 0.0))
        ideal_13p = float(ideal_satir.get("13+ (%)", 0.0))
        ideal_14p = float(ideal_satir.get("14+ (%)", 0.0))
        ideal_15p = float(ideal_satir.get("15/15 (%)", 0.0))
        hedef_evren_15 = float(stres_c["hedef_evren_15_yuzde"])
        ham_sablon_15 = float(stres_c["ham_sablon_15_yuzde"])
        kutle_koruma = hedef_evren_15 / max(1e-6, ham_sablon_15)
        kutle_kaybi_cezasi = max(0.0, 0.35 - kutle_koruma) * 140.0

        cekirdek_risk = _cekirdek_hata_riski_hesapla_v211(
            s_ver_c, sablon_c, g0_idx_list=g0_list, g0_max_hata=g0_max_h
        )
        efektif_risk_c = float(cekirdek_risk["efektif_riski"])

        hedef_tam_c = bool(meta_c.get("hedef_tam", False))
        butce_uygun_c = len(garanti_c) <= hedef_k

        banko_say_c = sum(1 for s in sablon_c if len(s) == 1)
        cifte_say_c = sum(1 for s in sablon_c if len(s) == 2)
        kapali_say_c = sum(1 for s in sablon_c if len(s) == 3)
        yogunluk_yuzde_c = round(100.0 * len(garanti_c) / max(1, len(mat_c)), 2)
        puan_oto = _v214_otopilot_puanla(
            gar_d=gar_d, hedef_tam=hedef_tam_c, butce_uygun=butce_uygun_c,
            kapsama_adet=float(meta_c.get("kapsama_adet", 0.0)),
            kolon_say=len(garanti_c), filtreli_say=len(mat_c),
            hedef_evren_15=hedef_evren_15, kutle_koruma=kutle_koruma,
            ideal_12p=ideal_12p, ideal_13p=ideal_13p, ideal_14p=ideal_14p, ideal_15p=ideal_15p,
            genel_13_arti=float(stres_c["genel_13_arti"]),
            genel_14_arti=float(stres_c["genel_14_arti"]),
            genel_15=float(stres_c["genel_15"]),
            efektif_risk=efektif_risk_c, banko_say=banko_say_c
        )

        return {
            "aday": aday, "garanti_d": gar_d, "puan_oto": round(puan_oto, 2),
            "oto_durum": list(oto_durum),
            "df": df_c, "sablon": sablon_c, "s_veriler": s_ver_c,
            "g0_idx": g0_list, "g0_max_hata": g0_max_h,
            "g1_idx": g1_idx, "g2_idx": g2_idx, "g1_ar": g1_ar, "g2_ar": g2_ar,
            "mat": mat_c, "puan": puan_c, "komp": komp_c, "ham_ev": ham_ev_c,
            "ikr_aktif": ikr_aktif_c, "max_fav": max_f_c, "min_fav_disi": min_fd_c,
            "min_agir": min_ag_c, "z_ust": z_ust_c, "pop": pop_c,
            "ikr_meta": ikr_meta_c, "self_heal_notu": self_heal_notu,
            "boost_notlari": [],
            "garanti": garanti_c, "kapsama": float(kapsama_c), "bud": bud_c, "swp": swp_c,
            "meta": meta_c, "stres": stres_c,
            "hedef_tam": hedef_tam_c,
            "sablon_str": (
                f"{banko_say_c}B-{len(g0_list)}G0-{max(0, cifte_say_c - len(g0_list))}Ç-{kapali_say_c}K"
                if g0_list else f"{banko_say_c}B-{cifte_say_c}Ç-{kapali_say_c}K"
            ),
            "banko_say": banko_say_c, "cifte_say": cifte_say_c, "kapali_say": kapali_say_c,
            "ham_adet": len(ham_ev_c), "filtreli_adet": len(mat_c), "yogunluk_yuzde": yogunluk_yuzde_c,
            "ideal_s15": ideal_s15, "ideal_12p": ideal_12p, "ideal_13p": ideal_13p,
            "ideal_14p": ideal_14p, "ideal_15p": ideal_15p,
            "hedef_evren_15": hedef_evren_15,
            "kutle_koruma_yuzde": round(kutle_koruma * 100.0, 1),
            "efektif_cekirdek_riski": efektif_risk_c,
            "g0_hata_riski": float(cekirdek_risk["g0_riski"]),
            "banko_risk": stres_c["banko_hata_riski_yuzde"],
        }

    # Her garanti derecesi (14, 13, 12) için zorunlu kapalı maç + G0 Çekirdek aday havuzu
    if hedef_k <= 120:
        tier_adaylari = {
            14: [
                {"ad": "🥇 14 Garanti • Ekonomik Keskin", "garanti": 14, "max_banko": 6, "min_kapali": 2, "raw_cap": 30000, "max_fav": 12, "min_fav_disi": 2, "min_agir": 0, "z_ust": 1.35, "pop": 5 if halk_tam else 0, "g0_modu": False},
                {"ad": "🥇 14 Garanti • G0 Çekirdek (Maks 1 Hata)", "garanti": 14, "max_banko": 6, "min_kapali": 2, "raw_cap": 18000, "max_fav": 12, "min_fav_disi": 2, "min_agir": 0, "z_ust": 1.35, "pop": 5 if halk_tam else 0, "g0_modu": True, "g0_hedef_say": 3},
            ],
            13: [
                {"ad": "🥈 13 Garanti • Ekonomik Sürpriz", "garanti": 13, "max_banko": 5, "min_kapali": 3, "raw_cap": 50000, "max_fav": 11, "min_fav_disi": 3, "min_agir": 1, "z_ust": 1.15, "pop": 10 if halk_tam else 0, "g0_modu": False},
                {"ad": "🥈 13 Garanti • G0 Çekirdek (Maks 1 Hata)", "garanti": 13, "max_banko": 5, "min_kapali": 3, "raw_cap": 26000, "max_fav": 11, "min_fav_disi": 3, "min_agir": 1, "z_ust": 1.15, "pop": 10 if halk_tam else 0, "g0_modu": True, "g0_hedef_say": 3},
            ],
            12: [
                {"ad": "🥉 12 Garanti • Geniş Sürpriz Kuşatması", "garanti": 12, "max_banko": 3, "min_kapali": 5, "raw_cap": 95000, "max_fav": 10, "min_fav_disi": 4, "min_agir": 1, "z_ust": 1.00, "pop": 15 if halk_tam else 0, "g0_modu": False},
                {"ad": "🥉 12 Garanti • G0 Çekirdek Kuşatma", "garanti": 12, "max_banko": 4, "min_kapali": 4, "raw_cap": 45000, "max_fav": 10, "min_fav_disi": 4, "min_agir": 1, "z_ust": 1.05, "pop": 15 if halk_tam else 0, "g0_modu": True, "g0_hedef_say": 3},
            ],
        }
    else:
        tier_adaylari = {
            14: [
                {"ad": "🥇 14 Garanti • Keskin Sendika (Min 3K)", "garanti": 14, "max_banko": 4, "min_kapali": 3, "raw_cap": 45000, "max_fav": 11, "min_fav_disi": 3, "min_agir": 1, "z_ust": 1.15, "pop": 10 if halk_tam else 0, "g0_modu": False},
                {"ad": "🥇 14 Garanti • G0 Çekirdek (1 Hata Tolerans)", "garanti": 14, "max_banko": 5, "min_kapali": 3, "raw_cap": 32000, "max_fav": 11, "min_fav_disi": 3, "min_agir": 1, "z_ust": 1.15, "pop": 10 if halk_tam else 0, "g0_modu": True, "g0_hedef_say": 3},
            ],
            13: [
                {"ad": "🥈 13 Garanti • İdeal İkramiye (Min 5K)", "garanti": 13, "max_banko": 3, "min_kapali": 5, "raw_cap": 85000, "max_fav": 10, "min_fav_disi": 4, "min_agir": 1, "z_ust": 0.95, "pop": 15 if halk_tam else 0, "g0_modu": False},
                {"ad": "🥈 13 Garanti • G0 Çekirdek Sürpriz (Maks 1 Hata)", "garanti": 13, "max_banko": 5, "min_kapali": 5, "raw_cap": 55000, "max_fav": 10, "min_fav_disi": 4, "min_agir": 1, "z_ust": 0.95, "pop": 15 if halk_tam else 0, "g0_modu": True, "g0_hedef_say": 4},
            ],
            12: [
                {"ad": "🥉 12 Garanti • Maksimum Sürpriz (Min 7K)", "garanti": 12, "max_banko": 2, "min_kapali": 7, "raw_cap": 155000, "max_fav": 10, "min_fav_disi": 4, "min_agir": 1, "z_ust": 0.95, "pop": 15 if halk_tam else 0, "g0_modu": False},
                {"ad": "🥉 12 Garanti • G0 Çekirdek Kuşatma (Maks 1 Hata)", "garanti": 12, "max_banko": 4, "min_kapali": 6, "raw_cap": 90000, "max_fav": 10, "min_fav_disi": 4, "min_agir": 1, "z_ust": 0.95, "pop": 15 if halk_tam else 0, "g0_modu": True, "g0_hedef_say": 4},
            ],
        }

    # --- 3. GEÇİŞ YARDIMCISI: BOŞTA KALAN BÜTÇEYLE ÜST KADEME (13+/14+/15) YOĞUNLAŞTIRMA ---
    def _yogunlastir_ust_kademe_v212(cur):
        gar_d = int(cur["garanti_d"])
        garanti_c = cur["garanti"]
        mat_c = cur["mat"]
        komp_c = cur["komp"]
        n_cur = len(garanti_c)
        if gar_d >= 15 or n_cur == 0 or n_cur >= hedef_k or len(mat_c) <= n_cur:
            return cur
        ek_limit = min(hedef_k - n_cur, len(mat_c) - n_cur)
        if ek_limit <= 0:
            return cur
        lookup = {tuple(row): idx for idx, row in enumerate(mat_c.tolist())}
        mevcut_idx = [lookup[tuple(row)] for row in garanti_c.tolist() if tuple(row) in lookup]
        if len(mevcut_idx) != n_cur:
            return cur

        hedef_ust = gar_d + 1
        r_ust = 15 - hedef_ust
        n_mat = len(mat_c)
        order = np.argsort(-np.asarray(komp_c, dtype=float), kind="stable")
        w = _kutle(mat_c, cur["s_veriler"])
        w = w / max(1e-15, float(w.sum()))
        eklenen = []

        if r_ust == 0:
            sec_set = set(mevcut_idx)
            for j in order:
                j_i = int(j)
                if j_i not in sec_set:
                    eklenen.append(j_i)
                    sec_set.add(j_i)
                    if len(eklenen) >= ek_limit:
                        break
        else:
            try:
                code_mat = _kodla(mat_c)
                eng_ust = _OrtukKomsuluk143(code_mat, r_ust)
            except (OverflowError, MemoryError, ValueError):
                return cur
            uncovered = np.ones(n_mat, dtype=bool)
            eligible = np.ones(n_mat, dtype=bool)
            eligible[mevcut_idx] = False
            for j in mevcut_idx:
                nb = eng_ust.neighbors([j]).ravel()
                nb = nb[nb >= 0]
                uncovered[nb] = False
            if uncovered.any():
                unc_w = np.where(uncovered, w, 0.0)
                gains, _ = eng_ust.initial(unc_w)
                rank = np.empty(n_mat, dtype=np.int32)
                rank[order] = np.arange(n_mat, dtype=np.int32)
                for _ in range(ek_limit):
                    g_arr = np.where(eligible, gains, -np.inf)
                    best_g = float(g_arr.max())
                    if best_g <= 1e-12:
                        break
                    ties = np.flatnonzero(g_arr >= best_g - 1e-12)
                    j_best = int(ties[np.argmin(rank[ties])])
                    eklenen.append(j_best)
                    eligible[j_best] = False
                    nb = eng_ust.neighbors([j_best]).ravel()
                    nb = nb[nb >= 0]
                    newly = nb[uncovered[nb]]
                    if len(newly):
                        uncovered[newly] = False
                        eng_ust.update(gains, newly, w)

        if not eklenen:
            return cur
        yeni_garanti = mat_c[mevcut_idx + eklenen]
        if len(yeni_garanti) > hedef_k:
            return cur

        # Metrikleri ve stres testini yeni yoğunlaştırılmış kuponlarla tazele (100% alt kademe garantisi korunur)
        stres_n = surpriz_stres_testi_simule_et_v191(yeni_garanti, cur["s_veriler"], cur["sablon"], hedef_evren=mat_c, n_sim=2500)
        ideal_sat = next((x for x in stres_n["satirlar"] if "İdeal" in x["Hafta Senaryosu"]), {})
        ideal_12p = float(ideal_sat.get("12+ (%)", 0.0))
        ideal_13p = float(ideal_sat.get("13+ (%)", 0.0))
        ideal_14p = float(ideal_sat.get("14+ (%)", 0.0))
        ideal_15p = float(ideal_sat.get("15/15 (%)", 0.0))
        hedef_evren_15 = float(stres_n["hedef_evren_15_yuzde"])
        ham_sablon_15 = float(stres_n["ham_sablon_15_yuzde"])
        kutle_koruma = hedef_evren_15 / max(1e-6, ham_sablon_15)
        efektif_risk_c = float(cur["efektif_cekirdek_riski"])
        banko_say_c = int(cur["banko_say"])
        puan_n = _v214_otopilot_puanla(
            gar_d=gar_d, hedef_tam=True, butce_uygun=(len(yeni_garanti) <= hedef_k),
            kapsama_adet=float(cur["meta"].get("kapsama_adet", 100.0)),
            kolon_say=len(yeni_garanti), filtreli_say=len(mat_c),
            hedef_evren_15=hedef_evren_15, kutle_koruma=kutle_koruma,
            ideal_12p=ideal_12p, ideal_13p=ideal_13p, ideal_14p=ideal_14p, ideal_15p=ideal_15p,
            genel_13_arti=float(stres_n["genel_13_arti"]),
            genel_14_arti=float(stres_n["genel_14_arti"]),
            genel_15=float(stres_n["genel_15"]),
            efektif_risk=efektif_risk_c, banko_say=banko_say_c
        )
        yeni_cur = dict(cur)
        yeni_cur["garanti"] = yeni_garanti
        yeni_cur["stres"] = stres_n
        yeni_cur["ideal_s15"] = float(ideal_sat.get("Şablon 15'i Kapsar (%)", 0.0))
        yeni_cur["ideal_12p"] = ideal_12p
        yeni_cur["ideal_13p"] = ideal_13p
        yeni_cur["ideal_14p"] = ideal_14p
        yeni_cur["ideal_15p"] = ideal_15p
        yeni_cur["puan_oto"] = round(puan_n, 2)
        yeni_cur["yogunluk_yuzde"] = round(100.0 * len(yeni_garanti) / max(1, len(mat_c)), 2)
        yeni_cur["meta"] = dict(cur["meta"])
        yeni_cur["meta"]["yontem"] = str(cur["meta"].get("yontem", "")) + f" + {hedef_ust}+ Yoğunlaştırıcı (+{len(eklenen)}K)"
        yeni_cur["boost_notlari"] = list(cur.get("boost_notlari", [])) + [
            f"+{len(eklenen)} kolon ile {hedef_ust}+ yoğunlaştırma"
        ]
        return yeni_cur

    # --- 2. & 3. GEÇİŞ BÜTÇE YÜKSELTİCİ (v21.2: %85 EŞİĞİ + 13+/14+ YOĞUNLAŞTIRMA) ---
    def _butce_yukselt_v21(mevcut):
        if (not butce_yukselt_aktif) or (not mevcut["hedef_tam"]) or hedef_k < 50:
            return mevcut
        cur = mevcut
        for _step in range(3):
            if len(cur["garanti"]) >= int(hedef_k * 0.85):
                break
            durum = list(cur["oto_durum"])
            mevcut_raw = math.prod(durum)
            g0_cur = list(cur["g0_idx"])
            yeni_durum = None
            yeni_g0 = list(g0_cur)
            etiket_b = ""

            # Öncelik A: En riskli / en yüksek tuzaklı kilitsiz bankoyu çifteye çıkar (banko patlama riskini düşür!)
            banko_aday = [i for i, k in enumerate(durum) if k == 1 and i not in kilitli_idx_set]
            banko_aday.sort(
                key=lambda i: (
                    - _mac_surpriz_potansiyeli_v191(veriler[i], (halk_map or {}).get(int(veriler[i]["id"])))[1],
                    max(veriler[i]["1"], veriler[i]["X"], veriler[i]["2"])
                )
            )
            if banko_aday and mevcut_raw * 2 <= 265000:
                b_i = banko_aday[0]
                yeni_durum = list(durum)
                yeni_durum[b_i] = 2
                if g0_cur and len(g0_cur) < 5:
                    yeni_g0 = sorted(g0_cur + [b_i])
                    etiket_b = f"#{b_i + 1} (Banko→G0 Çifte)"
                else:
                    etiket_b = f"#{b_i + 1} (Banko→Çifte)"
            elif banko_aday and sum(1 for k in durum if k == 3) >= 5:
                # Öncelik A2 (v21.4 Banko Korumalı Takas): Ham tavan doluysa en az sürprizli Kapalı'yı Çifte'ye indirip
                # en riskli Banko'yu Çifte/G0 yap (ham evren 2/3 küçülür, çekirdek riski sert düşer!)
                kapali_takas = [i for i, k in enumerate(durum) if k == 3 and i not in kilitli_idx_set]
                kapali_takas.sort(
                    key=lambda i: (
                        _mac_surpriz_potansiyeli_v191(veriler[i], (halk_map or {}).get(int(veriler[i]["id"])))[0],
                        -max(veriler[i]["1"], veriler[i]["X"], veriler[i]["2"])
                    )
                )
                if kapali_takas:
                    b_i = banko_aday[0]
                    k_i = kapali_takas[0]
                    yeni_durum = list(durum)
                    yeni_durum[b_i] = 2
                    yeni_durum[k_i] = 2
                    if g0_cur and len(g0_cur) < 5:
                        yeni_g0 = sorted(g0_cur + [b_i])
                        etiket_b = f"Takas: #{b_i + 1} (Banko→G0) ↔ #{k_i + 1} (Kapalı→Çifte)"
                    else:
                        etiket_b = f"Takas: #{b_i + 1} (Banko→Çifte) ↔ #{k_i + 1} (Kapalı→Çifte)"
            if yeni_durum is None:
                # Öncelik B: En yüksek sürpriz potansiyelli kilitsiz çifteyi (G0 dışı) kapalıya (1-X-2) çıkar!
                cifte_aday = [i for i, k in enumerate(durum) if k == 2 and i not in kilitli_idx_set and i not in g0_cur]
                cifte_aday.sort(
                    key=lambda i: _mac_surpriz_potansiyeli_v191(veriler[i], (halk_map or {}).get(int(veriler[i]["id"])))[0],
                    reverse=True
                )
                if cifte_aday and (mevcut_raw // 2) * 3 <= 265000:
                    c_i = cifte_aday[0]
                    yeni_durum = list(durum)
                    yeni_durum[c_i] = 3
                    etiket_b = f"#{c_i + 1} (Çifte→Kapalı)"
                else:
                    # Öncelik C: Boşta ciddi bütçe kaldıysa en riskli kilitsiz G0 çiftesini tam kapalıya çıkar
                    g0_aday = [i for i in g0_cur if durum[i] == 2 and i not in kilitli_idx_set and i not in zorunlu_g0_idx]
                    g0_aday.sort(
                        key=lambda i: _mac_surpriz_potansiyeli_v191(veriler[i], (halk_map or {}).get(int(veriler[i]["id"])))[0],
                        reverse=True
                    )
                    if g0_aday and (mevcut_raw // 2) * 3 <= 265000:
                        g_i = g0_aday[0]
                        yeni_durum = list(durum)
                        yeni_durum[g_i] = 3
                        yeni_g0 = [x for x in g0_cur if x != g_i]
                        if len(yeni_g0) < 2 and not zorunlu_g0_idx:
                            yeni_g0 = []
                        etiket_b = f"#{g_i + 1} (G0 Çifte→Kapalı)"

            if yeni_durum is None:
                break
            deneme = _tek_aday_hesapla(yeni_durum, cur["garanti_d"], cur["aday"], g0_idx_list=yeni_g0, allow_scale_down=False)
            if (
                deneme is not None
                and deneme["hedef_tam"]
                and len(deneme["garanti"]) <= hedef_k
                and (
                    deneme["puan_oto"] > cur["puan_oto"]
                    or (deneme["banko_say"] < cur["banko_say"] and deneme["efektif_cekirdek_riski"] <= cur["efektif_cekirdek_riski"] - 5.0 and deneme["puan_oto"] >= cur["puan_oto"] - 10.0)
                )
            ):
                deneme["boost_notlari"] = list(cur.get("boost_notlari", [])) + [etiket_b]
                cur = deneme
            else:
                break

        # 3. Geçiş: Şablon yükseltmeden sonra hâlâ boş bütçe kaldıysa üst kademe (13+/14+/15) yoğunlaştırma uygula
        if len(cur["garanti"]) < hedef_k:
            cur = _yogunlastir_ust_kademe_v212(cur)
        return cur

    # Her 3 garanti derecesi (14, 13, 12) için en iyi adayı bul, bütçe yükselticiyi uygula ve tam pakete dönüştür
    paketler = {}
    for g_tier in (14, 13, 12):
        tier_sonuclar = []
        for arama_carpani in (1.0, 0.62, 0.42):
            if tier_sonuclar:  # önce normal profiller, gerekirse ayrı alternatifler
                break
            for aday in tier_adaylari[g_tier]:
                if aday.get("g0_modu") and not g0_aktif:
                    continue
                hedef_opt_k = max(1, int(hedef_k * arama_carpani * (0.86 if aday.get("g0_modu") and arama_carpani == 1.0 else 1.0)))
                oto_durum = butceye_gore_sablon_optimize_et(
                    veriler, hedef_opt_k, g_tier,
                    mutlak_mod=False, hibrit_mod=False, tuzak_aktif=True, risk_politikasi="butce_uyumlu",
                    max_banko=aday["max_banko"] if arama_carpani == 1.0 else min(8, aday["max_banko"]+1), surpriz_kapatma_odakli=True,
                    ikramiye_filtre_aktif=True, halk_map=halk_map,
                    min_kapali=aday["min_kapali"] if arama_carpani == 1.0 else max(2, aday["min_kapali"]-1), raw_cap_override=aday["raw_cap"],
                    kilitli_secimler=kilit_dict
                )
                # DP ön tahmini kısıtlıdır. G0 sonrası gerçek tavanı ayrıca zorunlu kıl.
                g0_idx_list = []
                if aday.get("g0_modu"):
                    oto_durum, g0_idx_list = _g0_uygula_oto_durum(
                        oto_durum, hedef_g0_say=aday.get("g0_hedef_say", 4), raw_limit=240000
                    )
                    if not g0_idx_list:
                        continue
                elif zorunlu_g0_idx:
                    oto_durum, g0_idx_list = _g0_uygula_oto_durum(
                        oto_durum, hedef_g0_say=max(2, len(zorunlu_g0_idx)), raw_limit=240000
                    )
                aday = dict(aday, ad=aday["ad"] + (f" • Alternatif şablon araması {arama_carpani:.0%}" if arama_carpani < 1 else ""))
                s_res = _tek_aday_hesapla(oto_durum, g_tier, aday, g0_idx_list=g0_idx_list, allow_scale_down=True)
                if s_res is not None:
                    tier_sonuclar.append(s_res)
        if not tier_sonuclar:
            continue
        tier_sonuclar.sort(key=lambda x: x["puan_oto"], reverse=True)
        en_iyi = tier_sonuclar[0]
        # Sabit hedefte minimum araması, sonra bağımsız denetim.
        v221_ilk_kolonlar = en_iyi["garanti"].copy()
        reduced, min_rep = v22_sabit_hedef_minimum(en_iyi["mat"], en_iyi["mat"], en_iyi["garanti"], g_tier, V22_BANKO_TAVAN[g_tier])
        if len(reduced) < len(en_iyi["garanti"]):
            en_iyi["bud"] += len(en_iyi["garanti"]) - len(reduced)
            en_iyi["garanti"] = reduced
            en_iyi["stres"] = surpriz_stres_testi_simule_et_v191(reduced, en_iyi["s_veriler"], en_iyi["sablon"], hedef_evren=en_iyi["mat"], n_sim=2500)
            ideal = next((x for x in en_iyi["stres"]["satirlar"] if "İdeal" in x["Hafta Senaryosu"]), {})
            for k, label in (("ideal_12p", "12+ (%)"), ("ideal_13p", "13+ (%)"), ("ideal_14p", "14+ (%)"), ("ideal_15p", "15/15 (%)")):
                en_iyi[k] = float(ideal.get(label, 0.0))
            en_iyi["yogunluk_yuzde"] = round(100 * len(reduced)/len(en_iyi["mat"]), 2)
        en_iyi["meta"].update({"optimal": min_rep["optimal"], "alt_sinir": min_rep["alt_sinir"], "v22_minimum": min_rep})
        v221_temel_kolonlar = en_iyi["garanti"].copy()
        if butce_yukselt_aktif:
            en_iyi = _yogunlastir_ust_kademe_v212(en_iyi)
            if len(en_iyi["garanti"]) != min_rep["son_kolon"]:
                en_iyi["meta"]["optimal"] = False
        audit22 = v22_kapsam_raporu(en_iyi["garanti"], en_iyi["mat"], en_iyi["ham_ev"], en_iyi["sablon"], en_iyi["s_veriler"], g_tier)
        if not audit22["hedef_tam"] or audit22["gercek_banko"] > V22_BANKO_TAVAN[g_tier] or len(en_iyi["garanti"]) > hedef_k:
            continue
        audit22["v221_asamalar"] = {name: {"kolon": len(a), "kapsama": float(100*np.mean(_en_yakin_isabet(a, en_iyi["mat"])>=g_tier)), "sha256": v22_hedef_ozeti(a)} for name, a in (("ilk", v221_ilk_kolonlar), ("temel", v221_temel_kolonlar), ("nihai", en_iyi["garanti"]))}
        if any(x["kapsama"] != 100.0 for x in audit22["v221_asamalar"].values()):
            continue
        try:
            audit22["dis_hata_denetimi"] = v22_dis_hata_denetimi(en_iyi["garanti"], en_iyi["sablon"], g_tier)
        except MemoryError:
            audit22["dis_hata_denetimi"] = []
            audit22["dis_hata_notu"] = "Bellek sınırı; hesaplanamadı."
        en_iyi["puan_oto"] = _v214_otopilot_puanla(g_tier, True, True, 100.0, len(en_iyi["garanti"]), len(en_iyi["mat"]), en_iyi["hedef_evren_15"], audit22["korunan_kutle"]/100, en_iyi["ideal_12p"], en_iyi["ideal_13p"], en_iyi["ideal_14p"], en_iyi["ideal_15p"], en_iyi["stres"]["genel_13_arti"], en_iyi["stres"]["genel_14_arti"], en_iyi["stres"]["genel_15"], en_iyi["efektif_cekirdek_riski"], audit22["gercek_banko"])

        mc_t = monte_carlo_simule_et(en_iyi["garanti"], en_iyi["s_veriler"], en_iyi["sablon"])
        den_sec_t = deterministik_garanti_denetle(en_iyi["garanti"], en_iyi["mat"])
        den_ham_t = deterministik_garanti_denetle(en_iyi["garanti"], en_iyi["ham_ev"])

        aktif_ayar_t = dict(V20_VARSAYILAN_OTOPILOT_AYAR)
        aktif_ayar_t.update({
            "garanti_derecesi": g_tier,
            "mutlak_sablon_garantisi": False,
            "hibrit_ekonomi_modu": False,
            "kati_filtre_kilidi": True,
            "v173_opt_in": bool(halk_tam),
            "v173_weight": float(crowd_w),
            "ikramiye_filtre_aktif": bool(en_iyi["ikr_aktif"]),
            "ikramiye_max_fav": int(en_iyi["max_fav"]),
            "ikramiye_min_fav_disi": int(en_iyi["min_fav_disi"]),
            "ikramiye_min_agir_surp": int(en_iyi["min_agir"]),
            "ikramiye_z_ust_tavan": float(en_iyi["z_ust"]),
            "ikramiye_populer_ele_yuzde": int(en_iyi["pop"]),
            "max_banko_tavani": V22_BANKO_TAVAN[g_tier],
            "surpriz_kapatma_odakli": True,
            "g0_aktif": bool(en_iyi["g0_idx"]),
            "g0_max_hata": int(en_iyi["g0_max_hata"]),
            "butce_yukselt_aktif": bool(butce_yukselt_aktif),
        })

        sol_imza_t, param_imza_t = _v20_imza_hesapla(
            en_iyi["sablon"], en_iyi["s_veriler"], en_iyi["g1_idx"], en_iyi["g2_idx"],
            aktif_ayar_t["garanti_derecesi"], aktif_ayar_t["mutlak_sablon_garantisi"], aktif_ayar_t["hibrit_ekonomi_modu"],
            aktif_ayar_t["ortogonal_anahtar_aktif"], aktif_ayar_t["kati_filtre_kilidi"], aktif_ayar_t["hedef_kapsama_orani"],
            hedef_k, "Bütçe kontrollü", kolon_fiyati,
            halk_ctx if halk_tam else None, aktif_ayar_t["v173_opt_in"], aktif_ayar_t["v173_weight"], crowd_w,
            aktif_ayar_t["strateji_modu"], aktif_ayar_t["benzerlik_elemesi"], aktif_ayar_t["akilli_merkez"], aktif_ayar_t["arama_derinligi"],
            aktif_ayar_t["log_zarf_aktif"], aktif_ayar_t["kademe_filtre_aktif"], aktif_ayar_t["homojen_bulten"], aktif_ayar_t["entropi_filtresi"],
            aktif_ayar_t["ikramiye_filtre_aktif"], aktif_ayar_t["ikramiye_max_fav"], aktif_ayar_t["ikramiye_min_fav_disi"],
            aktif_ayar_t["ikramiye_min_agir_surp"], aktif_ayar_t["ikramiye_z_ust_tavan"], aktif_ayar_t["ikramiye_populer_ele_yuzde"],
            aktif_ayar_t["ai_filtre_modu"], None, aktif_ayar_t["grup_guvence_aktif"], en_iyi["g1_ar"], en_iyi["g2_ar"],
            g0_indeksleri=en_iyi["g0_idx"], g0_max_hata=en_iyi["g0_max_hata"]
        )

        ozet_t = {
            "optimizasyon": en_iyi["meta"],
            "karsilastirma": [], "uretim_modu": "Bütçe kontrollü", "kolon_fiyati": kolon_fiyati, "imza": param_imza_t,
            "mac_ids": [v["id"] for v in en_iyi["s_veriler"]],
            "filtreli_adet": en_iyi["filtreli_adet"],
            "saf_filtreli_adet": en_iyi["filtreli_adet"],
            "ham_adet": en_iyi["ham_adet"],
            "garanti_derecesi": g_tier,
            "mutlak_sablon": False,
            "hibrit_mod": False,
            "kapsama": en_iyi["kapsama"],
            "budanan_adet": en_iyi["bud"],
            "swap_adet": en_iyi["swp"],
            "mc": mc_t,
            "stres_testi": en_iyi["stres"],
            "ikramiye_meta": en_iyi["ikr_meta"],
            "g0_indeksleri": list(en_iyi["g0_idx"]),
            "g0_max_hata": int(en_iyi["g0_max_hata"]),
            "boost_notlari": list(en_iyi.get("boost_notlari", [])),
            "denetim": den_sec_t,
            "denetim_ham": den_ham_t,
            "v22_denetim": audit22,
            "v221_ilk_kolonlar": ["".join(row) for row in v221_ilk_kolonlar.tolist()],
            "v221_temel_kolonlar": ["".join(row) for row in v221_temel_kolonlar.tolist()],
            "v22_hedef_satirlari": ["".join(row) for row in en_iyi["mat"].tolist()],
            "s_veriler": en_iyi["s_veriler"],
            "g_sablon": en_iyi["sablon"],
            "esnetilenler": [],
            "v173_public_sha256": halk_ctx["sha256"] if halk_tam else None,
            "v173_crowd_weight": crowd_w,
            "v173_note": "Crowd proxy is not payout, EV, or true joint popularity"
        }

        halk_notu = (
            f"15 maçlık halk oranları algılandı; Anti-Public (0.12) ve {teshis['tuzak_sayisi']} tuzak koruması uygulandı."
            if halk_tam else
            "Saf piyasa/model olasılıklarıyla üretildi."
        )
        g0_notu = (
            f" **🛡️ G0 Çekirdek:** {len(en_iyi['g0_idx'])} sağlam favori çifte açıldı (maks. 1 hata toleransı)."
            if en_iyi["g0_idx"] else ""
        )
        kilit_notu = f" **🔒 Kilitli:** {len(kilit_dict)} maç kullanıcı tercihine kilitlendi." if kilit_dict else ""
        boost_notu = (
            f" **📈 2./3. Geçiş Bütçe Yükseltici:** {', '.join(en_iyi['boost_notlari'])}."
            if en_iyi.get("boost_notlari") else ""
        )
        neden_t = (
            f"**{en_iyi['aday']['ad']}** aktif: **{en_iyi['sablon_str']}** şablonu (**{en_iyi['kapali_say']} kapalı maç**), "
            f"**{en_iyi['ikr_meta'].get('elenen_ucuz_kolon', 0):,}** ucuz kolon elendi ve "
            f"**{len(en_iyi['garanti']):,} nihai kolon ({len(en_iyi['garanti']) * float(kolon_fiyati):,.0f} TL)** ile "
            f"**{g_tier} hedefinde %{en_iyi['meta'].get('kapsama_adet', 0.0):.1f} kapsama** "
            f"({'doğrulandı ✅' if en_iyi['hedef_tam'] else 'kısmi kapsama ⚠️'}).{g0_notu}{kilit_notu}{boost_notu} {halk_notu}"
        )
        if en_iyi["self_heal_notu"]:
            neden_t += f" *(Otomatik ölçekleme: {en_iyi['self_heal_notu']})*"

        paketler[g_tier] = {
            "garanti_d": g_tier,
            "v22_denetim": audit22,
            "v22_minimum": min_rep,
            "aday_ad": en_iyi["aday"]["ad"],
            "puan_oto": en_iyi["puan_oto"],
            "sablon_str": en_iyi["sablon_str"],
            "banko_say": en_iyi["banko_say"],
            "cifte_say": en_iyi["cifte_say"],
            "kapali_say": en_iyi["kapali_say"],
            "g0_say": len(en_iyi["g0_idx"]),
            "g0_idx": list(en_iyi["g0_idx"]),
            "boost_notlari": list(en_iyi.get("boost_notlari", [])),
            "ham_adet": en_iyi["ham_adet"],
            "filtreli_adet": en_iyi["filtreli_adet"],
            "yogunluk_yuzde": en_iyi.get("yogunluk_yuzde", round(100.0 * len(en_iyi["garanti"]) / max(1, en_iyi["filtreli_adet"]), 2)),
            "kolon_say": len(en_iyi["garanti"]),
            "maliyet_tl": float(len(en_iyi["garanti"]) * float(kolon_fiyati)),
            "kapsama_yuzde": float(en_iyi["meta"].get("kapsama_adet", 0.0)),
            "hedef_tam": en_iyi["hedef_tam"],
            "ideal_s15": en_iyi["ideal_s15"],
            "ideal_13p": en_iyi["ideal_13p"],
            "ideal_14p": en_iyi["ideal_14p"],
            "ideal_15p": en_iyi["ideal_15p"],
            "hedef_evren_15": en_iyi["hedef_evren_15"],
            "kutle_koruma_yuzde": en_iyi["kutle_koruma_yuzde"],
            "efektif_cekirdek_riski": en_iyi["efektif_cekirdek_riski"],
            "g0_hata_riski": en_iyi["g0_hata_riski"],
            "banko_risk": en_iyi["banko_risk"],
            "elenen_ucuz": int(en_iyi["ikr_meta"].get("elenen_ucuz_kolon", 0)),
            "df": en_iyi["df"],
            "garanti": en_iyi["garanti"],
            "ozet": ozet_t,
            "aktif_ayar": aktif_ayar_t,
            "sol_imza": sol_imza_t,
            "param_imza": param_imza_t,
            "neden_secildi": neden_t,
        }

    if not paketler:
        raise RuntimeError("Bu bütçe ve kesin banko tavanlarıyla denenen adaylarda tam filtreli kapsama doğrulanamadı. Bu, matematiksel imkânsızlık ispatı değildir. Geçersiz paket üretilmedi.")

    onerilen_g = max(paketler.keys(), key=lambda g: paketler[g]["puan_oto"])
    kazanan = paketler[onerilen_g]

    yarisma_tablosu = []
    for g_tier in (14, 13, 12):
        if g_tier not in paketler:
            continue
        p = paketler[g_tier]
        yarisma_tablosu.append({
            "Seçenek": f"⭐ {g_tier} Garanti (Önerilen)" if g_tier == onerilen_g else f"{g_tier} Garanti",
            "Strateji": p["aday_ad"],
            "Şablon": p["sablon_str"],
            "Ham → Filtreli": f"{p['ham_adet']:,} → {p['filtreli_adet']:,}",
            "Nihai Kolon": p["kolon_say"],
            "Kolon Yoğunluğu": f"%{p.get('yogunluk_yuzde', 0.0):.2f}",
            "Maliyet (TL)": round(p["maliyet_tl"], 0),
            "Kapsama": f"%{p['kapsama_yuzde']:.1f} {'✅' if p['hedef_tam'] else '⚠️'}",
            "Hedef Evren 15": f"%{p['hedef_evren_15']:.2f} (Koruma %{p['kutle_koruma_yuzde']:.0f})",
            "İdeal 13+ / 14+": f"%{p['ideal_13p']:.1f} / %{p['ideal_14p']:.2f}",
            "Efektif Çekirdek Riski": f"%{p['efektif_cekirdek_riski']:.1f}",
            "Otopilot Skoru": p["puan_oto"],
        })

    return {
        "paketler": paketler,
        "onerilen_garanti": int(onerilen_g),
        "df": kazanan["df"],
        "garanti": kazanan["garanti"],
        "ozet": kazanan["ozet"],
        "aktif_ayar": kazanan["aktif_ayar"],
        "sol_imza": kazanan["sol_imza"],
        "param_imza": kazanan["param_imza"],
        "bulten_teshis": teshis,
        "yarisma_tablosu": yarisma_tablosu,
        "neden_secildi": kazanan["neden_secildi"],
        "kazanan_ad": kazanan["aday_ad"],
        "kazanan_sablon_str": kazanan["sablon_str"],
        "tarz": tarz,
        "hedef_kolon": hedef_k,
        "kolon_fiyati": float(kolon_fiyati),
        "kilitli_secimler": dict(kilit_dict),
        "g0_aktif": bool(g0_aktif),
        "butce_yukselt_aktif": bool(butce_yukselt_aktif),
    }


def kupon_dosyasi_coz(dosya):
    if dosya is None:
        return None
    try:
        satirlar = dosya.getvalue().decode("utf-8-sig").strip().splitlines()
        k = []
        for s in satirlar:
            temiz = s.strip().upper()
            if not temiz or "KUPON" in temiz or "MAC" in temiz:
                continue
            if len(temiz) == 15 and all(c in ["1", "X", "2", "0"] for c in temiz):
                k.append(["X" if c == "0" else c for c in temiz])
            else:
                parcalar = ["X" if h == "0" else h for h in temiz.replace(",", " ").replace(";", " ").replace("-", " ").split() if h in ["1", "X", "2", "0"]]
                if len(parcalar) == 15:
                    k.append(parcalar)
        return np.array(k) if k else None
    except Exception:
        return None


# ==============================================================================
# KOLON METİN DÖNÜŞÜM VE BÜTÜNLÜK FONKSİYONLARI
# ==============================================================================
def tum_kolonlar_txt153(kolonlar, ozet, guncel_imza, mac_ids, max_k=None, ayirici=""):
    """Güncel oturumun bütün nihai kolonlarını, sıra değiştirmeden metne çevirir."""
    if not isinstance(ozet, dict) or not guncel_imza or ozet.get("imza") != guncel_imza:
        raise ValueError("Güncel üretim yok. Önce 1. sekmede KAPSAMA HESAPLA düğmesine basın.")
    ids = [str(x) for x in ozet.get("mac_ids", [])]
    if len(ids) != 15 or len(set(ids)) != 15 or ids != [str(x) for x in mac_ids]:
        raise ValueError("15 maçın bülten sırası uyuşmuyor. Yeniden hesaplayın.")
    a = np.asarray(kolonlar)
    if a.ndim != 2 or a.shape[1] != 15 or a.shape[0] == 0:
        raise ValueError("İndirilebilecek 15 maçlık kolon bulunamadı.")
    if max_k is not None and len(a) > max_k:
        raise ValueError("Güncel bütçe sınırı aşıldı. Yeniden hesaplayın.")
    if not np.isin(a, ("1", "X", "2")).all():
        raise ValueError("Geçersiz kolon işareti bulundu. Yeniden hesaplayın.")
    if ayirici not in ("", " "):
        raise ValueError("Geçersiz TXT biçimi.")
    rows = [ayirici.join(row) for row in a.tolist()]
    if len(set(rows)) != len(rows):
        raise ValueError("Mükerrer kolon bulundu. Hiçbir kolonu sessizce silmeden işlem durduruldu.")
    return ("\n".join(rows) + "\n").encode("utf-8"), len(rows)


# ==============================================================================
# V17: BAĞIMSIZ DOĞRULANABİLİR ŞABLON, VERİ, BÜTÇE VE DOSYA DENETİMİ
# ==============================================================================
V17_SAAT = ZoneInfo("Europe/Istanbul")
V17_SONUC = ("1", "X", "2")


def v17_utc(tarih):
    t = pd.Timestamp(tarih)
    if pd.isna(t) or t.tzinfo is None:
        raise ValueError("ISO 8601 tarih/saat dilimi (örn. +03:00 veya Z) gerekli.")
    return t.tz_convert("UTC")


def v17_resmi_bulten_denetle(csv_bayt, secilenler, simdi=None):
    """Yalnız KULLANICI CSV'sinin API seçimiyle tutarlılığını ölçer; kaynağı doğrulayamaz."""
    df = pd.read_csv(io.BytesIO(csv_bayt), dtype={"fixture_id": "string", "bulletin_id":"string"})
    required = {"bulletin_id", "order", "fixture_id", "home", "away", "starts_at", "closes_at", "source_url", "obtained_at"}
    if not required <= set(df.columns):
        raise ValueError("Eksik CSV sütunu: " + ", ".join(sorted(required-set(df.columns))))
    if len(df) != 15 or len(secilenler) != 15:
        raise ValueError("CSV ve seçilen bülten tam 15 satır olmalıdır.")
    if df[list(required)].isna().any().any():
        raise ValueError("CSV'de boş alan var.")
    if len(set(df.bulletin_id.astype(str).str.strip())) != 1:
        raise ValueError("Bülten kodları tutarsız.")
    order = pd.to_numeric(df['order'], errors='raise')
    if order.tolist() != list(range(1,16)):
        raise ValueError("CSV satırları 1..15 sırasıyla yazılmalıdır.")
    if not df.fixture_id.str.fullmatch(r"[0-9]+").all():
        raise ValueError("fixture_id sayısal olmalıdır.")
    ids=[int(x) for x in df.fixture_id.tolist()]
    if len(set(ids)) != 15 or ids != [int(x['id']) for x in secilenler]:
        raise ValueError("CSV ile seçilen 15 maçın ID veya sırası farklı.")
    now = v17_utc(simdi) if simdi is not None else pd.Timestamp.now(tz='UTC')
    closes = [v17_utc(x) for x in df.closes_at]
    obtained = [v17_utc(x) for x in df.obtained_at]
    if len(set(closes))!=1: raise ValueError("Bülten kapanış saatleri farklı.")
    if any(t>now for t in obtained): raise ValueError("Gelecek tarihli alım zamanı olamaz.")
    if any((now-t)>pd.Timedelta(hours=24) for t in obtained):
        raise ValueError("Bülten dosyası alım zamanı 24 saatten eski; güncelleyiniz.")
    for i,(row,m) in enumerate(zip(df.to_dict('records'),secilenler),1):
        if metin_temizle(str(row['home'])) != metin_temizle(m['ev']) or metin_temizle(str(row['away'])) != metin_temizle(m['dep']):
            raise ValueError(f"Maç {i}: ev/deplasman takım adı uyuşmuyor.")
        # API selected list contains the local fixture date/time; compare minutes, do not infer timezone.
        kick=v17_utc(row['starts_at']).tz_convert(V17_SAAT).strftime('%Y-%m-%d %H:%M')
        expected=f"{m['tarih']} {m['saat']}"
        if kick != expected:
            raise ValueError(f"Maç {i}: başlama saati farklı: CSV {kick} / API {expected}")
        if closes[0] > v17_utc(row['starts_at']):
            raise ValueError(f"Maç {i}: bülten kapanışı maçtan sonra olamaz.")
        if not str(row['source_url']).strip().startswith(('https://','http://')):
            raise ValueError(f"Maç {i}: kaynak URL eksik/geçersiz.")
    return {"bulletin_id":str(df.bulletin_id.iloc[0]).strip(),
            "closes_at":closes[0].isoformat(),
            "closed":bool(now >= closes[0]),
            "rows":len(df),
            "file_sha256":hashlib.sha256(csv_bayt).hexdigest(),
            "source_url":str(df.source_url.iloc[0]),
            "verification":"USER_SUPPLIED_CONSISTENCY_ONLY"}


def v17_tahmin_kalitesi(veriler, simdi=None, max_age_minutes=V19_API_MAX_AGE_MINUTES, allow_missing_source=False):
    """Kaynaksız, bozuk veya zaman aşımına uğramış tahminleri denetler."""
    issues=[]
    if not isinstance(veriler,list) or len(veriler)!=15:
        return ["Tam 15 maçlık tahmin yok."]
    if len({str(v.get('id')) for v in veriler})!=15:
        issues.append("Mükerrer maç kimliği.")
    now=v17_utc(simdi) if simdi is not None else pd.Timestamp.now(tz='UTC')
    for i,v in enumerate(veriler,1):
        src=str(v.get('kaynak',''))
        if not allow_missing_source and (not src or 'VERİ YOK' in src or 'varsayım' in src.lower()):
            issues.append(f"{i}. maç: güvenilir tahmin kaynağı yok.")
        try:
            p=np.array([float(v[k]) for k in V17_SONUC],float)
            if not np.isfinite(p).all() or (p<=0).any() or abs(sum(p)-100)>0.5:
                issues.append(f"{i}. maç: 1/X/2 yüzde dağılımı geçersiz.")
            snap=v17_utc(v['snapshot_utc'])
            if snap>now + pd.Timedelta(seconds=5) or now-snap>pd.Timedelta(minutes=max_age_minutes):
                issues.append(f"{i}. maç: hesaplama snapshot'ı {max_age_minutes} dakika dışında.")
        except (KeyError,ValueError,TypeError):
            issues.append(f"{i}. maç: zaman/olasılık alanları eksik.")
    return issues


def v17_paket_uret(kolonlar, ozet, param_imza, mac_ids, maclar, birim_fiyat, butce, strict=True):
    """Tam 15 sütun, tekil, güncel, bütçe kontrollü çıktı + SHA256 manifest."""
    if not (Decimal(str(birim_fiyat))>0 and Decimal(str(butce))>=0):
        raise ValueError('Fiyat/bütçe geçersiz.')
    raw, count = tum_kolonlar_txt153(kolonlar, ozet, param_imza, mac_ids,
                                    max_k=int(Decimal(str(butce))//Decimal(str(birim_fiyat))), ayirici='')
    if len(maclar)!=15 or [str(x.get('id')) for x in maclar] != [str(x) for x in mac_ids]:
        raise ValueError('Paket maç sırası üretimle farklı.')
    relaxed = list(ozet.get('esnetilenler') or [])
    target_met = bool(ozet.get('optimizasyon',{}).get('hedef_tam',False))
    if strict and (relaxed or not target_met):
        raise ValueError('Filtre esnetilmiş veya hedef kapsama sağlanmamış: kritik dışa aktarım durduruldu.')
    cost=Decimal(count)*Decimal(str(birim_fiyat))
    if cost>Decimal(str(butce)):
        raise ValueError('Bütçe aşıldı.')
    rows=[{'order':i+1,'fixture_id':str(m['id']),'match':str(m['mac']), 'date':m.get('tarih'), 'time':m.get('saat')} for i,m in enumerate(maclar)]
    manifest={"version":"19.0 ULTIMATE FINAL ANALYSIS ONLY", "mode":"ANALYSIS_ONLY_NOT_A_BET",
              "bulletin_verification":"NOT_INDEPENDENTLY_VERIFIED",
              "columns":count,"rows_per_column":15,"cost_assumption_tl":str(cost),
              "unit_price_assumption_tl":str(birim_fiyat),"budget_tl":str(butce),
              "model_scope":"conditional scenario coverage, not real-result guarantee",
              "coverage_target_met":target_met,
              "relaxed_filters":relaxed,
              "partial_or_relaxed_accepted":bool((not strict) and (bool(relaxed) or not target_met)),
              "coverage_selected_universe_percent":ozet.get('optimizasyon',{}).get('kapsama_adet'),
              "coverage_raw_universe_percent":ozet.get('denetim_ham',{}).get({15:'tam_15',14:'en_az_14',13:'en_az_13',12:'en_az_12'}.get(ozet.get('garanti_derecesi',0),'')),
              "target_correct_matches":ozet.get('garanti_derecesi'),
              "parameter_hash":str(param_imza),"matches":rows,
              "crowd_proxy_weight":ozet.get('v173_crowd_weight',0.0),
              "crowd_csv_sha256":ozet.get('v173_public_sha256'),
              "crowd_proxy_not_payout_forecast":True,
              "txt_sha256":hashlib.sha256(raw).hexdigest()}
    # v18.1: Bağımsız denetim için orijinal ham şablon ve raporlanan dört değer pakete bağlanır.
    manifest['version']='19.0 ULTIMATE FINAL ANALYSIS ONLY'
    if ozet.get('g_sablon') is not None:
        original_template=v181_template_canonical(ozet['g_sablon'])
        original_size=math.prod(map(len,original_template))
        if int(ozet.get('ham_adet',-1))!=original_size:
            raise ValueError('Ham şablon sayısı manifest hazırlığında tutarsız.')
        manifest['raw_template']=original_template
        manifest['raw_template_sha256']=v181_template_hash(original_template)
        manifest['raw_universe_count']=original_size
        manifest['reported_raw_coverage']=ozet.get('denetim_ham')
        manifest['independent_audit_required']=True
    else:
        # Eski test/yardımcı paketlerinde şablon yoksa işlev geriye uyumlu kalır;
        # A10/B04 kabul kontrolleri ve bağımsız denetçi, tam şablonu OLMADAN PASS vermez.
        manifest['independent_audit_required']=False
    payload=json.dumps(manifest,ensure_ascii=False,sort_keys=True,indent=2).encode('utf-8')
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr('KOLONLAR_ANALIZ.txt',raw)
        z.writestr('BULTEN_MANIFEST.json',payload)
    return raw,payload,out.getvalue(),manifest


def v17_paket_kontrol(txt,manifest_bytes):
    m=json.loads(manifest_bytes)
    rows=txt.decode('utf-8-sig').splitlines()
    if len(rows)!=m['columns'] or any(len(s)!=15 or any(k not in '1X2' for k in s) for s in rows):
        raise ValueError('Paket kolon biçimi/sayısı bozuk.')
    if len(set(rows))!=len(rows):raise ValueError('Paket mükerrer kolon içeriyor.')
    if hashlib.sha256(txt).hexdigest()!=m['txt_sha256']:
        raise ValueError('TXT SHA-256 uyuşmuyor.')
    if len(m['matches'])!=15 or [x['order'] for x in m['matches']]!=list(range(1,16)):
        raise ValueError('Manifest maç sırası hatalı.')
    return True




# ==============================================================================
# v17.1: EŞLEŞTİRME, İZLENEBİLİR KAYNAK, API FİKSTÜR YENİDEN KONTROLÜ
# Resmî kaynağın kriptografik imzası/otantikliği BU İŞLEVLERLE kanıtlanmaz.
# ==============================================================================
def v171_mac_imzasi(maclar):
    if not isinstance(maclar, list) or len(maclar) != 15:
        raise ValueError('İmza için tam 15 maç gerekli.')
    items=[]
    for m in maclar:
        items.append([str(m['id']),str(m['ev']),str(m['dep']),str(m['tarih']),str(m['saat']),str(m.get('lig_id',''))])
    if len({x[0] for x in items})!=15: raise ValueError('Mükerrer ID.')
    payload=json.dumps(items,ensure_ascii=False,separators=(',',':')).encode('utf-8')
    return hashlib.sha256(payload).hexdigest()


def v171_takim_kimlik(ad):
    """Katı, isim koruyan karşılaştırma (spor, şehir ve isim kökleri atılmaz)."""
    t=unicodedata.normalize('NFKD',str(ad).translate(str.maketrans('çğıöşüÇĞİÖŞÜ','cgiosuCGIOSU'))).encode('ascii','ignore').decode('ascii').lower()
    t=re.sub(r'[^a-z0-9]+',' ',t).strip()
    t=re.sub(r'\b(?:a s|a s s|fk|fc|sk)\b',' ',t)
    return ' '.join(t.split())


def v171_liste_metin_denetle(metin,maclar):
    """Kullanıcının resmî sayfadan bağımsız kopyaladığı 1..15 satırını sırasıyla karşılaştırır."""
    if not isinstance(metin,str) or len(metin)>12000:
        raise ValueError('Liste metni boş veya aşırı uzun.')
    rows=[r.strip() for r in metin.splitlines() if r.strip()]
    if len(rows)!=15 or len(maclar)!=15:
        raise ValueError('Bağımsız maç listesi tam 15 satır olmalıdır.')
    names=[]
    for i,(line,m) in enumerate(zip(rows,maclar),1):
        a=re.match(r'^\s*(\d{1,2})\s*[.)\-:]\s*(.+)$',line)
        if not a or int(a.group(1))!=i:
            raise ValueError(f'Satır {i}: numaralar 1..15 sıralı olmalıdır.')
        match=re.split(r'\s+(?:-|–|—|vs\.?|VS\.?)\s+',a.group(2),maxsplit=1,flags=re.IGNORECASE)
        if len(match)!=2 or not match[0].strip() or not match[1].strip():
            raise ValueError(f'Satır {i}: Ev Takımı - Deplasman Takımı bekleniyor.')
        home,away=[x.strip() for x in match]
        ev_uyum = (v171_takim_kimlik(home) == v171_takim_kimlik(m['ev'])) or (bool(metin_temizle(home)) and metin_temizle(home) == metin_temizle(m['ev']))
        dep_uyum = (v171_takim_kimlik(away) == v171_takim_kimlik(m['dep'])) or (bool(metin_temizle(away)) and metin_temizle(away) == metin_temizle(m['dep']))
        if not ev_uyum or not dep_uyum:
            raise ValueError(f'Satır {i}: takım isimleri veya ev/deplasman sırası uyuşmuyor ({home} - {away}).')
        names.append([home,away])
    return {'count':15,'match_signature':v171_mac_imzasi(maclar),
            'text_sha256':hashlib.sha256(metin.encode('utf-8')).hexdigest(),
            'status':'USER_PASTED_LIST_MATCHES_API_NOT_SOURCE_AUTHENTICATED'}


def v171_url_resmi_aday(url):
    """URL, yalnızca resmî web alanı biçiminde mi? İçeriği doğrulamaz."""
    x=urllib.parse.urlsplit(str(url).strip())
    return bool(x.scheme=='https' and x.hostname in ('sportoto.gov.tr','www.sportoto.gov.tr')
                and not x.username and not x.password and (x.port in (None,443)))


def v171_bulten_csv_denetle(csv_bytes,maclar,simdi=None):
    """Güvenilmez kullanıcı CSV'sinin 15/15 tutarlılık ve kaynak ADRESİ sınaması."""
    if not isinstance(csv_bytes,(bytes,bytearray)) or not 50<len(csv_bytes)<200_000:
        raise ValueError('CSV boyutu geçersiz.')
    checked=v17_resmi_bulten_denetle(csv_bytes,maclar,simdi=simdi)
    df=pd.read_csv(io.BytesIO(csv_bytes),dtype=str)
    urls=[str(v).strip() for v in df.source_url]
    if len(set(urls))!=1 or not v171_url_resmi_aday(urls[0]):
        raise ValueError('Kaynak URL her satırda aynı ve https://www.sportoto.gov.tr/... olmalı.')
    closes=v17_utc(checked['closes_at'])
    now=v17_utc(simdi) if simdi is not None else pd.Timestamp.now(tz='UTC')
    if closes-now<=pd.Timedelta(minutes=5):
        raise ValueError('Kapanışa 5 dakika veya daha az kaldı, güvenlik kilidi etkin.')
    obtained=[v17_utc(x) for x in df.obtained_at]
    if max(now-v for v in obtained)>pd.Timedelta(hours=2):
        raise ValueError('Bağımsız kaynak alım beyanı 2 saatten eski.')
    checked['match_signature']=v171_mac_imzasi(maclar)
    checked['verification']='USER_CSV_OFFICIAL_URL_CLAIM_ONLY_NOT_AUTHENTICATED'
    return checked


def v171_api_fikstur_tekrar_kontrol(api_response,maclar,simdi=None):
    """API'den tekrar alınan fikstürü yalnız güncel kaynak tutarlılığı için denetler."""
    now=v17_utc(simdi) if simdi is not None else pd.Timestamp.now(tz='UTC')
    entries=api_response.get('response') if isinstance(api_response,dict) else None
    if not isinstance(entries,list) or len(entries)!=15:
        raise ValueError('API güncel fikstür yanıtında tam 15 karşılaşma yok.')
    by_id={}
    for entry in entries:
        fid=int(entry['fixture']['id'])
        if fid in by_id: raise ValueError('API yinelenen ID döndü.')
        by_id[fid]=entry
    if set(by_id)!={int(m['id']) for m in maclar}:
        raise ValueError('API 15 maç kimliğinde farklılık var.')
    for i,m in enumerate(maclar,1):
        obj=by_id[int(m['id'])]
        name_home=obj['teams']['home']['name'];name_away=obj['teams']['away']['name']
        if v171_takim_kimlik(name_home)!=v171_takim_kimlik(m['ev']) or v171_takim_kimlik(name_away)!=v171_takim_kimlik(m['dep']):
            raise ValueError(f'API güncellemesi: {i}. maçta takım adı/ev sahibi değişmiş.')
        kickoff=v17_utc(obj['fixture']['date'])
        if kickoff.tz_convert(V17_SAAT).strftime('%Y-%m-%d %H:%M') != f"{m['tarih']} {m['saat']}":
            raise ValueError(f'API güncellemesi: {i}. maçta başlama saati değişmiş.')
        if kickoff<=now: raise ValueError(f'{i}. maç başlamış veya başlama zamanı geçmiş.')
        if obj['fixture']['status']['short']!='NS':
            raise ValueError(f'{i}. maç: API durumu NS değil; otomatik güvenilir kabul edilmez.')
        if m.get('lig_id') is not None and int(obj['league']['id'])!=int(m['lig_id']):
            raise ValueError(f'{i}. maçın lig kimliği değişmiş.')
    audit={'count':15,'match_signature':v171_mac_imzasi(maclar),
           'checked_at':now.isoformat(),
           'api_response_sha256':hashlib.sha256(json.dumps(entries,ensure_ascii=False,sort_keys=True,default=str).encode('utf-8')).hexdigest(),
           'status':'API_FIXTURE_MATCHES_SELECTION_NOT_OFFICIAL_BULLETIN'}
    return audit


def v171_bagimsiz_kontrol_kapisi(csv_bytes, liste_metin, maclar, api_kontrol, tahminler, simdi=None):
    """Ön-oyun analiz paketi kapısı. Gerçek oyun yetkisi ASLA vermez."""
    now=v17_utc(simdi) if simdi is not None else pd.Timestamp.now(tz='UTC')
    errors=[]; csvinfo=None; listinfo=None; signature=None
    try:
        signature=v171_mac_imzasi(maclar)
    except (KeyError,ValueError,TypeError) as e: errors.append(str(e))
    try:
        csvinfo=v171_bulten_csv_denetle(csv_bytes,maclar,simdi=now)
    except (KeyError,ValueError,TypeError,AttributeError) as e: errors.append('CSV: '+str(e))
    try:
        listinfo=v171_liste_metin_denetle(liste_metin,maclar)
    except (KeyError,ValueError,TypeError) as e: errors.append('Bağımsız liste: '+str(e))
    if not isinstance(api_kontrol,dict):errors.append('API tekrar kontrolü yok.')
    else:
        try:
            at=v17_utc(api_kontrol['checked_at'])
            if at>now or now-at>pd.Timedelta(minutes=10) or signature!=api_kontrol['match_signature'] or api_kontrol.get('count')!=15:
                errors.append('API tekrar kontrolü bayat, eksik veya farklı bültene ait.')
        except (KeyError,ValueError,TypeError):errors.append('API kontrol zaman bilgisi bozuk.')
    if not isinstance(tahminler,list) or len(tahminler)!=15:
        errors.append('Tam 15 analiz tahmini yok.')
    else:
        if [str(m.get('id')) for m in maclar]!=[str(v.get('id')) for v in tahminler]:
            errors.append('Tahmin maç sırası / kimliği uyuşmuyor.')
        errors.extend(v17_tahmin_kalitesi(tahminler,simdi=now))
    return {'ok':not errors, 'issues':errors, 'csv':csvinfo,'manual_list':listinfo,
            'api':api_kontrol if isinstance(api_kontrol,dict) else None,
            'match_signature':signature,'evaluated_at':now.isoformat(),
            'expected_export_rows':[{'order':i+1,'fixture_id':str(m['id']),
                'match':f"{m['ev']} - {m['dep']}",'date':m['tarih'],'time':m['saat']}
                for i,m in enumerate(maclar)] if signature else [],
            'status':'INDEPENDENT_INPUTS_CONSISTENT_NOT_OFFICIALLY_AUTHENTICATED' if not errors else 'BLOCKED'}


def v171_toto_0_txt(raw):
    """Spor Toto'nun resmî sonuç alfabesi 1/0/2'dir; iç sistem 1/X/2 kullanır."""
    rows=raw.decode('utf-8').splitlines()
    if not rows or any(len(r)!=15 or set(r)-set('1X2') for r in rows):
        raise ValueError('İç TXT biçimi geçersiz.')
    return ('\n'.join(r.replace('X','0') for r in rows)+'\n').encode('utf-8')


def v171_denetimli_analiz_zip(raw,manifest_bytes,kapisi):
    """İki alfabe + giriş kanıtları. Bu bir resmî işlem dosyası değildir."""
    if not isinstance(kapisi,dict) or not kapisi.get('ok'):
        raise ValueError('Denetimli paket için 15/15 kontrol kapısı geçilmeli.')
    v17_paket_kontrol(raw,manifest_bytes)
    manifest=json.loads(manifest_bytes)
    ids=[str(x['fixture_id']) for x in manifest['matches']]
    if len(ids)!=15: raise ValueError('Manifest maç listesi eksik.')
    if manifest['matches'] != kapisi.get('expected_export_rows'):
        raise ValueError('Üretilen kolon paketindeki maç adları/saatleri resmî liste kontrollerinden farklı.')
    if not all(isinstance(kapisi.get(k),dict) and kapisi[k].get('match_signature')==kapisi.get('match_signature')
               for k in ('csv','manual_list','api')):
        raise ValueError('Çapraz kontrol kanıtları aynı bültene ait değil.')
    evidence=kapisi.copy()
    evidence['note']='Girilen kaynak verilerinin tutarlılığı denetlendi; resmî kaynak otantikliği bağımsız kanıtlanmadı.'
    zero=v171_toto_0_txt(raw)
    evidence['txt_1X2_sha256']=hashlib.sha256(raw).hexdigest()
    evidence['txt_102_sha256']=hashlib.sha256(zero).hexdigest()
    bundle=io.BytesIO()
    with zipfile.ZipFile(bundle,'w',compression=zipfile.ZIP_DEFLATED) as zipout:
        zipout.writestr('KOLONLAR_ANALIZ_1X2.txt',raw)
        zipout.writestr('KOLONLAR_SPORTOTO_102_INCELEME.txt',zero)
        zipout.writestr('BULTEN_MANIFEST.json',manifest_bytes)
        zipout.writestr('KONTROL_KANITLARI.json',json.dumps(evidence,ensure_ascii=False,indent=2,default=str).encode('utf-8'))
    return bundle.getvalue()




# =============================================================================
# v17.2: GERCEK API VERI ALIM SAATI + GECMIS TAHMIN BACKTEST / CHRONO SPLIT
# NOT: Kullanicinin sagladigi gecmis veriler bagimsiz olarak onaylanmaz.
# =============================================================================
V172_SOURCES = ('market', 'api', 'model', 'blend')
V172_REQUIRED = ('match_id','kickoff_utc','snapshot_utc','league','result')
V172_NUMERIC = tuple(f'{src}_{r}' for src in V172_SOURCES for r in ('1','x','2'))


def v172_source_quality(records, simdi=None, max_age_minutes=V19_API_MAX_AGE_MINUTES, allow_missing_source=False):
    """Arayuzde yeniden hesaplanmis olmasi kaynak alimini yeni yapmaz."""
    now=v17_utc(simdi) if simdi is not None else pd.Timestamp.now(tz='UTC')
    out=[]
    if not isinstance(records,list) or len(records)!=15:
        return ['15 tahmin satiri gerekli.']
    for i,r in enumerate(records,1):
        try:
            fetched=v17_utc(r['source_fetched_at'])
            if fetched>now + pd.Timedelta(seconds=5) or now-fetched>pd.Timedelta(minutes=max_age_minutes):
                out.append(f'{i}. mac: API veri alim zamani {max_age_minutes} dakikadan eski/gelecekte.')
            if not allow_missing_source and r.get('source_provenance')!='API_REQUEST_AT':
                out.append(f'{i}. mac: API tahmin/oran kaynagi dogrulanamadi.')
        except (KeyError,ValueError,TypeError):
            out.append(f'{i}. mac: gercek API alis zamani yok (eski oturum olabilir).')
    return out


def v172_history_parse(csv_bytes, now=None):
    """Tarihsel tahminler: baslamadan EN AZ 30 dk once kaydedilmis olmalidir.
    Yalnizca skorlardan geriye donuk model tahmini uretmez.
    """
    if not isinstance(csv_bytes,bytes) or not csv_bytes or len(csv_bytes)>16_000_000:
        raise ValueError('Gecmis tahmin CSV dosyasi yok veya 16 MB sinirini asiyor.')
    df=pd.read_csv(io.BytesIO(csv_bytes),dtype={'match_id':'string','league':'string','result':'string'},low_memory=False)
    if not set(V172_REQUIRED) <= set(df.columns):
        raise ValueError('Eksik CSV alanlari: '+', '.join(sorted(set(V172_REQUIRED)-set(df.columns))))
    if not 1<=len(df)<=50_000:
        raise ValueError('CSV 1 ile 50000 mac icermelidir.')
    if df[list(V172_REQUIRED)].isna().any().any():
        raise ValueError('Mac ID, lig, baslama, snapshot veya sonuc bos.')
    df['match_id']=df.match_id.str.strip()
    if (df.match_id.str.len()>60).any() or (df.match_id=='').any() or df.match_id.duplicated().any():
        raise ValueError('Tekrarlanan/bos/asiri uzun mac ID.')
    df['league']=df.league.str.strip()
    if (df.league=='').any() or (df.league.str.len()>90).any():
        raise ValueError('Lig etiketi gecersiz.')
    for c in ('kickoff_utc','snapshot_utc'):
        raw=df[c].astype(str).str.strip()
        # Offset kaybolmus sessiz UTC varsayimi yasak.
        if not raw.str.contains(r'(?:Z|[+-]\d{2}:?\d{2})$',regex=True).all():
            raise ValueError(c+' saat dilimi icermeli (Z veya +03:00).')
        try:df[c]=pd.to_datetime(raw,utc=True,errors='raise',format='ISO8601')
        except (ValueError,TypeError):df[c]=pd.to_datetime(raw,utc=True,errors='raise')
    t_now=v17_utc(now) if now is not None else pd.Timestamp.now(tz='UTC')
    if (df.kickoff_utc>=t_now).any():
        raise ValueError('Gecmiste bitmis mac olmalidir; henuz baslamamis maclar yasak.')
    if (df.snapshot_utc >= df.kickoff_utc-pd.Timedelta(minutes=30)).any():
        raise ValueError('Maç baslamadan en az 30 dakika oncesine ait tahmin kaydi gerekli.')
    if (df.kickoff_utc-df.snapshot_utc > pd.Timedelta(days=30)).any():
        raise ValueError('Tahmin kaydi mactan 30 gun oncesine ait olamaz.')
    df['result']=df.result.str.strip().str.upper().replace({'0':'X'})
    if not df.result.isin(('1','X','2')).all():
        raise ValueError('90 dakika normal sure mac sonucu 1/X/2 olmali (0 -> X).')
    active=[]
    for src in V172_SOURCES:
        cols=[f'{src}_{r}' for r in ('1','x','2')]
        exists=[c in df.columns for c in cols]
        if any(exists) and not all(exists):
            raise ValueError(f'{src} eksik 1/X/2 sutunu.')
        if not all(exists):continue
        vals=df[cols].apply(pd.to_numeric,errors='coerce').to_numpy(float)
        valid=np.isfinite(vals).all(axis=1)
        absent=df[cols].isna().all(axis=1).to_numpy()
        if ((~valid)&(~absent)).any():
            raise ValueError(f'{src}: kismi, metin veya sonsuz olasilik satiri var.')
        if valid.any():
            p=vals[valid]
            if ((p<0)|(p>100)).any() or (abs(p.sum(axis=1)-100)>1.0).any():
                raise ValueError(f'{src}: olasiliklar 0-100 arasi ve toplami yaklasik 100 olmali.')
            active.append(src)
        for c in cols: df[c]=pd.to_numeric(df[c],errors='coerce')
    if not active:raise ValueError('En az bir kaynaga ait baslangic oncesi 1/X/2 tahminleri gerekli.')
    df=df.sort_values(['kickoff_utc','match_id'],kind='stable').reset_index(drop=True)
    return df,active


def v172_prob_and_label(df, src):
    cols=[f'{src}_{x}' for x in ('1','x','2')]
    p=df[cols].to_numpy(float)/100.
    mask=np.isfinite(p).all(axis=1)
    # 99.7 gibi kucuk yuzde yuvarlama farklarini normalleştir.
    p=p[mask]; p=p/np.sum(p,axis=1,keepdims=True)
    yy=df.loc[mask,'result'].map({'1':0,'X':1,'2':2}).to_numpy(int)
    return mask,p,yy


def v172_metrics(probs,y):
    p=np.asarray(probs,dtype=float);y=np.asarray(y,dtype=int)
    if p.ndim!=2 or p.shape[1]!=3 or len(y)!=len(p) or len(p)==0:
        raise ValueError('3 sinifli pozitif sayida tahmin gerekli.')
    if not np.isfinite(p).all() or (p<0).any() or (p.sum(axis=1)<=0).any():
        raise ValueError('Sayisal olasilik gecersiz.')
    p=p/p.sum(axis=1,keepdims=True)
    if not np.isin(y,[0,1,2]).all():raise ValueError('Sonuc 0,1,2 siniflarinda olmali.')
    onehot=np.eye(3)[y]
    brier=np.mean(np.sum((p-onehot)**2,axis=1))
    ll=np.mean(-np.log(np.clip(p[np.arange(len(y)),y],1e-12,1)))
    prediction=np.argmax(p,axis=1)
    confidence=np.max(p,axis=1)
    # Multiclass ECE: top confidence binning; sample size yetmezse yorum icin az.
    ece=0.
    for j in range(10):
        inbin=(confidence>=j/10)&((confidence<(j+1)/10) if j<9 else (confidence<=1.0))
        if inbin.any():ece+=inbin.mean()*abs((prediction[inbin]==y[inbin]).mean()-confidence[inbin].mean())
    return {'n':int(len(y)),'brier':float(brier),'log_loss':float(ll),
            'top1_accuracy':float(np.mean(prediction==y)),'ece_top1':float(ece)}


def v172_temperature(probs, t):
    p=np.asarray(probs,float)
    if t<=0:raise ValueError('Temperature pozitif olmali.')
    logits=np.log(np.clip(p,1e-12,1.))/float(t)
    logits-=np.max(logits,axis=1,keepdims=True)
    e=np.exp(logits)
    return e/e.sum(axis=1,keepdims=True)


def v172_temporal_calibration(df,src):
    """Takvim gunu kesmesi + embargo; test sonucuyla sicaklik ogrenilmez."""
    from scipy.optimize import minimize_scalar
    mask,p,y=v172_prob_and_label(df,src)
    data=df.loc[mask].reset_index(drop=True)
    result={'source':src,'total_n':int(len(data)),'status':'INSUFFICIENT_DATA','train_n':0,'holdout_n':0}
    if len(data)<120:return result
    dates=data.kickoff_utc.dt.floor('D')
    days=np.sort(dates.unique())
    if len(days)<20:return result
    # Her gun tamamen ya train ya test; test baslangicindan once 24h embargo.
    cutday=days[int(len(days)*0.70)]
    cut=pd.Timestamp(cutday)
    tr=(data.kickoff_utc < cut-pd.Timedelta(days=1)).to_numpy()
    te=(data.kickoff_utc >= cut).to_numpy()
    result['train_n']=int(tr.sum());result['holdout_n']=int(te.sum())
    if tr.sum()<80 or te.sum()<30:return result
    def objective(t):
        pc=v172_temperature(p[tr],t)
        return float(-np.mean(np.log(np.clip(pc[np.arange(tr.sum()),y[tr]],1e-12,1))))
    fit=minimize_scalar(objective,bounds=(.5,4),method='bounded',options={'xatol':1e-3})
    if not fit.success or not np.isfinite(fit.x):return result
    val_raw=v172_metrics(p[te],y[te]); val_cal=v172_metrics(v172_temperature(p[te],fit.x),y[te])
    freq=(np.bincount(y[tr],minlength=3)+1)/(int(tr.sum())+3)
    val_base=v172_metrics(np.tile(freq,(int(te.sum()),1)),y[te])
    result.update(status='OUT_OF_TIME_TEST',temperature=float(fit.x),
                  holdout_start=cut.isoformat(),train_end=(cut-pd.Timedelta(days=1)).isoformat(),
                  raw=val_raw,calibrated=val_cal,baseline=val_base,
                  calibrated_better_log_loss=bool(val_cal['log_loss']<val_raw['log_loss']))
    return result


def v172_backtest_report(df,sources):
    rows=[];temp=[]; league=[]
    for src in sources:
        mask,p,y=v172_prob_and_label(df,src)
        met=v172_metrics(p,y)
        rows.append({'Kaynak':src,'Mac':met['n'],'Brier':round(met['brier'],5),
                     'LogLoss':round(met['log_loss'],5),'1X2_Isabet_%':round(100*met['top1_accuracy'],2),
                     'ECE_%':round(100*met['ece_top1'],2),'Not':'Retrospektif; bagimsiz onay yok'})
        temp.append(v172_temporal_calibration(df,src))
        srcdf=df.loc[mask].copy()
        for lig, grp in srcdf.groupby('league',sort=True):
            if len(grp)<10:continue
            _,pl,yl=v172_prob_and_label(grp,src)
            r=v172_metrics(pl,yl)
            league.append({'Kaynak':src,'Lig':str(lig),'Mac':r['n'],
                           'Brier':round(r['brier'],5),'LogLoss':round(r['log_loss'],5),
                           'Uyari':'Az ornek (<30)' if r['n']<30 else 'Betimleyici'})
    common=np.ones(len(df),bool)
    for src in sources:
        common &= np.isfinite(df[[f'{src}_{r}' for r in ('1','x','2')]].to_numpy(float)).all(axis=1)
    paired=[]
    if common.sum()>=30:
        for src in sources:
            _,p,y=v172_prob_and_label(df.loc[common],src)
            m=v172_metrics(p,y)
            paired.append({'Kaynak':src,'Ayni_mac_adedi':m['n'],'Brier':round(m['brier'],5),
                           'LogLoss':round(m['log_loss'],5),'1X2_Isabet_%':round(100*m['top1_accuracy'],2)})
    return rows,temp,league,paired


# ============================================================================
# v17.3 Anti-Public PRO: user-supplied FULL verified-form 15-match CSV only.
# "verified-form" != external authenticity; no payout/EV or win guarantees.
# ============================================================================
def v173_halk_dogrula(raw, fixture_ids, kickoff_times=None, now=None, max_age_hours=72):
    """Parse fully aligned public marginal percentages; fail closed for scoring.

    CSV columns: fixture_id,h1,hx,h2,source,snapshot. `source` must be an
    HTTPS URL, but its contents and ownership are NOT verified here.
    """
    from urllib.parse import urlparse
    ids=[int(x) for x in fixture_ids]
    if len(ids)!=15 or len(set(ids))!=15:
        raise ValueError('Anti-Public: 15 farkli mac kimligi gerekli.')
    if not isinstance(raw,(bytes,bytearray)) or not raw or len(raw)>1_000_000:
        raise ValueError('Anti-Public CSV bos ya da 1 MB uzerinde.')
    df=pd.read_csv(io.BytesIO(raw),dtype={'fixture_id':'string','source':'string','snapshot':'string'})
    needed={'fixture_id','h1','hx','h2','source','snapshot'}
    if not needed.issubset(df.columns) or len(df)!=15:
        raise ValueError('Anti-Public tam 15 satir ve fixture_id,h1,hx,h2,source,snapshot sutunlari ister.')
    if df.fixture_id.isna().any() or not df.fixture_id.str.fullmatch(r'[0-9]+').fillna(False).all():
        raise ValueError('Anti-Public: mac ID hatali.')
    found=[int(x) for x in df.fixture_id]
    if len(set(found))!=15 or set(found)!=set(ids):
        raise ValueError('Anti-Public: eksik, fazla veya mukerrer mac kimligi.')
    q=df[['h1','hx','h2']].apply(pd.to_numeric,errors='raise').to_numpy(float)
    if not np.isfinite(q).all() or np.any(q<0) or np.any(q>100) or np.any(abs(q.sum(axis=1)-100)>0.20):
        raise ValueError('Anti-Public: oranlar 0..100 araliginda ve yaklasik 100 toplami olmalidir.')
    if df.source.isna().any():raise ValueError('Anti-Public: kaynak adresi bos.')
    for v in df.source.astype(str):
        u=urlparse(v.strip())
        if u.scheme.lower()!='https' or not u.hostname or '.' not in u.hostname or u.username or u.password or len(v)>1000:
            raise ValueError('Anti-Public: source alani HTTPS URL olmalidir (otantiklik kaniti degildir).')
    if df.snapshot.isna().any() or not df.snapshot.astype(str).str.contains(r'(?:Z|[+-]\d{2}:?\d{2})$',regex=True).all():
        raise ValueError('Anti-Public: saat dilimli snapshot gerekli.')
    ts=pd.to_datetime(df.snapshot,utc=True,errors='raise')
    now_ts=pd.Timestamp.now(tz='UTC') if now is None else pd.Timestamp(now)
    if now_ts.tzinfo is None:raise ValueError('Anti-Public: simdi zaman dilimli olmali.')
    now_ts=now_ts.tz_convert('UTC')
    age=(now_ts-ts).dt.total_seconds()/3600
    if (age<0).any() or (age>max_age_hours).any():
        raise ValueError(f'Anti-Public: gelecek veya {max_age_hours} saatten eski snapshot var.')
    kick_dict={}
    if kickoff_times is not None:
        if len(kickoff_times)!=15:raise ValueError('Anti-Public: 15 baslama zamani gerekli.')
        for mid,kick in zip(ids,kickoff_times):
            k=pd.Timestamp(kick)
            if k.tzinfo is None:raise ValueError('Anti-Public: baslama zamani dilimsiz.')
            kick_dict[mid]=k.tz_convert('UTC')
    pub={}
    for i,(mid,row) in enumerate(zip(found,q)):
        if kick_dict and ts.iloc[i]>=kick_dict[mid]:
            raise ValueError('Anti-Public: mac basladiktan sonra toplanmis halk oranlari reddedildi.')
        pub[mid]={'q':(row/row.sum()).tolist(),'source':str(df.source.iloc[i]).strip(),
                  'snapshot':ts.iloc[i].isoformat()}
    return {'ok':True,'data':pub,'sha256':hashlib.sha256(raw).hexdigest(),
            'max_age_hours':float(age.max()),'source_count':len({v['source'] for v in pub.values()}),
            'provenance':'USER_SUPPLIED_UNVERIFIED','match_ids':ids}


def v173_skor_olustur(code, model, crowd=None, crowd_strength=0.0):
    """Bounded log-score ranking ONLY; not payout prediction or calibration."""
    code=np.asarray(code)
    p=np.asarray(model,dtype=float)
    strength=float(crowd_strength)
    if code.ndim!=2 or code.shape[1]!=15 or p.shape!=(15,3) or not np.isin(code,[0,1,2]).all():
        raise ValueError('Anti-Public: matris boyutlari hatali.')
    if not np.isfinite(p).all() or np.any(p<=0) or np.any(abs(p.sum(axis=1)-100)>1.5):
        raise ValueError('Anti-Public: model yuzdeleri gecersiz.')
    if not np.isfinite(strength) or not 0<=strength<=0.25:
        raise ValueError('Anti-Public: agirlik 0..0.25 araliginda olmali.')
    score=np.sum(np.log(np.maximum(p[np.arange(15),code],1)/100),axis=1)
    if strength==0 or crowd is None:
        if strength>0 and crowd is None:
            raise ValueError('Anti-Public: halk CSV olmadan pozitif agirlik uygulanamaz.')
        return score
    q=np.asarray(crowd,float)
    if q.shape!=(15,3) or not np.isfinite(q).all() or (q<0).any() or (q>1).any() or not np.allclose(q.sum(axis=1),1,atol=.002):
        raise ValueError('Anti-Public: halk matrisi 15x3 normalize olasalik olmali.')
    crowd_log=np.log(np.clip(q[np.arange(15),code],.01,1)).sum(axis=1)
    return score-strength*crowd_log


def v173_portfoy_raporu(kolonlar,veriler,public=None,strength=0.0,max_rows=60):
    """Produces stable diagnostic rankings without changing coupon membership."""
    a=np.asarray(kolonlar)
    if a.ndim!=2 or a.shape[1]!=15 or not np.isin(a,['1','X','2']).all():
        raise ValueError('Anti-Public: 15 kolon isareti gerekli.')
    if not len(a) or len(a)>300000:raise ValueError('Anti-Public: kolon adedi 1..300000 olmali.')
    if len(veriler)!=15:raise ValueError('Anti-Public: 15 tahmin gerekli.')
    code=np.where(a=='X',1,np.where(a=='2',2,0)).astype(np.int8)
    model=np.array([[v[k] for k in ('1','X','2')] for v in veriler],float)
    q=None
    if public is not None:
        q=np.array([public[int(v['id'])]['q'] for v in veriler],float)
    score=v173_skor_olustur(code,model,q,strength)
    pure=v173_skor_olustur(code,model,None,0)
    ranks=np.argsort(-score,kind='stable')[:max_rows]
    unique=int(len(np.unique(code,axis=0)))
    # deterministic evenly spaced sample: O(200^2 * 15), never n*n at 300k.
    ix=np.unique(np.linspace(0,len(a)-1,min(200,len(a)),dtype=int))
    sampled=code[ix]
    if len(sampled)>1:
        distances=np.sum(sampled[:,None,:]!=sampled[None,:,:],axis=2)
        pairs=distances[np.triu_indices(len(sampled),1)]
        distance_min=int(pairs.min()); distance_avg=float(pairs.mean())
    else: distance_min=None;distance_avg=None
    rows=[]
    for ind in ranks:
        r={'rank':len(rows)+1,'original_no':int(ind+1),'column':''.join(a[ind]),
           'model_log_score':round(float(pure[ind]),6),
           'crowd_proxy_score':round(float(score[ind]),6)}
        if q is not None:
            r['crowd_log_proxy']=round(float(np.log(np.clip(q[np.arange(15),code[ind]],.01,1)).sum()),6)
        rows.append(r)
    return {'count':len(a),'unique':unique,'duplicates':len(a)-unique,
            'sample_size':len(sampled),'min_pairwise_hamming_sample':distance_min,
            'mean_pairwise_hamming_sample':distance_avg,
            'crowd_complete':public is not None,'weight':float(strength),
            'top_rows':rows,'method':'MODEL_LOG_MINUS_LAMBDA_CROWD_LOG_NOT_EV',
            'warning':'Halk marjinalleri kupon ortak-dagilimini, ikramiye paylasimini veya kar olasiligini olcmez.'}


# ==============================================================================
# v18.0 KABUL MERKEZİ — SADECE ANALİZ ÇIKTISI
# Bu fonksiyonlar resmî Spor Toto sayfasının kimliğini, ödeme ve makbuzu
# ONAYLAMAZ. SHA-256 dosya bozulmasını tespit eder, kaynak otantikliği sağlamaz.
# ==============================================================================
V18_DOSYALAR = (
    'KOLONLAR_ANALIZ_1X2.txt',
    'KOLONLAR_SPORTOTO_102_INCELEME.txt',
    'BULTEN_MANIFEST.json',
    'KABUL_RAPORU.json',
)



# ===== v18.1 / EXACT INDEPENDENT MATH AUDITOR (NO PREDICTION ENGINE) =====
V181_KEYS = ('tam_15', 'en_az_14', 'en_az_13', 'en_az_12')


def v181_template_canonical(template):
    if not isinstance(template, list) or len(template) != 15:
        raise ValueError('Tam 15 satırlı ham şablon gereklidir.')
    normalized = []
    for n, row in enumerate(template, 1):
        if not isinstance(row, (list, tuple)) or not 1 <= len(row) <= 3:
            raise ValueError(f'{n}. ham şablon satırı geçersiz.')
        if any(not isinstance(x, str) or x not in ('1', 'X', '2') for x in row) or len(row) != len(set(row)):
            raise ValueError(f'{n}. şablonda geçersiz veya mükerrer işaret.')
        # Kanonik sıralama: farklı serileştirme sıralarından kaynaklanan imza karışıklığını önler.
        normalized.append([x for x in ('1', 'X', '2') if x in row])
    if math.prod(map(len, normalized)) > 300000:
        raise ValueError('Ham evren 300.000 sınırının üzerinde. Kör/eksik hesap yapılmaz.')
    return normalized


def v181_template_hash(template):
    normalized = v181_template_canonical(template)
    return hashlib.sha256(json.dumps(normalized, separators=(',', ':'), ensure_ascii=False).encode('utf-8')).hexdigest()


def v181_parse_txt(raw):
    if not isinstance(raw, (bytes, bytearray)) or not 0 < len(raw) < 8_000_000:
        raise ValueError('Kolon TXT eksik veya güvenli boyut sınırı dışında.')
    try:
        lines = raw.decode('utf-8-sig').splitlines()
    except UnicodeDecodeError as exc:
        raise ValueError('TXT UTF-8 olmalıdır.') from exc
    if not 0 < len(lines) <= 300000:
        raise ValueError('Geçersiz kolon sayısı.')
    if any(len(s) != 15 or any(c not in '1X2' for c in s) for s in lines):
        raise ValueError('Tüm kolonlar 15 karakterli 1/X/2 olmalıdır.')
    if len(set(lines)) != len(lines):
        raise ValueError('Mükerrer kolon bulunuyor.')
    return lines


def v181_exact_audit(raw, template, expected=None, max_universe=300000):
    """Sıfır örnekleme ile ürün evrenindeki HER olasılığı sayar.
    min-plus Hamming uzaklık dönüşümü; 15 eksenin hepsinde geçiş tamdır.
    """
    t = v181_template_canonical(template)
    n = math.prod(map(len, t))
    if n > max_universe:
        raise ValueError('Bu çalıştırmadaki evren kaynak limiti aşıldı; kapsam iddiası yok.')
    lines = v181_parse_txt(raw)
    dims = tuple(len(row) for row in t)
    lookups = [{symbol: idx for idx, symbol in enumerate(row)} for row in t]
    coords = [[] for _ in range(15)]
    for k, line in enumerate(lines, 1):
        for axis, ch in enumerate(line):
            if ch not in lookups[axis]:
                raise ValueError(f'{k}. kolon {axis + 1}. maçta ham şablon dışında.')
            coords[axis].append(lookups[axis][ch])
    distances = np.full(dims, 16, dtype=np.uint8)
    distances[tuple(np.asarray(c, dtype=np.intp) for c in coords)] = 0
    # Min-plus Hamming transform: bir eksen için d'(s)=min(d(s), 1+min_{u} d(u)).
    # Her eksende geçildiğinde kalan eksenlerden bağımsız en yakın kupon uzaklığı elde edilir.
    for axis in range(15):
        if dims[axis] == 1:
            continue
        minima = distances.min(axis=axis, keepdims=True)
        np.minimum(distances, minima + np.uint8(1), out=distances)
    closest = np.subtract(np.uint8(15), distances.reshape(-1))
    histogram = np.bincount(closest, minlength=16)
    if int(histogram.sum()) != n:
        raise AssertionError('Dahili toplam sayım hatası.')
    counts = {key: int(histogram[cutoff:].sum()) for cutoff, key in [(15, V181_KEYS[0]), (14, V181_KEYS[1]), (13, V181_KEYS[2]), (12, V181_KEYS[3])]}
    percents = {key: 100.0 * count / n for key, count in counts.items()}
    mismatches = []
    if expected is not None:
        if not isinstance(expected, dict):
            raise ValueError('Bildirilen kapsama özeti JSON nesnesi olmalıdır.')
        for key in V181_KEYS:
            if key not in expected:
                raise ValueError(f'Bildirilen ham kapsamada {key} alanı eksik.')
            try:
                claim = float(expected[key])
            except (TypeError, ValueError) as exc:
                raise ValueError(f'{key} yüzdesi sayı değil.') from exc
            if not math.isfinite(claim) or abs(claim - percents[key]) > 1e-6:
                mismatches.append({'metric': key, 'reported_percent': expected[key], 'exact_percent': percents[key]})
    # En zayıf en iyi isabetli senaryo bir karşı-örnektir (tüm eşiği geçmeyebilir).
    worst_flat = int(np.argmin(closest))
    worst_coords = np.unravel_index(worst_flat, dims)
    witness = ''.join(t[i][int(worst_coords[i])] for i in range(15))
    return {
        'audit_version': '19.0 INDEPENDENT EXACT FULL-UNIVERSE',
        'algorithm': 'EXACT_MIXED_RADIX_HAMMING_MIN_PLUS_FULL_ENUMERATION',
        'scope': 'RAW_TEMPLATE_CARTESIAN_UNIVERSE_ONLY',
        'input_txt_sha256': hashlib.sha256(raw).hexdigest(),
        'template_sha256': v181_template_hash(t),
        'template': t,
        'scenario_count': n,
        'unique_columns': len(lines),
        'closest_hit_histogram_0_to_15': [int(x) for x in histogram],
        'exact_count': counts,
        'exact_percent': percents,
        'minimum_best_hits': int(closest.min()),
        'worst_case_example': witness,
        'reported_coverage_agrees': not mismatches if expected is not None else None,
        'mismatches': mismatches,
        'official_bulletin_verified': False,
        'prediction_accuracy_verified': False,
        'payment_verified': False,
        'real_money_approved': False,
        'warning': 'Kapsama yalnız verilen ham şablon senaryolarında. Tahmin, ikramiye veya gerçek maç garantisi değildir.'
    }


def v181_audit_archive(zip_bytes, external_template=None):
    """v18.x analiz ZIP'i açar; yeni imzalı şablon veya dışarıdan açık şablon gerekir."""
    if not isinstance(zip_bytes, (bytes, bytearray)) or not 100 < len(zip_bytes) <= 16_000_000:
        raise ValueError('ZIP boyutu geçersiz.')
    try:
        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
            members = z.infolist()
            names = [m.filename for m in members]
            required = {'KOLONLAR_ANALIZ_1X2.txt','BULTEN_MANIFEST.json','KABUL_RAPORU.json','DOSYA_BUTUNLUK.json','KOLONLAR_SPORTOTO_102_INCELEME.txt'}
            if set(names) != required or len(names) != 5 or len(names) != len(set(names)):
                raise ValueError('ZIP içindeki dosya listesi beklenen biçimde değil.')
            if any(m.is_dir() or m.file_size > 8_000_000 for m in members) or sum(m.file_size for m in members) > 17_000_000:
                raise ValueError('Şişirilmiş ZIP içerikleri reddedildi.')
            data = {name: z.read(name) for name in names}
    except (zipfile.BadZipFile, RuntimeError) as exc:
        raise ValueError('ZIP okunamadı.') from exc
    try:
        integrity = json.loads(data['DOSYA_BUTUNLUK.json'])
        manifest = json.loads(data['BULTEN_MANIFEST.json'])
        acceptance = json.loads(data['KABUL_RAPORU.json'])
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError('ZIP içindeki JSON bozuk.') from exc
    if integrity.get('format') != 'SHA256_FILE_INTEGRITY_NOT_ORIGIN_AUTHENTICATION' or set(integrity.get('sha256', {})) != (required - {'DOSYA_BUTUNLUK.json'}):
        raise ValueError('Dosya bütünlük şeması geçersiz.')
    for name in required - {'DOSYA_BUTUNLUK.json'}:
        if hashlib.sha256(data[name]).hexdigest() != integrity['sha256'][name]:
            raise ValueError(f'{name} SHA-256 uyuşmuyor.')
    raw = data['KOLONLAR_ANALIZ_1X2.txt']
    lines = v181_parse_txt(raw)
    if hashlib.sha256(raw).hexdigest() != manifest.get('txt_sha256') or len(lines) != manifest.get('columns'):
        raise ValueError('Kolon dosyası manifestle uyuşmuyor.')
    if acceptance.get('manifest_sha256') != hashlib.sha256(data['BULTEN_MANIFEST.json']).hexdigest() or acceptance.get('txt_sha256') != hashlib.sha256(raw).hexdigest():
        raise ValueError('Kabul raporu başka pakete ait.')
    if acceptance.get('analysis_package_eligible') is not True or acceptance.get('real_money_approved') is not False:
        raise ValueError('ZIP analiz kabul raporu uygun değil.')
    if data['KOLONLAR_SPORTOTO_102_INCELEME.txt'] != raw.replace(b'X',b'0'):
        raise ValueError('102 dönüştürme dosyası eşleşmiyor.')
    t = manifest.get('raw_template')
    if t is None:
        if external_template is None:
            raise ValueError('Bu eski ZIP orijinal ham şablonu taşımıyor. 15 satırlı g_sablon JSON ayrıca gerekir; yalnız 1.849 kolondan şablon çıkarılamaz.')
        t = external_template
        provenance = 'EXTERNAL_TEMPLATE_NOT_BOUND_TO_OLD_MANIFEST'
    else:
        if external_template is not None and v181_template_hash(external_template) != v181_template_hash(t):
            raise ValueError('Harici şablonla manifest şablonu uyuşmuyor.')
        if manifest.get('raw_template_sha256') != v181_template_hash(t):
            raise ValueError('Manifest şablon imzası uyuşmuyor.')
        if manifest.get('raw_universe_count') != math.prod(len(x) for x in t):
            raise ValueError('Manifest evren büyüklüğü hatalı.')
        provenance = 'EMBEDDED_TEMPLATE_MANIFEST_BOUND'
    expected = manifest.get('reported_raw_coverage') if provenance == 'EMBEDDED_TEMPLATE_MANIFEST_BOUND' else None
    audit = v181_exact_audit(raw, t, expected=expected)
    target = manifest.get('target_correct_matches')
    metric = {15:V181_KEYS[0],14:V181_KEYS[1],13:V181_KEYS[2],12:V181_KEYS[3]}.get(target)
    if metric is None:
        raise ValueError('Hedef isabet geçersiz.')
    if manifest.get('coverage_raw_universe_percent') is not None and abs(float(manifest['coverage_raw_universe_percent']) - audit['exact_percent'][metric]) > 1e-6:
        raise ValueError('Manifest ham kapsam yüzdesi ile tam yeniden sayım farklı.')
    if audit['mismatches']:
        raise ValueError('Ham senaryo kapsam iddiaları bağımsız tam hesapla eşleşmiyor.')
    audit['template_provenance'] = provenance
    audit['bulletin_signature'] = acceptance.get('bulletin_signature')
    audit['analysis_zip_sha256'] = hashlib.sha256(zip_bytes).hexdigest()
    return audit



def _v19_cache_get_or_set(cache_name, key, fn, max_entries=6):
    cache = st.session_state.get(cache_name)
    if not isinstance(cache, dict):
        cache = {}
        st.session_state[cache_name] = cache
    if key in cache:
        return cache[key]
    val = fn()
    if len(cache) >= max_entries:
        cache.pop(next(iter(cache)))
    cache[key] = val
    return val


def v19_cached_exact_audit(raw, template, expected=None, max_universe=300000):
    raw_sha = hashlib.sha256(raw).hexdigest()
    tpl_sha = v181_template_hash(template)
    exp_key = json.dumps(expected, sort_keys=True) if expected is not None else None
    key = (raw_sha, tpl_sha, exp_key, int(max_universe))
    return _v19_cache_get_or_set(
        "v19_exact_audit_cache",
        key,
        lambda: v181_exact_audit(raw, template, expected=expected, max_universe=max_universe)
    )


def v19_cached_paket_uret(kolonlar, ozet, param_imza, mac_ids, maclar, birim_fiyat, butce, strict=True):
    key = (
        str(param_imza),
        tuple(int(x) for x in mac_ids),
        str(birim_fiyat),
        str(butce),
        bool(strict),
        len(kolonlar) if kolonlar is not None else 0,
    )
    def _build():
        raw, manifest_bytes, zip_bytes, info = v17_paket_uret(
            kolonlar, ozet, param_imza, mac_ids, maclar, birim_fiyat, butce, strict=strict
        )
        v17_paket_kontrol(raw, manifest_bytes)
        return raw, manifest_bytes, zip_bytes, info
    return _v19_cache_get_or_set("v19_paket_cache", key, _build)


def v19_cached_kabul_zip(raw, manifest_bytes, report):
    rep_bytes = json.dumps(report, ensure_ascii=False, sort_keys=True).encode("utf-8")
    key = (
        hashlib.sha256(raw).hexdigest(),
        hashlib.sha256(manifest_bytes).hexdigest(),
        hashlib.sha256(rep_bytes).hexdigest(),
    )
    def _build():
        audit_zip = v18_kabul_zip(raw, manifest_bytes, report)
        validate_info = v18_zip_kontrol(audit_zip, skip_recount=True)
        return audit_zip, validate_info
    return _v19_cache_get_or_set("v19_kabul_zip_cache", key, _build)


def v18_sablon_kontrol(raw, ozet, limit=300000, use_cache=True):
    """v18.1: tüm ham evrende bağımsız 12/13/14/15 tam sayımı."""
    if not isinstance(ozet, dict):
        raise ValueError('Ham şablon özeti gerekli.')
    template = ozet.get('g_sablon')
    if not isinstance(ozet.get('denetim_ham'), dict):
        raise ValueError('Karşılaştırılacak eski ham kapsama yüzdeleri eksik.')
    audit = (
        v19_cached_exact_audit(raw, template, expected=ozet['denetim_ham'], max_universe=limit)
        if use_cache else
        v181_exact_audit(raw, template, expected=ozet['denetim_ham'], max_universe=limit)
    )
    if int(ozet.get('ham_adet', -1)) != audit['scenario_count']:
        raise ValueError('Ham evren büyüklüğü özetle farklı.')
    if audit['mismatches']:
        raise ValueError('Bağımsız tam sayım: önceki ham kapsama değerleriyle uyuşmazlık.')
    return {'mode':'EXACT_RAW_UNIVERSE_RECOMPUTED',
            'universe_count':audit['scenario_count'],
            'raw_coverage_percent':audit['exact_percent'],
            'closest_hit_histogram_0_to_15':audit['closest_hit_histogram_0_to_15'],
            'input_txt_sha256':audit['input_txt_sha256'],
            'template_sha256':audit['template_sha256']}

# =============================================================================
# v18.0.2 — İSTEĞE BAĞLI KULLANICI ONAYLI BÜLTEN KAPISI (ANALİZ AMAÇLI)
# CSV, bağımsız metin veya tekrar API sorgusu bu modda GEREKMEZ.
# Beyan resmî doğrulama, canlı oyun yetkisi veya resmî kapanış bilgisi değildir.
# =============================================================================
V1802_BEYAN = 'USER_CHECKED_15_MATCHES_AND_ORDER_NOT_OFFICIALLY_VERIFIED'


def v1802_onay_kapisi(maclar, tahminler, beyan, simdi=None):
    now=v17_utc(simdi) if simdi is not None else pd.Timestamp.now(tz='UTC')
    errors=[]
    signature=None
    try:
        signature=v171_mac_imzasi(maclar)
    except (ValueError,TypeError,KeyError,AttributeError) as exc:
        errors.append('15 maç kimliği/sırası geçersiz: '+str(exc))
    if not isinstance(beyan,dict) or beyan.get('declaration')!=V1802_BEYAN:
        errors.append('Kullanıcının açık onay kaydı eksik.')
    else:
        if not signature or beyan.get('match_signature')!=signature:
            errors.append('Kullanıcı onayı bu bültenin sırası/kimliğiyle eşleşmiyor.')
        try:
            approved=v17_utc(beyan['attested_at'])
            if approved>now+pd.Timedelta(minutes=1) or now-approved>pd.Timedelta(hours=24):
                errors.append('Kullanıcı onayı 24 saatten eski veya gelecekte.')
        except (KeyError,TypeError,ValueError,AttributeError):
            errors.append('Kullanıcı onayı zaman damgası eksik/hatalı.')
    if not isinstance(tahminler,list) or len(tahminler)!=15:
        errors.append('Tam 15 tahmin kaydı yok.')
    elif isinstance(maclar,list) and len(maclar)==15:
        if [str(m.get('id')) for m in maclar]!=[str(v.get('id')) for v in tahminler]:
            errors.append('Tahmin ID/sırası bültenle eşleşmiyor.')
        errors.extend(v17_tahmin_kalitesi(tahminler,simdi=now,allow_missing_source=True))
        errors.extend(v172_source_quality(tahminler,simdi=now,allow_missing_source=True))
    expected=[{'order':i+1,'fixture_id':str(m['id']),
               'match':f"{m['ev']} - {m['dep']}",'date':m['tarih'],'time':m['saat']}
              for i,m in enumerate(maclar)] if signature else []
    return {'ok':not errors,'mode':'USER_ATTESTED','status':'USER_ATTESTED_NOT_OFFICIAL_VERIFIED' if not errors else 'BLOCKED',
            'issues':errors,'match_signature':signature,'evaluated_at':now.isoformat(),
            'manual_attestation':dict(beyan) if isinstance(beyan,dict) else None,
            'csv':None,'manual_list':None,'api':None,'expected_export_rows':expected,
            'official_source_verified':False,'official_closing_verified':False}


def v18_kabul_raporu(raw, manifest_bytes, kapi, maclar, tahminler, param_imza,
                     kolon_fiyati, butce, simdi=None, ozet=None, allow_partial_user_accept=False):
    """Bütün sonuçlar deterministik ve fail-closed. Canlı oynama yetkisi ASLA üretmez."""
    now = v17_utc(simdi) if simdi is not None else pd.Timestamp.now(tz='UTC')
    checks=[]
    def kaydet(code, title, passed, detail, blocking=True):
        checks.append({'code':code, 'title':title,
                       'status':'PASS' if passed else ('FAIL' if blocking else 'NOT_VERIFIED'),
                       'blocking_for_analysis':bool(blocking), 'detail':str(detail)[:600]})

    signature=None
    try:
        signature=v171_mac_imzasi(maclar)
        kaydet('A01','15 benzersiz maçın kimliği ve sırası',True,'15 benzersiz ID, sıra 1–15.')
    except (ValueError,TypeError,KeyError) as exc:
        kaydet('A01','15 benzersiz maçın kimliği ve sırası',False,exc)

    # Açıkça seçilen kullanıcı onayı modunda dış CSV/metin/API üçlü kapısı YOKTUR.
    # Bu iki kontrolü PASS diye sunmuyoruz; USER_ACCEPTED ayrı durumdur.
    manual_mode=isinstance(kapi,dict) and kapi.get('mode')=='USER_ATTESTED'
    if manual_mode:
        manual_issues=[]
        att=kapi.get('manual_attestation')
        if not isinstance(att,dict) or att.get('declaration')!=V1802_BEYAN:
            manual_issues.append('Kullanıcının açık onay kaydı yok.')
        elif not signature or att.get('match_signature')!=signature:
            manual_issues.append('Kullanıcı onayı farklı maç sırasına ait.')
        else:
            try:
                approved=v17_utc(att['attested_at'])
                if approved>now+pd.Timedelta(minutes=1) or now-approved>pd.Timedelta(hours=24):
                    manual_issues.append('Kullanıcı onayı 24 saatten eski veya gelecekte.')
            except (KeyError,ValueError,TypeError,AttributeError):
                manual_issues.append('Kullanıcı onay zamanı hatalı.')
        if not kapi.get('ok') or kapi.get('status')!='USER_ATTESTED_NOT_OFFICIAL_VERIFIED':
            manual_issues.append('Kullanıcı beyanı kontrol kapısı başarısız.')
        if signature!=kapi.get('match_signature'):
            manual_issues.append('Maç imzası farklı.')
        issues=kapi.get('issues')
        if issues is None or not isinstance(issues,list):
            manual_issues.append('Kullanıcı beyanı kontrol listesi bozuk.')
        elif issues:
            manual_issues.extend(str(i) for i in issues[:5])
        try:
            evaluated=v17_utc(kapi['evaluated_at'])
            if evaluated>now+pd.Timedelta(minutes=1) or now-evaluated>pd.Timedelta(minutes=10):
                manual_issues.append('Kullanıcı beyanı mevcut kabul hesabına ait değil.')
        except (KeyError,TypeError,ValueError,AttributeError):
            manual_issues.append('Beyan değerlendirme saati bulunamadı.')
        if manual_issues:
            kaydet('A02','Kullanıcının 15 maç listesi ve sıra onayı',False,'; '.join(dict.fromkeys(manual_issues)))
        else:
            checks.append({'code':'A02','title':'Kullanıcı 15 maç sırasını kabul etti (bağımsız doğrulama yok)',
                'status':'USER_ACCEPTED','blocking_for_analysis':True,
                'detail':'CSV/metin/API karşılaştırması kullanıcı isteğiyle kaldırıldı; resmî 15 maç listesi bağımsız doğrulanmadı.'})
    else:
        # Üçlü kontrol modu: yanlış/eksik girdileri otomatik onaylama.
        # A02 her durumda zorunludur; eksik kanıt varsa ASLA varsayılan PASS verme.
        a02_issues=[]
        if not isinstance(kapi,dict):
            a02_issues.append('Bülten karşılaştırma kaydı yok. 1. sekmedeki üçlü kontrolü tamamlayın.')
        else:
            if not signature or kapi.get('match_signature')!=signature:
                a02_issues.append('Maç kimliği/sırası mevcut bültenle aynı değil.')
            for label,key in [('CSV','csv'),('Bağımsız maç listesi','manual_list'),('API tekrar sorgusu','api')]:
                part=kapi.get(key)
                if not isinstance(part,dict):
                    a02_issues.append(f'{label} doğrulama kaydı eksik veya başarısız.')
                elif signature and part.get('match_signature')!=signature:
                    a02_issues.append(f'{label} farklı maç sırasına/bültene ait.')
            if not kapi.get('ok'):
                a02_issues.append('Üçlü kontrol kapısı başarısız (ok=False); işlem engeli korunuyor.')
            issues=kapi.get('issues')
            if isinstance(issues,list) and issues:
                a02_issues.extend(str(x) for x in issues[:8])
            elif issues is not None and not isinstance(issues,list):
                a02_issues.append('Üçlü kontrol hata listesi geçersiz biçimde.')
            if kapi.get('status')!='INDEPENDENT_INPUTS_CONSISTENT_NOT_OFFICIALLY_AUTHENTICATED':
                a02_issues.append('Üçlü karşılaştırmanın onay durumu geçerli değil.')
            try:
                tt=v17_utc(kapi['evaluated_at'])
                if tt>now:
                    a02_issues.append('Bülten karşılaştırma tarihi gelecekte.')
                elif now-tt>pd.Timedelta(minutes=10):
                    a02_issues.append('Bülten karşılaştırması 10 dakikadan eski; API kontrolünü yenileyin.')
            except (KeyError,TypeError,ValueError,AttributeError):
                a02_issues.append('Bülten karşılaştırma zamanı eksik/hatalı.')
        kaydet('A02','Bülten CSV/metin/API ön-kontrol kapısı',not a02_issues,
               '; '.join(dict.fromkeys(a02_issues)) if a02_issues else
               'CSV, bağımsız liste ve taze API tekrar sorgusu aynı 15 maçla uyumlu; resmî kaynak otantikliği değildir.')

    try:
        if not isinstance(maclar,list) or len(maclar)!=15:
            raise ValueError('15 maç gereklidir.')
        for i_m, m in enumerate(maclar, 1):
            m_durum = str(m.get('durum') or '').strip().upper()
            if m_durum and m_durum not in ('NS', 'TBD'):
                raise ValueError(f"{i_m}. maç ({m.get('ev', '')} - {m.get('dep', '')}) durumu oynanabilir değil: {m_durum}")
        kickoff=[v17_utc(f"{m['tarih']}T{m['saat']}:00+03:00") for m in maclar]
        if min(kickoff)-now<=pd.Timedelta(minutes=5):
            raise ValueError('En erken maç başlamış veya 5 dakikalık emniyet sınırında.')
        if manual_mode:
            if any(c['code']=='A02' and c['status']=='FAIL' for c in checks):
                raise ValueError('Kullanıcı onayı geçersiz; A02 kontrolünü tamamlayın.')
            # Maçların kayıtlı başlama zamanları sınanır, fakat resmî kapanış bilinmiyor.
            checks.append({'code':'A03','title':'Başlama saatleri kontrolü; resmî kapanış bilinmiyor',
                'status':'USER_ACCEPTED','blocking_for_analysis':True,
                'detail':'Seçili 15 maçın kayıtlı başlangıç zamanı gelecekte. Resmî bülten kapanışı doğrulanmadı.'})
        else:
            csv_proof=kapi.get('csv') if isinstance(kapi,dict) else None
            if not isinstance(csv_proof,dict):
                raise ValueError('CSV kapanış bilgisi doğrulanmadı; önce A02 bülten kontrolünü tamamlayın.')
            close_value=csv_proof.get('closes_at')
            if not close_value:
                raise ValueError('CSV closes_at alanı eksik; önce A02 bülten kontrolünü tamamlayın.')
            close=v17_utc(close_value)
            if close-now<=pd.Timedelta(minutes=5):
                raise ValueError('Kullanıcı beyanındaki bülten kapanışına 5 dakika veya daha az kaldı.')
            if close>min(kickoff):
                raise ValueError('Kapanış en erken maç saatini geçiyor.')
            kaydet('A03','Başlama ve kapanış emniyet sınırı',True,'Tüm maçlar başlamamış, beyan edilen kapanış öncesi.')
    except (KeyError,ValueError,TypeError,AttributeError,OverflowError) as exc:
        kaydet('A03','Başlama ve kapanış emniyet sınırı',False,exc)

    try:
        strict_issues=v17_tahmin_kalitesi(tahminler,simdi=now)+v172_source_quality(tahminler,simdi=now)
        soft_issues=v17_tahmin_kalitesi(tahminler,simdi=now,allow_missing_source=True)+v172_source_quality(tahminler,simdi=now,allow_missing_source=True)
        if isinstance(tahminler,list) and isinstance(maclar,list):
            if [str(x.get('id')) for x in tahminler]!=[str(x.get('id')) for x in maclar]:
                strict_issues.append('Tahmin ve bülten maç ID sırası uyuşmuyor.')
                soft_issues.append('Tahmin ve bülten maç ID sırası uyuşmuyor.')
        _time_issues = v221_snapshot_issues(maclar, tahminler)
        strict_issues.extend(_time_issues)
        soft_issues.extend(_time_issues)
        if not strict_issues:
            kaydet('A04','15 maç tahmin kaynağı ve gerçek API alım zamanı',True,
                   'Güncel API alım ve hesaplama zamanı mevcut.')
        elif manual_mode and not soft_issues:
            checks.append({'code':'A04','title':'15 maç tahmin kaynağı (bazı maçlarda API oranı eksik — kullanıcı kabulü)',
                'status':'USER_ACCEPTED','blocking_for_analysis':True,
                'detail':'; '.join(strict_issues[:4])})
        else:
            kaydet('A04','15 maç tahmin kaynağı ve gerçek API alım zamanı',False,'; '.join(strict_issues[:6]))
    except (KeyError,ValueError,TypeError,AttributeError) as exc:
        kaydet('A04','15 maç tahmin kaynağı ve gerçek API alım zamanı',False,exc)

    try:
        if not isinstance(raw,(bytes,bytearray)) or not isinstance(manifest_bytes,(bytes,bytearray)):
            raise ValueError('TXT/manifest yok.')
        if not (0<len(raw)<=8_000_000 and 0<len(manifest_bytes)<=200_000):
            raise ValueError('TXT veya manifest boyutu sınır dışında.')
        v17_paket_kontrol(raw,manifest_bytes)
        manifest=json.loads(manifest_bytes)
        expected=[{'order':i+1,'fixture_id':str(m['id']),
                   'match':f"{m['ev']} - {m['dep']}",'date':m['tarih'],'time':m['saat']}
                  for i,m in enumerate(maclar)]
        if manifest['matches']!=expected:
            raise ValueError('Manifest maç adları, saatleri veya sırası seçili bültenle uyuşmuyor.')
        if manifest['parameter_hash']!=str(param_imza) or not param_imza:
            raise ValueError('Üretim parametre imzası uyuşmuyor veya yok.')
        if manifest.get('mode')!='ANALYSIS_ONLY_NOT_A_BET':
            raise ValueError('Manifest güvenli analiz modunda değil.')
        kaydet('A05','TXT/manifest/SHA-256, maç sırası ve parametre bağlama',True,
               f"{manifest['columns']} benzersiz kolon; TXT SHA-256 ve sıra tutarlı.")
    except (ValueError,TypeError,KeyError,UnicodeError,OverflowError) as exc:
        manifest=None
        kaydet('A05','TXT/manifest/SHA-256, maç sırası ve parametre bağlama',False,exc)

    try:
        if not isinstance(manifest,dict): raise ValueError('Geçerli manifest yok.')
        unit=Decimal(str(kolon_fiyati)); budget=Decimal(str(butce))
        if not unit.is_finite() or not budget.is_finite() or unit<=0 or budget<0:
            raise ValueError('Fiyat veya bütçe geçersiz.')
        if Decimal(str(manifest['unit_price_assumption_tl']))!=unit or Decimal(str(manifest['budget_tl']))!=budget:
            raise ValueError('Manifest ile güncel bütçe/fiyat ayarları farklı.')
        cost=unit*int(manifest['columns'])
        if cost>budget or Decimal(str(manifest['cost_assumption_tl']))!=cost:
            raise ValueError('Bütçe sınırı aşıldı veya hesaplanan tutar tutarsız.')
        kaydet('A06','Tam TL maliyet ve bütçe kilidi',True,f'{cost} / {budget} TL (kullanıcı fiyat varsayımı).')
    except (ValueError,TypeError,KeyError,InvalidOperation,OverflowError) as exc:
        kaydet('A06','Tam TL maliyet ve bütçe kilidi',False,exc)

    try:
        if not isinstance(manifest,dict) or not isinstance(ozet,dict):
            raise ValueError('Kapsama özeti ve manifest gerekli.')
        if ozet.get('imza')!=param_imza:
            raise ValueError('Eski parametrelerle üretilmiş kapsama özeti.')
        key={15:'tam_15',14:'en_az_14',13:'en_az_13',12:'en_az_12'}.get(ozet.get('garanti_derecesi'))
        if key is None: raise ValueError('Geçersiz kapsama hedefi.')
        listed=ozet.get('denetim',{}).get(key)
        if listed is None or abs(float(listed)-float(ozet['optimizasyon']['kapsama_adet']))>1.1:
            raise ValueError('Seçilen senaryo evreni için kapsama raporu tutarsız.')
        if not (0<=float(listed)<=100): raise ValueError('Kapsama yüzdesi aralık dışında.')
        hedef_ok = bool(ozet.get('optimizasyon',{}).get('hedef_tam',False)) and bool(manifest.get('coverage_target_met'))
        esnetilmis = bool(ozet.get('esnetilenler'))
        if hedef_ok and not esnetilmis:
            kaydet('A07','Şartlı evren kapsaması ve katı filtre',True,
                   f'Seçilen evren %{float(listed):.2f} kapsama; gerçek sonuç garantisi değildir.')
        elif allow_partial_user_accept and manifest.get('partial_or_relaxed_accepted'):
            nedenler=[]
            if not hedef_ok: nedenler.append(f'kısmi kapsama (%{float(listed):.2f})')
            if esnetilmis: nedenler.append('esnetilen filtreler: '+', '.join(ozet['esnetilenler']))
            checks.append({'code':'A07','title':'Şartlı evren kapsaması (kısmi/esnetilmiş — kullanıcı kabulü)',
                'status':'USER_ACCEPTED','blocking_for_analysis':True,
                'detail':'Kullanıcı açık onayıyla oluşturuldu: ' + '; '.join(nedenler) + '.'})
        else:
            if not hedef_ok:
                raise ValueError('Kapsama hedefi doğrulanmadı (bütçe yetersiz olabilir; kısmi onay kutusunu işaretleyebilirsiniz).')
            raise ValueError('Katı filtre esnetilmiş (analiz için kısmi/esnetilmiş onay kutusunu işaretleyebilirsiniz).')
    except (TypeError,KeyError,ValueError,OverflowError) as exc:
        kaydet('A07','Şartlı evren kapsaması ve katı filtre',False,exc)

    try:
        if not isinstance(manifest,dict) or not isinstance(ozet,dict):raise ValueError('Halk optimizasyon özeti/manifest yok.')
        w=float(ozet.get('v173_crowd_weight',0))
        if not (0<=w<=0.25) or w!=float(manifest.get('crowd_proxy_weight',0)):
            raise ValueError('Halk ağırlığı uyuşmuyor.')
        if ozet.get('v173_public_sha256')!=manifest.get('crowd_csv_sha256'):
            raise ValueError('Halk CSV özeti uyuşmuyor.')
        if w>0 and not re.fullmatch('[0-9a-f]{64}',str(manifest.get('crowd_csv_sha256',''))):
            raise ValueError('Halk CSV SHA-256 eksik.')
        kaydet('A08','Anti-Public izlenebilirliği',True,'İsteğe bağlı halk verisi/parametreler manifestle tutarlı.')
    except (TypeError,ValueError,KeyError) as exc:
        kaydet('A08','Anti-Public izlenebilirliği',False,exc)

    try:
        zero=v171_toto_0_txt(raw)
        if zero.replace(b'0',b'X')!=raw or len(zero)!=len(raw):
            raise ValueError('X/0 dönüşümü birebir geri çevrilemiyor.')
        kaydet('A09','1X2 ile 102 kolonlarının birebir dönüşümü',True,'Sıra ve kolon sayısı değiştirilmedi.')
    except (ValueError,TypeError,UnicodeError,AttributeError) as exc:
        kaydet('A09','1X2 ile 102 kolonlarının birebir dönüşümü',False,exc)

    try:
        template_audit=v18_sablon_kontrol(raw,ozet)
        kaydet('A10','Şablon üyeliği ve ham kapsama iç tutarlılığı',True,
               f"{template_audit['universe_count']} ham senaryo; {template_audit['mode']}.")
    except (ValueError,TypeError,KeyError,UnicodeError,OverflowError,AttributeError) as exc:
        template_audit=None
        kaydet('A10','Şablon üyeliği ve ham kapsama iç tutarlılığı',False,exc)

    # Aşağıdaki maddeler için bu programda bağımsız kaynak/işlem doğrulaması YOK.
    kaydet('B01','Resmî Spor Toto web içeriğinin bağımsız otantikliği',False,
           'Kullanıcı onaylı modda resmî kaynağın kimliği ve kapanışı kontrol edilmedi.' if manual_mode else 'Kullanıcıdan gelen URL, metin ve CSV resmî sayfa olduğunun kanıtı değildir.',blocking=False)
    kaydet('B02','Gerçek geçmişte kalibre edilmiş üstün tahmin başarısı',False,
           'Geniş, kaynak doğrulanmış pre-match tarihsel test ve bağımsız holdout bulunmuyor.',blocking=False)
    kaydet('B03','Bahis sitesi ekran işaretleri, fiyat ve ödeme makbuzu teyidi',False,
           'Canlı site DOM/ödeme entegrasyonu kapalı; E2E test yapılmadı.',blocking=False)
    if template_audit and template_audit.get('mode')=='EXACT_RAW_UNIVERSE_RECOMPUTED':
        kaydet('B04','Büyük ham evrenin bağımsız tam yeniden sayımı',True,
               f"{template_audit['universe_count']} ham senaryonun 12/13/14/15 tam sayımı yapıldı.",blocking=False)
    else:
        kaydet('B04','Büyük ham evrenin bağımsız tam yeniden sayımı',False,
               'Tam bağımsız sayım yok veya kontrol başarısız.',blocking=False)
    errors=[x['code']+': '+x['detail'] for x in checks if x['status']=='FAIL']
    eligible=not errors
    result={'version':'19.0 ULTIMATE FINAL ANALYSIS ONLY','scope':'ANALYSIS_ONLY',
            'checked_at_utc':now.isoformat(), 'bulletin_signature':signature,
            'manifest_sha256':hashlib.sha256(manifest_bytes).hexdigest() if isinstance(manifest_bytes,(bytes,bytearray)) else None,
            'txt_sha256':hashlib.sha256(raw).hexdigest() if isinstance(raw,(bytes,bytearray)) else None,
            'parameter_signature':str(param_imza) if param_imza else None,
            'analysis_package_eligible':eligible,'real_money_approved':False,
            'result':'ANALYSIS_PACKAGE_ELIGIBLE_NOT_LIVE_APPROVED' if eligible else 'BLOCKED',
            'bulletin_verification_mode':'USER_ATTESTED_UNVERIFIED' if manual_mode else 'TRIPLE_INPUT_UNAUTHENTICATED',
            'official_list_verified':False,
            'official_closing_verified':False,
            'manual_attestation':kapi.get('manual_attestation') if manual_mode else None,
            'failures':errors,'checks':checks,
            'warning':'SHA-256 bütünlük kanıtıdır, resmî kaynak otantikliği veya ödeme teyidi değildir.'}
    return result


def v18_kabul_zip(raw, manifest_bytes, report):
    """Yalnız rapor PASS ise izlenebilir ANALİZ paketi oluşturur."""
    if not isinstance(report,dict) or not report.get('analysis_package_eligible') or report.get('real_money_approved') is not False:
        raise ValueError('Analiz kabul kapısı geçilmedi veya canlı kullanım iddiası var.')
    v17_paket_kontrol(raw,manifest_bytes)
    m=json.loads(manifest_bytes)
    if report.get('txt_sha256')!=hashlib.sha256(raw).hexdigest() or report.get('manifest_sha256')!=hashlib.sha256(manifest_bytes).hexdigest():
        raise ValueError('Kabul raporundaki imzalar güncel dosyalarla uyuşmuyor.')
    if report.get('parameter_signature')!=m.get('parameter_hash') or not report.get('bulletin_signature'):
        raise ValueError('Kabul parametre ve bülten imzası eksik.')
    zero=v171_toto_0_txt(raw)
    data={'KOLONLAR_ANALIZ_1X2.txt':bytes(raw),
          'KOLONLAR_SPORTOTO_102_INCELEME.txt':zero,
          'BULTEN_MANIFEST.json':bytes(manifest_bytes),
          'KABUL_RAPORU.json':json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True).encode('utf-8')}
    checks={'format':'SHA256_FILE_INTEGRITY_NOT_ORIGIN_AUTHENTICATION','sha256':{k:hashlib.sha256(v).hexdigest() for k,v in data.items()}}
    data['DOSYA_BUTUNLUK.json']=json.dumps(checks,ensure_ascii=False,indent=2,sort_keys=True).encode('utf-8')
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name,payload in data.items():z.writestr(name,payload)
    return out.getvalue()


def v18_zip_kontrol(zip_bytes, skip_recount=False):
    """Disk üstündeki ZIP'in kapalı şemalı dosya bütünlüğü kontrolü; resmî belge değil."""
    if not isinstance(zip_bytes,(bytes,bytearray)) or len(zip_bytes)<300 or len(zip_bytes)>16_000_000:
        raise ValueError('ZIP boyutu geçersiz.')
    expected=set(V18_DOSYALAR)|{'DOSYA_BUTUNLUK.json'}
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
        members=z.infolist()
        if len(members)!=5 or [x.filename for x in members]!=list(V18_DOSYALAR)+['DOSYA_BUTUNLUK.json']:
            raise ValueError('Dosya listesi/sırası, tekrarlar veya harici dosyalar geçersiz.')
        if any(x.is_dir() or x.file_size>8_000_000 for x in members) or sum(x.file_size for x in members)>17_000_000:
            raise ValueError('Açılmış dosya boyutu güvenli sınır dışında.')
        data={x.filename:z.read(x.filename) for x in members}
    check=json.loads(data['DOSYA_BUTUNLUK.json'])
    if not isinstance(check,dict):raise ValueError('Bütünlük JSON nesnesi gerekli.')
    if check.get('format')!='SHA256_FILE_INTEGRITY_NOT_ORIGIN_AUTHENTICATION' or set(check.get('sha256',{}))!=set(V18_DOSYALAR):
        raise ValueError('Bütünlük şeması geçersiz.')
    if any(hashlib.sha256(data[name]).hexdigest()!=check['sha256'][name] for name in V18_DOSYALAR):
        raise ValueError('ZIP dosya içerikleri SHA-256 kontrolünden geçmedi.')
    txt=data['KOLONLAR_ANALIZ_1X2.txt']; manifest_bytes=data['BULTEN_MANIFEST.json']
    v17_paket_kontrol(txt,manifest_bytes)
    if v171_toto_0_txt(txt)!=data['KOLONLAR_SPORTOTO_102_INCELEME.txt']:
        raise ValueError('102 dosyası 1X2 dosyasıyla eşleşmiyor.')
    report=json.loads(data['KABUL_RAPORU.json']); m=json.loads(manifest_bytes)
    if not isinstance(report,dict) or report.get('result')!='ANALYSIS_PACKAGE_ELIGIBLE_NOT_LIVE_APPROVED' or report.get('real_money_approved') is not False:
        raise ValueError('Raporda desteklenmeyen kullanım iddiası var.')
    if not isinstance(report.get('checks'),list) or any(not isinstance(v,dict) for v in report['checks']):
        raise ValueError('Kabul raporu kontrol listesi geçersiz.')
    if not report.get('analysis_package_eligible') or any(v.get('status')=='FAIL' for v in report['checks']):
        raise ValueError('Kabul raporu analiz için başarısız.')
    cmap={v.get('code'):v.get('status') for v in report['checks']}
    if report.get('bulletin_verification_mode')=='USER_ATTESTED_UNVERIFIED':
        att=report.get('manual_attestation')
        if not isinstance(att,dict) or att.get('declaration')!=V1802_BEYAN or att.get('match_signature')!=report.get('bulletin_signature'):
            raise ValueError('Analiz ZIP kullanıcı beyanı eksik veya bülten imzası farklı.')
        if cmap.get('A02')!='USER_ACCEPTED' or cmap.get('A03')!='USER_ACCEPTED' or report.get('official_list_verified') is not False or report.get('official_closing_verified') is not False:
            raise ValueError('Kullanıcı beyanı modunda resmî doğrulama iddia edilemez.')
    elif report.get('bulletin_verification_mode') not in (None,'TRIPLE_INPUT_UNAUTHENTICATED'):
        raise ValueError('Bilinmeyen bülten doğrulama modu.')
    if report.get('manifest_sha256')!=hashlib.sha256(manifest_bytes).hexdigest() or report.get('txt_sha256')!=hashlib.sha256(txt).hexdigest():
        raise ValueError('Kabul raporu TXT veya manifestle uyuşmuyor.')
    if cmap.get('A07')=='USER_ACCEPTED' and not m.get('partial_or_relaxed_accepted'):
        raise ValueError('A07 kullanıcı kabulü manifest bayrağıyla eşleşmiyor.')
    if report.get('parameter_signature')!=m.get('parameter_hash'):
        raise ValueError('Parametre imzaları tutarsız.')
    if m.get('independent_audit_required') and not skip_recount:
        audit181=v181_audit_archive(zip_bytes)
        if audit181.get('mismatches'):
            raise ValueError('Tam matematiksel sayım paket iddiasıyla eşleşmiyor.')
    return {'status':'OFFLINE_INTEGRITY_OK_NOT_OFFICIAL_AUTHENTICATED','columns':m['columns'],
            'txt_sha256':m['txt_sha256'],'matches':len(m['matches']),
            'analyzed_at':report.get('checked_at_utc')}

# v22.2 — replay runs in an isolated UI, never alters the live session.
def v221_snapshot_issues(maclar, tahminler, saved_at=None):
    issues = []
    try:
        if len(maclar) != 15 or len(tahminler) != 15 or len({int(m["id"]) for m in maclar}) != 15:
            return ["15 benzersiz maç ve tahmin gerekli."]
        if [int(m["id"]) for m in maclar] != [int(v["id"]) for v in tahminler]:
            return ["Maç/tahmin sırası farklı."]
        cutoff = min(v17_utc(f"{m['tarih']}T{m['saat']}:00+03:00") for m in maclar) - pd.Timedelta(minutes=5)
        saved = v17_utc(saved_at) if saved_at is not None else None
        if saved is not None and saved >= cutoff:
            issues.append("Yedek, bülten başlangıcından önce kaydedilmemiş.")
        for i, v in enumerate(tahminler, 1):
            try:
                p = np.array([float(v[k]) for k in ("1", "X", "2")])
                if not np.isfinite(p).all() or (p <= 0).any() or abs(p.sum()-100) > .5:
                    raise ValueError("olasılık dağılımı geçersiz")
                source, snap = [v17_utc(v[k]) for k in ("source_fetched_at", "snapshot_utc")]
                if pd.isna(source) or pd.isna(snap) or source > snap or max(source,snap) >= cutoff or (saved is not None and max(source,snap)>saved):
                    raise ValueError("maç öncesi kaynak/snapshot koşulu sağlanmadı")
            except (KeyError, ValueError, TypeError, OverflowError) as e:
                issues.append(f"{i}. maç: {e}")
    except (KeyError, ValueError, TypeError, OverflowError) as e:
        issues.append(str(e))
    return issues


def v221_replay_input(d):
    mac = d["secilen_15_mac"]
    v = d["analiz_verisi"]
    errors = v221_snapshot_issues(mac, v, d["kayit_zamani_utc"])
    if [int(x) for x in d["secilen_mac_idleri"]] != [int(m["id"]) for m in mac]:
        errors.append("Yedek bülten kimlikleri farklı.")
    if errors:
        raise ValueError("; ".join(errors))
    opts = _v221_restore_widgets_early(d)
    return mac, [dict(x) for x in v], opts


# v22.2 — independent reference audit (does not change generation or live acceptance).
# Canonical rows use literal 1/X/2; no production Hamming helper is called.
def v222_rows(rows, label='satırlar'):
    if rows is None:
        raise ValueError(f'{label}: eksik veri')
    seq = [''.join(row) if not isinstance(row, str) else row for row in rows]
    if not seq or any(len(row)!=15 or set(row)-set('1X2') for row in seq):
        raise ValueError(f'{label}: geçersiz veya boş 15 işaretli satır')
    if len(set(seq)) != len(seq):
        raise ValueError(f'{label}: yinelenen satır')
    return seq


def v222_sha(rows):
    return hashlib.sha256('\n'.join(sorted(rows)).encode('ascii')).hexdigest()


def v222_payload_sha(payload):
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode('utf-8')).hexdigest()


def v222_digits(rows):
    return np.asarray([[{'1':0,'X':1,'2':2}[c] for c in row] for row in rows], dtype=np.int8)


def v222_best(tickets, targets, limit=60_000_000):
    # Independent, direct pairwise Hamming count; fail closed at explicit resource cap.
    if len(tickets)*len(targets)>limit:
        raise MemoryError('Bağımsız doğrudan sayım kaynak sınırı; sonuç kanıtlanmadı.')
    a,b=v222_digits(tickets),v222_digits(targets)
    best=np.zeros(len(b),dtype=np.int8)
    for i in range(0,len(b),256):
        x=b[i:i+256]; scores=np.zeros(len(x),dtype=np.int8)
        for j in range(0,len(a),256):
            scores=np.maximum(scores,(x[:,None,:]==a[None,j:j+256,:]).sum(axis=2).max(axis=1))
        best[i:i+len(x)]=scores
    return best


def v222_raw(template, cap=265000):
    from itertools import product
    if len(template)!=15 or any(not s or len(set(s))!=len(s) or set(s)-set('1X2') for s in template):
        raise ValueError('Geçersiz şablon')
    if math.prod(map(len,template))>cap:
        raise MemoryError('Ham evren kaynak sınırı; bağımsız sayım yapılmadı.')
    return [''.join(x) for x in product(*template)]


def v222_counts(best):
    return {str(g):int(np.count_nonzero(best>=g)) for g in (12,13,14,15)}


def v222_external(tickets, template, g):
    # Enumerate the union of all radius-(15-g) ternary Hamming balls.
    # Unlike the main engine, no min-plus distance transform is used.
    from itertools import combinations, product
    from collections import Counter
    a=v222_digits(tickets).astype(np.int32)
    powers=3**np.arange(15,dtype=np.int32)
    ids=a@powers
    rad=15-int(g)
    size=3**15
    volume=sum(math.comb(15,k)*2**k for k in range(rad+1))
    if len(a)*volume>25_000_000:
        raise MemoryError('Dış hata sayımı kaynak sınırı; ispat yok.')
    covered=np.zeros(size,dtype=bool)
    covered[ids]=True
    for k in range(1,rad+1):
        for pos in combinations(range(15),k):
            pos=np.asarray(pos,dtype=np.intp)
            old=a[:,pos]
            for delta in product((1,2),repeat=k):
                diff=((old+np.asarray(delta))%3-old)@powers[pos]
                covered[ids+diff]=True
    totals=[1]
    for s in template:
        nxt=[0]*(len(totals)+1)
        for i,n in enumerate(totals):
            nxt[i]+=n*len(s); nxt[i+1]+=n*(3-len(s))
        totals=nxt
    hit=np.zeros(16,dtype=np.int64)
    for start in range(0,size,250000):
        ix=np.flatnonzero(covered[start:start+250000])+start
        if not len(ix): continue
        outside=np.zeros(len(ix),dtype=np.int8)
        for i,s in enumerate(template):
            outside+=np.asarray([c not in s for c in '1X2'],dtype=np.int8)[(ix//powers[i])%3]
        hit+=np.bincount(outside,minlength=16)
    return [{'dis_hata':i,'senaryo':int(totals[i]),'kapsanan':int(hit[i]),'kapsama':100*int(hit[i])/totals[i] if totals[i] else None} for i in range(4)]


def v222_rebuild_old(old, archive):
    # Legacy targets were not archived. Reconstruct using saved parameters,
    # not today's result or any changed odds. Mark as reconstructed evidence.
    z=old['ozet']; cfg=old['aktif_ayar']; s=z['g_sablon']; v=z['s_veriler']
    if [int(x['id']) for x in v] != [int(x) for x in archive['secilen_mac_idleri']]:
        raise ValueError('Eski hedef maç sırası farklı.')
    g0=list(z.get('g0_indeksleri') or [])
    df=sorted(old['df'],key=lambda x:int(x['Sıra']))
    if [int(x['ID']) for x in df]!=[int(x['id']) for x in v]:
        raise ValueError('Eski hedef tablo sırası farklı.')
    g1=[i for i,r in enumerate(df) if i not in g0 and r['🌟 G1'] and len(s[i])>1]
    g2=[i for i,r in enumerate(df) if i not in g0 and r['🔥 G2'] and len(s[i])>1]
    ar1=(0,max(1,math.ceil(len(g1)*.65))) if g1 else (0,15)
    ar2=(0,max(2,math.ceil(len(g2)*.80))) if g2 else (0,15)
    pub=None; crowd=float(z.get('v173_crowd_weight',0))
    if crowd:
        hm,bad,hc=tablo_halk_verisi_derle_v191(pd.DataFrame(df))
        if bad or not hc or hc['sha256']!=z.get('v173_public_sha256'):
            raise ValueError('Eski halk verisi özeti eşleşmedi.')
        pub=np.asarray([hm[int(x['id'])]['q'] for x in v],dtype=float)
    lim=tam_otonom_analiz(v,cfg['strateji_modu'],aktif_sablon=s)
    t,*_=vektorel_filtrele(s,v,lim,g1,ar1,g2,ar2,
        log_zarf_aktif=cfg['log_zarf_aktif'],kademe_aktif=cfg['kademe_filtre_aktif'],
        entropi_aktif=cfg['entropi_filtresi'],homojen_aktif=cfg['homojen_bulten'],
        kati_filtre=cfg['kati_filtre_kilidi'],public_prob=pub,crowd_strength=crowd,
        ikramiye_filtre_aktif=cfg['ikramiye_filtre_aktif'],ikramiye_max_fav=cfg['ikramiye_max_fav'],
        ikramiye_min_fav_disi=cfg['ikramiye_min_fav_disi'],ikramiye_min_agir_surp=cfg['ikramiye_min_agir_surp'],
        ikramiye_z_ust_tavan=cfg['ikramiye_z_ust_tavan'],ikramiye_populer_ele_yuzde=cfg['ikramiye_populer_ele_yuzde'],
        g0_indeksleri=g0,g0_max_hata=int(z.get('g0_max_hata',1)))
    rows=v222_rows(t,'eski yeniden oluşturulan hedef')
    if len(rows)!=int(z['filtreli_adet']): raise ValueError('Eski hedef adedi yeniden üretilemedi.')
    return rows


def v222_independent(package, g, archive=None):
    z=package['ozet']; original=package['v22_denetim']; minimum=package['v22_minimum']
    t=v222_rows(z['v22_hedef_satirlari'],'hedef'); a=v222_rows(package['garanti'],'nihai')
    template=z['g_sablon']; raw=v222_raw(template); rawset=set(raw)
    if not set(t)<=rawset or not set(a)<=rawset or not set(a)<=set(t):
        raise ValueError('Hedef/aday/kolon üyeliği tutarsız.')
    digest=v222_sha(t); g=int(g)
    if digest!=original['hedef_sha256'] or digest!=minimum['hedef_sha256']:
        raise ValueError('Hedef SHA-256 farklı.')
    best=v222_best(a,t); hb=v222_best(a,raw)
    tc=v222_counts(best); rc=v222_counts(hb)
    stages={}
    for name,rows in [('ilk',z['v221_ilk_kolonlar']),('temel',z['v221_temel_kolonlar']),('nihai',a)]:
        rows=v222_rows(rows,name); h=v222_best(rows,t); stage=original['v221_asamalar'][name]
        if not set(rows)<=set(t) or stage['sha256']!=v222_sha(rows) or stage['kolon']!=len(rows) or not np.all(h>=g):
            raise ValueError(f'{name} aşaması bağımsız doğrulamayı geçemedi.')
        stages[name]={'columns':len(rows),'sha256':v222_sha(rows),'covered':int(np.sum(h>=g)),'target_sha256':digest}
    fixed=[i+1 for i in range(15) if len({row[i] for row in a})==1]
    hidden=[i for i in fixed if len(template[i-1])>1]
    if len(fixed)>V22_BANKO_TAVAN[g] or fixed!=original['bankolar'] or hidden!=original['gizli_banko']:
        raise ValueError('Bağımsız banko denetimi başarısız.')
    probs=[]
    for i in fixed:
        v=z['s_veriler'][i-1]; probs.append(float(v[a[0][i-1]])/sum(float(v[k]) for k in '1X2'))
    risk=100*(1-math.prod(probs))
    if tc[str(g)]!=len(t) or len(t)!=original['hedef_adet'] or len(raw)!=original['ham_adet'] or int(hb.min())!=original['ham_min_isabet'] or abs(100*rc[str(g)]/len(raw)-original['ham_kapsama'])>1e-8 or abs(risk-original['banko_riski'])>1e-8:
        raise ValueError('Kapsama/risk iddiası bağımsız sayımla eşleşmedi.')
    external=v222_external(a,template,g)
    expected=original.get('dis_hata_denetimi') or []
    if expected and any((x['senaryo'],x['kapsanan'])!=(y['senaryo'],y['kapsanan']) for x,y in zip(external,expected)):
        raise ValueError('Dış hata sayımı uyuşmuyor.')
    if external[0]['kapsanan']!=rc[str(g)]: raise ValueError('İki bağımsız sayım uyuşmuyor.')
    # A separately computed conservative bound for the *same* candidate set.
    # No solver status is promoted to an independent optimality certificate.
    lower=None; max_cover=None
    if len(t)**2<=20_000_000:
        td=v222_digits(t); max_cover=0
        for j in range(0,len(td),128):
            hit=(td[:,None,:]==td[None,j:j+128,:]).sum(axis=2)>=g
            max_cover=max(max_cover,int(hit.sum(axis=0).max()))
        lower=math.ceil(len(t)/max_cover)
    base=stages['temel']['columns']
    result={'status':'PASS_INDEPENDENT_EXACT_COUNTS','target_sha256':digest,'candidate_sha256':digest,
        'candidate_scope':'Adaylar = filtreli hedef; daha geniş aday evreni incelenmedi.',
        'target_count':len(t),'raw_count':len(raw),'target_12_15_counts':tc,'raw_12_15_counts':rc,
        'raw_min_hits':int(hb.min()),'bankos':fixed,'hidden_bankos':hidden,'banko_risk_independence_model_pct':risk,
        'external':external,'stages':stages,'lower_bound_independent':lower,'max_cover_per_candidate':max_cover,
        'base_upper_bound':base,'minimum_independently_proved':lower==base if lower is not None else False,
        'original_minimum_solver_claim':bool(minimum.get('optimal',False)),
        'legacy_comparison':{'status':'NO_LEGACY_TARGET'}}
    if archive is not None:
        old=(archive.get('v20_otopilot_paketler') or {}).get(str(g))
        if old:
            try:
                saved=old['ozet'].get('v22_hedef_satirlari')
                ot=v222_rows(saved) if saved else v222_rebuild_old(old,archive)
                oa=v222_rows(old['garanti']); ob=v222_best(oa,ot)
                old_same_ids=[int(i) for i in old['ozet']['mac_ids']]==[int(i) for i in z['mac_ids']]
                same=old_same_ids and set(ot)==set(t)
                result['legacy_comparison']={'status':'MATCH' if same else 'DIFFERENT_TARGET',
                    'evidence':'ARCHIVED_TARGET_ROWS' if saved else 'RECONSTRUCTED_LEGACY_TARGET_NOT_ORIGINAL_CERTIFICATE',
                    'old_target_sha256':v222_sha(ot),'old_target_count':len(ot),'old_target_covered':int(np.sum(ob>=g)),
                    'same_target':same,'old_columns':len(oa),'new_columns':len(a),
                    'same_target_cost_comparison_valid':same and bool(np.all(ob>=g))}
            except (ValueError,KeyError,TypeError,MemoryError) as e:
                result['legacy_comparison']={'status':'NOT_VERIFIED','reason':str(e)}
    return result


def v222_create_record(mac, predictions, package, g, budget, price, now=None):
    # Manual, local analysis record. Hash integrity is NOT trusted timestamping.
    supplied_now=now is not None
    now=v17_utc(now if supplied_now else datetime.now(timezone.utc))
    errors=v221_snapshot_issues(mac,predictions,now.isoformat())
    if errors: raise ValueError('; '.join(errors))
    z=package['ozet']; ids=[int(m['id']) for m in mac]
    if ids!=[int(i) for i in z['mac_ids']]: raise ValueError('Paket/maç sırası farklı.')
    if any([float(v[k]) for k in '1X2']!=[float(w[k]) for k in '1X2'] for v,w in zip(predictions,z['s_veriler'])):
        raise ValueError('Paket ve maç öncesi olasılıklar farklı.')
    rows=v222_rows(package['garanti'])
    cost=Decimal(len(rows))*Decimal(str(price))
    if cost>Decimal(str(budget)): raise ValueError('Bütçe aşıldı.')
    audit=v222_independent(package,g)
    if not supplied_now:
        now=v17_utc(datetime.now(timezone.utc))
        errors=v221_snapshot_issues(mac,predictions,now.isoformat())
        if errors: raise ValueError('; '.join(errors))
    payload={'version':'22.2','scope':'PREMATCH_ANALYSIS_RECORD_ONLY','recorded_at_utc':now.isoformat(),
        'real_money_approved':False,'timestamp_authentication':'LOCAL_CLOCK_NOT_INDEPENDENTLY_AUTHENTICATED',
        'matches':[{k:m[k] for k in ('id','ev','dep','tarih','saat')} for m in mac],
        'predictions':[{k:v[k] for k in ('id','1','X','2','source_fetched_at','snapshot_utc')} for v in predictions],
        'target':int(g),'budget_tl':float(budget),'price_tl':float(price),'cost_tl':float(cost),
        'columns':rows,'columns_sha256':v222_sha(rows),'audit':audit}
    return {'payload':payload,'payload_sha256':v222_payload_sha(payload)}


def v222_score_record(record, outcome, now=None):
    p=record['payload']
    if p.get('scope')!='PREMATCH_ANALYSIS_RECORD_ONLY' or v222_payload_sha(p)!=record.get('payload_sha256'):
        raise ValueError('Kayıt özeti veya türü geçersiz.')
    errors=v221_snapshot_issues(p['matches'],p['predictions'],p['recorded_at_utc'])
    if errors: raise ValueError('; '.join(errors))
    last=max(v17_utc(f"{m['tarih']}T{m['saat']}:00+03:00") for m in p['matches'])
    if v17_utc(now if now is not None else datetime.now(timezone.utc))<=last:
        raise ValueError('Tüm maçların başlangıç zamanı geçmeden sonuç değerlendirilmez.')
    a=v222_rows(p['columns']); o=v222_rows([outcome],'sonuç')[0]
    if v222_sha(a)!=p['columns_sha256']: raise ValueError('Kolon özeti farklı.')
    hits=[sum(x==y for x,y in zip(row,o)) for row in a]
    # A proper score for the stored probabilities, independent of the columns.
    losses=[]; brier=[]
    for v,y in zip(p['predictions'],o):
        q=np.asarray([float(v[k]) for k in '1X2']); q/=q.sum(); idx='1X2'.index(y)
        losses.append(-math.log(q[idx])); brier.append(float(np.sum((q-np.eye(3)[idx])**2)))
    return {'scope':'RETROSPECTIVE_USER_ENTERED_RESULTS_ONLY','record_sha256':record['payload_sha256'],
        'results':o,'real_money_approved':False,'results_verified':False,'timestamp_authenticated':False,
        'columns':len(a),'best_hits':max(hits),'mean_hits':float(np.mean(hits)),
        'hit_histogram':{str(i):hits.count(i) for i in range(16)},'mean_log_loss':float(np.mean(losses)),
        'mean_multiclass_brier':float(np.mean(brier))}


def v221_replay_report(d, raw_sha, boost=False):
    mac, v, opts = v221_replay_input(d)
    budget, price = opts["v221_budget"], opts["v221_unit_price"]
    cap = int(Decimal(str(budget)) // Decimal(str(price)))
    if cap < 1: raise ValueError("Arşiv bütçesi bir kolon için yetersiz.")
    # Saved final analysis already contains any manual odds adjustments. Never reapply them.
    df = pd.DataFrame([{"ID":int(x["id"]), "Sıra":i+1, "Halk 1 (%)":x.get("h1"), "Halk X (%)":x.get("hX"), "Halk 2 (%)":x.get("h2")} for i,x in enumerate(v)])
    hm, bad, hc = tablo_halk_verisi_derle_v191(df) if d.get("v20_otopilot_halk_raw") else ({}, [], None)
    if bad: raise ValueError("Arşiv halk yüzdeleri geçersiz: " + ", ".join(bad))
    locks = kilit_coz_detayli_v213(d.get("v21_mac_kilitleri_map") or {}, mac, veriler=v, halk_map=hm, kilit_kalkani_aktif=opts["v213_oto_kilit_kalkan_toggle"], hedef_kolon=cap)
    report = {"version":"22.2", "scope":"HISTORICAL_ANALYSIS_ONLY", "real_money_approved":False, "analysis_package_eligible":False, "archive_sha256":raw_sha, "saved_at_utc":d["kayit_zamani_utc"], "budget_tl":budget, "unit_price_tl":price, "column_limit":cap, "boost":bool(boost), "source_timing":"ARCHIVE_PRE_KICKOFF_TIMESTAMPS_CONSISTENT_NOT_AUTHENTICATED", "A03_live":"BLOCKED_HISTORICAL_MODE", "A04_archive":"PASS_TIMESTAMP_CONSISTENCY_ONLY", "packages":{}, "unavailable":[], "notes":["Sonuçlar optimizasyona verilmedi; API çağrısı yok.", "Tarihsel yeniden hesaplama; maç öncesi üretilmiş yeni tahmin değildir.", "Hedefler farklıysa maliyet kıyası aynı kapsam anlamına gelmez."]}
    try:
        r = v20_otopilot_calistir(v, cap, opts["v20_otopilot_tarz"], halk_map=hm, halk_ctx=hc, kolon_fiyati=price, kilitli_secimler=locks["kilitli_secimler"], g0_aktif=opts["v21_oto_g0_toggle"], butce_yukselt_aktif=bool(boost), zorunlu_g0_ids=locks["zorunlu_g0_ids"])
    except RuntimeError as e:
        if not str(e).startswith("Bu bütçe ve kesin banko"):
            raise
        report["unavailable"] = [14,13,12]; report["search_note"] = str(e); report["unavailable_reason"] = "SEARCH_NO_FEASIBLE_CANDIDATE_FOUND_NOT_INFEASIBILITY_PROOF"; return report
    for g,p in r["paketler"].items():
        a = np.asarray(p["garanti"])
        audit = p["v22_denetim"]
        base = p["ozet"]["v221_temel_kolonlar"]
        target = np.array([list(x) for x in p["ozet"]["v22_hedef_satirlari"]])
        base_a = np.array([list(x) for x in base])
        if len(a)>cap or len(np.unique(a,axis=0))!=len(a) or audit["gercek_banko"]>V22_BANKO_TAVAN[g] or not np.all(_en_yakin_isabet(a,target)>=g) or not np.all(_en_yakin_isabet(base_a,target)>=g):
            raise ValueError("Tarihsel bağımsız kontrol başarısız.")
        report["packages"][str(g)] = {"columns":len(a),"cost_tl":float(Decimal(len(a))*Decimal(str(price))),"base_columns":len(base),"added_columns":len(a)-len(base),"audit":audit,"minimum":p["v22_minimum"],"old_columns":len((d.get("v20_otopilot_paketler") or {}).get(str(g),{}).get("garanti",[]))}
    report["unavailable"] = [g for g in (14,13,12) if str(g) not in report["packages"]]
    report["unavailable_reason"] = "SEARCH_NO_FEASIBLE_CANDIDATE_FOUND_NOT_INFEASIBILITY_PROOF"
    for g,p in r["paketler"].items():
        try:
            report["packages"][str(g)]["independent_audit"] = v222_independent(p,g,d)
        except (ValueError, MemoryError, KeyError, TypeError) as e:
            report["packages"][str(g)]["independent_audit"] = {"status":"NOT_VERIFIED","reason":str(e)}
    return report


# ==============================================================================
# v23.0 — FOOTBALL PERFORMANCE RESEARCH (shadow / analysis only)
# v22.2 production, mathematical coverage, budget and historical schemas unchanged.
# ==============================================================================
import time as _v23_time

V23_BASE = 'https://v3.football.api-sports.io/'
V23_KEYS = {
    'expectedgoals':'xg','xg':'xg','shotsongoal':'sot','totalshots':'shots',
    'shotsinsidebox':'insidebox','ballpossession':'possession','passes':'passes',
    'passesaccurate':'accurate_passes','totalpasses':'passes','passpercentage':'pass_pct',
    'passespercent':'pass_pct','cornerkicks':'corners','goalkeepersaves':'saves',
    'bigchances':'big_chances','bigchancescreated':'big_chances',
    'touchesinoppositionbox':'box_touches','nonpenaltyexpectedgoals':'npxg',
    'npxg':'npxg','postshotexpectedgoals':'psxg','psxg':'psxg',
    'ppda':'ppda','oppda':'oppda','fieldtilt':'field_tilt',
    'setpieceexpectedgoals':'setpiece_xg',
}


def v23_num(x):
    try:
        v=float(str(x).strip().replace('%',''))
        return v if math.isfinite(v) and v>=0 else None
    except (ValueError,TypeError):
        return None


def v23_stats(row):
    result={}
    for field in row.get('statistics') or []:
        raw=str(field.get('type','')).lower()
        key=re.sub(r'[^a-z0-9]','',raw)
        if raw.strip()=='passes %': key='passespercent'
        name=V23_KEYS.get(key)
        v=v23_num(field.get('value'))
        if name and v is not None:
            if name in ('possession','pass_pct','field_tilt') and v>100: continue
            if name in ('xg','npxg','psxg','setpiece_xg') and v>20: continue
            result[name]=v
    if "pass_pct" not in result and result.get("passes",0)>0 and 0<=result.get("accurate_passes",-1)<=result["passes"]:
        result["pass_pct"]=100*result["accurate_passes"]/result["passes"]
    return result


def v23_prob(lh,la):
    # Independent Poisson score matrix. Not a calibrated Dixon-Coles model.
    def pmf(l):
        p=[math.exp(-l)]
        for k in range(1,25): p.append(p[-1]*l/k)
        return np.asarray(p)
    if not all(math.isfinite(x) and 0<x<=8 for x in (lh,la)): raise ValueError('Lambda geçersiz')
    m=np.outer(pmf(lh),pmf(la));m/=m.sum()
    return np.array([np.tril(m,-1).sum(),np.trace(m),np.triu(m,1).sum()])


def v23_stamp(item):
    return pd.to_datetime(item['fixture']['date'],utc=True)


@st.cache_data(ttl=1800,show_spinner=False,max_entries=3500)
def _v23_cached(key,endpoint,params):
    # Only actual network requests are paced. Exceptions are not cached.
    _v23_time.sleep(.35)
    r=requests.get(V23_BASE+endpoint,params=dict(params),headers={'x-apisports-key':key},timeout=15)
    r.raise_for_status(); payload=r.json()
    if payload.get('errors'): raise RuntimeError('API yanıtında hata: '+str(payload['errors'])[:200])
    if not isinstance(payload.get('response'),list): raise ValueError('API response listesi bulunamadı')
    return payload['response'],r.headers.get('x-ratelimit-requests-remaining'),datetime.now(timezone.utc).isoformat()


class V23Client:
    def __init__(self,key,limit=600):
        self.key=key;self.limit=limit;self.calls=0;self.remaining=None;self.memo={};self.errors=[];self.stopped=False;self.timestamps={}
    def get(self,endpoint,**params):
        k=(endpoint,tuple(sorted(params.items())))
        if k in self.memo: return self.memo[k]
        if self.stopped or self.calls>=self.limit: return None
        self.calls+=1
        try:
            data,remaining,stamp=_v23_cached(self.key,*k)
            if remaining is not None:
                self.remaining=int(remaining)
                if self.remaining<=100: self.stopped=True
            self.memo[k]=data;self.timestamps[k]=stamp
            return data
        except Exception as exc:
            self.errors.append(f'{endpoint}: {type(exc).__name__} / {str(exc)[:180]}')
            if isinstance(exc,requests.HTTPError) and exc.response is not None and exc.response.status_code in (401,403,429): self.stopped=True
            if len(self.errors)>=15: self.stopped=True
            self.memo[k]=None
            return None


def v23_team_side(item,team):
    for side,other in [('home','away'),('away','home')]:
        if item['teams'][side]['id']==team: return side,other
    raise ValueError('Takım fikstürde yok')


def v23_history_row(item,team,stats,events):
    side,other=v23_team_side(item,team); opp=item['teams'][other]['id']
    # Finished regular-time games only; no penalty shoot-outs or extra time.
    hg=v23_num(item['goals'][side]);ag=v23_num(item['goals'][other])
    if hg is None or ag is None or hg%1 or ag%1: raise ValueError('Skor yok')
    byid={x.get('team',{}).get('id'):v23_stats(x) for x in (stats or [])}
    own=byid.get(team,{});against=byid.get(opp,{})
    r={'id':int(item['fixture']['id']),'date':v23_stamp(item).isoformat(),'venue':side,'gf':hg,'ga':ag,
       'points':3 if hg>ag else 1 if hg==ag else 0,**own}
    for k in ('xg','npxg','psxg','big_chances','setpiece_xg','sot','shots','insidebox'):
        if k in against:r[k+'_against']=against[k]
    if 'xg' in own and 'xg' in against:
        p=v23_prob(max(.01,min(8,own['xg'])),max(.01,min(8,against['xg'])))
        r['xpts_poisson']=float(3*p[0]+p[1]);r['goals_minus_xg']=hg-own['xg']
    if 'psxg' in against:r['psxg_minus_ga']=against['psxg']-ag
    # Use only reconciled goal events; absent or incomplete events are NOT zero.
    valid=[]
    if isinstance(events,list):
        for e in events:
            if e.get('type')!='Goal' or str(e.get('detail','')).lower() in ('missed penalty','penalty missed'):continue
            tid=e.get('team',{}).get('id');minute=v23_num(e.get('time',{}).get('elapsed'))
            extra=v23_num(e.get('time',{}).get('extra')) or 0
            if tid in (team,opp) and minute is not None:valid.append((minute,extra,tid))
        valid.sort(key=lambda e:(e[0],e[1]))
        if sum(x[2]==team for x in valid)==hg and sum(x[2]==opp for x in valid)==ag:
            r['events_verified']=True;r['first_goal']=None if not valid else int(valid[0][2]==team)
            if valid and valid[0][2]==team:r['points_after_first_for']=r['points']
            if valid and valid[0][2]==opp:r['points_after_first_against']=r['points']
            r['early_goals']=sum(x[2]==team and x[0]<=15 for x in valid)
            r['late_goals']=sum(x[2]==team and x[0]>=75 for x in valid)
    return r


def v23_summary(rows):
    if not rows:return {'n':0,'mean':{},'counts':{},'home_n':0,'away_n':0,'venue_means':{},'venue_counts':{}}
    skip={'id','date','venue','events_verified','opponent_id'};keys=sorted(set().union(*(set(r) for r in rows))-skip)
    def group(rs):
        means={};counts={}
        for k in keys:
            values=[float(r[k]) for r in rs if r.get(k) is not None]
            if values: means[k]=float(np.mean(values));counts[k]=len(values)
        return means,counts
    means,counts=group(rows);ven={};vc={}
    for side in ('home','away'):ven[side],vc[side]=group([r for r in rows if r['venue']==side])
    return {'n':len(rows),'mean':means,'counts':counts,'home_n':sum(r['venue']=='home' for r in rows),
            'away_n':sum(r['venue']=='away' for r in rows),'venue_means':ven,'venue_counts':vc}


def v23_model(home,away):
    # Predeclared exploratory rule; no fitted coefficients, no payout advice.
    # At least 5 regular-time matches each; xG only when paired xG coverage >=5 each.
    if min(len(home),len(away))<5:return None
    xrows=lambda rs:[r for r in rs if 'xg' in r and 'xg_against' in r]
    hx,ax=xrows(home),xrows(away)
    use_xg=min(len(hx),len(ax))>=5
    h,a=(hx,ax) if use_xg else (home,away)
    forkey,againstkey=('xg','xg_against') if use_xg else ('gf','ga')
    def estimate(rs,key,venue):
        # Recent form half-life 4 matches; venue upweight; 2 pseudo-games of shrinkage
        # toward the pooled observed rate (not a fake per-match statistic).
        weights=np.array([2**(-i/4)*(1.5 if r['venue']==venue else 1.) for i,r in enumerate(rs)])
        vals=np.array([r[key] for r in rs]);return float(weights@vals),float(weights.sum())
    prior=float(np.mean([r[k] for r in h+a for k in (forkey,againstkey)]))
    def avg(rs,k,venue):
        s,w=estimate(rs,k,venue);return (s+2*prior)/(w+2)
    lh=max(.05,min(6.,(avg(h,forkey,'home')+avg(a,againstkey,'away'))/2))
    la=max(.05,min(6.,(avg(a,forkey,'away')+avg(h,againstkey,'home'))/2))
    return {'method':'xG Poisson (deneysel)' if use_xg else 'Skor Poisson (deneysel; xG yetersiz)',
            'lambda_home':lh,'lambda_away':la,'p':(v23_prob(lh,la)*100).tolist(),'n_home':len(h),'n_away':len(a)}


def v23_collect(matches,key):
    now=pd.Timestamp.now(tz='UTC');client=V23Client(key);progress=st.progress(0,text='v23: fikstürler doğrulanıyor')
    try:
        ids=[int(m['id']) for m in matches]
        if len(ids)!=15 or len(set(ids))!=15: raise ValueError('15 farklı maç seçilmelidir.')
        current=client.get('fixtures',ids='-'.join(map(str,ids))) or []
        byid={int(f['fixture']['id']):f for f in current}
        if set(byid)!=set(ids):raise ValueError('API 15 fikstürün tamamını doğrulamadı.')
        for m in matches:
            f=byid[int(m['id'])];kick=v23_stamp(f)
            if f['fixture']['status']['short']!='NS' or kick<=now+pd.Timedelta(minutes=30):raise ValueError('Maç başladı veya 30 dakikadan az kaldı; maç öncesi kayıt yapılamaz.')
            if f['teams']['home']['name']!=m['ev'] or f['teams']['away']['name']!=m['dep']:raise ValueError('Takım eşleşmesi uyuşmuyor.')
            if kick.tz_convert('Europe/Istanbul').strftime('%Y-%m-%d %H:%M')!=f"{m['tarih']} {m['saat']}":raise ValueError('Fikstür saati uyuşmuyor; bülteni yenileyin.')
        team_hist={}; detail_ids=set();coverage={}
        for f in current:
            lig=f['league'];lk=(lig['id'],lig['season'])
            if lk not in coverage:
                cov=client.get('leagues',id=lk[0],season=lk[1])
                coverage[lk]=next((s.get('coverage') for l in (cov or []) for s in l.get('seasons',[]) if s.get('year')==lk[1]),None)
            for side in ('home','away'):
                tid=f['teams'][side]['id']
                if tid in team_hist:continue
                hist=client.get('fixtures',team=tid,last=12,status='FT') or []
                clean={}
                for item in hist:
                    try:
                        if item['fixture']['status']['short']=='FT' and v23_stamp(item)<now-pd.Timedelta(hours=6):
                            v23_team_side(item,tid);clean[int(item['fixture']['id'])]=item
                    except (KeyError,TypeError,ValueError):continue
                team_hist[tid]=sorted(clean.values(),key=v23_stamp,reverse=True)[:8]
                detail_ids.update(int(x['fixture']['id']) for x in team_hist[tid])
        detail={};dids=sorted(detail_ids)
        for offset in range(0,len(dids),20):
            batch=client.get('fixtures',ids='-'.join(map(str,dids[offset:offset+20]))) or []
            detail.update({int(x['fixture']['id']):x for x in batch})
        rows_by_team={}
        for i,(tid,hist) in enumerate(team_hist.items()):
            rows=[]
            for orig in hist:
                fid=int(orig['fixture']['id']);d=detail.get(fid,orig)
                if d.get('fixture',{}).get('status',{}).get('short')!='FT':continue
                stats=d.get('statistics') or client.get('fixtures/statistics',fixture=fid)
                ev=d.get('events') or client.get('fixtures/events',fixture=fid)
                try:rows.append(v23_history_row(orig,tid,stats,ev))
                except (KeyError,TypeError,ValueError):continue
            rows_by_team[tid]=rows
            progress.progress(.15+.55*(i+1)/len(team_hist),text=f'v23: takım geçmişi {i+1}/{len(team_hist)}')
        results=[]
        for i,m in enumerate(matches):
            f=byid[int(m['id'])];fid=int(m['id']);ht=f['teams']['home']['id'];at=f['teams']['away']['id'];kick=v23_stamp(f)
            h=rows_by_team[ht];a=rows_by_team[at];model=v23_model(h,a)
            # Direct market reference, independent from manual odds and the production state.
            odds=client.get('odds',fixture=fid) or []; triples=[]; seen=set()
            for o in odds:
                for bureau in o.get('bookmakers',[]):
                    bid=bureau.get('id')
                    if bid is None or bid in seen:continue
                    for bet in bureau.get('bets',[]):
                        if bet.get('id')!=1 and bet.get('name')!='Match Winner':continue
                        vals={x.get('value'):v23_num(x.get('odd')) for x in bet.get('values',[])}
                        p=[vals.get(k) for k in ('Home','Draw','Away')]
                        if all(x is not None and x>1 for x in p):
                            triples.append(marj_arindir(*p));seen.add(bid)
                        break
                    if len(triples)>=10:break
                if len(triples)>=10:break
            market=None
            if triples:
                p=np.median(triples,axis=0);market=(100*p/p.sum()).tolist()
            inj=client.get('injuries',fixture=fid)
            injuries=None if inj is None else [{'team':x.get('team',{}).get('name'),'player':x.get('player',{}).get('name'),'type':x.get('player',{}).get('type'),'reason':x.get('player',{}).get('reason')} for x in inj]
            lineups=client.get('fixtures/lineups',fixture=fid)
            formations=None if lineups is None else [{'team':x.get('team',{}).get('name'),'formation':x.get('formation')} for x in lineups]
            lk=(f['league']['id'],f['league']['season']);stand=client.get('standings',league=lk[0],season=lk[1]); ranks={}
            for item in stand or []:
                for group in item.get('league',{}).get('standings',[]):
                    for r in group:
                        tid=r.get('team',{}).get('id')
                        if tid in (ht,at):ranks[str(tid)]={'rank':r.get('rank'),'points':r.get('points'),'description':r.get('description'),'group':r.get('group')}
            def rest(tid):
                hist=team_hist[tid]
                return None if not hist else (kick-v23_stamp(hist[0])).total_seconds()/86400
            # Experimental fixed blend only for comparison; not calibrated or passed to v22.2.
            hybrid=None if market is None or model is None else (.8*np.array(market)+.2*np.array(model['p'])).tolist()
            results.append({'match_id':fid,'match':m['karsilasma'],'league':str(m.get('lig','')),'kickoff_utc':kick.isoformat(),
                'home_id':ht,'away_id':at,'home':v23_summary(h),'away':v23_summary(a),'home_history':h,'away_history':a,
                'model':model,'market':market,'hybrid_test':hybrid,'bookmakers':len(triples),'injuries':injuries,'formations':formations,
                'standings_context':ranks,'home_rest_kickoff_days':rest(ht),'away_rest_kickoff_days':rest(at),'coverage_declared':coverage[lk]})
            progress.progress(.7+.3*(i+1)/15,text=f'v23: karşılaştırma {i+1}/15')
        saved=pd.Timestamp.now(tz='UTC')
        if any(saved>=pd.Timestamp(r['kickoff_utc'])-pd.Timedelta(minutes=30) for r in results):raise ValueError('Analiz tamamlandığında 30 dakika güvenlik aralığı kalmadı; kayıt oluşturulmadı.')
        return {'version':'23.0-shadow','snapshot_utc':saved.isoformat(),'started_utc':now.isoformat(),'records':results,
                'request_upper_bound':client.calls,'reported_remaining':client.remaining,'api_errors':client.errors,'request_stopped':client.stopped,
                'status':'RESEARCH_ONLY_NOT_CALIBRATED','market_source':'API odds, max 10 distinct bookmakers, no sharp-book verification'}
    finally:progress.empty()


def v23_score_snapshot(snapshot,outcomes,now=None):
    now=pd.Timestamp.now(tz='UTC') if now is None else pd.Timestamp(now)
    if snapshot.get('version')!='23.0-shadow':raise ValueError('v23 araştırma kaydı gerekli.')
    records=snapshot['records'];stamp=pd.to_datetime(snapshot['snapshot_utc'],utc=True)
    if len(records)!=15 or len({int(r['match_id']) for r in records})!=15:raise ValueError('15 benzersiz kayıt gerekli.')
    if not {'match_id','result'}<=set(outcomes):raise ValueError('CSV: match_id,result alanları gerekli.')
    if outcomes['match_id'].duplicated().any():raise ValueError('Mükerrer maç sonucu.')
    labels={int(r.match_id):str(r.result).strip().upper().replace('0','X') for r in outcomes.itertuples()}
    if set(labels)!={int(r['match_id']) for r in records} or not set(labels.values())<={'1','X','2'}:raise ValueError('15 maçın tamamı ve 1/X/2 sonuçları gerekli.')
    pairs=[]
    for r in records:
        kick=pd.to_datetime(r['kickoff_utc'],utc=True)
        if stamp>=kick-pd.Timedelta(minutes=30) or now<kick+pd.Timedelta(hours=3):raise ValueError('Kayıt zamanı veya maç bitiş aralığı geçersiz.')
        if r.get('market') is not None and r.get('model') and r.get('hybrid_test') is not None:pairs.append(r)
    if not pairs:raise ValueError('Ortak piyasa/model örneklemi yok.')
    y=np.array([{'1':0,'X':1,'2':2}[labels[int(r['match_id'])]] for r in pairs]);rows=[]
    for name,extract in [('Piyasa',lambda r:r['market']),('Bağımsız',lambda r:r['model']['p']),('Deneysel hibrit',lambda r:r['hybrid_test'])]:
        p=np.array([extract(r) for r in pairs],float)
        if p.shape!=(len(pairs),3) or not np.isfinite(p).all() or (p<0).any() or not np.allclose(p.sum(1),100,atol=.1):raise ValueError('Olasılıklar geçersiz.')
        rows.append({'model':name,**v172_metrics(p,y)})
    return rows


def v23_panel(api_key):
    st.subheader('v23.0 — Futbol Performans Laboratuvarı')
    st.info('Araştırma / gölge mod: v22.2 üretim olasılıkları, bankolar ve kolonlar değişmez. Deneysel model kalibre edilmemiştir.')
    st.caption('Son 8 bitmiş normal süre maçı; xG varsa bağımsız Poisson, yoksa geçmiş skor modeli. Kadro, taktik ve maç senaryosu ölçümleri ayrı teşhis verileridir; henüz tahmine katılmaz.')
    matches=st.session_state.secilen_15_mac
    if st.button('15 maçın performans verilerini getir',key='v23_run',disabled=not api_key or len(matches)!=15):
        st.session_state.pop('v23_snapshot',None)
        try:st.session_state['v23_snapshot']=v23_collect(matches,api_key)
        except Exception as e:st.error(f'v23 analiz durdu: {e}')
    snapshot=st.session_state.get('v23_snapshot')
    if snapshot:
        records=snapshot['records']
        if [int(m['id']) for m in matches]!=[int(r['match_id']) for r in records]:st.warning('Bu kayıt önceki bültene ait; yeni bülten için analizi yeniden çalıştırın.')
        st.caption(f"Kayıt: {snapshot['snapshot_utc']} • Sorgu üst sınır sayacı: {snapshot['request_upper_bound']} • Son bildirilen kota: {snapshot['reported_remaining']}")
        if snapshot['request_stopped'] or snapshot['api_errors']:st.warning('Bazı kaynaklar eksik veya kota koruması etkin; eksik değerler doldurulmadı.')
        def fmt(p):return '—' if p is None else ' / '.join(f'{x:.1f}' for x in p)
        overview=[]
        for r in records:
            h,a=r['home'],r['away'];m=r['model']
            overview.append({'Maç':r['match'],'Geçmiş E/D':f"{h['n']}/{a['n']}",'xG E/D':f"{h['counts'].get('xg',0)}/{a['counts'].get('xg',0)}",'Piyasa 1/X/2':fmt(r['market']),'Bağımsız 1/X/2':fmt(m['p'] if m else None),'Deneysel hibrit':fmt(r['hybrid_test']),'Model':m['method'] if m else 'Yetersiz veri'})
        st.dataframe(pd.DataFrame(overview),hide_index=True,use_container_width=True)
        st.download_button('Maç öncesi araştırma kaydını indir (JSON)',json.dumps(snapshot,ensure_ascii=False,indent=2,allow_nan=False).encode(),'SPOR_TOTO_V23_PERFORMANS_KAYDI.json','application/json',key='v23_download')
        st.download_button('Sonuç giriş şablonu (CSV)',pd.DataFrame([{'match_id':r['match_id'],'result':''} for r in records]).to_csv(index=False).encode(),'V23_SONUCLAR.csv','text/csv',key='v23_outcomes')
        with st.expander('Takım metrikleri ve veri kapsamı',expanded=False):
            for r in records:
                st.markdown('**'+r['match']+'**')
                h,a=r['home'],r['away'];keys=sorted(set(h['mean'])|set(a['mean']))
                st.dataframe(pd.DataFrame([{'Metrik':k,'Ev ort.':h['mean'].get(k),'Ev n':h['counts'].get(k,0),'Dep ort.':a['mean'].get(k),'Dep n':a['counts'].get(k,0),'Ev kendi saha':h['venue_means'].get('home',{}).get(k),'Dep deplasman':a['venue_means'].get('away',{}).get(k)} for k in keys]),hide_index=True,use_container_width=True)
                st.write({'Kadro eksikleri (API kaydı; boş liste kesin eksiksiz demek değildir)':r['injuries'],'Diziliş (varsa)':r['formations'],'Puan tablosu':r['standings_context'],'Başlama saatleri arası gün E/D':[r['home_rest_kickoff_days'],r['away_rest_kickoff_days']],'Beyan edilen lig kapsamı':r['coverage_declared']})
        with st.expander('API hata günlüğü'):st.write(snapshot['api_errors'])
    st.markdown('#### Maç sonrası aynı örneklemde bağımsız karşılaştırma')
    rec=st.file_uploader('Önceden kaydedilmiş v23 JSON',type=['json'],key='v23_eval_rec')
    out=st.file_uploader('Tamamlanmış maçlar için sonuç CSV (match_id,result)',type=['csv'],key='v23_eval_out')
    if st.button('Brier / Log Loss / isabet karşılaştır',key='v23_eval',disabled=not(rec and out)):
        try:
            scores=v23_score_snapshot(json.loads(rec.getvalue()),pd.read_csv(out,dtype={'result':str}))
            st.dataframe(pd.DataFrame(scores),hide_index=True,use_container_width=True)
            st.caption('Yalnız ortak örneklem. Brier ve Log Loss düşük, isabet yüksek olduğunda daha iyi. Kullanıcının sağladığı sonuç ve kayıt zamanı bağımsız olarak doğrulanmış değildir; tek bülten kalibrasyon için yetersizdir.')
        except Exception as e:st.error(f'Değerlendirme durdu: {e}')


# v23.1 — Separate, read-only API coverage audit. No predictions or production state writes.
def v231_data_audit(ids, key):
    ids = [int(x) for x in ids]
    if len(ids) != 15 or len(set(ids)) != 15 or min(ids) <= 0:
        raise ValueError('15 farklı geçerli fikstür kimliği gerekli.')
    started = pd.Timestamp.now(tz='UTC')
    client = V23Client(key)
    progress = st.progress(0, text='Veri denetimi: fikstürler doğrulanıyor')
    try:
        current = client.get('fixtures', ids='-'.join(map(str, ids))) or []
        byid = {int(f['fixture']['id']): f for f in current}
        if set(byid) != set(ids):
            raise ValueError('API 15 fikstürün tamamını doğrulamadı. ' + '; '.join(client.errors[:3]))
        # Exclude every selected bulletin fixture. No history after earliest kickoff.
        cutoff = min(started, min(v23_stamp(f) for f in current)) - pd.Timedelta(hours=6)
        histories, coverage, details = {}, {}, {}
        for f in current:
            league = f['league']; lk = (league['id'], league['season'])
            if lk not in coverage:
                cov = client.get('leagues', id=lk[0], season=lk[1])
                coverage[lk] = next((s.get('coverage') for l in (cov or []) for s in l.get('seasons', []) if s.get('year') == lk[1]), None)
            for side in ('home', 'away'):
                tid = f['teams'][side]['id']
                if tid in histories: continue
                hist = client.get('fixtures', team=tid, last=12, status='FT')
                clean = {}
                for item in hist or []:
                    try:
                        fid = int(item['fixture']['id'])
                        if fid not in ids and item['fixture']['status']['short'] == 'FT' and v23_stamp(item) < cutoff:
                            v23_team_side(item, tid); clean[fid] = item
                    except (KeyError, TypeError, ValueError): continue
                histories[tid] = (hist is not None, sorted(clean.values(), key=v23_stamp, reverse=True)[:8])
        dids = sorted({int(f['fixture']['id']) for _, hist in histories.values() for f in hist})
        for offset in range(0, len(dids), 20):
            batch = client.get('fixtures', ids='-'.join(map(str, dids[offset:offset+20]))) or []
            details.update({int(f['fixture']['id']): f for f in batch})
        summaries = {}
        for i, (tid, (history_ok, hist)) in enumerate(histories.items()):
            rows = []; stats_n = events_n = 0
            for orig in hist:
                fid = int(orig['fixture']['id']); d = details.get(fid, orig)
                stats = d.get('statistics') or client.get('fixtures/statistics', fixture=fid)
                ev = d.get('events') or client.get('fixtures/events', fixture=fid)
                try:
                    row = v23_history_row(orig, tid, stats, ev)
                    rows.append(row)
                    stats_n += int(any(x.get('team', {}).get('id') == tid and bool(v23_stats(x)) for x in (stats or [])))
                    events_n += int(row.get('events_verified', False))
                except (KeyError, TypeError, ValueError): continue
            summaries[tid] = {'history_request_ok': history_ok, 'history_selected': len(hist), 'statistics_matches': stats_n,
                'verified_goal_events_matches': events_n, 'summary': v23_summary(rows), 'history': rows}
            progress.progress(.1+.65*(i+1)/len(histories), text=f'Veri denetimi: takım {i+1}/{len(histories)}')
        records = []
        for i, fid in enumerate(ids):
            f = byid[fid]; ht = f['teams']['home']['id']; at = f['teams']['away']['id']; league = f['league']; lk = (league['id'], league['season'])
            # Current context is observed now, NOT a reconstructed pre-match snapshot.
            inj = client.get('injuries', fixture=fid)
            line = client.get('fixtures/lineups', fixture=fid)
            stand = client.get('standings', league=lk[0], season=lk[1])
            ranks = {}
            for item in stand or []:
                for group in item.get('league', {}).get('standings', []):
                    for r in group:
                        tid = r.get('team', {}).get('id')
                        if tid in (ht, at): ranks[str(tid)] = {k:r.get(k) for k in ('rank','points','description','group')}
            records.append({'match_id': fid, 'match': f"{f['teams']['home']['name']} - {f['teams']['away']['name']}",
                'league_id': lk[0], 'league': league.get('name'), 'season': lk[1], 'kickoff_utc': v23_stamp(f).isoformat(),
                'fixture_status_reported': f['fixture']['status']['short'], 'home_id': ht, 'away_id': at,
                'home': summaries[ht], 'away': summaries[at], 'coverage_declared': coverage[lk],
                'current_context_not_prematch': {'injuries_request_ok': inj is not None, 'injuries_records': None if inj is None else len(inj),
                    'lineups_request_ok': line is not None, 'formations': None if line is None else [{'team': x.get('team',{}).get('name'), 'formation': x.get('formation')} for x in line],
                    'standings_request_ok': stand is not None, 'standings': ranks}})
            progress.progress(.75+.25*(i+1)/15, text=f'Veri denetimi: maç {i+1}/15')
        return {'version':'23.1-data-audit', 'scope':'DATA_COVERAGE_ONLY_NOT_PREMATCH', 'prediction_eligible':False,
                'coupon_eligible':False, 'started_utc':started.isoformat(), 'saved_utc':pd.Timestamp.now(tz='UTC').isoformat(),
                'history_cutoff_utc':cutoff.isoformat(), 'selected_fixture_ids':ids, 'records':records,
                'request_upper_bound':client.calls, 'reported_remaining':client.remaining, 'request_stopped':client.stopped,
                'api_errors':client.errors, 'notes':['Geçmiş maçlar ilk seçilen maçtan en az 6 saat önce başlamış FT kayıtlarından seçilir; tamamlanma zamanı ayrıca doğrulanmaz.',
                    'Son 12 FT listesinden en fazla 8 uygun maç; eski bültende örneklem eksik kalabilir.',
                    'Kadro ve puan tablosu denetim anındaki API verisidir; maç öncesine ait oldukları varsayılmaz.',
                    'Önbellek nedeniyle bazı yanıtlar 30 dakikaya kadar eski olabilir. Boş yanıt, verinin kesin yokluğu anlamına gelmez.',
                    'Olasılık tahmini, piyasa oranı, kolon, performans skoru veya geriye dönük tahmin kaydı üretilmez.']}
    finally:
        progress.empty()


def v231_audit_panel():
    st.title('v26.0 — Serbest Veri Denetimi')
    st.info('Başlamış ve bitmiş maçlar dahil. Yalnız API kapsamı ve geçmiş takım istatistikleri incelenir. Kupon motoru bu modda çalışmaz.')
    key = st.sidebar.text_input('API-Football anahtarı (PRO)', type='password', key='v231_api_key')
    source = st.radio('Bülten kaynağı', ['Mevcut seçili 15 maç / oturum yedeği', 'Tarih aralığından maç seç', '15 API fikstür ID gir'], key='v231_source')
    ids = []
    try:
        if source.startswith('Mevcut'):
            backup = st.file_uploader('İsteğe bağlı eski oturum JSON (15 maç)', type=['json'], key='v231_backup')
            if backup is not None:
                obj = json.loads(backup.getvalue().decode('utf-8-sig'))
                ids = [int(x['id']) for x in obj.get('secilen_15_mac', [])] or [int(x) for x in obj.get('secilen_mac_idleri', [])] or [int(x) for x in obj.get('selected_fixture_ids', [])]
                if not ids: st.warning('Bu JSON oturum yedeği değil veya fikstür ID içermiyor. Tarih aralığından seçebilirsiniz.')
            else:
                ids = [int(x['id']) for x in st.session_state.get('secilen_15_mac', [])]
                if not ids: st.info('Mevcut seçim yok. Tarih aralığından maç seçin veya oturum yedeği yükleyin.')
        elif source.startswith('Tarih'):
            today = datetime.now(ZoneInfo('Europe/Istanbul')).date()
            dates = st.date_input('Bülten tarih aralığı (başlamış maçlar dahil)', value=(today, today+timedelta(days=3)), key='v231_dates')
            popular = st.checkbox('Sadece desteklenen/popüler ligler', value=True, key='v231_popular')
            if st.button('Tüm durumlarda maçları getir', disabled=not key, key='v231_load'):
                if not isinstance(dates,(list,tuple)) or len(dates)!=2 or not 0<=(dates[1]-dates[0]).days<=6:
                    raise ValueError('En fazla 7 günlük tarih aralığı seçin.')
                st.session_state['v231_fixture_options'] = tarih_araligi_maclarini_getir(dates[0],dates[1],key,popular,False)
                st.session_state.pop('v231_selected_ids',None)
            options = {int(x['id']): x['label'] for x in st.session_state.get('v231_fixture_options',[])}
            ids = st.multiselect('Bültendeki 15 maçı seç', options=list(options), format_func=lambda x:options[x], max_selections=15, key='v231_selected_ids')
        else:
            raw = st.text_area('15 fikstür ID (boşluk, virgül veya satır ile ayrılmış)', key='v231_id_text')
            if raw.strip(): ids = [int(x) for x in re.split(r'[,;\s]+',raw.strip())]
        st.caption(f'Seçilen fikstür: {len(ids)} / 15')
        valid = len(ids)==15 and len(set(ids))==15 and all(x>0 for x in ids)
        if st.button('Serbest veri denetimini başlat', type='primary', disabled=not key or not valid, key='v231_run'):
            st.session_state.pop('v231_audit_report',None)
            st.session_state['v231_audit_report'] = v25_collect(ids,key,audit=True)
    except Exception as exc:
        st.error(f'Veri denetimi durdu: {exc}')
    report = st.session_state.get('v231_audit_report')
    if report and report.get('version')=='26.0-data-audit':
        if report['selected_fixture_ids'] != ids: st.warning('Aşağıdaki rapor önceki seçime aittir.')
        v25_show(report,'v25_audit_download')
        v26_archive_panel()
        return
    if report:
        if report['selected_fixture_ids'] != ids: st.warning('Aşağıdaki rapor önceki seçime aittir.')
        st.caption(f"Sorgu üst sınır sayacı: {report['request_upper_bound']} | Son bildirilen kota: {report['reported_remaining']}")
        if report['request_stopped'] or report['api_errors']: st.warning('Eksik yanıt veya kota koruması var. Rapor kısmi olabilir.')
        overview=[]
        for r in report['records']:
            h,a=r['home'],r['away']; hc,ac=h['summary']['counts'],a['summary']['counts']
            overview.append({'Maç':r['match'],'Durum':r['fixture_status_reported'],'Geçmiş E/D':f"{h['summary']['n']}/{a['summary']['n']}",
                'xG E/D':f"{hc.get('xg',0)}/{ac.get('xg',0)}",'xGA E/D':f"{hc.get('xg_against',0)}/{ac.get('xg_against',0)}",
                'Doğrulanan gol olayları E/D':f"{h['verified_goal_events_matches']}/{a['verified_goal_events_matches']}"})
        st.dataframe(pd.DataFrame(overview),hide_index=True,use_container_width=True)
        st.download_button('Veri denetim raporunu indir (JSON)',json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False).encode(),
            file_name='SPOR_TOTO_V231_VERI_DENETIM.json',mime='application/json',key='v231_download')
        with st.expander('Ayrıntılı metrikler ve API hata günlüğü'):
            st.json(report)


# ==============================================================================
# v26.0 — Independent performance laboratory. NEVER writes production inputs.
# ==============================================================================
def v25_clean_fixtures(items, cutoff, excluded):
    out={}
    for f in items or []:
        try:
            fid=int(f['fixture']['id']); h=f['teams']['home']['id']; a=f['teams']['away']['id']
            goals=[v23_num(f['goals'][s]) for s in ('home','away')]
            if fid not in excluded and h!=a and f['fixture']['status']['short']=='FT' and v23_stamp(f)<cutoff and all(g is not None and g%1==0 for g in goals):out[fid]=f
        except (KeyError,TypeError,ValueError):continue
    return sorted(out.values(),key=lambda f:(v23_stamp(f),int(f['fixture']['id'])))


def v25_dc_fit(fixtures, force_poisson=False):
    """Regularized team attack/defence DC likelihood; chronological input only."""
    from scipy.optimize import minimize
    if len(fixtures)<100:return None
    ids=sorted({int(f['teams'][k]['id']) for f in fixtures for k in ('home','away')}); ix={t:i for i,t in enumerate(ids)}; n=len(ids)
    h=np.array([ix[int(f['teams']['home']['id'])] for f in fixtures]); a=np.array([ix[int(f['teams']['away']['id'])] for f in fixtures]); x=np.array([f['goals']['home'] for f in fixtures],float); y=np.array([f['goals']['away'] for f in fixtures],float)
    latest=v23_stamp(fixtures[-1]); w=np.array([2**(-(latest-v23_stamp(f)).total_seconds()/86400/180) for f in fixtures]); masks=[(x==0)&(y==0),(x==0)&(y==1),(x==1)&(y==0),(x==1)&(y==1)]
    def rates(z):
        return np.exp(z[0]+z[1]+z[2:2+n][h]+z[2+n:2+2*n][a]),np.exp(z[0]+z[2:2+n][a]+z[2+n:2+2*n][h])
    def obj(z):
        lh,la=rates(z); r=z[-1]; tau=np.ones(len(x));
        for mask,t in zip(masks,(1-lh*la*r,1+lh*r,1+la*r,np.full(len(x),1-r))):tau[mask]=t[mask]
        # All four low-score probabilities must remain positive, even if the observed score is not low.
        if min(np.min(1-lh*la*r),np.min(1+lh*r),np.min(1+la*r),1-r)<=1e-8:return 1e8+float(np.sum(z*z))
        return float(-np.sum(w*(x*np.log(lh)-lh+y*np.log(la)-la+np.log(tau)))+3*np.sum(z[2:-1]**2)+10*r*r)
    z=np.zeros(2*n+3); z[0]=np.log(max(.2,float(np.mean(y)))); z[1]=np.clip(np.log(max(.2,float(np.mean(x)))/max(.2,float(np.mean(y)))),-.4,.4)
    fit=minimize(obj,z,method='L-BFGS-B',bounds=[(-1.5,1.2),(-.5,.7)]+[(-.85,.85)]*(2*n)+[(0.,0.) if force_poisson else (-.12,.12)],options={'maxiter':180,'ftol':1e-8})
    if not fit.success or not np.isfinite(fit.fun) or fit.fun>=1e8:return None
    z=fit.x;return {'base':float(z[0]),'home_adv':float(z[1]),'attack':{t:float(z[2+i]) for t,i in ix.items()},'defence':{t:float(z[2+n+i]) for t,i in ix.items()},'rho':float(z[-1]),'n':len(fixtures),'rho_at_boundary':bool(abs(z[-1])>=.1199)}


def v25_dc_rates(model,h,a):
    if not model or h not in model['attack'] or a not in model['attack']:return None
    lh=math.exp(model['base']+model['home_adv']+model['attack'][h]+model['defence'][a]);la=math.exp(model['base']+model['attack'][a]+model['defence'][h]);rho=model['rho']
    if max(lh,la)>8 or min(1-lh*la*rho,1+lh*rho,1+la*rho,1-rho)<=0:return None
    return lh,la,rho


def v25_holdout(fixtures):
    # One strictly time-ordered holdout; no refitting or tuning on the test set.
    if len(fixtures)<150:return {'status':'insufficient_history','n':0}
    split=v23_stamp(fixtures[int(.75*len(fixtures))]); train=[f for f in fixtures if v23_stamp(f)<split]; test=[f for f in fixtures if v23_stamp(f)>=split]
    dc=v25_dc_fit(train)
    if not dc:return {'status':'fit_unavailable','n':0}
    base=v23_prob(max(.05,np.mean([f['goals']['home'] for f in train])),max(.05,np.mean([f['goals']['away'] for f in train])))
    preds=[]; labels=[]
    for f in test:
        rates=v25_dc_rates(dc,int(f['teams']['home']['id']),int(f['teams']['away']['id']))
        if rates is None:continue
        preds.append(v25_prob(*rates));x,y=f['goals']['home'],f['goals']['away'];labels.append(0 if x>y else 1 if x==y else 2)
    if not preds:return {'status':'no_common_sample','n':0}
    y=np.array(labels); oh=np.eye(3)[y]
    def score(p):return {'log_loss':float(-np.log(np.clip(p[np.arange(len(y)),y],1e-12,1)).mean()),'brier':float(np.mean(np.sum((p-oh)**2,axis=1))),'accuracy':float(np.mean(np.argmax(p,axis=1)==y))}
    return {'status':'chronological_score_model_only','n':len(y),'train_n':len(train),'test_total':len(test),'split_utc':split.isoformat(),'dc':score(np.array(preds)),'league_mean_poisson':score(np.tile(base,(len(y),1))),'market_comparison':False,'hybrid_calibrated':False}


def v25_league_strength(fixtures):
    # Sequential Elo, carried across seasons with partial regression to the mean.
    fixtures=sorted({int(f['fixture']['id']):f for f in fixtures}.values(),key=v23_stamp)
    ratings={};before={};n={};season=None;gh=[];ga=[]
    for f in fixtures:
        ss=f['league']['season']
        if season is not None and ss!=season:ratings={k:1500+.8*(v-1500) for k,v in ratings.items()}
        season=ss;h,a=[int(f['teams'][k]['id']) for k in ('home','away')];fid=int(f['fixture']['id']);rh,ra=ratings.get(h,1500.),ratings.get(a,1500.);before[fid]={h:rh,a:ra}
        x,y=[float(f['goals'][k]) for k in ('home','away')];gh.append(x);ga.append(y);p=1/(1+10**(-(rh+60-ra)/400));d=20*((1. if x>y else .5 if x==y else 0.)-p);ratings[h]=rh+d;ratings[a]=ra-d;n[h]=n.get(h,0)+1;n[a]=n.get(a,0)+1
    dc=v25_dc_fit(fixtures)
    return {'n':len(fixtures),'ratings':ratings,'counts':n,'before':before,'league_home_goals':float(np.mean(gh)) if gh else None,'league_away_goals':float(np.mean(ga)) if ga else None,'rho':dc['rho'] if dc else None,'dc':dc,'holdout':None,'seasons':sorted({f['league']['season'] for f in fixtures})}

def v25_prob(lh,la,rho=None):
    if rho is None:return v23_prob(lh,la)
    def pmf(l):
        p=[math.exp(-l)]
        for i in range(1,25):p.append(p[-1]*l/i)
        return np.asarray(p)
    m=np.outer(pmf(lh),pmf(la)); factors=[1-lh*la*rho,1+lh*rho,1+la*rho,1-rho]
    if min(factors)<=0:return v23_prob(lh,la)
    for (i,j),t in zip(((0,0),(0,1),(1,0),(1,1)),factors):m[i,j]*=t
    m/=m.sum();return np.array([np.tril(m,-1).sum(),np.trace(m),np.triu(m,1).sum()])


def v25_players(detail,tid):
    out=[]
    for team in detail.get('players') or []:
        if team.get('team',{}).get('id')!=tid:continue
        for p in team.get('players') or []:
            ss=p.get('statistics') or [];s=ss[0] if ss else {};g=s.get('games') or {};go=s.get('goals') or {}; player=p.get('player') or {}
            minutes=v23_num(g.get('minutes'))
            if player.get('id') is None or minutes is None or minutes>90:continue
            out.append({'id':int(player['id']),'name':player.get('name'),'minutes':minutes,'position':g.get('position'),'goals':v23_num(go.get('total')),'assists':v23_num(go.get('assists'))})
    return out


def v25_profile(hist,details,tid,strength,kick):
    recent=hist[:8];home=[f for f in hist if f['teams']['home']['id']==tid][:8];away=[f for f in hist if f['teams']['away']['id']==tid][:8]
    unique={int(f['fixture']['id']):f for f in recent+home+away};rows={};players={};formations={};raw_keys=set();player_games=0
    recent_ids={int(f['fixture']['id']) for f in recent}
    for fid,f in unique.items():
        d=details.get(fid,{})
        try:r=v23_history_row(f,tid,d.get('statistics'),d.get('events'))
        except (KeyError,TypeError,ValueError):continue
        other=v23_team_side(f,tid)[1];opp=int(f['teams'][other]['id']);r['opponent_id']=opp;r['opponent_elo_before']=strength['before'].get(fid,{}).get(opp)
        rows[fid]=r
        for team in d.get('statistics') or []:
            if team.get('team',{}).get('id')==tid:
                for field in team.get('statistics') or []:
                    if re.sub(r'[^a-z0-9]','',str(field.get('type','')).lower())=='goalsprevented':
                        try:
                            value=float(field.get('value'))
                            if math.isfinite(value):r['goals_prevented_provider']=value
                        except (TypeError,ValueError):pass
        for team in d.get('statistics') or []:
            if team.get('team',{}).get('id')==tid:raw_keys.update(str(s.get('type')) for s in team.get('statistics') or [])
        if fid not in recent_ids:continue
        pp=v25_players(d,tid);player_games+=int(bool(pp))
        for p in pp:
            q=players.setdefault(p['id'],{'name':p['name'],'position':p['position'],'minutes':0.,'appearances':0,'goals':0.,'assists':0.,'goals_observed':0,'assists_observed':0})
            q['minutes']+=p['minutes'];q['appearances']+=int(p['minutes']>0)
            for k in ('goals','assists'):
                if p['minutes']>0 and p[k] is not None:q[k]+=p[k];q[k+'_observed']+=1
        for line in d.get('lineups') or []:
            if line.get('team',{}).get('id')==tid and line.get('formation'):
                k=str(line['formation']);formations[k]=formations.get(k,0)+1
    def group(fs):return [rows[int(f['fixture']['id'])] for f in fs if int(f['fixture']['id']) in rows]
    rr,hh,aa=group(recent),group(home),group(away)
    for p in players.values():
        p['minutes_share_of_covered_matches']=p['minutes']/(90*player_games) if player_games else None
        p['goals_per90_observed']=90*p['goals']/p['minutes'] if p['minutes']>0 and p['goals_observed']==p['appearances'] else None
        p['assists_per90_observed']=90*p['assists']/p['minutes'] if p['minutes']>0 and p['assists_observed']==p['appearances'] else None
    return {'recent':rr,'home':hh,'away':aa,'recent_summary':v23_summary(rr),'home_summary':v23_summary(hh),'away_summary':v23_summary(aa),'players':{k:v for k,v in players.items() if v['appearances']>0},'player_matches':player_games,'formations':formations,'raw_stat_fields':sorted(raw_keys),'elo':strength['ratings'].get(tid),'elo_matches':strength['counts'].get(tid,0)}


def v25_model(h,a,strength):
    # Fixed research assumptions, not trained/validated; no model if sparse.
    def paired(rs):return [r for r in rs if 'xg' in r and 'xg_against' in r]
    use_xg=min(len(paired(h['recent'])),len(paired(a['recent'])))>=5
    fk,ak=('xg','xg_against') if use_xg else ('gf','ga')
    if min(len(h['recent']),len(a['recent']))<5:return None
    prior=float(np.mean([r[k] for t in (h,a) for r in (paired(t['recent']) if use_xg else t['recent']) for k in (fk,ak)]))
    def rate(profile,side,k):
        # Deduplicate, recency in days, extra venue weight; bounded Elo opponent correction.
        unique={r['id']:r for r in profile['recent']+profile[side]};rs=sorted(unique.values(),key=lambda r:r['date'],reverse=True)
        if use_xg:rs=paired(rs)
        latest=pd.Timestamp(rs[0]['date']);total=0.;weights=0.
        for r in rs:
            w=2**(-max(0,(latest-pd.Timestamp(r['date'])).total_seconds()/86400)/30)*(1.5 if r['venue']==side else 1.)
            opp=r.get('opponent_elo_before');corr=1. if opp is None else math.exp(float(np.clip((opp-1500)/1600,-.18,.18)))
            total+=w*r[k]*(corr if k==fk else 1/corr);weights+=w
        return (total+3*prior)/(weights+3)
    lh=(rate(h,'home',fk)+rate(a,'away',ak))/2;la=(rate(a,'away',fk)+rate(h,'home',ak))/2
    lh=float(np.clip(lh,.05,6));la=float(np.clip(la,.05,6));rho=strength.get('rho')
    if rho is not None and min(1-lh*la*rho,1+lh*rho,1+la*rho,1-rho)<=0:rho=None
    return {'method':('xG' if use_xg else 'score fallback')+' + bounded opponent Elo + '+('league DC-style correction' if rho is not None else 'Poisson'),'lambda_home':lh,'lambda_away':la,'rho_used':rho,'p':(100*v25_prob(lh,la,rho)).tolist(),'xg_n_home':len(paired(h['recent'])),'xg_n_away':len(paired(a['recent'])),'calibrated':False}


def v25_market(client,fid):
    triples=[];seen=set()
    for o in client.get('odds',fixture=fid) or []:
        for b in o.get('bookmakers') or []:
            bid=b.get('id')
            if bid is None or bid in seen:continue
            for bet in b.get('bets') or []:
                if bet.get('id')!=1 and bet.get('name')!='Match Winner':continue
                vals={v.get('value'):v23_num(v.get('odd')) for v in bet.get('values') or []};p=[vals.get(k) for k in ('Home','Draw','Away')]
                if all(x is not None and x>1 for x in p):triples.append(marj_arindir(*p));seen.add(bid)
                break
            if len(triples)>=10:break
        if len(triples)>=10:break
    if not triples:return None,0
    p=np.median(triples,axis=0);return (100*p/p.sum()).tolist(),len(triples)


def v25_collect(ids,key,audit=True,matches=None):
    ids=list(map(int,ids));started=pd.Timestamp.now(tz='UTC')
    if len(ids)!=15 or len(set(ids))!=15 or min(ids)<=0:raise ValueError('15 benzersiz fikstür gerekli.')
    client=V23Client(key,limit=1200);progress=st.progress(0,text='v26: fikstür doğrulama')
    try:
        current=client.get('fixtures',ids='-'.join(map(str,ids))) or [];byid={int(f['fixture']['id']):f for f in current}
        if set(byid)!=set(ids):raise ValueError('15 fikstür doğrulanamadı.')
        if matches is not None:
            if [int(m['id']) for m in matches]!=ids:raise ValueError('Bülten sırası uyuşmuyor.')
            for m in matches:
                f=byid[int(m['id'])]
                if f['teams']['home']['name']!=m['ev'] or f['teams']['away']['name']!=m['dep']:raise ValueError('Takım eşleşmesi uyuşmuyor.')
                if v23_stamp(f).tz_convert('Europe/Istanbul').strftime('%Y-%m-%d %H:%M')!=f"{m['tarih']} {m['saat']}":raise ValueError('Fikstür saati değişmiş; bülteni yenileyin.')
        earliest=min(v23_stamp(f) for f in current)
        if not audit and (earliest<=started+pd.Timedelta(minutes=30) or any(f['fixture']['status']['short']!='NS' for f in current)):raise ValueError('Maç öncesi kayıt kilitli; serbest veri denetimini kullanın.')
        cutoff=min(started,earliest)-pd.Timedelta(hours=6);excluded=set(ids);strengths={};league_fixtures={};histories={};selected={};all_detail={}
        for f in current:
            lk=(int(f['league']['id']),int(f['league']['season']))
            if lk not in strengths:
                lf=[]
                for season in (lk[1]-1,lk[1]):
                    raw=client.get('fixtures',league=lk[0],season=season,status='FT') or []
                    lf.extend(v25_clean_fixtures([x for x in raw if (x.get('league',{}).get('id'),x.get('league',{}).get('season'))==(lk[0],season)],cutoff,excluded))
                league_fixtures[lk]=lf;strengths[lk]=v25_league_strength(lf)
            for side in ('home','away'):
                tid=int(f['teams'][side]['id']);tk=(tid,lk)
                if tid not in histories:histories[tid]=list(reversed(v25_clean_fixtures(client.get('fixtures',team=tid,last=60,status='FT'),cutoff,excluded)))
                hist=[x for x in histories[tid] if x['league']['id']==lk[0] and x['league']['season'] in (lk[1]-1,lk[1])];selected[tk]=hist
                for x in hist[:8]+[x for x in hist if x['teams']['home']['id']==tid][:8]+[x for x in hist if x['teams']['away']['id']==tid][:8]:all_detail[int(x['fixture']['id'])]=x
        details={};dids=sorted(all_detail)
        for i in range(0,len(dids),20):
            for f in client.get('fixtures',ids='-'.join(map(str,dids[i:i+20]))) or []:
                fid=int(f['fixture']['id']);orig=all_detail.get(fid)
                if orig is not None and f['fixture']['status']['short']=='FT' and v23_stamp(f)==v23_stamp(orig):details[fid]=f
            progress.progress(.1+.4*min(1,(i+20)/max(1,len(dids))),text='v26: geçmiş maç ayrıntıları')
        # Missing embedded statistics/events: fallback individually, capped by client.
        for fid in dids:
            d=details.get(fid,{})
            for k,ep in [('statistics','fixtures/statistics'),('events','fixtures/events'),('players','fixtures/players'),('lineups','fixtures/lineups')]:
                if not d.get(k):d[k]=client.get(ep,fixture=fid)
            details[fid]=d
        records=[]
        for i,fid in enumerate(ids):
            f=byid[fid];lk=(f['league']['id'],f['league']['season']);kick=v23_stamp(f);strength=strengths[lk];prof={}
            for side in ('home','away'):
                tid=f['teams'][side]['id'];p=v25_profile(selected[(tid,lk)],details,tid,strength,kick)
                hist=histories[tid];p['rest_days_kickoff_proxy']=None if not hist else (kick-v23_stamp(hist[0])).total_seconds()/86400
                p['played_last_14_days_before_cutoff']=sum(v23_stamp(x)>=cutoff-pd.Timedelta(days=14) for x in hist);prof[side]=p
            inj=client.get('injuries',fixture=fid);missing=[]
            for r in inj or []:
                tid=r.get('team',{}).get('id');p=r.get('player') or {};side=next((s for s in ('home','away') if f['teams'][s]['id']==tid),None)
                if side is not None:missing.append({'team_id':tid,'name':p.get('name'),'id':p.get('id'),'type':p.get('type'),'reason':p.get('reason'),'historical_player_profile':prof[side]['players'].get(p.get('id'))})
            r={'match_id':fid,'match':f"{f['teams']['home']['name']} - {f['teams']['away']['name']}",'league':f['league'].get('name'),'kickoff_utc':kick.isoformat(),'fixture_status':f['fixture']['status']['short'],**prof,'home_id':f['teams']['home']['id'],'away_id':f['teams']['away']['id'],'league_sample':strength['n'],'league_rho':strength['rho'],'dc_fit_ok':strength['dc'] is not None,'dc_rho_at_boundary':(strength['dc'] or {}).get('rho_at_boundary'),'elo_seasons':strength['seasons'],'injuries_observed_now':missing if inj is not None else None,'injuries_request_ok':inj is not None}
            if not audit:
                model=v25_model(prof['home'],prof['away'],dict(strength,rho=None));market,n=v25_market(client,fid)
                rates=v25_dc_rates(strength['dc'],f['teams']['home']['id'],f['teams']['away']['id'])
                if model and rates:
                    model['dc_score_only_p']=(100*v25_prob(*rates)).tolist();model['dc_lambda_home'],model['dc_lambda_away'],model['dc_rho']=rates
                # Keep xG and DC separately; no unvalidated learned blending of these two.
                # Prespecified experimental blend depends on paired xG counts; not fitted.
                w=0.20 if model and min(model['xg_n_home'],model['xg_n_away'])>=7 and strength['n']>=80 else .10
                r.update(model=model,market=market,market_observed_utc=client.timestamps.get(('odds',(('fixture',fid),))),bookmakers=n,hybrid_test=(np.asarray(market)*(1-w)+np.asarray(model['p'])*w).tolist() if market is not None and model is not None else None,experimental_model_weight=w if market is not None and model is not None else None)
            records.append(r);progress.progress(.5+.5*(i+1)/15,text=f'v26: {i+1}/15')
        validation={f'{k[0]}:{k[1]}':v26_score_holdout(v) for k,v in league_fixtures.items()} if audit else {}
        try:feature_validation=v26_lab(league_fixtures,client,details) if audit else {'status':'not_run_in_prematch_mode'}
        except Exception as exc:feature_validation={'status':'validation_failed','reason':str(exc)[:300]}
        end=pd.Timestamp.now(tz='UTC')
        if not audit and end>=earliest-pd.Timedelta(minutes=30):raise ValueError('Maç öncesi süre sınırı aşıldı; kayıt oluşturulmadı.')
        return {'version':'26.0-data-audit' if audit else '26.0-shadow','scope':'DATA_ONLY_NOT_PREMATCH' if audit else 'UNCALIBRATED_PREMATCH_RESEARCH','prediction_eligible':not audit,'coupon_eligible':False,'started_utc':started.isoformat(),'snapshot_utc':end.isoformat(),'history_cutoff_utc':cutoff.isoformat(),'selected_fixture_ids':ids,'records':records,'request_upper_bound':client.calls,'reported_remaining':client.remaining,'api_errors':client.errors,'request_stopped':client.stopped,'league_validation':validation,'feature_validation':feature_validation,'notes':['Aynı lig, mevcut ve önceki sezon; son 8 genel, ev ve deplasman; bulunabilen kadar.','Elo önceki sezondan %80 sapma aktarımı; K=20, ev avantajı 60; katsayılar deneysel.','Takım bazlı DC ve takım Poisson ortak tam test; geçersiz tahminlerde lig ortalaması ve açık fallback sayısı. Ek özellikler %60/%20/%20 kronolojik araştırma; canlı piyasa kıyası değildir.','Goals prevented sağlayıcının imzalı ham sayısal değeri; PSxG eşdeğerliği doğrulanmadı.','Oyuncu, diziliş, sakatlık ve kaleci metrikleri teşhis; olasılığa doğrudan eklenmedi.','Tüm kulvarlarda bitmiş normal süre maçları üzerinden başlangıçlar arası dinlenme; eksik/uzatmalı maçlar hariç.','Denetim modunda bülten tahmini veya kupon yok; API zaman damgaları bağımsız doğrulanmadı.']}

    finally:progress.empty()


def v25_show(report,key):
    st.caption(f"Sorgu sayacı: {report['request_upper_bound']} | Kalan bildirilen kota: {report['reported_remaining']}")
    if report['api_errors'] or report['request_stopped']:st.warning('Kısmi veri: API hata/kota günlüğüne bakın.')
    rows=[]
    for r in report['records']:
        h,a=r['home'],r['away'];row={'Maç':r['match'],'Genel E/D':f"{len(h['recent'])}/{len(a['recent'])}",'İlgili saha E/D':f"{len(h['home'])}/{len(a['away'])}",'xG E/D':f"{h['recent_summary']['counts'].get('xg',0)}/{a['recent_summary']['counts'].get('xg',0)}",'Oyuncu verisi E/D':f"{h['player_matches']}/{a['player_matches']}",'Elo E/D':f"{h['elo'] or '-'} / {a['elo'] or '-'}"}
        if report['version']=='26.0-shadow':
            for k,p in [('Piyasa',r.get('market')),('Bağımsız',(r.get('model') or {}).get('p')),('Hibrit',r.get('hybrid_test'))]:row[k]=' / '.join(f'{x:.1f}' for x in p) if p is not None else 'Eksik'
        rows.append(row)
    st.dataframe(pd.DataFrame(rows),hide_index=True,use_container_width=True)
    with st.expander('Lig bazlı kronolojik model testi (skor verisi)'):
        st.json({k:{x:y for x,y in v.items() if x!='rows'} for k,v in report.get('league_validation',{}).items()})
    with st.expander('v26 — Özellik katkısı ve kronolojik kalibrasyon'):
        fv=report.get('feature_validation',{});st.json({k:v for k,v in fv.items() if k not in ('rows','coverage_test','calibration')})
    name='SPOR_TOTO_V26_VERI_DENETIM.json' if report['version']=='26.0-data-audit' else 'SPOR_TOTO_V26_PERFORMANS_KAYDI.json'
    st.download_button('v26 JSON raporunu indir',json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False).encode(),file_name=name,mime='application/json',key=key)
    with st.expander('Ayrıntılı veriler ve sınırlamalar'):st.write(report.get('notes',[]));st.caption('Tam maç bazlı sonuçlar indirilen JSON raporundadır.')


def v25_panel(api_key):
    st.subheader('v26.0 — Independent Validation & Adaptive Calibration')
    v26_archive_panel()
    st.info('Mevcut üretim motoru değişmez. Yeni olasılıklar kalibre edilmemiş araştırma sonuçlarıdır.')
    ids=[int(m['id']) for m in st.session_state.secilen_15_mac]
    if st.button('v26 maç öncesi araştırma kaydını oluştur',disabled=not api_key or len(ids)!=15,key='v25_run'):
        st.session_state.pop('v25_snapshot',None)
        try:st.session_state['v25_snapshot']=v25_collect(ids,api_key,audit=False,matches=st.session_state.secilen_15_mac)
        except Exception as exc:st.error(f'v26 analiz durdu: {exc}')
    report=st.session_state.get('v25_snapshot')
    if report:
        if report['selected_fixture_ids']!=ids:st.warning('Önceki bülten kaydı.')
        v25_show(report,'v25_download')
# v26 — retrospective research, not coupon generation.
V26_GROUPS={'score_form':('gf','ga','points','elo'), 'xg':('xg','xg_against','xpts_poisson'), 'keeper':('goals_prevented_provider','saves'), 'tactics':('possession','pass_pct','sot','sot_against','insidebox','corners','first_goal'), 'schedule_league_only':('rest','load14'), 'player_continuity':('continuity',)}

def v26_metrics(p,y):
    p=np.asarray(p,float);y=np.asarray(y,int)
    if not len(y):return None
    if p.shape!=(len(y),3) or not np.isfinite(p).all() or (p<0).any() or not np.allclose(p.sum(1),1,atol=1e-6):raise ValueError('Geçersiz olasılık')
    conf=p.max(1);ok=p.argmax(1)==y;ece=0.
    bins=np.minimum((conf*10).astype(int),9)
    for b in range(10):
        m=bins==b
        if m.any():ece+=m.mean()*abs(conf[m].mean()-ok[m].mean())
    return {'n':len(y),'log_loss':float(-np.log(np.clip(p[np.arange(len(y)),y],1e-12,1)).mean()),'brier':float(np.mean(np.sum((p-np.eye(3)[y])**2,axis=1))),'accuracy':float(ok.mean()),'ece_10_top_label':float(ece)}

def v26_label(f):
    h,a=map(float,(f['goals']['home'],f['goals']['away']));return 0 if h>a else 1 if h==a else 2

def v26_score_holdout(fixtures):
    if len(fixtures)<150:return {'status':'insufficient_history'}
    split=v23_stamp(fixtures[int(.75*len(fixtures))]);train=[f for f in fixtures if v23_stamp(f)<=split-pd.Timedelta(hours=6)];test=[f for f in fixtures if v23_stamp(f)>=split]
    dc=v25_dc_fit(train);pois=v25_dc_fit(train,force_poisson=True)
    base=v23_prob(max(.05,np.mean([float(f['goals']['home']) for f in train])),max(.05,np.mean([float(f['goals']['away']) for f in train])))
    out=[];fallback={'dc':0,'team_poisson':0}
    for f in test:
        h,a=[int(f['teams'][s]['id']) for s in ('home','away')];row={'match_id':int(f['fixture']['id']),'kickoff_utc':v23_stamp(f).isoformat(),'result':v26_label(f),'league_mean_poisson':base.tolist()}
        for key,m in [('dc',dc),('team_poisson',pois)]:
            r=v25_dc_rates(m,h,a);fallback[key]+=int(r is None);row[key]=(v25_prob(*r) if r is not None else base).tolist();row[key+'_fallback']=r is None
        out.append(row)
    y=[r['result'] for r in out]
    return {'status':'chronological_full_test_with_fallback','train_n':len(train),'test_total':len(test),'n':len(test),'split_utc':split.isoformat(),'gap_excluded':len(fixtures)-len(train)-len(test),'fallback_counts':fallback,'fit_ok':{'dc':dc is not None,'team_poisson':pois is not None},'metrics':{k:v26_metrics([r[k] for r in out],y) for k in ('dc','team_poisson','league_mean_poisson')},'rows':out}

def v26_history_features(fixtures,details,targets=()):
    # Simultaneous kickoffs evaluated together; only games starting >= 6 hours earlier enter history.
    from collections import defaultdict,deque
    hist=defaultdict(list);ratings={};pending=deque();out=[];seen=set();last_season=None;gh=[];ga=[]
    def get_features(t,side,kick):
        rs=hist[t][-8:];v={}
        for k in set(sum((list(z) for z in V26_GROUPS.values()),[]))-{'elo','rest','load14','continuity'}:
            subset=[r for r in rs if r.get(k) is not None and np.isfinite(r[k])]
            if subset:
                w=np.array([2**(-(kick-r['_date']).total_seconds()/86400/45)*(1.5 if r['venue']==side else 1.) for r in subset]);v[k]=float(np.average([r[k] for r in subset],weights=w))
            else:v[k]=None
        v['elo']=ratings.get(t,1500.)
        v['rest']=min(30.,(kick-rs[-1]['_date']).total_seconds()/86400) if rs else None
        v['load14']=sum(r['_date']>=kick-pd.Timedelta(days=14) for r in hist[t]) if rs else None
        pairs=[(x['_players'],y['_players']) for x,y in zip(rs,rs[1:]) if x['_players'] and y['_players']]
        v['continuity']=float(np.mean([len(x&y)/len(x|y) for x,y in pairs])) if pairs else None
        return v,len(rs)
    target_ids={int(f['fixture']['id']) for f in targets}
    for f in sorted(list(fixtures)+list(targets),key=lambda z:(v23_stamp(z),int(z['fixture']['id']))):
        fid=int(f['fixture']['id']);kick=v23_stamp(f);season=f['league']['season'];h,a=[int(f['teams'][s]['id']) for s in ('home','away')]
        if fid in seen:continue
        seen.add(fid)
        while pending and pending[0][0]<=kick-pd.Timedelta(hours=6):
            dt,ss,hh,aa,rr,rx,ry=pending.popleft()
            if last_season is not None and ss!=last_season:ratings={k:1500+.8*(v-1500) for k,v in ratings.items()}
            last_season=ss;rh,ra=ratings.get(hh,1500.),ratings.get(aa,1500.);p=1/(1+10**(-(rh+60-ra)/400));d=20*((1 if rx>ry else .5 if rx==ry else 0)-p);ratings[hh]=rh+d;ratings[aa]=ra-d
            gh.append(rx);ga.append(ry)
            rr[0]['opponent_elo_before']=ra;rr[1]['opponent_elo_before']=rh
            for t,r in zip((hh,aa),rr):hist[t].append(r)
        hv,hn=get_features(h,'home',kick);av,an=get_features(a,'away',kick)
        # Fixed warm-up gate depends on prior games only; no selection by future outcomes or xG coverage.
        if min(hn,an)>=5:
            row={'match_id':fid,'kickoff_utc':kick.isoformat(),'league_id':int(f['league']['id']),'result':None if fid in target_ids else v26_label(f),'features':{**{k+'_h':v for k,v in hv.items()},**{k+'_a':v for k,v in av.items()}}}
            row['league_mean_poisson']=v23_prob(max(.05,float(np.mean(gh))),max(.05,float(np.mean(ga)))).tolist()
            def profile(t,side):
                past=list(reversed(hist[t]));return {'recent':past[:8],side:[r for r in past if r['venue']==side][:8]}
            model=v25_model(profile(h,'home'),profile(a,'away'),{'rho':None})
            row['v25_xg_or_score']= (np.asarray(model['p'])/100).tolist() if model else row['league_mean_poisson'];row['v25_xg_used']=bool(model and model['method'].startswith('xG'));out.append(row)
        if fid in target_ids:continue  # Never insert target games into history.
        d=details.get(fid,{});rr=[]
        for t in (h,a):
            r=v23_history_row(f,t,d.get('statistics'),d.get('events'));r['_date']=kick
            r['_players']={p['id'] for p in v25_players(d,t) if p['minutes']>=45}
            for team in d.get('statistics') or []:
                if team.get('team',{}).get('id')==t:
                    for field in team.get('statistics') or []:
                        if re.sub(r'[^a-z0-9]','',str(field.get('type','')).lower())=='goalsprevented':
                            try:
                                v=float(field['value']);
                                if math.isfinite(v):r['goals_prevented_provider']=v
                            except (TypeError,ValueError,KeyError):pass
            rr.append(r)
        pending.append((kick,season,h,a,rr,float(f['goals']['home']),float(f['goals']['away'])))
    return out

def v26_feature_validation(rows):
    from scipy.optimize import minimize_scalar
    from sklearn.linear_model import LogisticRegression
    rows=sorted(rows,key=lambda r:(r['kickoff_utc'],r['match_id']));n=len(rows)
    if n<200:return {'status':'insufficient_history','eligible_rows':n}
    d1=rows[int(n*.6)]['kickoff_utc'];d2=rows[int(n*.8)]['kickoff_utc'];g1=(pd.Timestamp(d1)-pd.Timedelta(hours=6)).isoformat();g2=(pd.Timestamp(d2)-pd.Timedelta(hours=6)).isoformat();t=[r for r in rows if r['kickoff_utc']<=g1];c=[r for r in rows if d1<=r['kickoff_utc']<=g2];s=[r for r in rows if r['kickoff_utc']>=d2]
    if min(len(c),len(s))<30 or len(set(r['result'] for r in t))!=3:return {'status':'insufficient_split','eligible_rows':n}
    yt,yc,ys=([r['result'] for r in z] for z in (t,c,s));yt=np.array(yt);yc=np.array(yc)
    variants={'score_form':['score_form']};variants.update({'score_plus_'+g:['score_form',g] for g in V26_GROUPS if g!='score_form'});variants['all_features']=list(V26_GROUPS)
    for g in V26_GROUPS:
        if g!='score_form':variants['all_without_'+g]=[k for k in V26_GROUPS if k!=g]
    metrics={'league_mean_poisson':v26_metrics([r['league_mean_poisson'] for r in s],ys),'v25_xg_or_score':v26_metrics([r['v25_xg_or_score'] for r in s],ys)};coverage={};cal={};preds={}
    def temperature(p,T):
        z=np.log(np.clip(p,1e-12,1))/T;z-=z.max(1,keepdims=True);z=np.exp(z);return z/z.sum(1,keepdims=True)
    for name,groups in variants.items():
        keys=[k+'_'+side for g in groups for k in V26_GROUPS[g] for side in ('h','a')]
        def raw(z):return np.array([[r['features'].get(k,np.nan) if r['features'].get(k) is not None else np.nan for k in keys] for r in z],float)
        x=raw(t);xc=raw(c);xs=raw(s);med=np.array([np.median(v[np.isfinite(v)]) if np.isfinite(v).any() else 0. for v in x.T]);present=np.isfinite(x);filled=np.where(present,x,med);mu=filled.mean(0);sd=filled.std(0);sd[sd<1e-8]=1
        def transform(a):return np.column_stack(((np.where(np.isfinite(a),a,med)-mu)/sd,~np.isfinite(a)))
        model=LogisticRegression(C=.2,max_iter=1000).fit(transform(x),yt);pc=model.predict_proba(transform(xc));ps=model.predict_proba(transform(xs));opt=minimize_scalar(lambda T:v26_metrics(temperature(pc,T),yc)['log_loss'],bounds=(.5,3),method='bounded');T=float(opt.x) if opt.success else 1.;p=temperature(ps,T);metrics[name]=v26_metrics(p,ys);cal[name]={'temperature':T,'validation_log_loss':v26_metrics(temperature(pc,T),yc)['log_loss'],'uncalibrated_test':v26_metrics(ps,ys)};preds[name]=p
        coverage[name]={k:int(np.isfinite(xs[:,i]).sum()) for i,k in enumerate(keys)}
    resultrows=[{'match_id':r['match_id'],'league_id':r['league_id'],'kickoff_utc':r['kickoff_utc'],'result':r['result'],'league_mean_poisson':r['league_mean_poisson'],'v25_xg_or_score':r['v25_xg_or_score'],'v25_xg_used':r['v25_xg_used'],**{k:p[i].tolist() for k,p in preds.items()}} for i,r in enumerate(s)]
    return {'status':'historical_reconstructed_not_prematch_archive','eligible_rows':n,'train_n':len(t),'calibration_n':len(c),'test_n':len(s),'gap_excluded':n-len(t)-len(c)-len(s),'split_utc':[d1,d2],'metrics':metrics,'calibration':cal,'coverage_test':coverage,'v25_xg_used_test_n':sum(r['v25_xg_used'] for r in s),'rows':resultrows,'limitations':['Retrospective provider stats may have been revised.','Only league rest/load and past player continuity; not injuries, all-competition workload, or lineup causal effects.','No market history. No winner selected from test.']}

def v26_lab(league_fixtures,client,existing_details):
    # All fixture IDs in the historical leagues; capped extra batch calls, no fabricated detail.
    detail=dict(existing_details); originals={int(f['fixture']['id']):f for fs in league_fixtures.values() for f in fs};missing=sorted(set(originals)-set(detail));extra=0
    for i in range(0,len(missing),20):
        if extra>=150 or client.stopped or client.calls>=client.limit:break
        ids=missing[i:i+20];extra+=1
        for f in client.get('fixtures',ids='-'.join(map(str,ids))) or []:
            fid=int(f['fixture']['id']);orig=originals.get(fid)
            if fid in ids and orig and v23_stamp(f)==v23_stamp(orig) and f['fixture']['status']['short']=='FT' and all(f['teams'][side]['id']==orig['teams'][side]['id'] for side in ('home','away')):
                detail[fid]=f
    rows=[]
    for fs in league_fixtures.values():rows.extend(v26_history_features(fs,detail))
    # Duplicate IDs across league groups must never enter multiple splits.
    rows=list({r['match_id']:r for r in rows}.values());result=v26_feature_validation(rows)
    result.update({'league_fixture_count':len(originals),'detail_ids':sum(k in detail for k in originals),'stats_fixture_count':sum(bool(detail.get(k,{}).get('statistics')) for k in originals),'extra_batch_requests':extra,'warmup_excluded':len(originals)-len(rows)})
    return result

def v26_archive_eval(snapshots,outcomes,now=None):
    # Local timestamps and user-provided labels are consistency checks, not external authentication.
    now=pd.Timestamp.now(tz='UTC') if now is None else pd.Timestamp(now)
    if not {'match_id','result'}<=set(outcomes):raise ValueError('CSV: match_id,result gerekli')
    labels={}
    for r in outcomes.itertuples():
        fid=int(r.match_id);val=str(r.result).strip().upper().replace('0','X')
        if fid in labels or val not in ('1','X','2'):raise ValueError('Mükerrer veya geçersiz sonuç')
        labels[fid]='1X2'.index(val)
    rows=[];seen=set();missing=0
    def p3(p):
        a=np.array(p,float)/100
        if a.shape!=(3,) or not np.isfinite(a).all() or (a<0).any() or not np.isclose(a.sum(),1,atol=.001):raise ValueError('Geçersiz kayıt olasılığı')
        return a/a.sum()
    for obj in snapshots:
        if obj.get('version')!='26.0-shadow' or obj.get('scope')!='UNCALIBRATED_PREMATCH_RESEARCH' or obj.get('prediction_eligible') is not True or obj.get('coupon_eligible') is not False:raise ValueError('Yalnız v26 maç öncesi araştırma kayıtları')
        stamp=pd.to_datetime(obj['snapshot_utc'],utc=True);start=pd.to_datetime(obj['started_utc'],utc=True);records=obj['records'];ids=[int(r['match_id']) for r in records]
        if len(ids)!=15 or len(set(ids))!=15 or ids!=obj['selected_fixture_ids'] or stamp<start:raise ValueError('Bülten kimliği veya zaman tutarsız')
        for r in records:
            fid=int(r['match_id']);kick=pd.to_datetime(r['kickoff_utc'],utc=True)
            if fid in seen:raise ValueError('Arşivde mükerrer maç; tek orijinal kayıt yükleyin')
            seen.add(fid)
            if r['fixture_status']!='NS' or stamp>=kick-pd.Timedelta(minutes=30):raise ValueError('Maç öncesi kilit ihlali')
            if fid not in labels or now<kick+pd.Timedelta(hours=3):missing+=1;continue
            m=r.get('model') or {};market=r.get('market');xg=m.get('p');dc=m.get('dc_score_only_p');obs=r.get('market_observed_utc')
            if market is None or xg is None or dc is None or not obs or not str(m.get('method','')).startswith('xG'):missing+=1;continue
            ts=pd.to_datetime(obs,utc=True)
            if ts>stamp or ts<start-pd.Timedelta(minutes=30):raise ValueError('Piyasa veri çekim zamanı tutarsız')
            rows.append({'match_id':fid,'kickoff_utc':kick.isoformat(),'market':p3(market),'xg':p3(xg),'dc':p3(dc),'result':labels[fid]})
    rows.sort(key=lambda r:(r['kickoff_utc'],r['match_id']));n=len(rows)
    result={'status':'local_archive_consistency_only','total_records':len(seen),'common_n':n,'excluded_or_pending':missing,'market_comparison':n>0,'hybrid_calibrated':False,'metrics':{},'notes':['CSV sonuçları ve yerel kayıt zamanları bağımsız doğrulanmadı.','Hibrit katsayıları yalnız eski arşiv bölümünde öğrenilir; üretime aktarılmaz.']}
    if not n:return result
    y=[r['result'] for r in rows];result['metrics']={k:v26_metrics([r[k] for r in rows],y) for k in ('market','xg','dc')}
    if n>=200:
        cut=rows[n//2]['kickoff_utc'];tr=[r for r in rows if r['kickoff_utc']<cut];te=[r for r in rows if r['kickoff_utc']>=cut]
        if min(len(tr),len(te))>=100:
            # Convex weights from old records only; untouched later comparison.
            from scipy.optimize import minimize
            def blend(z,w):return sum(w[i]*np.asarray([r[k] for r in z]) for i,k in enumerate(('market','xg','dc')))
            yy=[r['result'] for r in tr];fit=minimize(lambda w:v26_metrics(blend(tr,w),yy)['log_loss'],[1.,0.,0.],bounds=[(0,1)]*3,constraints=[{'type':'eq','fun':lambda w:w.sum()-1}],method='SLSQP')
            if fit.success:
                w=np.maximum(fit.x,0);w/=w.sum();yy=[r['result'] for r in te];result.update(hybrid_calibrated=True,weights=dict(zip(('market','xg','dc'),map(float,w))),calibration_n=len(tr),test_n=len(te),split_utc=cut,test_metrics={**{k:v26_metrics([r[k] for r in te],yy) for k in ('market','xg','dc')},'hybrid':v26_metrics(blend(te,w),yy)})
    return result

def v26_archive_panel():
    with st.expander('v26 — Birikimli maç öncesi arşiv karşılaştırması'):
        st.caption('Birden çok v26 araştırma JSON ve sonuç CSV (match_id,result). 200 ortak maç ve her zaman bölümünde en az 100 maç olmadan hibrit kalibrasyonu yapılmaz. Yerel kayıtlar bağımsız doğrulanmış değildir.')
        uploads=st.file_uploader('v26 maç öncesi JSON arşivleri',type=['json'],accept_multiple_files=True,key='v26_archives');csv=st.file_uploader('Sonuç CSV',type=['csv'],key='v26_results')
        if st.button('Arşivi karşılaştır',disabled=not uploads or not csv,key='v26_archive_run'):
            try:st.session_state['v26_archive_eval']=v26_archive_eval([json.loads(x.getvalue()) for x in uploads],pd.read_csv(csv))
            except Exception as e:st.session_state.pop('v26_archive_eval',None);st.error(str(e))
        result=st.session_state.get('v26_archive_eval')
        if result:
            st.json(result);st.download_button('Arşiv karşılaştırma JSON',json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False),file_name='SPOR_TOTO_V26_ARSIV_KARSILASTIRMA.json',key='v26_archive_download')


# ==============================================================================
# v27 — FINAL research protocol; no writes to the production probability/cover engine.
# ==============================================================================
V27_PROTOCOL = 'v27.0-fixed-candidates-2026-12'
V27_NAMES = ('market','score_raw','score_cal','xg_raw','xg_cal','team_poisson','dc','league_poisson','v25_xg_or_score')
V27_CANDIDATES = {'score':('score_form',),'xg':('score_form','xg')}


def v27_digest(obj):
    return hashlib.sha256(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')).hexdigest()


def v27_time(value):
    t=pd.Timestamp(value)
    if pd.isna(t) or t.tzinfo is None:raise ValueError('Saat dilimi olan geçerli zaman gerekli.')
    return t.tz_convert('UTC')


def v27_p3(value):
    p=np.asarray(value,dtype=float)
    if p.shape!=(3,) or not np.isfinite(p).all() or (p<0).any() or not np.isclose(p.sum(),1,atol=1e-7,rtol=0):raise ValueError('MS 1/X/2 olasılıkları geçersiz.')
    return p/p.sum()


def v27_temperature(p,T):
    z=np.log(np.clip(np.asarray(p,float),1e-12,1))/T;z-=z.max(axis=-1,keepdims=True);z=np.exp(z);return z/z.sum(axis=-1,keepdims=True)


class V27Client(V23Client):
    def fresh(self,endpoint,**params):
        # Fixture and market capture bypass the 30-minute cache; historical data still cached.
        if self.stopped or self.calls>=self.limit:raise ValueError('API kota/sorgu sınırı: yeni kayıt oluşturulamadı.')
        self.calls+=1
        try:
            _v23_time.sleep(.35)
            response=requests.get(V23_BASE+endpoint,params=params,headers={'x-apisports-key':self.key},timeout=15)
            response.raise_for_status();payload=response.json();data=payload.get('response')
            if payload.get('errors') or not isinstance(data,list):raise ValueError('API geçerli yanıt vermedi.')
            remaining=response.headers.get('x-ratelimit-requests-remaining')
            if remaining is not None:
                self.remaining=int(remaining)
                if self.remaining<=100:self.stopped=True
            stamp=pd.Timestamp.now(tz='UTC').isoformat()
            self.timestamps[(endpoint,tuple(sorted(params.items())))]=stamp
            return data,stamp
        except Exception as exc:
            self.errors.append(endpoint+': '+type(exc).__name__)
            if isinstance(exc,requests.HTTPError) and exc.response is not None and exc.response.status_code in (401,403,429):self.stopped=True
            if len(self.errors)>=15:self.stopped=True
            raise ValueError(endpoint+' canlı sorgusu başarısız: '+type(exc).__name__) from None


def v27_identity(f):
    return (int(f['fixture']['id']),v23_stamp(f).isoformat(),int(f['teams']['home']['id']),int(f['teams']['away']['id']),int(f['league']['id']),int(f['league']['season']))


def v27_fit_candidates(rows):
    from sklearn.linear_model import LogisticRegression
    from scipy.optimize import minimize_scalar
    rows=sorted(rows,key=lambda r:(r['kickoff_utc'],r['match_id']))
    if len(rows)<200:raise ValueError('En az 200 uygun tarihsel maç gerekli.')
    if len({r['match_id'] for r in rows})!=len(rows):raise ValueError('Mükerrer eğitim maçı.')
    cut=v27_time(rows[int(.8*len(rows))]['kickoff_utc']);t=[r for r in rows if v27_time(r['kickoff_utc'])<=cut-pd.Timedelta(hours=6)];c=[r for r in rows if v27_time(r['kickoff_utc'])>=cut]
    if len(t)<100 or len(c)<30 or set(r['result'] for r in t)!={0,1,2} or set(r['result'] for r in c)!={0,1,2}:raise ValueError('Eğitim/kalibrasyon örneklemi yetersiz.')
    models={};meta={}
    for name,groups in V27_CANDIDATES.items():
        keys=[k+'_'+side for g in groups for k in V26_GROUPS[g] for side in ('h','a')]
        def raw(z):return np.array([[np.nan if r['features'].get(k) is None else r['features'][k] for k in keys] for r in z],float)
        x=raw(t);xc=raw(c);present=np.isfinite(x);med=np.array([np.median(v[np.isfinite(v)]) if np.isfinite(v).any() else 0. for v in x.T]);filled=np.where(present,x,med);mu=filled.mean(0);sd=filled.std(0);sd[sd<1e-8]=1.
        def transform(z):return np.column_stack(((np.where(np.isfinite(z),z,med)-mu)/sd,~np.isfinite(z)))
        model=LogisticRegression(C=.2,max_iter=1000,solver='lbfgs').fit(transform(x),[r['result'] for r in t]);pc=model.predict_proba(transform(xc));yc=[r['result'] for r in c]
        opt=minimize_scalar(lambda T:v26_metrics(v27_temperature(pc,T),yc)['log_loss'],bounds=(.5,3),method='bounded');temp=float(opt.x) if opt.success and np.isfinite(opt.x) else 1.
        # Both raw and calibrated predictions are tracked, never choose from this test.
        spec={'keys':keys,'median':med.tolist(),'mean':mu.tolist(),'std':sd.tolist(),'coef':model.coef_.tolist(),'intercept':model.intercept_.tolist(),'classes':model.classes_.astype(int).tolist(),'temperature':temp}
        if spec['classes']!=[0,1,2]:raise ValueError('Sınıf sırası geçersiz.')
        models[name]=spec;meta[name]={'calibration_raw':v26_metrics(pc,yc),'calibration_temperature':v26_metrics(v27_temperature(pc,temp),yc),'train_observed':dict(zip(keys,present.sum(0).astype(int).tolist())),'temperature':temp}
    return models,{'eligible_n':len(rows),'train_n':len(t),'calibration_n':len(c),'gap_excluded':len(rows)-len(t)-len(c),'split_utc':cut.isoformat(),'train_last_utc':t[-1]['kickoff_utc'],'calibration_last_utc':c[-1]['kickoff_utc'],'historical_features_sha256':v27_digest(rows),'metrics':meta}


def v27_predict(spec,features):
    x=np.array([np.nan if features.get(k) is None else features[k] for k in spec['keys']],float);ok=np.isfinite(x)
    v=np.r_[ (np.where(ok,x,spec['median'])-spec['mean'])/spec['std'],~ok ];z=np.asarray(spec['coef'])@v+spec['intercept'];z=np.exp(z-z.max());p=z/z.sum()
    return v27_p3(p).tolist(),v27_p3(v27_temperature(p,spec['temperature'])).tolist(),int(ok.sum()),len(ok)


def v27_market_data(data):
    triples=[];seen=set();updates=[]
    for o in data:
        for b in o.get('bookmakers') or []:
            bid=b.get('id')
            if bid is None or bid in seen:continue
            for bet in b.get('bets') or []:
                if bet.get('id')!=1 and bet.get('name')!='Match Winner':continue
                vals={v.get('value'):v23_num(v.get('odd')) for v in bet.get('values') or []};p=[vals.get(k) for k in ('Home','Draw','Away')]
                if all(x is not None and x>1 for x in p):
                    q=1/np.asarray(p,float);triples.append((str(bid),(q/q.sum()).tolist()));seen.add(bid);updates.append(o.get('update'))
                break
    triples.sort(key=lambda a:a[0]);triples=triples[:10];n=len(triples)
    if n<3:return None,n,updates
    p=np.median([x[1] for x in triples],axis=0);return v27_p3(p/p.sum()).tolist(),n,updates


V276_HISTORY_POLICY = 'ADAPTIVE_HISTORY_2_TO_5_V276'
V276_LEGACY_POLICY = 'LEGACY_TWO_SEASONS'


def v276_eligible_history(fixtures):
    """Exact score-history warm-up gate of v26_history_features, without fetching stats."""
    from collections import Counter, deque
    counts=Counter();pending=deque();seen=set();out=[]
    for f in sorted(fixtures,key=lambda z:(v23_stamp(z),int(z['fixture']['id']))):
        fid=int(f['fixture']['id']);kick=v23_stamp(f)
        if fid in seen:continue
        seen.add(fid)
        while pending and pending[0][0]<=kick-pd.Timedelta(hours=6):
            _,h,a=pending.popleft();counts[h]+=1;counts[a]+=1
        h,a=(int(f['teams'][x]['id']) for x in ('home','away'))
        if min(counts[h],counts[a])>=5:out.append({'match_id':fid,'kickoff_utc':kick.isoformat(),'result':v26_label(f)})
        pending.append((kick,h,a))
    return out


def v276_split_check(rows):
    rows=sorted({r['match_id']:r for r in rows}.values(),key=lambda r:(r['kickoff_utc'],r['match_id']))
    n=len(rows);report={'eligible_n':n,'train_n':0,'calibration_n':0,'ok':False}
    if n<200:return report
    cut=v27_time(rows[int(.8*n)]['kickoff_utc']);t=[r for r in rows if v27_time(r['kickoff_utc'])<=cut-pd.Timedelta(hours=6)];c=[r for r in rows if v27_time(r['kickoff_utc'])>=cut]
    report.update(train_n=len(t),calibration_n=len(c),ok=len(t)>=100 and len(c)>=30 and set(r['result'] for r in t)=={0,1,2} and set(r['result'] for r in c)=={0,1,2})
    return report


def v276_history_options(client,lid,season,cutoff,excluded,max_seasons=5):
    hist={};options=[];attempts=[];used=[]
    for sy in range(season,season-max_seasons,-1):
        if client.stopped or client.calls>=client.limit:break
        data=client.get('fixtures',league=lid,season=sy,status='FT')
        if data is None:
            attempts.append({'season':sy,'status':'unavailable'});break
        ff=v25_clean_fixtures([x for x in data if (x.get('league',{}).get('id'),x.get('league',{}).get('season'))==(lid,sy)],cutoff,excluded)
        new={int(f['fixture']['id']):f for f in ff};merged={**hist,**new}
        if len(merged)>3000:
            attempts.append({'season':sy,'status':'history_cap','raw_n':len(merged)});break
        hist=merged;used.append(sy)
        if len(used)<2:continue
        fixtures=sorted(hist.values(),key=v23_stamp);rows=v276_eligible_history(fixtures);check=v276_split_check(rows)
        attempts.append({'season':sy,'status':'checked','raw_n':len(fixtures),**check})
        options.append({'fixtures':fixtures,'rows':rows,'seasons':list(used),'check':check})
        if check['ok']:break
    return options,attempts


def v276_choose_history(option_map):
    # Prefer the original two-season window for the whole packet. Expand only if needed.
    if not option_map or any(not v for v in option_map.values()):return None,{'eligible_n':0,'ok':False,'reason':'history_unavailable'}
    selected={k:v[0] for k,v in option_map.items()}
    def assess(sel):
        raw=len({int(f['fixture']['id']) for x in sel.values() for f in x['fixtures']})
        check=v276_split_check([r for x in sel.values() for r in x['rows']]);check['raw_n']=raw;check['ok']=check['ok'] and raw<=3000 and all(x['fixtures'] for x in sel.values())
        return check
    report=assess(selected)
    if report['ok']:return selected,report
    for depth in range(3,6):
        for k in sorted(option_map):
            candidate=next((x for x in option_map[k] if len(x['seasons'])==depth),None)
            if candidate is None:continue
            proposed={**selected,k:candidate};check=assess(proposed)
            if check['raw_n']>3000:continue
            selected=proposed;report=check
            if report['ok']:return selected,report
    return None,report


def v27_collect(ids,key,matches=None):
    try:
        import sklearn, scipy
        from sklearn.linear_model import LogisticRegression
        from scipy.optimize import minimize
    except ImportError as exc:
        raise ValueError('GitHub requirements.txt: scikit-learn ve scipy gerekli. Streamlit uygulamasını yeniden başlatın.') from exc
    ids=list(map(int,ids));started=pd.Timestamp.now(tz='UTC')
    if not 1<=len(ids)<=20 or len(set(ids))!=len(ids) or min(ids)<=0:raise ValueError('1–20 benzersiz fikstür ID gerekli.')
    client=V27Client(key,limit=1200);progress=st.progress(0,text='v27: maç öncesi güvenlik denetimi')
    try:
        raw,first_obs=client.fresh('fixtures',ids='-'.join(map(str,ids)));byid={int(f['fixture']['id']):f for f in raw}
        if len(raw)!=len(ids) or set(byid)!=set(ids):raise ValueError('Fikstürler doğrulanamadı.')
        current=[byid[i] for i in ids];earliest=min(v23_stamp(f) for f in current)
        if earliest<=pd.Timestamp.now(tz='UTC')+pd.Timedelta(minutes=30) or any(f['fixture']['status']['short']!='NS' for f in current):raise ValueError('Bültenin tamamı maç öncesi (en az 30 dakika) olmalı. Başlamış bülten için v26 veri denetimini kullanın.')
        if matches is not None:
            if [int(m['id']) for m in matches]!=ids:raise ValueError('Bülten sırası uyuşmuyor.')
            for m,f in zip(matches,current):
                if f['teams']['home']['name']!=m['ev'] or f['teams']['away']['name']!=m['dep'] or v23_stamp(f).tz_convert('Europe/Istanbul').strftime('%Y-%m-%d %H:%M')!=f"{m['tarih']} {m['saat']}":raise ValueError('Takım veya fikstür saati değişmiş; seçimi yenileyin.')
        cutoff=started-pd.Timedelta(hours=6);groups={};targets={}
        for f in current:
            lk=(int(f['league']['id']),int(f['league']['season']));targets.setdefault(lk,[]).append(f)
        if len({k[0] for k in targets})!=len(targets):raise ValueError('Aynı lig için birden çok sezon bülteni desteklenmiyor.')
        option_map={};history_attempts={}
        for lk in targets:
            options,attempts=v276_history_options(client,*lk,cutoff,set(ids),max_seasons=2)
            option_map[lk]=options;history_attempts[str(lk[0])]=attempts
        selected,precheck=v276_choose_history(option_map)
        if selected is None:
            for lk in targets:
                options,attempts=v276_history_options(client,*lk,cutoff,set(ids))
                option_map[lk]=options;history_attempts[str(lk[0])]=attempts
            selected,precheck=v276_choose_history(option_map)
        if selected is None:raise ValueError(f"2–5 sezon eğitim ön kontrolü başarısız: {precheck}; lig/sezon teşhisi: {history_attempts}. Farklı uygun maç grubu seçin.")
        groups={lk:x['fixtures'] for lk,x in selected.items()}
        history_policy=V276_HISTORY_POLICY if any(len(x['seasons'])>2 for x in selected.values()) else V276_LEGACY_POLICY
        history_meta={'policy':history_policy,'precheck':precheck,'attempts':history_attempts,'seasons_by_league':{str(k[0]):v['seasons'] for k,v in selected.items()}}
        originals={int(f['fixture']['id']):f for ff in groups.values() for f in ff};allids=sorted(originals);details={}
        if not allids or len(allids)>3000:raise ValueError('Tarihsel veri hacmi sınırı (3000 maç) veya boş lig geçmişi.')
        for i in range(0,len(allids),20):
            part=allids[i:i+20];data=client.get('fixtures',ids='-'.join(map(str,part)))
            for f in data or []:
                fid=int(f['fixture']['id']);orig=originals.get(fid)
                if fid in part and orig and v27_identity(f)==v27_identity(orig) and f['fixture']['status']['short']=='FT' and f['goals']==orig['goals']:details[fid]=f
            if client.stopped:raise ValueError('Kota koruması; araştırma kaydı tamamlanamadı.')
            progress.progress(.10+.45*min(1,(i+20)/len(allids)),text='v27: geçmiş lig verileri')
        if matches and any(m.get('coverage_probe') and m['lig_id']!=f['league']['id'] for m,f in zip(matches,current)):
            raise ValueError('Lig bilgisi değişti. Seçimi yeniden yapın.')
        probes={str(m['lig_id']):m['coverage_probe'] for m in (matches or []) if m.get('coverage_probe')}
        if probes:
            history_meta['coverage_probes']=probes
            for (lid,sy),ff in groups.items():
                if str(lid) not in probes:continue
                good=sum(v2761_valid_stats(details.get(int(f['fixture']['id']),{})) for f in ff)
                probes[str(lid)]={**probes[str(lid)],'valid_n':good,'total_n':len(ff)}
                if good*5<4*len(ff):
                    raise ValueError(f'Lig {lid}: doğrulanmış istatistik {good}/{len(ff)}, %80 altında. Genişletmeyi kapatıp tekrar tarayın.')
        coverage=sum(bool(details.get(i,{}).get('statistics')) for i in allids)/len(allids)
        if coverage<.8:raise ValueError(f'Geçmiş maç istatistiği kapsamı %{100*coverage:.2f} (asgari %80); {len(allids)} ham maç; sezonlar: {history_meta["seasons_by_league"]}. Kayıt durduruldu.')
        rows=[];targetrows={};score_models={};league_info={}
        for lk,ff in groups.items():
            combined=v26_history_features(ff,details,targets=targets[lk]);rows.extend(r for r in combined if r['result'] is not None);targetrows.update({r['match_id']:r for r in combined if r['result'] is None})
            if not ff:raise ValueError('Lig skor geçmişi boş.')
            base=v23_prob(max(.05,float(np.mean([f['goals']['home'] for f in ff]))),max(.05,float(np.mean([f['goals']['away'] for f in ff])))).tolist()
            score_models[lk]=(v25_dc_fit(ff,force_poisson=True),v25_dc_fit(ff),base)
            league_info[str(lk[0])]={'season':lk[1],'history_n':len(ff),'stats_n':sum(bool(details.get(int(f['fixture']['id']),{}).get('statistics')) for f in ff),'poisson_fit_ok':score_models[lk][0] is not None,'dc_fit_ok':score_models[lk][1] is not None}
        rows=list({r['match_id']:r for r in rows}.values());actual_check=v276_split_check(rows)
        if not actual_check['ok']:raise ValueError(f'Gerçek eğitim/kalibrasyon kontrolü başarısız: {actual_check}; sezonlar: {history_meta["seasons_by_league"]}')
        models,fit_meta=v27_fit_candidates(rows);fit_meta['history_selection']=history_meta;fit_meta['actual_check']=actual_check;records=[]
        for i,f in enumerate(current):
            fid=ids[i];_,kick,h,a,lid,season=v27_identity(f);pm,dc,base=score_models[(lid,season)];tr=targetrows.get(fid);fallback={};pred={'league_poisson':base};features=None if tr is None else tr['features'];counts={}
            for name in ('score','xg'):
                if features is None:pred[name+'_raw']=pred[name+'_cal']=list(base);fallback[name]='fewer_than_5_prior_league_matches';counts[name]=[0,len(models[name]['keys'])]
                else:
                    p,q,n,total=v27_predict(models[name],features);pred[name+'_raw']=p;pred[name+'_cal']=q;counts[name]=[n,total]
            for name,m in [('team_poisson',pm),('dc',dc)]:
                rates=v25_dc_rates(m,h,a);pred[name]=v27_p3(v25_prob(*rates)).tolist() if rates is not None else list(base)
                if rates is None:fallback[name]='league_poisson'
            pred['v25_xg_or_score']=list(base) if tr is None else v27_p3(tr['v25_xg_or_score']).tolist()
            if tr is None or not tr['v25_xg_used']:fallback['v25_xg_or_score']='score_or_league_fallback'
            obs=None;updates=[];n=0;market=None
            try:
                data,obs=client.fresh('odds',fixture=fid);market,n,updates=v27_market_data([o for o in data if (o.get('fixture') or {}).get('id')==fid])
            except ValueError:pass
            pred['market']=market
            records.append({'match_id':fid,'match':f"{f['teams']['home']['name']} - {f['teams']['away']['name']}",'league':f['league'].get('name'),'league_id':lid,'season':season,'home_id':h,'away_id':a,'kickoff_utc':kick,'fixture_status':'NS','market_observed_utc':obs,'market_provider_updates':updates,'bookmakers':n,'predictions':pred,'fallback':fallback,'feature_counts':counts,'features':features})
            progress.progress(.65+.30*(i+1)/len(ids),text=f'v27: {i+1}/{len(ids)}')
        final,final_obs=client.fresh('fixtures',ids='-'.join(map(str,ids)));end=pd.Timestamp.now(tz='UTC')
        if len(final)!=len(ids) or {v27_identity(f) for f in final}!={v27_identity(f) for f in current} or any(f['fixture']['status']['short']!='NS' for f in final) or end>=earliest-pd.Timedelta(minutes=30):raise ValueError('Son fikstür denetimi başarısız; kayıt oluşturulmadı.')
        # Common odds timing window: all captured within last 30 minutes and after start.
        for r in records:
            obs=r['market_observed_utc']
            if r['predictions']['market'] is not None and (obs is None or not started<=v27_time(obs)<=end or end-v27_time(obs)>pd.Timedelta(minutes=30)):
                r['predictions']['market']=None;r['fallback']['market']='outside_capture_window'
        payload={'version':'27.0-shadow','protocol':V27_PROTOCOL,'scope':'PREMATCH_RESEARCH_ONLY','prediction_eligible':True,'coupon_eligible':False,'started_utc':started.isoformat(),'snapshot_utc':end.isoformat(),'history_cutoff_utc':cutoff.isoformat(),'fixture_first_observed_utc':first_obs,'fixture_final_observed_utc':final_obs,'selected_fixture_ids':ids,'records':records,'training':fit_meta,'model_parameters':models,'software':{'numpy':np.__version__,'pandas':pd.__version__,'scikit_learn':sklearn.__version__,'scipy':scipy.__version__},'league_info':league_info,'historical_fixture_n':len(allids),'historical_stats_n':sum(bool(details.get(i,{}).get('statistics')) for i in allids),'request_upper_bound':client.calls,'reported_remaining':client.remaining,'api_errors':client.errors,'request_stopped':client.stopped,'notes':['Araştırma amaçlıdır; üretim/kupon motoruna aktarılmaz.','MS 1/X/2 sırası, olasılıklar 0–1 aralığında.','Sabit algoritma her bültende geçmiş veriyle yeniden eğitilir; katsayılar bültene göre değişebilir.','Yerel SHA-256 bağımsız zaman damgası değildir; harici arşiv önerilir.','Piyasa sağlayıcı güncelleme zamanı ham olarak kaydedilir, tazeliği bağımsız doğrulanmaz.','Geçmiş veriler sağlayıcı tarafından revize edilmiş olabilir.']}
        return {'payload':payload,'payload_sha256':v27_digest(payload)}
    finally:progress.empty()


def v27_verify(snapshot,now=None):
    now=pd.Timestamp.now(tz='UTC') if now is None else v27_time(now)
    if not isinstance(snapshot,dict) or not isinstance(snapshot.get('payload'),dict):raise ValueError('Yalnız v27 SHA-256 içeren maç öncesi JSON kabul edilir.')
    obj=snapshot['payload']
    if v27_digest(obj)!=snapshot.get('payload_sha256'):raise ValueError('SHA-256 bütünlük uyuşmazlığı.')
    if obj.get('version')!='27.0-shadow' or obj.get('protocol')!=V27_PROTOCOL or obj.get('scope')!='PREMATCH_RESEARCH_ONLY' or obj.get('prediction_eligible') is not True or obj.get('coupon_eligible') is not False:raise ValueError('Araştırma protokolü/kapsamı uyuşmuyor.')
    start,stamp,cutoff,first,final=map(v27_time,(obj['started_utc'],obj['snapshot_utc'],obj['history_cutoff_utc'],obj['fixture_first_observed_utc'],obj['fixture_final_observed_utc']))
    if not cutoff<=start-pd.Timedelta(hours=6) or not start<=first<=final<=stamp<=now:raise ValueError('Kayıt zamanları tutarsız.')
    tr=obj['training'];train_last,split,cal_last=map(v27_time,(tr['train_last_utc'],tr['split_utc'],tr['calibration_last_utc']))
    if not train_last<=split-pd.Timedelta(hours=6) or not split<=cal_last<cutoff:raise ValueError('Eğitim/kalibrasyon tarih sınırı ihlal ediliyor.')
    specs=obj['model_parameters']
    if set(specs)!=set(V27_CANDIDATES):raise ValueError('Model parametreleri eksik.')
    for name,groups in V27_CANDIDATES.items():
        spec=specs[name];keys=[k+'_'+side for g in groups for k in V26_GROUPS[g] for side in ('h','a')];d=len(keys)
        if spec['keys']!=keys or spec['classes']!=[0,1,2] or not .5<=float(spec['temperature'])<=3.:raise ValueError('Model protokolü uyuşmuyor.')
        for field,shape in [('median',(d,)),('mean',(d,)),('std',(d,)),('coef',(3,2*d)),('intercept',(3,))]:
            vals=np.asarray(spec[field],float)
            if vals.shape!=shape or not np.isfinite(vals).all() or (field=='std' and (vals<=0).any()):raise ValueError('Model parametreleri geçersiz.')
    records=obj['records'];ids=[int(r['match_id']) for r in records]
    if not 1<=len(ids)<=20 or len(set(ids))!=len(ids) or ids!=obj['selected_fixture_ids'] or min(ids)<=0:raise ValueError('Bülten kimlikleri tutarsız.')
    for r in records:
        kick=v27_time(r['kickoff_utc'])
        if r['fixture_status']!='NS' or stamp>=kick-pd.Timedelta(minutes=30):raise ValueError('Maç öncesi kilit ihlali.')
        if set(r['predictions'])!=set(V27_NAMES):raise ValueError('Model seti tutarsız.')
        for k,v in r['predictions'].items():
            if k!='market' or v is not None:v27_p3(v)
        for name in V27_CANDIDATES:
            if r['features'] is None:
                expected=[r['predictions']['league_poisson']]*2
            else:
                expected=v27_predict(specs[name],r['features'])[:2]
            if not all(np.allclose(r['predictions'][name+'_'+suffix],p,atol=1e-9,rtol=0) for suffix,p in zip(('raw','cal'),expected)):raise ValueError('Arşiv model parametresi ve tahmini uyuşmuyor.')
        if r['predictions']['market'] is not None:
            obs=v27_time(r['market_observed_utc'])
            if int(r['bookmakers'])<3 or not start<=obs<=stamp or stamp-obs>pd.Timedelta(minutes=30):raise ValueError('Piyasa kayıt zamanı veya kapsamı tutarsız.')
    return obj


def v27_class_metrics(p,y):
    p=np.asarray(p,float);y=np.asarray(y,int);out={}
    for j,name in enumerate(('1','X','2')):
        yy=(y==j);q=p[:,j];bins=np.minimum((q*10).astype(int),9);ece=0.;curve=[]
        for b in range(10):
            m=bins==b
            if m.any():
                a=float(q[m].mean());o=float(yy[m].mean());ece+=float(m.mean())*abs(a-o);curve.append({'bin':b,'n':int(m.sum()),'mean_p':a,'observed':o})
        out[name]={'mean_p':float(q.mean()),'observed':float(yy.mean()),'brier':float(np.mean((q-yy)**2)),'ece_10':ece,'argmax_n':int((p.argmax(1)==j).sum()),'correct_argmax_n':int(((p.argmax(1)==j)&yy).sum()),'bins':curve}
    return out


def v27_archive_rows(snapshots,now=None):
    out=[];seen=set();digests=set()
    for snap in snapshots:
        obj=v27_verify(snap,now);digest=snap['payload_sha256']
        if digest in digests:continue # identical file, not counted twice
        digests.add(digest)
        for r in obj['records']:
            fid=int(r['match_id'])
            if fid in seen:raise ValueError('Aynı maç için farklı kayıtlar var; önceden arşivlenen tek kaydı yükleyin.')
            seen.add(fid);out.append({**r,'snapshot_utc':obj['snapshot_utc'],'started_utc':obj['started_utc'],'snapshot_sha256':digest,'daily_test_id':obj.get('daily_test_id',digest[:12]),'history_policy':obj.get('training',{}).get('history_selection',{}).get('policy',V276_LEGACY_POLICY)})
    return sorted(out,key=lambda r:(r['kickoff_utc'],r['match_id']))


def v27_outcomes_csv(df):
    if not {'match_id','result'}<=set(df.columns):raise ValueError('CSV başlıkları: match_id,result')
    labels={}
    for row in df.itertuples():
        if pd.isna(row.result) or not str(row.result).strip():continue
        fid=int(row.match_id);val=str(row.result).strip().upper()
        if val=='0':val='X'
        if fid in labels or val not in ('1','X','2'):raise ValueError('Mükerrer ya da geçersiz sonuç; 1/X/2 kullanın.')
        labels[fid]='1X2'.index(val)
    return labels


# v27.5.1: result reconciliation only; no changes to archived predictions.
def v2751_score_pair(value):
    if not isinstance(value,dict):return None
    pair=[]
    for side in ('home','away'):
        raw=value.get(side)
        if isinstance(raw,bool) or raw is None:return None
        try:g=float(raw)
        except (TypeError,ValueError):return None
        if not math.isfinite(g) or g<0 or not g.is_integer():return None
        pair.append(int(g))
    return pair


def v2751_inspect_result(r,f):
    status=str((f.get('fixture',{}).get('status') or {}).get('short') or 'UNKNOWN')
    d={'api_status':status,'reason':'unknown','score_90':None,'score_source':None,'identity_differences':{}}
    try:
        fid,k,h,a,lid,ss=v27_identity(f)
        expected=(int(r['match_id']),v27_time(r['kickoff_utc']).isoformat(),int(r['home_id']),int(r['away_id']),int(r['league_id']),int(r['season']))
        actual=(fid,v27_time(k).isoformat(),h,a,lid,ss)
        d['identity_differences']={name:{'archive':old,'api':new} for name,old,new in zip(('match_id','kickoff_utc','home_id','away_id','league_id','season'),expected,actual) if old!=new}
    except (KeyError,TypeError,ValueError,AttributeError,OverflowError):
        d['reason']='invalid_identity';return d,None
    if d['identity_differences']:
        d['reason']='identity_mismatch';return d,None
    if status not in ('FT','AET','PEN'):
        d['reason']={'PST':'postponed','CANC':'cancelled','ABD':'abandoned','AWD':'technical_result','WO':'walkover','SUSP':'suspended','INT':'interrupted','TBD':'date_unconfirmed'}.get(status,'not_finished');return d,None
    score=f.get('score') or {};full=v2751_score_pair(score.get('fulltime') if isinstance(score,dict) else None);goals=v2751_score_pair(f.get('goals'))
    if status=='FT' and full is not None and goals is not None and full!=goals:
        d['reason']='conflicting_regular_score';return d,None
    if full is not None:pair=full;d['score_source']='score.fulltime'
    elif status=='FT' and goals is not None:pair=goals;d['score_source']='goals_FT_only'
    else:d['reason']='missing_90_minute_score';return d,None
    d['score_90']=pair;d['reason']='settled'
    return d,0 if pair[0]>pair[1] else 2 if pair[0]<pair[1] else 1


def v27_fetch_results(rows,key):
    client=V27Client(key,limit=200);now=pd.Timestamp.now(tz='UTC');labels={};diagnostics={};eligible={}
    for r in rows:
        fid=int(r['match_id']);ready=v27_time(r['kickoff_utc'])+pd.Timedelta(hours=3)<=now
        diagnostics[fid]={'match_id':fid,'match':r['match'],'league':r['league'],'kickoff_utc':r['kickoff_utc'],'api_status':None,'reason':'not_requested' if ready else 'before_three_hour_window','score_90':None,'score_source':None,'identity_differences':{},'attempts':[]}
        if ready:eligible[fid]=r
    def query(part,individual=False):
        try:data,stamp=client.fresh('fixtures',**({'id':part[0]} if individual else {'ids':'-'.join(map(str,part))}))
        except ValueError as exc:
            for fid in part:
                d=diagnostics[fid];d['attempts'].append({'mode':'single' if individual else 'batch','reason':'api_request_failed','error':str(exc)})
                if d['reason'] in ('not_requested','not_returned','api_request_failed'):d['reason']='api_request_failed'
            return
        grouped={fid:[] for fid in part}
        for f in data:
            try:fid=int(f['fixture']['id'])
            except (KeyError,TypeError,ValueError,AttributeError):continue
            if fid in grouped:grouped[fid].append(f)
        for fid,items in grouped.items():
            d=diagnostics[fid];mode='single' if individual else 'batch'
            if not items:
                d['attempts'].append({'mode':mode,'observed_utc':stamp,'reason':'not_returned'})
                if d['reason'] in ('not_requested','not_returned','api_request_failed'):d['reason']='not_returned'
                continue
            results=[v2751_inspect_result(eligible[fid],f) for f in items];first,y=results[0]
            if any(x!=first or yy!=y for x,yy in results[1:]):first={'api_status':None,'reason':'conflicting_api_rows','score_90':None,'score_source':None,'identity_differences':{}};y=None
            d.update(first);d['attempts'].append({'mode':mode,'observed_utc':stamp,**first})
            if y is not None:labels[fid]=y
    ids=list(eligible)
    for i in range(0,len(ids),20):
        if client.stopped or client.calls>=client.limit:break
        query(ids[i:i+20])
    # Retry unresolved data/identity issues individually; never force a label or retry every pending fixture.
    retry_reasons={'not_returned','api_request_failed','identity_mismatch','invalid_identity','missing_90_minute_score','conflicting_regular_score','conflicting_api_rows'}
    retry_ids=[fid for fid in ids if diagnostics[fid]['reason'] in retry_reasons]
    for fid in retry_ids[:20]:
        if client.stopped or client.calls>=client.limit:break
        query([fid],True)
    unmatched=[fid for fid,d in diagnostics.items() if d['reason'] in ('identity_mismatch','invalid_identity')]
    reason_counts={}
    for d in diagnostics.values():reason_counts[d['reason']]=reason_counts.get(d['reason'],0)+1
    return labels,{'source':'API_FOOTBALL_AT_EVALUATION','settlement_version':'27.5.1','settlement_rule':'REGULATION_90_MINUTES_PLUS_STOPPAGE','evaluated_utc':pd.Timestamp.now(tz='UTC').isoformat(),'unmatched_ids':unmatched,'api_errors':client.errors,'request_upper_bound':client.calls,'request_stopped':client.stopped,'single_retry_limit':20,'reason_counts':reason_counts,'fixture_diagnostics':list(diagnostics.values()),'missing_results':[d for fid,d in diagnostics.items() if fid not in labels]}


def v2751_show_missing(result):
    src=result.get('result_source',{});missing=src.get('missing_results')
    if missing is None:return
    st.write(f"Sonuçlanan: {result['settled_n']} / {result['total_archived']} | Eksik/bekleyen: {len(missing)}")
    if not missing:st.success('Bütün arşiv maçlarının normal süre sonucu doğrulandı.');return
    reasons={'identity_mismatch':'Kimlik/tarih uyuşmazlığı','invalid_identity':'Eksik/geçersiz kimlik','not_returned':'API maç döndürmedi','api_request_failed':'API sorgusu başarısız','not_requested':'Sorgu sınırı / sorgulanmadı','before_three_hour_window':'3 saatlik güvenlik süresi dolmadı','not_finished':'Maç henüz tamamlanmadı','postponed':'Ertelendi','cancelled':'İptal','abandoned':'Yarıda kaldı','technical_result':'Hükmen sonuç','walkover':'Oynanmadı','suspended':'Askıya alındı','interrupted':'Kesintiye uğradı','date_unconfirmed':'Tarih belirsiz','missing_90_minute_score':'90 dakika skoru eksik','conflicting_regular_score':'Normal süre skorları çelişkili','conflicting_api_rows':'API kayıtları çelişkili'}
    st.warning('Eksik sonuçlar tahmin arşivinden silinmedi. Birikimli API sonuçlarını tekrar getirerek yeniden sorgulayabilirsiniz.')
    st.dataframe(pd.DataFrame([{'Maç ID':d['match_id'],'Maç':d['match'],'Lig':d['league'],'API durumu':d['api_status'],'Neden':reasons.get(d['reason'],d['reason']),'Uyuşmayan alanlar':', '.join(d['identity_differences']),'Sorgu denemesi':len(d['attempts'])} for d in missing]),hide_index=True)
    with st.expander('Eksik maçların ayrıntılı API teşhisi'):
        st.json(missing)


def v27_evaluate(rows,labels,source,now=None):
    now=pd.Timestamp.now(tz='UTC') if now is None else v27_time(now);common=[];missing_market=0;pending=0;settled=0
    for r in rows:
        fid=r['match_id']
        if fid not in labels or now<v27_time(r['kickoff_utc'])+pd.Timedelta(hours=3):pending+=1;continue
        if labels[fid] not in (0,1,2):raise ValueError('Geçersiz sonuç etiketi.')
        settled+=1
        if r['predictions']['market'] is None:missing_market+=1;continue
        common.append({**r,'result':labels[fid]})
    n=len(common);result={'protocol':V27_PROTOCOL,'status':'RESEARCH_ONLY_NO_AUTOMATIC_PROMOTION','result_source':source,'total_archived':len(rows),'settled_n':settled,'pending_or_missing_results':pending,'missing_market_n':missing_market,'common_n':n,'unused_result_ids':sorted(set(labels)-{r['match_id'] for r in rows}),'metrics':{},'class_metrics':{},'league_metrics':{},'fallback_counts':{},'hybrid':{'status':'insufficient_archive'},'promotion_authorized':False,'notes':['Ortak örneklem: tüm adaylar ve en az üç bahis sağlayıcılı piyasa.','SHA-256 yerel bütünlük kontrolüdür; zaman ve sonuç kaynağı bağımsız doğrulanmış değildir.','200 maç asgari araştırma eşiğidir, kabul için tek başına yeterli değildir.','Katsayılar hiçbir koşulda otomatik olarak üretime aktarılmaz.']}
    if not n:return result
    y=np.asarray([r['result'] for r in common]);preds={k:np.array([r['predictions'][k] for r in common]) for k in V27_NAMES}
    result['metrics']={k:v26_metrics(p,y) for k,p in preds.items()};result['class_metrics']={k:v27_class_metrics(p,y) for k,p in preds.items()}
    for lid in sorted({r['league_id'] for r in common}):
        mask=np.array([r['league_id']==lid for r in common]);result['league_metrics'][str(lid)]={'n':int(mask.sum()),'name':next(r['league'] for r in common if r['league_id']==lid),'metrics':{k:v26_metrics(p[mask],y[mask]) for k,p in preds.items()}}
    # Target weighting: domestic league 60%, European big five 40%; cups separate.
    domestic=np.array([r['league_id']==203 for r in common]);europe=np.array([r['league_id'] in (39,78,140,135,61) for r in common])
    result['sportoto_reference']={'domestic_n':int(domestic.sum()),'europe_n':int(europe.sum()),'weights':[.6,.4],'metrics':{},'status':'insufficient_groups'}
    if domestic.any() and europe.any():
        ref=result['sportoto_reference'];ref['status']='descriptive_only'
        for k,p in preds.items():
            d=v26_metrics(p[domestic],y[domestic]);e=v26_metrics(p[europe],y[europe]);ref['metrics'][k]={m:.6*d[m]+.4*e[m] for m in ('log_loss','brier','accuracy') if m in d and m in e}
    result['league_class_metrics']={str(lid):{k:v27_class_metrics(p[mask],y[mask]) for k,p in preds.items()} for lid in sorted({r['league_id'] for r in common}) for mask in [np.array([r['league_id']==lid for r in common])]}
    result['fallback_counts']={k:sum(k in r['fallback'] for r in common) for k in sorted({k for r in common for k in r['fallback']})}
    # Paired ISO-week block bootstrap; exploratory, not multiple-comparison adjusted.
    buckets={}
    for i,r in enumerate(common):
        wk=v27_time(r['kickoff_utc']).isocalendar();buckets.setdefault((wk.year,wk.week),[]).append(i)
    result['weeks']=len(buckets)
    if len(buckets)>=8:
        rng=np.random.default_rng(2700);blocks=list(buckets.values());base=-np.log(np.clip(preds['market'][np.arange(n),y],1e-12,1));ci={}
        for k in ('score_raw','score_cal','xg_raw','xg_cal','team_poisson','dc'):
            diff=-np.log(np.clip(preds[k][np.arange(n),y],1e-12,1))-base;sums=np.array([diff[b].sum() for b in blocks]);sizes=np.array([len(b) for b in blocks]);z=rng.integers(0,len(blocks),size=(3000,len(blocks)));means=sums[z].sum(1)/sizes[z].sum(1);ci[k]={'delta_log_loss_vs_market':float(diff.mean()),'ci95':np.quantile(means,[.025,.975]).tolist()}
        result['paired_week_bootstrap']=ci
    # Split by whole capture dates; earlier training results must precede later capture by 6h.
    if n>=200 and len({r.get('history_policy',V276_LEGACY_POLICY) for r in common})>1:
        result['hybrid']={'status':'mixed_training_policy_no_hybrid'}
    elif n>=200:
        dates=sorted({v27_time(r['snapshot_utc']).floor('D') for r in common});cut=dates[len(dates)//2];test=[r for r in common if v27_time(r['snapshot_utc'])>=cut];train=[r for r in common if v27_time(r['snapshot_utc'])<cut and v27_time(r['kickoff_utc'])+pd.Timedelta(hours=6)<=cut]
        if min(len(train),len(test))>=100:
            from scipy.optimize import minimize
            keys=('market','xg_raw','team_poisson','dc')
            def arr(z):return np.array([[r['predictions'][k] for k in keys] for r in z],float)
            x=arr(train);z=arr(test);yt=np.array([r['result'] for r in train]);ys=np.array([r['result'] for r in test]);fit=minimize(lambda w:v26_metrics(np.einsum('nki,k->ni',x,w),yt)['log_loss'],[1.,0.,0.,0.],bounds=[(0,1)]*4,constraints=[{'type':'eq','fun':lambda w:w.sum()-1}],method='SLSQP',options={'ftol':1e-9})
            if fit.success and np.isfinite(fit.x).all():
                w=np.maximum(fit.x,0);w/=w.sum();blend=np.einsum('nki,k->ni',z,w);result['hybrid']={'status':'retrospective_archive_holdout_only','split_utc':cut.isoformat(),'train_n':len(train),'test_n':len(test),'gap_excluded':n-len(train)-len(test),'weights':dict(zip(keys,w.tolist())),'test_metrics':{**{k:v26_metrics(z[:,i,:],ys) for i,k in enumerate(keys)},'hybrid':v26_metrics(blend,ys)}}
        else:result['hybrid']={'status':'insufficient_chronological_split','train_n':len(train),'test_n':len(test),'split_utc':cut.isoformat()}
    result['rows']=[{'match_id':r['match_id'],'kickoff_utc':r['kickoff_utc'],'snapshot_sha256':r['snapshot_sha256'],'league_id':r['league_id'],'result':r['result'],'predictions':r['predictions'],'fallback':r['fallback'],'history_policy':r.get('history_policy',V276_LEGACY_POLICY)} for r in common]
    result['history_policy_metrics']={}
    for policy in sorted({r.get('history_policy',V276_LEGACY_POLICY) for r in common}):
        mask=np.array([r.get('history_policy',V276_LEGACY_POLICY)==policy for r in common]);result['history_policy_metrics'][policy]={'n':int(mask.sum()),'metrics':{k:v26_metrics(p[mask],y[mask]) for k,p in preds.items()}}
    result['fallback_model_metrics']={}
    for k,p in preds.items():
        fallback_key={'score_raw':'score','score_cal':'score','xg_raw':'xg','xg_cal':'xg'}.get(k,k)
        mask=np.array([fallback_key in r['fallback'] for r in common]);result['fallback_model_metrics'][k]={name:{'n':int(m.sum()),'metrics':v26_metrics(p[m],y[m]) if m.any() else {}} for name,m in [('fallback',mask),('native',~mask)]}
    return result


def v27_archive_panel(api_key=None):
    with st.expander('2. Arşiv ve sonuç karşılaştırması',expanded=False):
        st.caption('İlk maçtan önce kaydedilmiş v27 JSON dosyalarını birlikte yükleyin. Streamlit oturumuna güvenmeyin; dosyaları dışarıda saklayın. v26 denetim raporu tahmin arşivi değildir.')
        uploads=st.file_uploader('v27 maç öncesi arşivleri (çoklu)',type=['json'],accept_multiple_files=True,key='v27_archives')
        if not uploads:return
        try:rows=v27_archive_rows([json.loads(u.getvalue()) for u in uploads]);signature=v27_digest(sorted({r['snapshot_sha256'] for r in rows}))
        except Exception as exc:st.error('Arşiv reddedildi: '+str(exc));return
        st.caption(f'{len(rows)} benzersiz maç; yerel bütünlük ve zaman kontrolü geçti.')
        st.download_button('Sonuç CSV şablonu',pd.DataFrame([{'match_id':r['match_id'],'result':'','match':r['match']} for r in rows]).to_csv(index=False).encode('utf-8-sig'),file_name='V27_SONUCLAR.csv',key='v27_template')
        csv=st.file_uploader('Sonuç CSV (isteğe bağlı, 1/X/2)',type=['csv'],key='v27_results')
        csv_signature=hashlib.sha256(csv.getvalue()).hexdigest() if csv else None
        c1,c2=st.columns(2)
        manual=c1.button('CSV ile değerlendir',disabled=csv is None,key='v27_eval_csv');auto=c2.button('API sonuçlarını getir ve değerlendir',disabled=not api_key,key='v27_eval_api')
        if manual or auto:
            st.session_state.pop('v27_eval',None)
            try:
                labels,src=(v27_outcomes_csv(pd.read_csv(csv,dtype=str)),{'source':'USER_CSV_UNVERIFIED','sha256':csv_signature}) if manual else v27_fetch_results(rows,api_key)
                st.session_state['v27_eval']=(signature,csv_signature,v27_evaluate(rows,labels,src))
            except Exception as exc:st.error(str(exc))
        saved=st.session_state.get('v27_eval')
        if saved and saved[:2]==(signature,csv_signature):
            result=saved[2];st.write(f"Ortak sonuçlanmış maç: {result['common_n']} / {result['total_archived']} (asgari hedef: 200)");v2751_show_missing(result)
            if result['metrics']:
                st.dataframe(pd.DataFrame([{'Model':k,**v} for k,v in result['metrics'].items()]).sort_values('log_loss'),hide_index=True,use_container_width=True)
                st.dataframe(pd.DataFrame([{'Model':k,'MS X ortalama %':100*v['X']['mean_p'],'MS X gerçekleşen %':100*v['X']['observed'],'MS X Brier':v['X']['brier'],'MS X ECE':v['X']['ece_10'],'MS X tercih':v['X']['argmax_n'],'MS X doğru':v['X']['correct_argmax_n']} for k,v in result['class_metrics'].items()]),hide_index=True,use_container_width=True)
            ref=result.get('sportoto_reference',{});st.write('Spor Toto referansı (%60 Türkiye / %40 Avrupa):',ref.get('status'))
            if ref.get('metrics'):st.dataframe(pd.DataFrame([{'Model':k,**v} for k,v in ref['metrics'].items()]).sort_values('log_loss'),hide_index=True)
            st.write('Hibrit araştırma durumu:',result['hybrid']['status']);st.caption('Otomatik model kabulü ve kupon entegrasyonu kapalıdır.')
            st.download_button('v27 performans raporunu indir',json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False).encode(),file_name='SPOR_TOTO_V27_PERFORMANS_DENETIM.json',key='v27_eval_download')


def v27_panel(api_key,ids=None,matches=None):
    st.subheader('v27.0 — Maç Öncesi Araştırma ve Arşiv')
    st.info('Yeni model yalnız araştırma kaydı üretir. Eski kupon motoru değişmez. İlk maçtan en az 30 dakika önce tamamlanması gerekir.')
    ids=list(ids if ids is not None else [int(m['id']) for m in st.session_state.secilen_15_mac]);valid=1<=len(ids)<=20 and len(set(ids))==len(ids) and all(i>0 for i in ids)
    st.caption(f'Seçilen maç: {len(ids)} (1–20) | Yeni kayıt ayrı JSON olarak indirilir.')
    if st.button('1. Maç öncesi araştırma kaydını oluştur',disabled=not api_key or not valid,key='v27_capture',type='primary'):
        st.session_state.pop('v27_snapshot',None)
        try:st.session_state['v27_snapshot']=v27_collect(ids,api_key,matches)
        except Exception as exc:st.error('Araştırma kaydı oluşturulamadı: '+str(exc))
    snap=st.session_state.get('v27_snapshot')
    if snap:
        try:
            obj=v27_verify(snap)
            if obj['selected_fixture_ids']!=ids:st.warning('Kayıt önceki bültene ait; yeni seçimle karıştırmayın.')
            else:
                pretty=lambda p:' / '.join(f'{100*x:.1f}' for x in p) if p is not None else 'Eksik'
                st.dataframe(pd.DataFrame([{'Maç':r['match'],'Piyasa':pretty(r['predictions']['market']),'Skor/Elo ham':pretty(r['predictions']['score_raw']),'xG ham':pretty(r['predictions']['xg_raw']),'xG kalibre':pretty(r['predictions']['xg_cal']),'Poisson':pretty(r['predictions']['team_poisson']),'DC':pretty(r['predictions']['dc']),'Eksik/geçiş':', '.join(r['fallback'])} for r in obj['records']]),hide_index=True,use_container_width=True)
                st.caption(f"Kayıt UTC: {obj['snapshot_utc']} | Eğitim: {obj['training']['train_n']} | Kalibrasyon: {obj['training']['calibration_n']} | Sorgu sayacı: {obj['request_upper_bound']}")
                st.download_button('Maç öncesi v27 JSON kaydını indir',json.dumps(snap,ensure_ascii=False,indent=2,allow_nan=False).encode(),file_name='SPOR_TOTO_V27_MAC_ONCESI_'+v27_time(obj['snapshot_utc']).strftime('%Y%m%d_%H%M%S')+'.json',key='v27_capture_download')
                st.caption('Dosyayı değiştirmeden dışarıda saklayın. Özet hash, dış zaman damgası yerine geçmez.')
        except Exception as exc:st.error(str(exc))
    v27_archive_panel(api_key)


V272_LEAGUES = {203:'Türkiye Süper Lig',39:'Premier League',78:'Bundesliga',140:'La Liga',135:'Serie A',61:'Ligue 1',2:'Şampiyonlar Ligi',3:'Avrupa Ligi',848:'Konferans Ligi'}

def v272_batches(matches):
    # Same league per batch: predictable history volume; chronological ordering.
    groups={}
    for m in sorted(matches,key=lambda m:(m['tarih'],m['saat'],int(m['id']))):
        groups.setdefault(int(m['lig_id']),[]).append(int(m['id']))
    return sorted([v[i:i+20] for v in groups.values() for i in range(0,len(v),20)],key=lambda v:next((m['tarih']+' '+m['saat'] for m in matches if int(m['id'])==v[0]),''))

V273_PRIORITY = (203,39,78,140,135,61,2,3,848,204,40,88,94,144,179,103,218,197,119,106)

# v27.5: research-only league expansion. No production league changes.
V275_COUNTRIES = frozenset(('Turkey','England','Germany','Spain','Italy','France','Netherlands','Portugal','Belgium','Scotland','Austria','Switzerland','Denmark','Norway','Sweden','Finland','Poland','Czech-Republic','Czech Republic','Greece','Croatia','Serbia','Romania','Hungary','Ukraine','Slovakia','Slovenia','Brazil','Argentina','USA','Mexico','Japan','South-Korea','South Korea','Australia','Saudi-Arabia','Saudi Arabia'))
V275_CUP_NAMES = frozenset(('cup','national cup','fa cup','league cup','efl cup','carabao cup','dfb pokal','dfb-pokal','copa del rey','coppa italia','coupe de france','taca de portugal','taca da liga','turkiye kupasi','turkish cup','knvb beker','beker van belgie','crocky cup','scottish cup','league cup','schweizer pokal','ofb cup','dbu pokalen','nm cupen','svenska cupen','puchar polski','mol cup','greek cup','copa do brasil','copa argentina','us open cup','emperor cup','j league cup','australia cup'))
V275_LEAGUE_PATTERN = re.compile(r'^(?:premier league|premiership|super lig|super league(?: 1)?|superliga|superligaen|bundesliga|2\. bundesliga|la liga(?: 2)?|segunda division|serie [ab]|ligue [12]|eredivisie|eerste divisie|primeira liga|liga portugal(?: 2)?|segunda liga|pro league|jupiler pro league|championship|league one|league two|1\. liga|first league|first division|first division a|allsvenskan|eliteserien|veikkausliiga|ekstraklasa|fortuna liga|chance liga|hnl|liga i|liga 1|liga profesional argentina|liga profesional|major league soccer|mls|liga mx|j1 league|j2 league|k league [12]|a-league(?: men)?|saudi pro league|pro liga|1\. lig)$')
V275_EXCLUDE = re.compile(r'\b(?:women|woman|femenin\w*|feminin\w*|frauen|damen|ladies|female|youth|junior\w*|juvenil\w*|reserve\w*|amateur\w*|regional\w*|friendly|friendlies|university|college|academy|development|u[- ]?\d{2}|under[- ]?\d{2}|futsal|beach)\b')


def v275_name(x):
    return ' '.join(''.join(c for c in unicodedata.normalize('NFKD',str(x).casefold().replace('ı','i')) if not unicodedata.combining(c)).split())


# V27.6.2: verified identifiers from the 23 December diagnostic.
V2761_EXTRA={274:'Indonesia',291:'Iran',290:'Iran',296:'Thailand',278:'Malaysia',
             308:'Saudi-Arabia',310:'Albania',301:'United-Arab-Emirates',233:'Egypt',200:'Morocco'}

def v2761_valid_stats(f):
    try:
        teams={int(f['teams'][side]['id']) for side in ('home','away')}
        have={int(t['team']['id']) for t in f.get('statistics') or [] if v23_stats(t)}
        return len(teams)==2 and teams<=have
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError):
        return False

def v2761_probe(client,fixtures):
    # One batch distributed across the two seasons common to all history plans.
    sample=[fixtures[int(i)] for i in np.linspace(0,len(fixtures)-1,min(20,len(fixtures)),dtype=int)]
    originals={int(f['fixture']['id']):f for f in sample}
    if len(originals)<20:return 'sample_too_small',0,len(originals)
    if client.stopped or client.calls>=client.limit:return 'precheck_budget_limit',0,20
    data=client.get('fixtures',ids='-'.join(map(str,originals)))
    if client.stopped:return 'precheck_budget_limit',0,20
    if data is None:return 'sample_api_error',0,20
    valid=set()
    for f in data:
        try:
            fid=int(f['fixture']['id']);orig=originals.get(fid)
            if (orig and v27_identity(f)==v27_identity(orig) and f['fixture']['status']['short']=='FT'
                    and f['goals']==orig['goals'] and v2761_valid_stats(f)):valid.add(fid)
        except (ValueError,TypeError,KeyError,AttributeError,OverflowError):continue
    return ('sample_ok' if len(valid)>=16 else 'sample_below_80'),len(valid),20

def v275_tier(lid,country,name):
    name=v275_name(name)
    if V275_EXCLUDE.search(name):return None
    if lid in V273_PRIORITY[:6]:return 1
    if lid in V273_PRIORITY[6:]:return 2
    if lid in V2761_EXTRA and V2761_EXTRA[lid]==country:return 5
    if country not in V275_COUNTRIES:return None
    if name in V275_CUP_NAMES:return 3
    if V275_LEAGUE_PATTERN.fullmatch(name):return 4
    return None


def v275_time_reason(m,day,excluded,now):
    if m['durum']!='NS':return 'not_NS'
    if m['tarih']!=str(day):return 'other_date'
    if int(m['id']) in excluded:return 'already_archived'
    if datetime.fromisoformat(m['tarih']+'T'+m['saat']).replace(tzinfo=ZoneInfo('Europe/Istanbul'))<=now+timedelta(minutes=60):return 'within_60_min_or_past'
    return None


def v275_parse_fixtures(raw):
    out={};bad=0
    for f in raw:
        try:
            lg=f['league'];lid=int(lg['id']);season=int(lg['season']);fid=int(f['fixture']['id']);kick=v23_stamp(f).tz_convert('Europe/Istanbul')
            if pd.isna(kick) or fid<=0:raise ValueError('fixture')
            out[fid]={'id':fid,'lig_id':lid,'season':season,'country':str(lg.get('country','')),'lig':str(lg['name']),'tarih':kick.strftime('%Y-%m-%d'),'saat':kick.strftime('%H:%M'),'durum':str(f['fixture']['status']['short']).upper(),'ev':str(f['teams']['home']['name']),'dep':str(f['teams']['away']['name']),'tier':v275_tier(lid,str(lg.get('country','')),str(lg['name']))}
        except (KeyError,TypeError,ValueError,OverflowError):bad+=1
    return list(out.values()),bad


def v275_quality(client,lid,season,tier,cutoff,excluded,diag,second_pass=False):
    # Provider declarations are preliminary, not proof of actual coverage.
    data=client.get('leagues',id=lid,season=season)
    meta=next((x for x in data or [] if x.get('league',{}).get('id')==lid),None)
    if client.stopped:return 'precheck_budget_limit',0,[],[]
    if not meta:return 'league_metadata_unavailable',0,[],[]
    expected='Cup' if tier==3 else 'League' if tier in (4,5) else None
    if expected and meta.get('league',{}).get('type')!=expected:return 'competition_type_mismatch',0,[],[]
    cov=next((x.get('coverage') or {} for x in meta.get('seasons',[]) if x.get('year')==season),{})
    declared=(cov.get('fixtures') or {}).get('statistics_fixtures') is True
    diag.update(stats_declared=declared,odds_declared=cov.get('odds') is True)
    if cov.get('odds') is not True:return 'odds_coverage_not_declared',0,[],[]
    if not declared and not getattr(client,'extended',True):return 'statistics_coverage_not_declared',0,[],[]
    if not declared and not second_pass:return 'defer_probe',0,[],[]
    options,attempts=v276_history_options(client,lid,season,cutoff,excluded)
    if client.stopped or (not options and client.calls>=client.limit):return 'precheck_budget_limit',0,[],attempts
    if not options:return 'history_unavailable',0,[],attempts
    n=len(options[-1]['fixtures'])
    if n<50:return 'history_below_50_precheck',n,options,attempts
    if not options[-1]['rows']:return 'warmup_no_eligible_history',n,options,attempts
    if tier==5 or not declared:
        status,good,size=v2761_probe(client,options[0]['fixtures'])
        diag.update(sample_status=status,sample_valid=good,sample_n=size)
        if status!='sample_ok':return status,n,[],attempts
    return 'precheck_pass',n,options,attempts


def v275_plan(matches,day,excluded,now,client,target=15):
    rank={lid:i for i,lid in enumerate(V273_PRIORITY)};groups={};diagnostics={};chosen=[];total=0;selected_lids=set();checks=0;options_by_group={};checked_options={};selected_history=None;precheck={}
    for m in matches:
        g=(m['lig_id'],m['season']);d=diagnostics.setdefault(g,{'league_id':g[0],'season':g[1],'league':m['lig'],'country':m['country'],'tier':m['tier'],'received':0,'eligible_time':0,'selected':0,'history_n':None,'reasons':{}});d['received']+=1
        reason=v275_time_reason(m,day,excluded,now)
        if reason is None and m['tier'] is None:reason='outside_senior_research_policy'
        if reason:
            d['reasons'][reason]=d['reasons'].get(reason,0)+1;continue
        d['eligible_time']+=1;groups.setdefault(g,[]).append(m)
    order=sorted(groups,key=lambda g:(groups[g][0]['tier'],rank.get(g[0],999),min(x['saat'] for x in groups[g]),g))
    # Keep one slot open while pooled training remains insufficient; try next eligible league.
    # Probe undeclared competitions after existing declared ones, before new leagues.
    def scan_order():
        for expanded in (False,True):
            batch=[g for g in order if (diagnostics[g]['tier']==5)==expanded]
            yield from batch
            yield from (g for g in batch if diagnostics[g].get('decision')=='defer_probe')
    for g in scan_order():
        d=diagnostics[g];reason=None;n=0
        if len(chosen)>=target and selected_history is not None:reason='target_reached'
        elif client.calls>=client.limit or client.stopped:reason='precheck_budget_limit'
        elif g[0] in selected_lids:reason='multiple_seasons_same_league'
        else:
            deferred=d.get('decision')=='defer_probe'
            if not deferred:checks+=1
            reason,n,opts,attempts=v275_quality(client,*g,d['tier'],pd.Timestamp(now).tz_convert('UTC')-pd.Timedelta(hours=6),set(),d,deferred)
            if reason=='defer_probe':
                d['decision']=reason
                continue
            d.update(history_n=n,eligible_history_n=len(opts[-1]['rows']) if opts else 0,season_attempts=attempts)
            if reason=='precheck_pass':
                checked_options[g]=opts
                proposed={**options_by_group,g:opts};trial,check=v276_choose_history(proposed)
                if sum(len(x[0]['fixtures']) for x in proposed.values())>3000:reason='combined_history_above_3000_limit'
                elif selected_history is not None and trial is None:reason='would_invalidate_training_split'
                else:
                    room=target-len(chosen)-(1 if trial is None and target>1 else 0)
                    take=sorted(groups[g],key=lambda m:(m['saat'],m['id']))[:max(0,room)]
                    if take:
                        chosen.extend(take);options_by_group=proposed;selected_history=trial;precheck=check;selected_lids.add(g[0]);d['selected']=len(take);reason='precheck_pass_selected'
                        if trial is not None and len(chosen)<target:
                            # Fill remaining slots from already approved groups, in priority order.
                            for gg in order:
                                if gg not in options_by_group:continue
                                existing={m['id'] for m in chosen};extra=[m for m in sorted(groups[gg],key=lambda m:(m['saat'],m['id'])) if m['id'] not in existing][:target-len(chosen)]
                                chosen.extend(extra);diagnostics[gg]['selected']+=len(extra)
                    else:reason='reserve_slot_for_training_history'
        d['decision']=reason
    if chosen and selected_history is None:
        for d in diagnostics.values():
            if d['selected']:d['selected']=0;d['decision']='combined_eligible_history_insufficient'
        chosen=[]
    if not chosen:
        # A previous insufficient group may consume capacity; try a self-sufficient alternative.
        for g in order:
            if g not in checked_options:continue
            trial,check=v276_choose_history({g:checked_options[g]})
            if trial is None:continue
            chosen=sorted(groups[g],key=lambda m:(m['saat'],m['id']))[:target];selected_history=trial;precheck=check
            diagnostics[g]['selected']=len(chosen);diagnostics[g]['decision']='alternate_training_group_selected';break
    if selected_history:
        for m in chosen:
            diag=diagnostics[m['lig_id'],m['season']]
            if diag.get('sample_status')=='sample_ok':m['coverage_probe']={k:diag[k] for k in ('sample_n','sample_valid','stats_declared')}
        for g,o in selected_history.items():diagnostics[g].update(planned_seasons=o['seasons'],planned_eligible_n=len(o['rows']))
    for d in diagnostics.values():d.setdefault('decision','no_time_or_policy_eligible_fixture')
    return chosen,{'received_unique':len(matches),'chosen_n':len(chosen),'history_precheck_n':precheck.get('raw_n',0),'training_precheck':precheck,'league_checks':checks,'request_upper_bound':client.calls,'quota_stopped':client.stopped,'api_errors':[e.split(' / ')[0] for e in client.errors],'leagues':list(diagnostics.values()),'note':'2–5 sezon, 5 önceki maç ve 6 saat boşluk ile eğitim/kalibrasyon ön kontrolü. Gerçek istatistik kapsamı ve model eğitimi kayıt sırasında doğrulanır.'}


class V2762ScanClient(V27Client):
    """Daily selection only. Cached responses count toward the conservative scan cap."""
    plan=7500
    reserve=100
    maximum=120

    def __init__(self,key):
        super().__init__(key,limit=self.maximum)
        self.last_live=None
        self.initial_remaining=None
        self.stop_reason=None

    def apply_budget(self,remaining,stamp):
        if remaining is None:
            if self.last_live is None:self.limit=min(self.limit,60)
            return
        observed=v27_time(stamp)
        if self.last_live is not None and observed<=self.last_live:return
        self.last_live=observed
        self.remaining=max(0,int(remaining))
        if self.calls==1:self.initial_remaining=self.remaining
        self.limit=min(self.limit,self.calls+max(0,self.remaining-self.reserve))
        if self.remaining<=self.reserve:
            self.stop_reason='daily_reserve'
            self.stopped=True

    def get(self,endpoint,**params):
        k=(endpoint,tuple(sorted(params.items())))
        if k in self.memo:return self.memo[k]
        if self.stopped or self.calls>=self.limit:return None
        self.calls+=1
        try:
            data,remaining,stamp=_v23_cached(self.key,*k)
            self.apply_budget(remaining,stamp)
            self.timestamps[k]=stamp
        except Exception as exc:
            data=None
            code=getattr(getattr(exc,'response',None),'status_code',None)
            self.errors.append(f'{endpoint}: {type(exc).__name__} ({code})')
            if code in (401,403,429) or len(self.errors)>=15:
                self.stopped=True
                self.stop_reason='api_stop'
        self.memo[k]=data
        return data

def v275_scan(day,key,excluded,target=15,extended=True):
    client=V2762ScanClient(key)
    raw,stamp=client.fresh('fixtures',date=str(day),timezone='Europe/Istanbul')
    client.apply_budget(client.remaining,stamp)
    matches,bad=v275_parse_fixtures(raw)
    client.extended=extended
    if not extended:
        for m in matches:
            if m['tier']==5:m['tier']=None
    chosen,report=v275_plan(matches,day,excluded,datetime.now(ZoneInfo('Europe/Istanbul')),client,target)
    unfinished=[d for d in report['leagues'] if d['decision']=='precheck_budget_limit']
    reason=client.stop_reason
    if unfinished and not reason:
        reason=('scan_cap' if client.limit==client.maximum else
                'unknown_quota_cap' if client.initial_remaining is None and client.limit==60 else 'daily_reserve')
    report.update(plan_per_day=client.plan,scan_max=client.maximum,daily_reserve=client.reserve,
                  first_remaining=client.initial_remaining,last_reported_remaining=client.remaining,
                  budget_stop_reason=reason,unfinished_leagues=len(unfinished),
                  unfinished_matches=sum(d['eligible_time'] for d in unfinished))
    report.update(version='27.6.2',extended=extended,scan_request_limit=client.limit,api_raw_n=len(raw),invalid_rows=bad,date=str(day),scope='SELECTION_DIAGNOSTICS_ONLY')
    return chosen,report


def v275_show_diagnostics(report,key_suffix):
    if not report or 'leagues' not in report:return
    st.write(f"API: {report['api_raw_n']} maç | Ön seçim: {report['chosen_n']} | Lig kontrolü: {report['league_checks']}")
    if report.get('version')=='27.6.2':
        extra=[d for d in report['leagues'] if d['tier']==5]
        st.caption(f"Ek liglerde ön aday {sum(d['eligible_time'] for d in extra)} · Seçilen {sum(d['selected'] for d in extra)} · Sorgu üst sınırı {report['request_upper_bound']}/{report['scan_request_limit']}")
        balance=report['last_reported_remaining']
        st.caption(f"Günlük plan 7.500 · API’nin son bildirdiği kalan {balance if balance is not None else 'bilinmiyor'} · Korunan pay 100. Tarama sayacı önbellekten gelen sorguları da içerebilir.")
        why=report.get('budget_stop_reason')
        if why:
            label={'scan_cap':'120 sorguluk tarama sınırına ulaşıldı.',
                   'daily_reserve':'Günlük kota koruması devreye girdi.',
                   'unknown_quota_cap':'İlk yanıtta kota bilgisi yoktu. Tarama 60 sorguyla sınırlandı.',
                   'api_stop':'API erişim veya hız sınırı nedeniyle tarama durdu.'}[why]
            st.warning(f"{label} Kontrolü tamamlanamayan lig/sezon sayısı {report['unfinished_leagues']}, maç sayısı {report['unfinished_matches']}.")
        if report.get('api_errors'):st.warning('Bazı API istekleri başarısız oldu. Ayrıntılar teşhis dosyasında.')
    with st.expander('Lig bazında seçim ve eleme teşhisi',expanded=not report['chosen_n']):
        tr={'not_NS':'Başlamış / NS değil','other_date':'Tarih farklı','already_archived':'Arşivde var','within_60_min_or_past':'60 dk tamponu','outside_senior_research_policy':'Araştırma havuzu dışında','precheck_pass_selected':'Ön kontrol geçti / seçildi','target_reached':'15 maç hedefi doldu','precheck_budget_limit':'API ön kontrol sınırı','multiple_seasons_same_league':'Aynı lig farklı sezon','league_metadata_unavailable':'Lig kapsam bilgisi yok','competition_type_mismatch':'Organizasyon tipi uyuşmuyor','statistics_coverage_not_declared':'İstatistik kapsamı beyan edilmemiş','odds_coverage_not_declared':'Piyasa kapsamı beyan edilmemiş','history_unavailable':'Geçmiş veri alınamadı','history_below_50_precheck':'50 ham geçmiş maçtan az','history_above_3000_limit':'3000 geçmiş maç sınırı','combined_history_above_3000_limit':'Toplam geçmiş 3000 sınırı','combined_history_below_200':'Toplam ham geçmiş 200 altında','combined_eligible_history_insufficient':'Uygun eğitim/kalibrasyon yetersiz','warmup_no_eligible_history':'5 maç geçmiş şartını sağlayan eğitim satırı yok','would_invalidate_training_split':'Mevcut uygun eğitim ayrımını bozuyor','alternate_training_group_selected':'Alternatif uygun eğitim grubu seçildi','reserve_slot_for_training_history':'Eğitim geçmişi için yer ayrıldı','no_time_or_policy_eligible_fixture':'Zaman / havuz filtresi'}
        tr.update(sample_below_80='Örneklemde %80 sağlanmadı',sample_api_error='İstatistik sorgusu başarısız',sample_too_small='20 geçmiş maç yok')
        table=[{'Lig ID':d['league_id'],'Örneklem':str(d['sample_valid'])+'/'+str(d['sample_n']) if 'sample_n' in d else '—','Lig':d['league'],'Ülke':d['country'],'Sezon':d['season'],'Kademe':d['tier'],'Gelen':d['received'],'Ön uygun':d['eligible_time'],'Ham geçmiş':d['history_n'],'Uygun eğitim':d.get('planned_eligible_n',d.get('eligible_history_n')),'Sezonlar':', '.join(map(str,d.get('planned_seasons',[]))),'Seçilen':d['selected'],'Karar':tr.get(d['decision'],d['decision']),'Eleme':'; '.join(f'{tr.get(k,k)}: {v}' for k,v in d['reasons'].items())} for d in report['leagues']]
        st.dataframe(pd.DataFrame(table),hide_index=True,use_container_width=True)
        st.caption(report['note']);st.json({k:v for k,v in report.items() if k!='leagues'})
        st.download_button('Lig filtre teşhis JSON indir',json.dumps(report,ensure_ascii=False,indent=2).encode(),file_name='V2762_LIG_TESHIS_'+report['date']+'.json',key='v275_diag_'+key_suffix)


def v273_group_metrics(rows, labels, now):
    groups={}
    for r in rows:groups.setdefault(r['snapshot_sha256'],[]).append(r)
    out=[]
    for digest, group in groups.items():
        if len(group)!=15:continue
        settled=all(r['match_id'] in labels and now>=v27_time(r['kickoff_utc'])+pd.Timedelta(hours=3) for r in group)
        item={'snapshot_sha256':digest,'test_id':group[0].get('daily_test_id',digest[:12]),'n':15,'status':'pending' if not settled else 'settled','hits':{}}
        if settled:
            for k in V27_NAMES:
                if all(r['predictions'][k] is not None for r in group):
                    item['hits'][k]=sum(int(np.argmax(r['predictions'][k]))==labels[r['match_id']] for r in group)
        out.append(item)
    return out

def v275_strata(result):
    groups={'sportoto_core':[], 'original_complement':[], 'extra_v2761':[], 'expanded_or_other':[]}
    for r in result.get('rows',[]):
        lid=r['league_id'];g='sportoto_core' if lid in V273_PRIORITY[:6] else 'original_complement' if lid in V273_PRIORITY[6:] else 'extra_v2761' if lid in V2761_EXTRA else 'expanded_or_other';groups[g].append(r)
    return {g:{'n':len(rr),'metrics':{k:v26_metrics([r['predictions'][k] for r in rr],[r['result'] for r in rr]) for k in V27_NAMES} if rr else {}} for g,rr in groups.items()}


def v273_daily_panel(key):
    today=datetime.now(ZoneInfo('Europe/Istanbul')).date()
    day=st.date_input('Günlük araştırma tarihi',value=today,min_value=today,key='v273_day')
    uploads=st.file_uploader('Birikimli orijinal araştırma arşivleri (JSON / ZIP)',type=['json','zip'],accept_multiple_files=True,key='v273_prior')
    snaps=st.session_state.setdefault('v273_snaps',[])
    try:
        prior=[]
        for u in uploads:
            if u.name.lower().endswith('.zip'):
                with zipfile.ZipFile(io.BytesIO(u.getvalue())) as z:
                    entries=[x for x in z.infolist() if x.filename.lower().endswith('.json')]
                    if sum(x.file_size for x in entries)>100_000_000:raise ValueError('ZIP açılmış boyutu 100 MB sınırını aşıyor.')
                    prior.extend(json.loads(z.read(x)) for x in entries)
            else:prior.append(json.loads(u.getvalue()))
        allsnaps=list({x['payload_sha256']:x for x in prior+snaps}.values());rows=v27_archive_rows(allsnaps)
    except Exception as exc:st.error('Arşiv: '+str(exc));return
    excluded={r['match_id'] for r in rows}
    st.caption(f'Arşiv: {len(excluded)} benzersiz maç. Önceki tüm arşivleri her yeni oturumda yükleyin.')
    extended=st.checkbox('Ek 10 ligi ve istatistik kapsamı belirtilmeyen organizasyonları denetle',value=True,key='v2761_extended')
    st.caption('Ek adaylarda 20 geçmiş maçtan en az 16’sı, kayıtta lig geçmişinin en az %80’i doğrulanır. Günlük plan 7.500 sorgu. Her taramada en fazla 120 sorgu kullanılır. İlk yanıtta kota bilgisi yoksa sınır 60 olur. Klasik 4 kademe: ana ligler, tamamlayıcı ligler/Avrupa kupaları, ulusal kupalar, diğer ligler. 2–5 sezon ve uygun eğitim satırı ön kontrolü. 60 dakika seçim tamponu ve 30 dakika kayıt kilidi korunur.')
    if st.button('Günün uygun maçlarını otomatik seç (hedef 15)',disabled=not key,key='v273_scan'):
        st.session_state.pop('v273_selection',None)
        try:
            chosen,diag=v275_scan(day,key,excluded,extended=extended)
            st.session_state['v273_selection']=(str(day),chosen,diag)
        except Exception as exc:st.error(str(exc))
    saved=st.session_state.get('v273_selection')
    if saved and len(saved)==3 and saved[0]==str(day) and saved[2].get('version')=='27.6.2' and saved[2].get('extended')==extended:
        v275_show_diagnostics(saved[2],'daily')
        chosen=[m for m in saved[1] if v275_time_reason(m,day,excluded,datetime.now(ZoneInfo('Europe/Istanbul'))) is None]
        st.write(f'{len(chosen)}/15 uygun maç')
        if chosen:
            traincheck=saved[2].get('training_precheck',{});st.caption(f"Eğitim ön kontrolü: {traincheck.get('eligible_n',0)} uygun tarihsel maç | Eğitim: {traincheck.get('train_n',0)} | Kalibrasyon: {traincheck.get('calibration_n',0)}. Gerçek istatistik kapsamı kayıt sırasında doğrulanır.")
        st.dataframe(pd.DataFrame(chosen,columns=['lig','tarih','saat','ev','dep']),hide_index=True)
        if not chosen:st.warning('Uygun maç yok. Başka tarih seçin veya daha sonra yeniden tarayın.')
        elif len(chosen)<15:st.info(f'{len(chosen)} maçlık ek araştırma paketi oluşturulabilir; standart 15 maç isabet tablosundan ayrı tutulur.')
        if st.button(f'{len(chosen)} maçın araştırma kaydını oluştur',disabled=not key or not chosen,key='v273_capture'):
            st.session_state.pop('v274_success',None);st.session_state.pop('v274_error',None)
            try:
                snap=v27_collect([int(m['id']) for m in chosen],key,chosen)
                obj=snap['payload'];obj['daily_test_id']='DAILY-'+str(day)+'-'+v27_digest(obj['selected_fixture_ids'])[:12];obj['research_mode']='ADAPTIVE_DAILY_V2762';obj['selection_tiers']={str(m['id']):m['tier'] for m in chosen};snap['payload_sha256']=v27_digest(obj)
                v27_verify(snap);v27_archive_rows(allsnaps+[snap]);snaps.append(snap);st.session_state['v274_success']=f'{len(chosen)} maç kaydedildi.';st.session_state.pop('v274_error',None);st.rerun()
            except Exception as exc:st.session_state['v274_error']=f'{type(exc).__name__}: {exc}'
    if st.session_state.get('v274_error'):st.error('Kayıt oluşturulamadı: '+st.session_state['v274_error'])
    if st.session_state.get('v274_success'):st.success(st.session_state['v274_success'])
    if allsnaps:
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
            for i,snap in enumerate(sorted(allsnaps,key=lambda x:(x['payload']['snapshot_utc'],x['payload_sha256'])),1):
                obj=snap['payload'];date=v27_time(obj['snapshot_utc']).tz_convert('Europe/Istanbul').strftime('%Y-%m-%d');n=len(obj['records'])
                z.writestr(f'TEST_{i:03d}_{date}_{n}_MAC_{snap["payload_sha256"][:12]}.json',json.dumps(snap,ensure_ascii=False,indent=2,allow_nan=False))
        st.download_button('Birikimli araştırma arşivini ZIP indir',buf.getvalue(),file_name=f'SPOR_TOTO_V2762_BIRIKIMLI_{len(rows)}_MAC.zip',key='v273_zip')
        signature=v27_digest(sorted(x['payload_sha256'] for x in allsnaps))
        if st.button('Birikimli API sonuçlarını getir ve değerlendir',disabled=not key,key='v273_eval'):
            st.session_state.pop('v273_report',None)
            try:
                labels,src=v27_fetch_results(rows,key);result=v27_evaluate(rows,labels,src);result['daily15_groups']=v273_group_metrics(rows,labels,pd.Timestamp.now(tz='UTC'));result['research_strata']=v275_strata(result);result['archive_packages']=[{'test_id':x['payload'].get('daily_test_id',x['payload_sha256'][:12]),'n':len(x['payload']['records']),'standard15':len(x['payload']['records'])==15,'settled_n':sum(r['match_id'] in labels for r in x['payload']['records']),'pending_n':sum(r['match_id'] not in labels for r in x['payload']['records'])} for x in allsnaps];st.session_state['v273_report']=(signature,result)
            except Exception as exc:st.error(str(exc))
        report=st.session_state.get('v273_report')
        if report and report[0]==signature:
            r=report[1];st.write(f"Ortak sonuçlanmış: {r['common_n']} / {r['total_archived']}");v2751_show_missing(r)
            if r['metrics']:st.dataframe(pd.DataFrame([{'Model':k,**v} for k,v in r['metrics'].items()]).sort_values('log_loss'),hide_index=True)
            ref=r.get('sportoto_reference',{});st.write('Spor Toto %60 / %40 referansı:',ref.get('status','insufficient_groups'))
            if ref.get('metrics'):st.dataframe(pd.DataFrame([{'Model':k,**v} for k,v in ref['metrics'].items()]),hide_index=True)
            st.caption('Araştırma katmanları (ortak sonuçlanmış maçlar): ana Spor Toto ligleri, eski tamamlayıcı ligler, 10 ek lig (extra_v2761) ve diğer ligler.')
            for group,stat in r.get('research_strata',{}).items():
                st.write(group,stat['n'])
                if stat['metrics']:st.dataframe(pd.DataFrame([{'Model':k,**v} for k,v in stat['metrics'].items()]).sort_values('log_loss'),hide_index=True)
            st.caption('Eğitim politikası bazında ortak örneklem (betimsel; farklı maç grupları)')
            for policy,stat in r.get('history_policy_metrics',{}).items():
                st.write(policy,stat['n']);st.dataframe(pd.DataFrame([{'Model':k,**v} for k,v in stat['metrics'].items()]).sort_values('log_loss'),hide_index=True)
            st.caption('Tüm araştırma paketleri (eksik maçlar dahil)');st.dataframe(pd.DataFrame(r.get('archive_packages',[])),hide_index=True)
            st.caption('15 maçlık grup isabeti: her modelin en yüksek olasılıklı tek tercihi; kupon performansı değildir.')
            st.dataframe(pd.DataFrame([{'Test':g['test_id'],'Durum':g['status'],**g['hits']} for g in r['daily15_groups']]),hide_index=True)
            st.download_button('Birikimli performans JSON indir',json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False).encode(),file_name='SPOR_TOTO_V2762_PERFORMANS.json',key='v273_report_download')

def v274_replay_test(snapshots):
    # Read-only replay. Never creates or modifies a prematch prediction archive.
    rows=v27_archive_rows(snapshots)
    if not rows:raise ValueError('Arşiv boş.')
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
        for i,snap in enumerate(snapshots):
            z.writestr(f'replay_{i}.json',json.dumps(snap,ensure_ascii=False,allow_nan=False))
    with zipfile.ZipFile(io.BytesIO(buf.getvalue())) as z:
        reread=[json.loads(z.read(n)) for n in z.namelist()]
    other=v27_archive_rows(reread)
    if v27_digest(rows)!=v27_digest(other):raise ValueError('JSON/ZIP yeniden okuma uyuşmazlığı.')
    return {'scope':'TECHNICAL_ONLY_NOT_PERFORMANCE','mode':'ARCHIVE_REPLAY','status':'ok','steps':[
        {'step':'SHA256 and archive validation','status':'ok','n':len(rows)},
        {'step':'stored model parameter replay','status':'ok','note':'Score/xG raw and calibrated predictions recomputed; other models checked for probability validity only.'},
        {'step':'JSON/ZIP roundtrip','status':'ok'}],
        'models_with_probability':{k:sum(r['predictions'][k] is not None for r in rows) for k in V27_NAMES},
        'live_api_tested':False,'fresh_training_tested':False,'new_predictions_archived':0}


def v274_technical_panel(key):
    st.info('Teknik denemeler performans arşivine eklenmez. Arşiv testi API gerektirmez; canlı test API kotası kullanır.')
    mode=st.radio('Teknik test türü',['Mevcut arşivle çevrimdışı doğrulama','Canlı API ve yeni model analizi'],key='v2741_tech_mode')
    if mode.startswith('Mevcut'):
        uploads=st.file_uploader('Orijinal araştırma arşivleri (JSON / ZIP)',type=['json','zip'],accept_multiple_files=True,key='v2741_replay_files')
        if st.button('Arşiv teknik testini çalıştır',disabled=not uploads,key='v2741_replay_run'):
            try:
                snaps=[]
                for u in uploads:
                    if u.name.lower().endswith('.zip'):
                        with zipfile.ZipFile(io.BytesIO(u.getvalue())) as z:
                            entries=[x for x in z.infolist() if x.filename.lower().endswith('.json')]
                            if sum(x.file_size for x in entries)>100_000_000:raise ValueError('ZIP açılmış boyutu 100 MB sınırını aşıyor.')
                            snaps.extend(json.loads(z.read(x)) for x in entries)
                    else:snaps.append(json.loads(u.getvalue()))
                report=v274_replay_test(snaps)
            except Exception as exc:report={'scope':'TECHNICAL_ONLY_NOT_PERFORMANCE','mode':'ARCHIVE_REPLAY','status':'failed','error':f'{type(exc).__name__}: {exc}'}
            st.session_state['v2741_replay_report']=report
        report=st.session_state.get('v2741_replay_report')
        if report:
            if report['status']=='ok':st.success('Arşiv doğrulaması başarılı. Canlı API/yeni eğitim bu testte sınanmadı.')
            else:st.error(report['error'])
            st.json(report)
            st.download_button('Arşiv teknik test raporunu indir',json.dumps(report,ensure_ascii=False,indent=2).encode(),file_name='V275_ARSIV_TEKNIK_TEST.json',key='v2741_replay_download')
        return
    day=st.date_input('Teknik test tarihi',value=datetime.now(ZoneInfo('Europe/Istanbul')).date(),key='v274_tech_day')
    if st.button('Canlı teknik testi çalıştır (uygun paket)',disabled=not key,key='v274_tech_run'):
        report={'scope':'TECHNICAL_ONLY_NOT_PERFORMANCE','mode':'LIVE_API','steps':[],'date':str(day)}
        try:
            chosen,diag=v275_scan(day,key,set())
            report['steps'].append({'step':'API fixture scan','status':'ok','n':diag['api_raw_n']})
            report['selection_diagnostics']=diag
            if chosen:
                pass # Preserve the jointly prechecked training package.
            if not chosen:
                report['status']='partial';report['error']='API taraması başarılı; uygun maç yok. Canlı model testi atlandı. Arşiv teknik testi kullanılabilir.'
            else:
                report['steps'].append({'step':'selection','status':'ok','fixture_ids':[int(m['id']) for m in chosen]})
                snap=v27_collect([int(m['id']) for m in chosen],key,chosen);v27_verify(snap)
                report['steps'].append({'step':'model and snapshot verification','status':'ok'})
                buf=io.BytesIO()
                with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:z.writestr('technical.json',json.dumps(snap,allow_nan=False))
                with zipfile.ZipFile(io.BytesIO(buf.getvalue())) as z:v27_verify(json.loads(z.read('technical.json')))
                report['steps'].append({'step':'JSON/ZIP roundtrip','status':'ok'});report['status']='ok'
        except Exception as exc:report['status']='failed';report['error']=f'{type(exc).__name__}: {exc}'
        st.session_state['v2741_live_report']=report
    report=st.session_state.get('v2741_live_report')
    if report:
        if report['status']=='ok':st.success('Canlı teknik test başarılı. Performans arşivi değiştirilmedi.')
        elif report['status']=='partial':st.warning(report['error'])
        else:st.error(report['error'])
        v275_show_diagnostics(report.get('selection_diagnostics'),'live')
        st.json(report)
        st.download_button('Canlı teknik test raporunu indir',json.dumps(report,ensure_ascii=False,indent=2).encode(),file_name='V275_CANLI_TEKNIK_TEST.json',key='v2741_live_download')

def v27_standalone():
    st.title('Spor Toto AI PRO v27.6.2 — Adaptif tarihsel eğitim ve araştırma')
    key=st.sidebar.text_input('API-Football PRO anahtarı',type='password',key='v27_standalone_key')
    source=st.radio('Araştırma kaynağı',['Adaptif günlük araştırma (1–15 maç)','Otomatik lig ve tarih taraması','Mevcut seçim / JSON yedeği','Fikstür ID gir','Teknik sistem testi'],key='v272_source')
    if source=='Teknik sistem testi':
        v274_technical_panel(key);return
    if source=='Adaptif günlük araştırma (1–15 maç)':
        v273_daily_panel(key);return
    if source!='Otomatik lig ve tarih taraması':
        ids=[]
        try:
            if source.startswith('Mevcut'):
                f=st.file_uploader('Oturum JSON (yalnız maç ID)',type=['json'],key='v27_selection_upload')
                if f:
                    obj=json.loads(f.getvalue());obj=obj.get('payload',obj);ids=[int(x['id']) for x in obj.get('secilen_15_mac',[])] or [int(x) for x in obj.get('secilen_mac_idleri',[])] or [int(x) for x in obj.get('selected_fixture_ids',[])]
                else:ids=[int(m['id']) for m in st.session_state.get('secilen_15_mac',[])]
            else:
                raw=st.text_area('1–20 fikstür ID',key='v27_ids');ids=[int(x) for x in re.split(r'[,;\s]+',raw.strip())] if raw.strip() else []
        except Exception as exc:st.error(str(exc))
        v27_panel(key,ids);return
    today=datetime.now(ZoneInfo('Europe/Istanbul')).date()
    dates=st.date_input('Araştırma tarih aralığı',value=(today,today+timedelta(days=3)),key='v272_dates')
    leagues=st.multiselect('Ligler',list(V272_LEAGUES),default=list(V272_LEAGUES)[:6],format_func=lambda x:V272_LEAGUES[x])
    uploads=st.file_uploader('Önceden kaydedilmiş araştırma JSON dosyaları (tekrar önleme)',type=['json'],accept_multiple_files=True,key='v272_prior')
    prior=set();valid=True
    try:
        prior={r['match_id'] for r in v27_archive_rows([json.loads(u.getvalue()) for u in uploads])}
    except Exception as exc:st.error(str(exc));valid=False
    sig=(str(dates),tuple(leagues))
    if st.button('Uygun maçları otomatik bul',disabled=not key or not valid or not leagues):
        st.session_state.pop('v272_scan',None)
        try:
            if len(dates)!=2 or not 0<=(dates[1]-dates[0]).days<=6:raise ValueError('1–7 günlük aralık seçin.')
            found=tarih_araligi_maclarini_getir(dates[0],dates[1],key,True,True)
            st.session_state['v272_scan']=(sig,[m for m in found if m['lig_id'] in leagues and m['durum']=='NS'])
        except Exception as exc:st.error(str(exc))
    saved=st.session_state.get('v272_scan'); snaps=st.session_state.setdefault('v272_snapshots',[])
    done=prior|{r['match_id'] for snap in snaps for r in snap['payload']['records']}
    if saved and saved[0]==sig:
        cutoff=datetime.now(ZoneInfo('Europe/Istanbul'))+timedelta(minutes=30)
        eligible=[m for m in saved[1] if int(m['id']) not in done and datetime.fromisoformat(m['tarih']+'T'+m['saat']).replace(tzinfo=ZoneInfo('Europe/Istanbul'))>cutoff]
        batches=v272_batches(eligible)
        st.write(f'{len(eligible)} uygun yeni maç / {len(batches)} araştırma paketi')
        st.dataframe(pd.DataFrame(eligible,columns=['lig','tarih','saat','ev','dep']),hide_index=True)
        st.caption('Paketler lig bazında en fazla 20 maçtır. Model algoritmaları sabit, eğitim verisi ve katsayıları paket bazında değişebilir. API ve zaman sınırı nedeniyle bazı paketler tamamlanamayabilir.')
        if st.button('Tüm uygun paketleri analiz et',disabled=not key or not valid or not batches):
            st.session_state.pop('v272_batch_error', None)
            for batch in batches:
                try:
                    snap=v27_collect(batch,key);v27_verify(snap);snaps.append(snap)
                    if snap['payload'].get('request_stopped'):break
                except Exception as exc:
                    st.session_state['v272_batch_error'] = f'Paket {batch}: {type(exc).__name__}: {exc}. Kalan paketler durduruldu; tamamlanan kayıtlar korunur.'
                    break
            st.rerun()
    if st.session_state.get('v272_batch_error'):
        st.error(st.session_state['v272_batch_error'])
    if snaps:
        st.success(f'Bu oturumda {sum(len(x["payload"]["records"]) for x in snaps)} maç kaydedildi. Dosyaları dışarıda saklayın.')
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
            for snap in snaps:
                z.writestr('SPOR_TOTO_V27_MAC_ONCESI_'+snap['payload_sha256'][:16]+'.json',json.dumps(snap,ensure_ascii=False,indent=2,allow_nan=False))
        st.download_button('Tüm yeni araştırma arşivlerini ZIP indir',buf.getvalue(),file_name='SPOR_TOTO_V272_ARASTIRMA.zip')
        st.caption('ZIP dosyasını açın; içindeki JSON dosyalarını sonuç değerlendirmesine yükleyin.')
    v27_archive_panel(key)


if v27_mode:
    v27_standalone()
    st.stop()

if v231_audit:
    v231_audit_panel()
    st.stop()

if v221_historical:
    st.title("v22.2 — Tarihsel test / dondurulmuş veri")
    st.warning("Yalnız geçmiş inceleme. API yenileme, canlı onay, kupon TXT/ZIP dışa aktarımı ve ödeme yok.")
    f = st.file_uploader("Orijinal maç öncesi JSON yedeği", type=["json"], key="v221_archive")
    if f is not None:
        try:
            raw = f.getvalue(); sha = hashlib.sha256(raw).hexdigest(); d = json.loads(raw.decode("utf-8-sig"))
            mac, v, opts = v221_replay_input(d)
            st.success("Arşiv zamanları maç öncesiyle tutarlı (kaynak otantikliği bağımsız doğrulanmadı).")
            st.write(f"Kayıt: {d['kayit_zamani_utc']} | Bütçe: {opts['v221_budget']:g} TL | Birim: {opts['v221_unit_price']:g} TL")
            st.caption("Arşivdeki G0, kilitler, halk ve model olasılıkları korunur. Ek yoğunlaştırma bu ekonomik testte kapalıdır; eski arşiv ayarı ayrıca kayıtlıdır.")
            if st.button("Dondurulmuş verilerle tarihsel testi çalıştır", type="primary", key="v221_replay_run"):
                with st.spinner("Tarihsel matematiksel denetim"):
                    st.session_state["v221_replay_result"] = (sha, v221_replay_report(d, sha, boost=False))
            rr = st.session_state.get("v221_replay_result")
            if rr and rr[0] == sha:
                report = rr[1]
                st.dataframe(pd.DataFrame([{"Hedef":g,"Kolon":p["columns"],"Maliyet (TL)":p["cost_tl"],"Banko":p["audit"]["gercek_banko"],"Filtreli %":p["audit"]["filtreli_kapsama"],"Ham %":p["audit"]["ham_kapsama"]} for g,p in report["packages"].items()]), use_container_width=True)
                for _gg,_pp in report["packages"].items():
                    _aa=_pp.get("independent_audit",{})
                    if _aa.get("status")=="PASS_INDEPENDENT_EXACT_COUNTS":
                        st.success(f"{_gg}G: Bağımsız sayım eşleşti; eski hedef: {_aa['legacy_comparison']['status']}; minimum ispatı: {_aa['minimum_independently_proved']}")
                    else: st.warning(f"{_gg}G bağımsız denetim doğrulanamadı: {_aa.get('reason','belirsiz')}")
                if report["unavailable"]: st.info(f"Aday bulunamayan hedefler: {report['unavailable']}. İmkânsızlık ispatı değildir.")
                st.download_button("Tarihsel denetim raporu JSON", json.dumps(report, ensure_ascii=False, indent=2), file_name="SPOR_TOTO_V222_TARIHSEL_DENETIM.json", mime="application/json")
        except Exception as e:
            st.error(f"Tarihsel test reddedildi: {e}")
    with st.expander("Maç öncesi analiz kaydını sonuçlarla değerlendir (isteğe bağlı)"):
        st.caption("Yerel SHA-256 değişiklik denetimidir; bağımsız zaman damgası veya resmî sonuç doğrulaması değildir.")
        rf=st.file_uploader("v22.2 maç öncesi analiz kaydı",type=["json"],key="v222_record_file")
        if rf is not None:
            try:
                rec=json.loads(rf.getvalue().decode("utf-8-sig"))
                if v222_payload_sha(rec["payload"])!=rec.get("payload_sha256"): raise ValueError("Kayıt özeti farklı.")
                st.dataframe(pd.DataFrame(rec["payload"]["matches"]),use_container_width=True)
                out=st.text_input("Maç sırasıyla gerçekleşen 15 sonuç (1/X/2)",key="v222_outcomes")
                outcome="".join(out.upper().split())
                score_key=(rec["payload_sha256"],outcome)
                if st.button("Kayıtlı tahmini değerlendir",key="v222_score"):
                    st.session_state.pop("v222_score_result",None)
                    st.session_state["v222_score_result"]=(score_key,v222_score_record(rec,outcome))
                score_saved=st.session_state.get("v222_score_result")
                if score_saved and score_saved[0]==score_key:
                    score=score_saved[1]
                    st.json(score)
                    st.download_button("Sonuç değerlendirme JSON",json.dumps(score,ensure_ascii=False,indent=2),file_name="SPOR_TOTO_V222_PERFORMANS.json",mime="application/json")
            except Exception as e: st.error(f"Kayıt değerlendirilemedi: {e}")
    st.stop()

st.markdown("### 🏆 Spor Toto AI Pro v22.2 — Exact Minimum Cost & Banko Risk Control" if otopilot_modu else "### 🏆 Spor Toto AI Pro v22.2 — Uzman Modu (eski motor)")
_secili = len(st.session_state.secilen_15_mac)
_analiz_var = st.session_state.analiz_verisi is not None
_kolon_var = st.session_state.uretilen_kuponlar is not None and len(st.session_state.uretilen_kuponlar) > 0
if butce_kilidi_aktif:
    _mod_rozet = f"🟢 **OTOPİLOT MODU** ({otopilot_tarz})" if otopilot_modu else "🔧 **UZMAN MODU**"
    st.success(f"{_mod_rozet}  |  🔒 Bütçe: **{hedef_butce_tl:,.0f} TL** ({kolon_fiyati:,.0f} TL/kolon → maks **{hedef_kolon_sayisi:,} kolon**)")
else:
    st.error("🚨 **BÜTÇESİZ MATEMATİKSEL ANALİZ MODU** — Aşağıdaki ham tutarlar harcama sınırı değildir. Bütçeye dönmek için sol menü > Gelişmiş Ayarlar > Bütçesiz analiz iznini kapatın.")

if otopilot_modu:
    _onay_tamam_ust = bool(
        _secili == 15
        and isinstance(st.session_state.get("v1802_attestation"), dict)
        and st.session_state["v1802_attestation"].get("match_signature") == v171_mac_imzasi(st.session_state.secilen_15_mac)
    )
    _st1, _st2, _st3, _st4 = st.columns(4)
    _st1.metric("1️⃣ 15 Maç Seçimi", f"{_secili} / 15", "✅ Hazır" if _secili == 15 else "⏳ Bekliyor")
    _halk_raw_ust = str(st.session_state.get("v20_otopilot_halk_raw", "")).strip()
    _st2.metric("2️⃣ Halk % (Opsiyonel)", "Girildi" if _halk_raw_ust else "Opsiyonel", "Anti-Public" if _halk_raw_ust else "Geçilebilir")
    _st3.metric("3️⃣ Otopilot Hesap", f"{len(st.session_state.uretilen_kuponlar):,} Kolon" if _kolon_var else "Bekliyor", "✅ Hazır" if _kolon_var else "Tek Tık")
    _st4.metric("4️⃣ Onay & İndir", "Açık" if (_kolon_var and _onay_tamam_ust) else "Bekliyor", "✅ İndirilebilir" if (_kolon_var and _onay_tamam_ust) else "Onay Gerekli")
else:
    st.info("**Kısa yol (Uzman):** 15 maç seç → **Analizi Başlat** → **Bütçeme Göre Otomatik Kur** → **KAPSAMA HESAPLA** → bülten onayı → **2. Dosyaları İndir**.")

# v27.1: salt okunur üretim risk denetimi; üretim ve araştırma durumuna yazmaz.
def v271_risk_audit(columns, analysis, summary):
    a = np.asarray(columns, dtype=str)
    if a.ndim != 2 or a.shape[1] != 15 or not len(a) or not np.isin(a, ['1','X','2']).all():
        raise ValueError('Geçersiz kolon matrisi.')
    ids = list(summary.get('mac_ids') or [])
    lookup = {int(r['id']): r for r in analysis}
    if len(ids) != 15 or len(set(ids)) != 15 or set(map(int,ids)) != set(lookup):
        raise ValueError('Maç sırası doğrulanamadı.')
    rows = []
    for j, mid in enumerate(ids):
        r = lookup[int(mid)]
        counts = {k: int(np.sum(a[:,j] == k)) for k in ('1','X','2')}
        rows.append({'No':j+1,'Maç':r['mac'], **counts, 'Dışlanan': '/'.join(k for k in counts if not counts[k]), 'Banko':sum(v>0 for v in counts.values())==1})
    d = summary.get('v22_denetim') or {}
    return {'uygulama':'27.1','uretim':'22.2','arastirma':'27.0-shadow','kolon':len(a),'benzersiz':len(set(map(tuple,a))), 'X_dislanan':sum(r['X']==0 for r in rows),'satirlar':rows,'hedef':summary.get('garanti_derecesi'),'filtreli_kapsama':d.get('filtreli_kapsama'),'ham_kapsama':d.get('ham_kapsama'),'hedef_kutle_model':d.get('hedef_kutle'),'ham_kutle_model':d.get('ham_kutle'),'banko_riski_model':d.get('banko_riski'),'minimum_kanitli':(summary.get('optimizasyon') or {}).get('optimal',False)}

with st.expander('🔎 v27.1 — Üretim risk denetimi (salt okunur)', expanded=False):
    st.caption('Uygulama 27.1 | Üretim 22.2 | Araştırma 27.0 | Yedek şeması 22.2')
    st.warning('Koşullu kapsama gerçek kazanma garantisi değildir. Model kütleleri bağımsız doğrulanmış olasılıklar değildir.')
    try:
        _a271 = st.session_state.get('uretilen_kuponlar')
        if _a271 is not None:
            _r271 = v271_risk_audit(_a271, st.session_state.get('analiz_verisi') or [], st.session_state.get('son_uretim_ozeti') or {})
            st.write(f"Kolon: {_r271['kolon']} | Benzersiz: {_r271['benzersiz']} | X tamamen dışlanan maç: {_r271['X_dislanan']}")
            st.dataframe(pd.DataFrame(_r271['satirlar']), hide_index=True, use_container_width=True)
            st.json({k:v for k,v in _r271.items() if k!='satirlar'})
            st.download_button('Risk denetimi JSON',json.dumps(_r271,ensure_ascii=False,indent=2),file_name='SPOR_TOTO_V271_RISK_DENETIM.json',mime='application/json',key='v271_risk_dl')
        else:
            st.info('Henüz denetlenecek kolon yok.')
    except Exception as _e271:
        st.warning(f'Risk denetimi yapılamadı: {_e271}')

# Günlük işler 3 sekmede. Diğer 5 özgün bölüm silinmedi; yalnız ileri araçlara taşındı.
tab_uretim, tab_acceptance, tab_takip, tab_v23 = st.tabs([
    "🚀 1. Otopilot Sihirbazı" if otopilot_modu else "⚽ 1. Maçlar ve Kolonlar",
    "📥 2. Dosyaları İndir",
    "📡 3. Sonuç Takibi",
    "⚽ 4. Futbol Performans (v27)"
])
with st.expander("🔬 GELİŞMİŞ ARAÇLAR — teknik inceleme, önizleme ve testler", expanded=False):
    tab_txt153, tab_otomasyon, tab_backtest, tab_antipublic, tab_math181 = st.tabs([
        "📋 TXT Önizleme",
        "🛡️ İşlem Kayıtları",
        "🧪 Geçmiş Tahmin Testleri",
        "🧠 Anti-Public",
        "🧮 Bağımsız Matematik Denetimi"
    ])

# ------------------------------------------------------------------------------
# SEKME 1: PROFESYONEL MAÇ KONTROL PANELİ VE SENDİKA MOTORU
# ------------------------------------------------------------------------------
guncel_uretim_imzasi = None
public173_ctx=None
v173_active_weight=0.0
with tab_uretim:
    if otopilot_modu:
        # Otopilot modunda bülten onayı Adım 4'te indirme kartının hemen üstünde yer alır.
        _ml_oto = st.session_state.secilen_15_mac
        if len(_ml_oto) == 15:
            v171_current_gate = v1802_onay_kapisi(
                _ml_oto, st.session_state.analiz_verisi,
                st.session_state.get("v1802_attestation")
            )
        else:
            v171_current_gate = {"ok": False, "mode": "USER_ATTESTED", "issues": ["15 maç seçilmedi."]}
    else:
      with st.expander('✅ BÜLTEN ONAYI — 15 maç seçtikten sonra tamamlayın',expanded=(len(st.session_state.secilen_15_mac)==15)):
          st.warning('Bu uygulama resmî bülteni, resmî kapanışı veya ödeme işlemini bağımsız doğrulayamaz. Otomatik oynama ve ödeme kapalıdır.')
          v1802_mode=st.radio('Bülten kabul yöntemi',
              ['Benim liste onayım (CSV/metin/API zorunlu değil)', 'Eski üçlü karşılaştırma (CSV + metin + API)'],
              index=0,key='v1802_mode_selector',horizontal=False)
          if v1802_mode.startswith('Benim'):
              st.info('Kullanıcı beyanı yalnız analiz dosyalarını açar; resmî liste ve kapanış DOĞRULANMIŞ sayılmaz.')
              matchlist17=st.session_state.secilen_15_mac
              if len(matchlist17)==15:
                  st.dataframe(pd.DataFrame([{'Sıra':i+1,'Maç':f"{m['ev']} - {m['dep']}",
                      'Tarih':m['tarih'],'Saat':m['saat']} for i,m in enumerate(matchlist17)]),
                      hide_index=True,use_container_width=True,height=300)
                  v1802_checked=st.checkbox('15 maçın tamamını ve sırasını ben kontrol ettim. Resmî doğrulama ve kapanış teyidi yapılmadığını kabul ediyorum.',
                      value=False,key='v1802_ack_checkbox')
                  if st.button('✅ Bu bülten için onayımı kaydet',key='v1802_ack_button'):
                      if not v1802_checked:
                          st.error('Onay kutusu işaretlenmeden beyan kaydedilemez.')
                      else:
                          st.session_state['v1802_attestation']={
                              'declaration':V1802_BEYAN,
                              'match_signature':v171_mac_imzasi(matchlist17),
                              'attested_at':pd.Timestamp.now(tz='UTC').isoformat(),
                              'scope':'ANALYSIS_ONLY','official_verified':False}
                          st.success('Beyan kaydedildi; yalnız analiz dosyaları için geçerlidir.')
                  v171_current_gate=v1802_onay_kapisi(
                      matchlist17,st.session_state.analiz_verisi,
                      st.session_state.get('v1802_attestation'))
                  if v171_current_gate['ok']:
                      st.success('Kullanıcı onayı geçerli. CSV/metin/ek API sorgusu gerekmiyor. Resmî kapanış hâlâ bilinmiyor.')
                  else:
                      st.warning('Analiz kabulü için: '+ '; '.join(v171_current_gate['issues'][:3]))
              else:
                  v171_current_gate={'ok':False,'mode':'USER_ATTESTED','issues':['15 maç seçilmedi.']}
          else:
              st.warning('Güvenlik sınırı: Bu kontrollerin HİÇBİRİ resmî web sitesi adına işlem, makbuz onayı veya bağımsız kaynak otantikliği sağlamaz. Otomatik oynama kapalıdır.')
              st.markdown('[Spor Toto Teşkilatının resmî haftalık maç listesi](https://www.sportoto.gov.tr/spor-toto-listeler) — önce bu sayfadan 15 maçı ve resmî kapanışı kontrol edin.')
              st.caption('Resmî listeden elle kopyalanmış 15 satırı 1. Ev Sahibi - Deplasman şeklinde aşağıya yazın. Bu giriş, CSV/API kayıtlarından bağımsız olarak maç sırasını sınamak içindir.')
              matchlist17=st.session_state.secilen_15_mac
              v171_manual=st.text_area('Resmî sayfadan bağımsız alınan 15 maç listesi',key='v171_official_manual',height=135,
                                       placeholder='1. Galatasaray - Fenerbahçe\n2. Beşiktaş - Trabzonspor\n...')
              st.caption('CSV sütunları: bulletin_id,order,fixture_id,home,away,starts_at,closes_at,source_url,obtained_at. Tüm zamanlar +03:00 veya Z içermeli.')
              user_bulten17=st.file_uploader('Bülten karşılaştırma CSV',type=['csv'],key='v171_bulletin_uploader')
              if len(matchlist17)==15:
                  rows17=[{'bulletin_id':'', 'order':i+1,'fixture_id':str(m['id']),
                           'home':m['ev'],'away':m['dep'],
                           'starts_at':f"{m['tarih']}T{m['saat']}:00+03:00",
                           'closes_at':'','source_url':'https://www.sportoto.gov.tr/spor-toto-listeler','obtained_at':''} for i,m in enumerate(matchlist17)]
                  st.download_button('⬇️ Boş karşılaştırma CSV şablonu',
                      pd.DataFrame(rows17).to_csv(index=False).encode('utf-8-sig'),
                      file_name='SPOR_TOTO_V190_BULTEN_SABLONU.csv',mime='text/csv')
                  st.caption('CSV API listesinden oluşturulur; bağımsız kanıt DEĞİLDİR. Kapanışı, tarihleri ve takım isimlerini resmî kaynaktan karşılaştırın.')
                  if api_key and st.button('🔄 API-Football 15 maçı YENİDEN canlı kontrol et',key='v171_api_revalidate'):
                      try:
                          ids17='-'.join(str(m['id']) for m in matchlist17)
                          resp17=api_istegi_at(f'https://v3.football.api-sports.io/fixtures?ids={ids17}',api_key,timeout=12)
                          st.session_state.v171_api_proof=v171_api_fikstur_tekrar_kontrol(resp17,matchlist17)
                          st.success('API tekrar sorgusu: 15/15 isim, sıra, saat, statü aynı. Bu resmî Spor Toto bültenini doğrulamaz.')
                      except Exception as exc:
                          st.session_state.v171_api_proof=None
                          st.error('Fikstür kontrolü başarısız: '+str(exc))
              else:
                  st.info('Bülten çapraz kontrolü için önce 15 maç seçin.')
              if len(matchlist17)==15:
                  _now171=pd.Timestamp.now(tz='UTC')
                  v171_current_gate=v171_bagimsiz_kontrol_kapisi(
                      user_bulten17.getvalue() if user_bulten17 else b'',v171_manual,matchlist17,
                      st.session_state.get('v171_api_proof'),st.session_state.analiz_verisi,simdi=_now171)
                  v172_source_issues = v172_source_quality(st.session_state.analiz_verisi,simdi=_now171)
                  if v172_source_issues:
                      v171_current_gate['issues'].extend(v172_source_issues)
                      v171_current_gate['ok']=False
                      v171_current_gate['status']='BLOCKED'
                  if v171_current_gate['ok']:
                      st.success('✅ Kullanıcı CSV + bağımsız metin + güncel API + tahmin kayıtları birbiriyle tutarlı. RESMÎ KAYNAĞIN OTANTİKLİĞİ DOĞRULANMADI.')
                  else:
                      st.warning(f"Denetimli analiz paketi kilitli: {len(v171_current_gate['issues'])} kontrol uyarısı.")
                      with st.expander('Kontrol ayrıntıları'):
                          for message in v171_current_gate['issues'][:25]:st.write('• '+message)
              else:
                  v171_current_gate={'ok':False,'issues':['15 maç seçilmedi.']}
    if not api_key and st.session_state.analiz_verisi is None:
        st.info("👈 Başlamak için sol menüden **API-Football Anahtarınızı** girin veya kayıtlı **.JSON** oturumunuzu yükleyin.")
    else:
        acik_kal = (len(st.session_state.secilen_15_mac) != 15) or (not st.session_state.get("bulten_onay14", False)) if otopilot_modu else (st.session_state.analiz_verisi is None)
        with st.expander("1️⃣ ADIM 1: Bülten Maçlarını Seçin ve Resmî Sırayı Onaylayın", expanded=acik_kal):
            bugun = datetime.now(ZoneInfo("Europe/Istanbul")).date()
            varsayilan_bitis = bugun + timedelta(days=3)

            c_ust1, c_ust2, c_ust3, c_ust4 = st.columns([1.5, 1.1, 1.4, 0.8])
            with c_ust1:
                tarih_araligi = st.date_input("📅 Bülten Günleri:", value=(bugun, varsayilan_bitis))
            with c_ust2:
                sadece_toto = st.checkbox("Sadece Popüler Ligler", value=True)
                sadece_baslamamis = st.checkbox(
                    "Sadece Başlamamış (NS)",
                    value=True,
                    help="Ertelenmiş (PST), iptal (CANC), canlı veya bitmiş maçları havuzdan gizler."
                )
            with c_ust3:
                st.write("")
                if st.button("📥 Seçili Günlerin Maçlarını Yükle", type="primary", use_container_width=True):
                    if not api_key:
                        st.warning("Lütfen önce sol menüden API anahtarınızı girin.")
                    elif isinstance(tarih_araligi, (tuple, list)) and len(tarih_araligi) == 2:
                        try:
                            yeniler = tarih_araligi_maclarini_getir(tarih_araligi[0], tarih_araligi[1], api_key, sadece_toto, sadece_baslamamis)
                        except ValueError as exc:
                            st.error(str(exc))
                        else:
                            st.session_state.mac_listesi = yeniler
                            mac_secimi_senkronize_v161()
                            st.session_state["bulten_onay14"] = False
                            # Yeni havuzdan seçim değiştiyse eski kuponların yanlış bültene aktarılmasını önle.
                            st.session_state.analiz_verisi = None
                            st.session_state.v211_ham_analiz_verisi = None
                            st.session_state.tablo_baz_df = None
                            st.session_state.tablo_df = None
                            st.session_state.uretilen_kuponlar = None
                            st.session_state.son_uretim_ozeti = None
                            st.session_state.son_param_imzasi = None
                            st.session_state.son_sol_menu_imzasi = None
                    else:
                        st.warning("Lütfen başlangıç ve bitiş tarihini birlikte seçin.")
            with c_ust4:
                st.write("")
                if st.button("🗑️ Sıfırla", use_container_width=True):
                    st.session_state.canli_sonuclar=["⏳ Bekliyor"]*15
                    st.session_state.canli_sonuclar_baz=["⏳ Bekliyor"]*15
                    st.session_state.canli_skor_metni=["-"]*15
                    st.session_state["skor_revision14"]=st.session_state.get("skor_revision14",0)+1
                    st.session_state.secilen_mac_idleri=[]
                    st.session_state.mac_listesi = []
                    st.session_state.secilen_15_mac = []
                    st.session_state["bulten_onay14"] = False
                    st.session_state.eslesmeyen_satirlar = []
                    st.session_state.analiz_verisi = None
                    st.session_state.tablo_baz_df = None
                    st.session_state.tablo_df = None
                    st.session_state.uretilen_kuponlar = None
                    st.session_state.son_uretim_ozeti = None
                    st.session_state.son_param_imzasi = None
                    st.session_state.son_sol_menu_imzasi = None
                    st.session_state.v19_ilk_uretim_yapildi = False
                    st.session_state.v19_sablon_koru_bir_tur = False
                    st.session_state.v19_paket_cache = {}
                    st.session_state.v19_exact_audit_cache = {}
                    st.session_state.v19_kabul_zip_cache = {}
                    st.session_state.v20_otopilot_paketler = None
                    st.session_state.v20_otopilot_raporu = None
                    st.session_state.v20_otopilot_secili_garanti = None
                    st.session_state.v21_mac_kilitleri_map = {}
                    st.session_state.v213_kilit_versiyon = int(st.session_state.get("v213_kilit_versiyon", 0)) + 1
                    st.session_state.v213_saf_sonuc = None
                    st.session_state.v213_delta_raporu = None
                    st.session_state.v211_ham_analiz_verisi = None
                    st.rerun()

            if st.session_state.mac_listesi:
                mac_secimi_senkronize_v161()
                col_sol, col_sag = st.columns([1.05, 2.25])
                with col_sol:
                    yapistirilan = st.text_area(
                        "📋 Hızlı Eşleştir (İddaa/Nesine/Bilyoner'den 15 maçı yapıştırın):",
                        placeholder="1. Galatasaray - Fenerbahçe\n2. Beşiktaş - Trabzonspor...",
                        height=115
                    )
                    if st.button("🪄 Metinden Otomatik Eşleştir", use_container_width=True) and yapistirilan.strip():
                        bulunanlar, eslesmeyenler = bulten_metni_eslestir(yapistirilan, st.session_state.mac_listesi)
                        st.session_state.eslesmeyen_satirlar = eslesmeyenler
                        if bulunanlar:
                            st.session_state.secilen_15_mac = bulunanlar
                            st.session_state["bulten_onay14"] = False
                            st.toast(f"✅ {len(bulunanlar)} maç sırasıyla eşleştirildi!")
                            st.rerun()
                        else:
                            st.warning("⚠️ Eşleşme bulunamadı. Sağdaki kutudan aratarak seçebilirsiniz.")
                    if st.session_state.eslesmeyen_satirlar:
                        st.error(
                            "🚨 **Sıra Kayması Uyarısı — Aşağıdaki satırlar otomatik eşleşmedi:**\n"
                            + "\n".join(st.session_state.eslesmeyen_satirlar)
                            + "\n\nEksik maçı sağdan **➕ Ekle** ile eklediğinizde listenin sonuna eklenir; "
                              "aşağıdaki **⬆️ / ⬇️** düğmeleriyle resmî bülten sırasına mutlaka taşıyın!"
                        )

                with col_sag:
                    st.markdown("#### 🎯 Maçları Tek Tıkla Ekle")
                    st.caption("Bir karşılaşmanın yanındaki **➕ Ekle** düğmesine bir kez basın. Listeye hemen eklenir; seçimler bülten sırasıyla saklanır.")
                    arama = st.text_input("🔎 Karşılaşma veya lig ara", key="mac_ara_v161", placeholder="Takım adı, maç veya lig yazın...")
                    arama_norm = metin_temizle(arama)
                    aramaya_uyan = [m for m in st.session_state.mac_listesi
                                    if not arama_norm or arama_norm in metin_temizle(m["label"])]
                    secili_idler = {int(m["id"]) for m in st.session_state.secilen_15_mac}
                    adaylar = [m for m in aramaya_uyan if int(m["id"]) not in secili_idler]
                    st.caption(f"Havuz: {len(st.session_state.mac_listesi)} maç | Arama sonucu: {len(adaylar)} eklenebilir | Seçili: {len(secili_idler)}/15")
                    if len(adaylar)>12:
                        st.caption("İlk 12 karşılaşma gösteriliyor. Diğerlerini bulmak için takım/lig adıyla arayın.")
                    with st.container(height=285, border=True):
                        if not adaylar:
                            st.info("Eklenecek maç bulunamadı veya tüm eşleşmeler seçildi.")
                        for m in adaylar[:12]:
                            mac_yazi, mac_buton = st.columns([5.5, 1.2], vertical_alignment="center")
                            mac_yazi.write(m["label"])
                            mac_buton.button("➕ Ekle", key=f"mac_ekle_v161_{m['id']}",
                                              disabled=(len(secili_idler)>=15),use_container_width=True,
                                              on_click=mac_ekle_v161,args=(m["id"],))
                    with st.expander(f"✅ Seçilen maçlar ve sıraları ({len(st.session_state.secilen_15_mac)}/15)", expanded=True):
                        if not st.session_state.secilen_15_mac:
                            st.caption("Henüz maç eklenmedi.")
                        else:
                            toplam_sec = len(st.session_state.secilen_15_mac)
                            uygunsuz_durumlar = [
                                f"{idx_u}. {m['karsilasma']} ({m.get('durum')})"
                                for idx_u, m in enumerate(st.session_state.secilen_15_mac, 1)
                                if m.get("durum") and str(m.get("durum")).upper() not in ("NS", "TBD")
                            ]
                            if uygunsuz_durumlar:
                                st.error("⚠️ **Ertelenmiş / İptal / Başlamış Maç Uyarısı:** " + "; ".join(uygunsuz_durumlar))
                            for sec_no, m in enumerate(st.session_state.secilen_15_mac, 1):
                                idx_m = sec_no - 1
                                sec_yazi, yukari_btn, asagi_btn, sil_buton = st.columns([5.1, 0.7, 0.7, 0.8], vertical_alignment="center")
                                durum_ek = f" ⚠️[{m['durum']}]" if m.get("durum") and str(m.get("durum")).upper() not in ("NS", "TBD") else ""
                                sec_yazi.write(f"{sec_no}. {m['karsilasma']} ({m['tarih']} {m['saat']}){durum_ek}")
                                yukari_btn.button(
                                    "⬆️", key=f"mac_yukari_v19_{m['id']}", help="Bir sıra yukarı taşı",
                                    disabled=(idx_m == 0), use_container_width=True,
                                    on_click=mac_tasi_v161, args=(idx_m, -1)
                                )
                                asagi_btn.button(
                                    "⬇️", key=f"mac_asagi_v19_{m['id']}", help="Bir sıra aşağı taşı",
                                    disabled=(idx_m >= toplam_sec - 1), use_container_width=True,
                                    on_click=mac_tasi_v161, args=(idx_m, 1)
                                )
                                if sil_buton.button("✕", key=f"mac_cikar_v161_{m['id']}",
                                                    help="Bu maçı listeden çıkar", use_container_width=True):
                                    mac_cikar_v161(m["id"])
                                    st.rerun()
                    s_sayi = len(st.session_state.secilen_15_mac)
                    sira_onayi=st.checkbox("15 maçın resmî bülten sırasını kontrol ettim",key="bulten_onay14")
                    b_col1, b_col2 = st.columns([2, 1.2])
                    with b_col1:
                        if s_sayi == 15:
                            st.info('15/15 maç seçildi. Resmî bülten doğrulaması ayrı bir işlemdir; analiz başlatılabilir.')
                        else:
                            st.info(f"📌 Şu an **{s_sayi} / 15** maç seçili.")
                    with b_col2:
                        if otopilot_modu:
                            if s_sayi == 15 and sira_onayi:
                                st.success("✅ Adım 1 Tamam! Aşağıdaki **Adım 3: Otopilotu Başlat** düğmesine geçin.")
                            else:
                                st.info("15 maçı seçip üstteki sıra onay kutusunu işaretleyin.")
                        elif st.button("🚀 Analizi Başlat", type="primary", disabled=(s_sayi != 15 or not sira_onayi or not api_key), use_container_width=True):
                            st.session_state.canli_sonuclar = ["⏳ Bekliyor"]*15
                            st.session_state.canli_sonuclar_baz = ["⏳ Bekliyor"]*15
                            st.session_state.canli_skor_metni = ["-"]*15
                            st.session_state["skor_revision14"] = st.session_state.get("skor_revision14", 0) + 1
                            st.session_state.secilen_mac_idleri = [m["id"] for m in st.session_state.secilen_15_mac]
                            st.session_state.analiz_verisi = hibrit_tahminleri_al(st.session_state.secilen_15_mac, api_key)
                            st.session_state.tablo_baz_df = None
                            st.session_state.tablo_df = None
                            st.session_state.tablo_versiyon += 1
                            st.session_state.uretilen_kuponlar = None
                            st.session_state.son_uretim_ozeti = None
                            st.session_state.son_param_imzasi = None
                            st.session_state.son_sol_menu_imzasi = None
                            st.session_state.v19_ilk_uretim_yapildi = False
                            st.session_state.v19_sablon_koru_bir_tur = False
                            st.rerun()

        # ======================================================================
        # v20.0 OTOPİLOT SİHİRBAZI (ADIM 2 -> ADIM 3 -> ADIM 4)
        # ======================================================================
        if otopilot_modu:
            _oto_15_hazir = (len(st.session_state.secilen_15_mac) == 15)
            _oto_sira_onay = bool(st.session_state.get("bulten_onay14", False))
            _oto_uygunsuz = [
                f"{idx_u}. {m['karsilasma']} ({m.get('durum')})"
                for idx_u, m in enumerate(st.session_state.secilen_15_mac, 1)
                if m.get("durum") and str(m.get("durum")).upper() not in ("NS", "TBD")
            ]

            # --- ADIM 2: İSTEĞE BAĞLI HALK YÜZDESİ, İDDAA ORANI VE AKILLI KİLİTLİ MAÇLAR (v21.3) ---
            _sec_ids_adim2 = [int(m["id"]) for m in st.session_state.secilen_15_mac] if len(st.session_state.secilen_15_mac) == 15 else []
            _veriler_onizleme = (
                st.session_state.analiz_verisi
                if (
                    len(_sec_ids_adim2) == 15
                    and isinstance(st.session_state.analiz_verisi, list)
                    and len(st.session_state.analiz_verisi) == 15
                    and [int(v["id"]) for v in st.session_state.analiz_verisi] == _sec_ids_adim2
                )
                else None
            )
            _halk_onizleme_tuples = None
            _halk_onizleme_map = {}

            with st.expander("2️⃣ ADIM 2 (İsteğe Bağlı): Halk Yüzdesi • İddaa Oran Yedeği • 🛡️ Akıllı Kilitli Maçlarım", expanded=False):
                _t2_halk, _t2_iddaa, _t2_kilit = st.tabs([
                    "👥 Halk Yüzdeleri (Satır Korumalı)",
                    "📊 İddaa 1-X-2 Oranı (Satır Korumalı)",
                    "🛡️ Akıllı Kilitli Maçlarım"
                ])
                with _t2_halk:
                    st.caption("Zorunlu değildir. Varsa 15 satırlık Nesine/İddaa halk yüzdelerini yapıştırın (`68 19 13` veya `1. 68% - 19% - 13%`). 15/15 girilirse Otopilot **Anti-Public ve Tuzak Korumasını otomatik devreye alır**.")
                    _oto_halk_girdi = st.text_area(
                        "15 Satır Halk Yüzdesi (1 X 2):",
                        key="v20_otopilot_halk_raw",
                        height=135,
                        placeholder="68 19 13\n42 29 29\n55 25 20\n..."
                    )
                    if _oto_halk_girdi.strip():
                        try:
                            _halk_onizleme_tuples = halk_metni_coz_v191(_oto_halk_girdi)
                            st.success(f"✅ {len(_halk_onizleme_tuples)}/15 maçın halk yüzdesi geçerli! Anti-Public ve Tuzak Koruması otomatik açılacak.")
                            if len(st.session_state.secilen_15_mac) == 15:
                                for _hi_p, (_hm_p, _ht_p) in enumerate(zip(st.session_state.secilen_15_mac, _halk_onizleme_tuples)):
                                    _h_sum = max(1e-6, float(_ht_p[0] + _ht_p[1] + _ht_p[2]))
                                    _halk_onizleme_map[int(_hm_p["id"])] = {
                                        "q": [_ht_p[0] / _h_sum, _ht_p[1] / _h_sum, _ht_p[2] / _h_sum],
                                        "h1": _ht_p[0], "hx": _ht_p[1], "h2": _ht_p[2],
                                    }
                                _halk_kayma = satir_kaymasi_denetle_v213(
                                    st.session_state.secilen_15_mac,
                                    veriler=_veriler_onizleme,
                                    halk_tuples=_halk_onizleme_tuples
                                )
                                if _halk_kayma["kayma_riski"]:
                                    st.error(
                                        "🚨 **OLASI SATIR KAYMASI ALARMI!** Yapıştırdığınız halk yüzdelerinde birden fazla maçta "
                                        "Model ile Halk favorisi tamamen ters düşüyor (1 satır kayma olabilir). Lütfen aşağıdaki eşleştirmeyi kontrol edin:\n"
                                        + "\n".join(f"- {x}" for x in _halk_kayma["ters_maclar"][:5])
                                    )
                                elif _halk_kayma.get("tek_ters_uyari"):
                                    st.warning(
                                        "⚠️ **TEK MAÇLIK TERS FAVORİ / EV-DEPLASMAN UYARISI!** Bu maçta Model ile Halk zıt takımı favori görüyor "
                                        "(ev/deplasman sırası ters veya bu satır hatalı olabilir):\n"
                                        + "\n".join(f"- {x}" for x in _halk_kayma["ters_maclar"])
                                    )
                                with st.expander("🔍 Satır–Maç Eşleştirme Önizlemesi (1–15 Sıra Kontrolü)", expanded=bool(_halk_kayma["ters_maclar"])):
                                    st.dataframe(pd.DataFrame(_halk_kayma["satirlar"]), hide_index=True, use_container_width=True, height=340)
                        except Exception as _ohe:
                            st.error(f"⚠️ Halk yüzdesi biçimi hatalı (düzeltmezseniz yoksayılır): {_ohe}")
                    else:
                        st.info("ℹ️ Boş bırakıldı — Otopilot saf piyasa/API olasılıklarıyla çalışır.")

                with _t2_iddaa:
                    st.caption("Özellikle 1. Lig gibi Avrupa bürosu eksik (`VERİ YOK`) kalan maçları Türkiye İddaa oranlarıyla doldurmak veya Avrupa + İddaa oranlarını harmanlamak için 15 satır yapıştırın. Atlamak istediğiniz maçlara `-` yazabilirsiniz.")
                    _iddaa_mod_sec = st.radio(
                        "İddaa Oranı Uygulama Modu:",
                        [
                            "Yalnızca eksik (VERİ YOK) maçları doldur",
                            "Avrupa + İddaa oranlarını %50-%50 harmanla",
                            "Girilen tüm maçlarda İddaa oranını esas al"
                        ],
                        key="v21_iddaa_oran_mod",
                        horizontal=False
                    )
                    if "esas al" in str(_iddaa_mod_sec):
                        st.warning("⚠️ **Keskinlik Uyarısı:** Tüm maçlarda yalnızca İddaa oranını esas almak, API-Football'daki 10'a kadar keskin Avrupa bürosunun medyanını devre dışı bırakır. Çoğu hafta **'Yalnızca eksik maçları doldur'** veya **'%50-%50 harmanla'** daha tutarlıdır.")
                    _oto_iddaa_girdi = st.text_area(
                        "15 Satır İddaa 1-X-2 Oranı (örn. 1.45 3.60 4.80 veya -):",
                        key="v21_iddaa_oran_raw",
                        height=135,
                        placeholder="1.45 3.60 4.80\n-\n2.10 3.10 2.75\n..."
                    )
                    if _oto_iddaa_girdi.strip():
                        try:
                            _id_coz_prev, _dolu_id = iddaa_oran_metni_coz_v21(_oto_iddaa_girdi)
                            st.success(f"✅ {_dolu_id}/15 maç için geçerli İddaa oranı okundu! Otopilot çalıştığında marj arındırılarak uygulanacak.")
                            if len(st.session_state.secilen_15_mac) == 15:
                                _id_kayma = satir_kaymasi_denetle_v213(
                                    st.session_state.secilen_15_mac,
                                    veriler=_veriler_onizleme,
                                    iddaa_listesi=_id_coz_prev
                                )
                                if _id_kayma["kayma_riski"]:
                                    st.error(
                                        "🚨 **OLASI SATIR KAYMASI ALARMI!** Yapıştırdığınız İddaa oranları ile Avrupa API oranları arasında "
                                        "birden fazla maçta 22+ puan fark var. Satır sırasını aşağıdaki tablodan kontrol edin:\n"
                                        + "\n".join(f"- {x}" for x in _id_kayma["ters_maclar"][:5])
                                    )
                                elif _id_kayma.get("tek_ters_uyari"):
                                    st.warning(
                                        "⚠️ **TEK MAÇTA BÜYÜK ORAN FARKI:** Aşağıdaki satırda Avrupa API ile İddaa oranı çok farklı (ev/deplasman sırasını kontrol edin):\n"
                                        + "\n".join(f"- {x}" for x in _id_kayma["ters_maclar"])
                                    )
                                with st.expander("🔍 Satır–Maç İddaa Oran Önizlemesi (1–15 Sıra Kontrolü)", expanded=bool(_id_kayma["ters_maclar"])):
                                    st.dataframe(pd.DataFrame(_id_kayma["satirlar"]), hide_index=True, use_container_width=True, height=340)
                        except Exception as _iexc:
                            st.error(f"⚠️ İddaa oranı biçimi hatalı (düzeltmezseniz yoksayılır): {_iexc}")
                    else:
                        st.info("ℹ️ Boş bırakıldı — Yalnızca API-Football piyasa/tahmin verisi kullanılır.")

                with _t2_kilit:
                    st.caption("Kör kilitlemeye son! Önce oranları görüp **🛡️ G0 Çekirdek (Oto Çifte)** veya **🛡️ Kapalı (1-X-2)** kullanın; riskli maçlara katı Banko kilitlemekten kaçının.")
                    if len(st.session_state.secilen_15_mac) == 15:
                        if _veriler_onizleme is None:
                            _kc_info, _kc_btn = st.columns([2.6, 1.4], vertical_alignment="center")
                            with _kc_info:
                                st.info("💡 Kilit vermeden önce her maçın Model %, Tuzak ve Öneri sütunlarını görmek için sağdaki butona basın.")
                            with _kc_btn:
                                if st.button(
                                    "📊 Oranları Getir (Tabloyu Canlandır)",
                                    key="v213_kilit_oran_getir_btn",
                                    disabled=(not api_key),
                                    use_container_width=True
                                ):
                                    with st.spinner("15 maçın oran ve tahmin verileri getiriliyor..."):
                                        try:
                                            _taze_k = hibrit_tahminleri_al(st.session_state.secilen_15_mac, api_key)
                                            st.session_state.secilen_mac_idleri = list(_sec_ids_adim2)
                                            st.session_state.v211_ham_analiz_verisi = [dict(v) for v in _taze_k]
                                            st.session_state.analiz_verisi = [dict(v) for v in _taze_k]
                                            st.session_state.v171_api_proof = None
                                            st.toast("✅ 15 maçın oranları kilit ekranına yüklendi!")
                                            st.rerun()
                                        except Exception as _ke_fetch:
                                            st.error(f"Oranlar alınamadı: {_ke_fetch}")

                        _v_map_k = {int(v["id"]): v for v in (_veriler_onizleme or [])}
                        _mevcut_k_map = kilit_ham_normalize_v213(
                            st.session_state.get("v21_mac_kilitleri_map") or {},
                            st.session_state.secilen_15_mac
                        )
                        _kilit_satirlar = []
                        for i, m in enumerate(st.session_state.secilen_15_mac):
                            _mid_k = int(m["id"])
                            _vr_k = _v_map_k.get(_mid_k)
                            _hr_k = _halk_onizleme_map.get(_mid_k)
                            if _vr_k is not None:
                                _buro_yok_k = ("İddaa" not in str(_vr_k.get("kaynak", ""))) and (int(_vr_k.get("buro_sayisi", 0) or 0) == 0 or "Büro Oranı Eksik" in str(_vr_k.get("kaynak", "")))
                                _m_str_k = f"%{int(_vr_k['1'])} / %{int(_vr_k['X'])} / %{int(_vr_k['2'])}" + (" ⚠️BüroYok" if _buro_yok_k else "")
                                _fav_h = _mac_kademe_sirala_v212(_vr_k)[0]
                                _fav_p = float(_vr_k[_fav_h])
                                _ti_k = tuzak_tespit_et_v191(_vr_k, _hr_k, gap_esik=12.0)
                                if _ti_k and _ti_k.get("ters_favori"):
                                    _ht_str_k = f"🔄 TERS ({_ti_k['halk_tercihi']} %{_ti_k['halk_yuzde']:.0f})"
                                    _oneri_k = "⚠️ Ev/Dep Sırasını Kontrol Et!"
                                elif _ti_k and _ti_k["kritik_tuzak"]:
                                    _ht_str_k = f"🚨 Tuzak {_ti_k['halk_tercihi']} (+{_ti_k['fark_puan']:.0f}p)"
                                    _oneri_k = "🚨 Banko Yasak → Kapalı/Çifte"
                                elif _ti_k and _ti_k.get("populer_favori"):
                                    _ht_str_k = f"🔥 Popüler {_ti_k['halk_tercihi']} (+{_ti_k['fark_puan']:.0f}p)"
                                    _oneri_k = f"🛡️ G0 Çekirdek / Banko {_fav_h}" if (_fav_p >= 65.0 and not _buro_yok_k) else "🛡️ G0 Çekirdek (Oto Çifte)"
                                elif _ti_k and _ti_k["uyari_tuzak"]:
                                    _ht_str_k = f"⚠️ Şişkin {_ti_k['halk_tercihi']} (+{_ti_k['fark_puan']:.0f}p)"
                                    _oneri_k = "🛡️ G0 Çekirdek / Çifte"
                                else:
                                    _ht_str_k = f"Normal (%{_hr_k['h1']:g}/%{ _hr_k['hx']:g}/%{_hr_k['h2']:g})" if _hr_k else "—"
                                    if _buro_yok_k:
                                        _oneri_k = "📊 İddaa Oranı Giriniz"
                                    elif _fav_p >= 66.0 and float(_vr_k.get("piyasa_std", 0.0) or 0.0) < 2.5:
                                        _oneri_k = f"🛡️ G0 Çekirdek / Banko {_fav_h}"
                                    elif _fav_p >= 54.0:
                                        _oneri_k = "🛡️ G0 Çekirdek (Oto Çifte)"
                                    else:
                                        _oneri_k = "✌️ Çifte veya 🛡️ Kapalı"
                            else:
                                _m_str_k = "— (Oran yok)"
                                _ht_str_k = f"%{_hr_k['h1']:g}/%{_hr_k['hx']:g}/%{_hr_k['h2']:g}" if _hr_k else "—"
                                _oneri_k = "🤖 Otopilota Bırak"
                            _kilit_satirlar.append({
                                "No": i + 1,
                                "ID": _mid_k,
                                "Karşılaşma": m["karsilasma"],
                                "Model (1/X/2)": _m_str_k,
                                "Halk / Tuzak": _ht_str_k,
                                "Öneri": _oneri_k,
                                "Kilit": _mevcut_k_map.get(_mid_k, "🤖 Otopilot"),
                            })

                        _kilit_df_baz = pd.DataFrame(_kilit_satirlar)
                        _kilit_key = (
                            "v213_kilit_editor_"
                            + str(int(st.session_state.get("v213_kilit_versiyon", 0)))
                            + "_"
                            + hashlib.md5(str(_sec_ids_adim2).encode()).hexdigest()[:8]
                        )
                        _kilit_edit = st.data_editor(
                            _kilit_df_baz,
                            key=_kilit_key,
                            column_config={
                                "ID": None,
                                "No": st.column_config.NumberColumn("No", width="small"),
                                "Karşılaşma": st.column_config.TextColumn("Karşılaşma", width="medium"),
                                "Model (1/X/2)": st.column_config.TextColumn("Model (1/X/2)", width="small"),
                                "Halk / Tuzak": st.column_config.TextColumn("Halk / Tuzak", width="small"),
                                "Öneri": st.column_config.TextColumn("Sistem Önerisi", width="medium"),
                                "Kilit": st.column_config.SelectboxColumn(
                                    "Kilit Tercihi",
                                    options=list(V21_KILIT_SECENEKLERI.keys()),
                                    required=True,
                                    width="medium"
                                ),
                            },
                            disabled=["No", "Karşılaşma", "Model (1/X/2)", "Halk / Tuzak", "Öneri"],
                            hide_index=True,
                            use_container_width=True,
                            height=445
                        )
                        _yeni_k_map = {int(r["ID"]): str(r["Kilit"]) for _, r in _kilit_edit.iterrows() if str(r["Kilit"]) != "🤖 Otopilot"}
                        st.session_state.v21_mac_kilitleri_map = _yeni_k_map

                        if _yeni_k_map:
                            _k_denetim = kilit_coz_detayli_v213(
                                _yeni_k_map, st.session_state.secilen_15_mac,
                                veriler=_veriler_onizleme, halk_map=_halk_onizleme_map,
                                kilit_kalkani_aktif=bool(v213_kilit_kalkani_aktif),
                                hedef_kolon=hedef_kolon_sayisi
                            )
                            _k_riskler = _k_denetim["risk_raporu"]
                            if _k_riskler:
                                _kalkan_mesaj = (
                                    "Sol menüdeki **🛡️ Kilit Kalkanı AÇIK** olduğu için Otopilot çalıştığında bu riskli bankolar otomatik olarak **🛡️ G0 Çekirdek (Oto Çifte)** korumasına alınacaktır."
                                    if v213_kilit_kalkani_aktif else
                                    "⚠️ Sol menüdeki **Kilit Kalkanı KAPALI**! Bu riskli bankolarla devam ederseniz tek maçtan 15/15 şansınız yanabilir."
                                )
                                st.error(
                                    f"🛡️ **Kilit Güvenlik Kalkanı — {len(_k_riskler)} Riskli Banko Tespit Edildi!**\n"
                                    + "\n".join(
                                        f"- **#{rk['sira']} {rk['mac']}** (`{rk['kilit']}`): {'; '.join(rk['nedenler'])} → Öneri: **{rk['oneri']}**"
                                        for rk in _k_riskler
                                    )
                                    + f"\n\n{_kalkan_mesaj}"
                                )
                            for _gu_k in _k_denetim["genel_uyarilar"]:
                                st.warning(_gu_k)

                            _kb1, _kb2 = st.columns(2)
                            with _kb1:
                                if _k_riskler and st.button(
                                    f"🛡️ {len(_k_riskler)} Riskli Bankoyu Tek Tıkla G0 Çekirdek Yap",
                                    key="v213_riskli_g0_btn",
                                    type="primary",
                                    use_container_width=True
                                ):
                                    _guncel_km = dict(_yeni_k_map)
                                    for _rk in _k_riskler:
                                        _guncel_km[int(_rk["id"])] = "🛡️ G0 Çekirdek (Oto Çifte)"
                                    st.session_state.v21_mac_kilitleri_map = _guncel_km
                                    st.session_state.v213_kilit_versiyon = int(st.session_state.get("v213_kilit_versiyon", 0)) + 1
                                    st.toast("✅ Riskli bankolar G0 Çekirdek (Oto Çifte) korumasına alındı!")
                                    st.rerun()
                            with _kb2:
                                if st.button("🧹 Tüm Kilitleri Sıfırla (Saf Otopilot)", key="v213_kilit_sifirla_btn", use_container_width=True):
                                    st.session_state.v21_mac_kilitleri_map = {}
                                    st.session_state.v213_kilit_versiyon = int(st.session_state.get("v213_kilit_versiyon", 0)) + 1
                                    st.toast("🧹 Tüm kilitler temizlendi.")
                                    st.rerun()

                            st.info(f"🔒 **{len(_yeni_k_map)} maç kilitlendi.** Kalan {15 - len(_yeni_k_map)} maçı Otopilot kendi optimize edecek (ve çalıştığında Saf Otopilot ile kıyaslayacak).")
                    else:
                        st.info("Maç kilitlemek için önce Adım 1'de 15 maç seçin.")

            # --- ADIM 3: TEK TIKLA OTOPİLOTU BAŞLAT ---
            st.markdown("#### 3️⃣ ADIM 3: Tek Tıkla Otopilotu Başlat")
            if _oto_uygunsuz:
                st.error("⚠️ Ertelenmiş / başlamış maç var — Adım 1'de düzeltmeden Otopilot çalışmaz: " + "; ".join(_oto_uygunsuz))

            _oto_buton_engel = (
                (not _oto_15_hazir)
                or (not _oto_sira_onay)
                or bool(_oto_uygunsuz)
                or (hedef_kolon_sayisi <= 0)
                or (not api_key and st.session_state.analiz_verisi is None)
            )
            _oc1, _oc2 = st.columns([3.2, 1.3])
            with _oc1:
                _oto_baslat = st.button(
                    f"🚀 TEK TIKLA 3'LÜ OTOPİLOTU BAŞLAT — 14 / 13 / 12 GARANTİ ({hedef_butce_tl:,.0f} TL)",
                    type="primary",
                    use_container_width=True,
                    disabled=_oto_buton_engel,
                    key="v20_otopilot_baslat_btn"
                )
            with _oc2:
                _oto_api_yenile = st.button(
                    "🔄 Oranları Yenile",
                    use_container_width=True,
                    disabled=(not api_key or not _oto_15_hazir),
                    help="API-Football oranlarını yeniden çeker ve Otopilotu taze verilerle tekrar çalıştırır.",
                    key="v20_otopilot_yenile_btn"
                )

            if not _oto_15_hazir:
                st.info("👆 Önce **Adım 1**'de 15 maçı seçin ve resmî bülten sırasını onaylayın.")
            elif not _oto_sira_onay:
                st.warning("👆 Adım 1'deki **'15 maçın resmî bülten sırasını kontrol ettim'** kutusunu işaretleyin.")
            elif hedef_kolon_sayisi <= 0:
                st.warning("👈 Sol menüde en az 1 kolonluk bütçe belirleyin.")

            if (_oto_baslat or _oto_api_yenile) and not _oto_buton_engel:
                with st.spinner("🤖 3'lü Otopilot çalışıyor: 14, 13 ve 12 Garanti sistemleri kapalı-maç korumasıyla ayrı ayrı hazırlanıyor..."):
                    try:
                        if min(v17_utc(f"{m['tarih']}T{m['saat']}:00+03:00") for m in st.session_state.secilen_15_mac) <= pd.Timestamp.now(tz="UTC") + pd.Timedelta(minutes=5):
                            raise ValueError("Bülten başlamış veya emniyet sınırında. Sol menüden Tarihsel test moduna geçin; oranlar yenilenmedi.")
                        _sec_ids_now = [int(m["id"]) for m in st.session_state.secilen_15_mac]
                        _analiz_guncel_mi = (
                            st.session_state.analiz_verisi is not None
                            and len(st.session_state.analiz_verisi) == 15
                            and [int(v["id"]) for v in st.session_state.analiz_verisi] == _sec_ids_now
                            and not v17_tahmin_kalitesi(st.session_state.analiz_verisi, allow_missing_source=True)
                            and not v172_source_quality(st.session_state.analiz_verisi, allow_missing_source=True)
                        )
                        if _oto_api_yenile or not _analiz_guncel_mi:
                            if not api_key:
                                raise ValueError("Taze analiz için sol menüden API-Football anahtarınızı girin.")
                            if _oto_api_yenile:
                                tek_mac_analiz_cek.clear()
                            st.session_state.canli_sonuclar = ["⏳ Bekliyor"] * 15
                            st.session_state.canli_sonuclar_baz = ["⏳ Bekliyor"] * 15
                            st.session_state.canli_skor_metni = ["-"] * 15
                            st.session_state["skor_revision14"] = st.session_state.get("skor_revision14", 0) + 1
                            st.session_state.secilen_mac_idleri = list(_sec_ids_now)
                            _taze_api = hibrit_tahminleri_al(st.session_state.secilen_15_mac, api_key)
                            st.session_state.v211_ham_analiz_verisi = [dict(v) for v in _taze_api]
                            st.session_state.analiz_verisi = [dict(v) for v in _taze_api]
                            st.session_state.v171_api_proof = None
                        else:
                            st.session_state.secilen_mac_idleri = list(_sec_ids_now)
                            _ham_ref = st.session_state.get("v211_ham_analiz_verisi")
                            if not (isinstance(_ham_ref, list) and len(_ham_ref) == 15 and [int(v["id"]) for v in _ham_ref] == _sec_ids_now):
                                st.session_state.v211_ham_analiz_verisi = [dict(v) for v in st.session_state.analiz_verisi]

                        # Her zaman dokunulmamış ham API verisinden başla (çift harmanlama / kalıntı önlenir)
                        _veriler_oto = [dict(v) for v in st.session_state.v211_ham_analiz_verisi]
                        _iddaa_raw_txt = str(st.session_state.get("v21_iddaa_oran_raw", "")).strip()
                        _id_mod_str = str(st.session_state.get("v21_iddaa_oran_mod", ""))
                        _iddaa_uygulanan = 0
                        if _iddaa_raw_txt:
                            try:
                                _id_parsed, _ = iddaa_oran_metni_coz_v21(_iddaa_raw_txt)
                                _id_mod_kod = "eksik" if "eksik" in _id_mod_str else ("harman" if "harman" in _id_mod_str else "iddaa")
                                _veriler_oto, _iddaa_uygulanan = iddaa_oranlarini_uygula_v21(_veriler_oto, _id_parsed, mod=_id_mod_kod)
                            except Exception as _id_err:
                                st.warning(f"İddaa oranları biçim hatası nedeniyle atlandı ({_id_err}).")
                        st.session_state.analiz_verisi = [dict(v) for v in _veriler_oto]

                        # İsteğe bağlı halk yüzdelerini derle
                        _halk_map_oto, _halk_ctx_oto = {}, None
                        _halk_raw_txt = str(st.session_state.get("v20_otopilot_halk_raw", "")).strip()
                        if _halk_raw_txt:
                            try:
                                _h_tuples = halk_metni_coz_v191(_halk_raw_txt)
                                _tmp_df = pd.DataFrame([
                                    {
                                        "Sıra": i + 1, "ID": int(v["id"]),
                                        "Halk 1 (%)": _h_tuples[i][0],
                                        "Halk X (%)": _h_tuples[i][1],
                                        "Halk 2 (%)": _h_tuples[i][2],
                                    }
                                    for i, v in enumerate(_veriler_oto)
                                ])
                                _halk_map_oto, _, _halk_ctx_oto = tablo_halk_verisi_derle_v191(_tmp_df)
                                if _halk_map_oto:
                                    for _vo in _veriler_oto:
                                        _hro = _halk_map_oto.get(int(_vo["id"]))
                                        if _hro:
                                            _vo["h1"], _vo["hX"], _vo["h2"] = _hro["h1"], _hro["hx"], _hro["h2"]
                                            _vo["halk_favori"] = max(_hro["h1"], _hro["hx"], _hro["h2"])
                                            _ti_o = tuzak_tespit_et_v191(_vo, _hro, gap_esik=risk_gap)
                                            _vo["tuzak_farki"] = _ti_o["fark_puan"] if _ti_o else 0.0
                                    st.session_state.analiz_verisi = [dict(v) for v in _veriler_oto]
                            except Exception as _h_err:
                                st.warning(f"Halk yüzdeleri biçim hatası nedeniyle atlandı ({_h_err}); saf piyasa/modelle devam edildi.")

                        _kilit_detay_oto = kilit_coz_detayli_v213(
                            st.session_state.get("v21_mac_kilitleri_map") or {},
                            st.session_state.secilen_15_mac,
                            veriler=_veriler_oto,
                            halk_map=_halk_map_oto,
                            kilit_kalkani_aktif=bool(v213_kilit_kalkani_aktif),
                            hedef_kolon=hedef_kolon_sayisi
                        )
                        _kilitli_oto = _kilit_detay_oto["kilitli_secimler"]
                        _zorunlu_g0_oto = _kilit_detay_oto["zorunlu_g0_ids"]
                        _kilit_ham_norm = _kilit_detay_oto["norm_map"]

                        _oto_sonuc = v20_otopilot_calistir(
                            _veriler_oto, hedef_kolon_sayisi, otopilot_tarz,
                            halk_map=_halk_map_oto, halk_ctx=_halk_ctx_oto, kolon_fiyati=kolon_fiyati,
                            kilitli_secimler=_kilitli_oto,
                            g0_aktif=bool(v21_g0_aktif),
                            butce_yukselt_aktif=bool(v21_butce_yukselt),
                            zorunlu_g0_ids=_zorunlu_g0_oto
                        )
                        # UI bütçe emniyet kapısı
                        if len(_oto_sonuc["garanti"]) > hedef_kolon_sayisi or (
                            Decimal(len(_oto_sonuc["garanti"])) * Decimal(str(kolon_fiyati)) > Decimal(str(hedef_butce_tl))
                        ):
                            raise ValueError("Bütçe koruma sınırı aşıldı; çıktı reddedildi.")

                        # Kullanıcı en az 1 kilit verdiyse, arka planda Saf Otopilot (0 Kilit) ile kıyasla!
                        _saf_sonuc_oto = None
                        _delta_rep_oto = None
                        if _kilit_ham_norm:
                            try:
                                _saf_sonuc_oto = v20_otopilot_calistir(
                                    _veriler_oto, hedef_kolon_sayisi, otopilot_tarz,
                                    halk_map=_halk_map_oto, halk_ctx=_halk_ctx_oto, kolon_fiyati=kolon_fiyati,
                                    kilitli_secimler={},
                                    g0_aktif=bool(v21_g0_aktif),
                                    butce_yukselt_aktif=bool(v21_butce_yukselt),
                                    zorunlu_g0_ids=None
                                )
                                _delta_rep_oto = v213_delta_karsilastir(
                                    _oto_sonuc, _saf_sonuc_oto, secili_garanti=int(_oto_sonuc["onerilen_garanti"])
                                )
                            except Exception:
                                _saf_sonuc_oto = None
                                _delta_rep_oto = None

                        st.session_state.v213_saf_sonuc = _saf_sonuc_oto
                        st.session_state.v213_delta_raporu = _delta_rep_oto
                        st.session_state.v20_otopilot_paketler = _oto_sonuc["paketler"]
                        st.session_state.v20_otopilot_secili_garanti = int(_oto_sonuc["onerilen_garanti"])
                        st.session_state["v201_garanti_secici_radio"] = int(_oto_sonuc["onerilen_garanti"])
                        st.session_state.v20_otopilot_aktif_ayar = dict(_oto_sonuc["aktif_ayar"])
                        st.session_state.v20_otopilot_raporu = {
                            "bulten_teshis": _oto_sonuc["bulten_teshis"],
                            "yarisma_tablosu": _oto_sonuc["yarisma_tablosu"],
                            "neden_secildi": _oto_sonuc["neden_secildi"],
                            "kazanan_ad": _oto_sonuc["kazanan_ad"],
                            "kazanan_sablon_str": _oto_sonuc["kazanan_sablon_str"],
                            "onerilen_garanti": int(_oto_sonuc["onerilen_garanti"]),
                            "aktif_garanti": int(_oto_sonuc["onerilen_garanti"]),
                            "tarz": _oto_sonuc["tarz"],
                            "hedef_kolon": _oto_sonuc["hedef_kolon"],
                            "kolon_fiyati": _oto_sonuc["kolon_fiyati"],
                            "halk_tam": bool(_halk_ctx_oto and _halk_ctx_oto.get("ok")),
                            "halk_ctx": _halk_ctx_oto,
                            "halk_map": _halk_map_oto,
                            "kilitli_secimler": dict(_kilitli_oto),
                            "kilit_ham_norm": dict(_kilit_ham_norm),
                            "kalkan_donusenler": list(_kilit_detay_oto["kalkan_donusenler"]),
                            "kilit_kalkani_aktif": bool(v213_kilit_kalkani_aktif),
                            "g0_aktif": bool(v21_g0_aktif),
                            "butce_yukselt_aktif": bool(v21_butce_yukselt),
                            "iddaa_uygulanan": int(_iddaa_uygulanan),
                            "halk_raw_sha256": _v211_metin_sha256(_halk_raw_txt),
                            "iddaa_raw_sha256": _v211_metin_sha256(_iddaa_raw_txt),
                            "iddaa_mod": _id_mod_str,
                        }
                        st.session_state.tablo_baz_df = _oto_sonuc["df"].copy()
                        st.session_state.tablo_df = _oto_sonuc["df"].copy()
                        st.session_state.tablo_versiyon += 1
                        st.session_state.uretilen_kuponlar = _oto_sonuc["garanti"]
                        st.session_state.son_uretim_ozeti = _oto_sonuc["ozet"]
                        st.session_state.son_sol_menu_imzasi = _oto_sonuc["sol_imza"]
                        st.session_state.son_param_imzasi = _oto_sonuc["param_imza"]
                        st.session_state.v19_ilk_uretim_yapildi = True
                        st.session_state.v19_sablon_koru_bir_tur = True
                        st.session_state.v212_yedek_takip_modu = False
                        st.toast("✅ Doğrulanabilen hedef paketleri hazır. Uygun olmayan hedefler gösterilmiyor.")
                        st.rerun()
                    except Exception as _oto_exc:
                        st.session_state.uretilen_kuponlar = None
                        st.session_state.son_uretim_ozeti = None
                        st.session_state.v20_otopilot_paketler = None
                        st.session_state.v20_otopilot_raporu = None
                        st.error(f"Otopilot çalıştırılamadı: {_oto_exc}")

            # --- OTOPİLOT KARAR KARTI & ADIM 4 (TEK EKRAN ONAY + İNDİRME) ---
            _oto_rep = st.session_state.get("v20_otopilot_raporu")
            _ozet_o = st.session_state.get("son_uretim_ozeti")
            _gar_o = st.session_state.get("uretilen_kuponlar")
            if _oto_rep and _ozet_o and _gar_o is not None and len(_gar_o) > 0:
                _halk_ctx_saved = _oto_rep.get("halk_ctx")
                if _halk_ctx_saved and _halk_ctx_saved.get("ok"):
                    public173_ctx = _halk_ctx_saved
                    v173_active_weight = float(_ozet_o.get("v173_crowd_weight", 0.0))

                # Güncel bütçe / bülten / tarz değiştiyse bayatlık kontrolü
                _sablon_o = _ozet_o["g_sablon"]
                _sver_o = _ozet_o["s_veriler"]
                _df_o = st.session_state.tablo_df
                _g0_o = list(_ozet_o.get("g0_indeksleri") or [])
                _g0_max_o = int(_ozet_o.get("g0_max_hata", 1)) if _g0_o else 0
                _g1_o = [i for i, r in _df_o.iterrows() if (i not in _g0_o) and bool(r["🌟 G1"]) and len(_sablon_o[i]) > 1] if _df_o is not None else []
                _g2_o = [i for i, r in _df_o.iterrows() if (i not in _g0_o) and bool(r["🔥 G2"]) and len(_sablon_o[i]) > 1] if _df_o is not None else []
                _g1_ar_o = (0, max(1, int(math.ceil(len(_g1_o) * 0.65)))) if _g1_o else (0, 15)
                _g2_ar_o = (0, max(2, int(math.ceil(len(_g2_o) * 0.80)))) if _g2_o else (0, 15)

                _, _guncel_o_imza = _v20_imza_hesapla(
                    _sablon_o, _sver_o, _g1_o, _g2_o,
                    garanti_derecesi, mutlak_sablon_garantisi, hibrit_ekonomi_modu,
                    ortogonal_anahtar_aktif, kati_filtre_kilidi, hedef_kapsama_orani,
                    max_kolon_limiti, uretim_modu, kolon_fiyati,
                    public173_ctx if v173_opt_in else None, v173_opt_in, v173_weight, v173_active_weight,
                    strateji_modu, benzerlik_elemesi, akilli_merkez, arama_derinligi,
                    log_zarf_aktif, kademe_filtre_aktif, homojen_bulten, entropi_filtresi,
                    ikramiye_filtre_aktif, ikramiye_max_fav, ikramiye_min_fav_disi,
                    ikramiye_min_agir_surp, ikramiye_z_ust_tavan, ikramiye_populer_ele_yuzde,
                    ai_filtre_modu, None, grup_guvence_aktif, _g1_ar_o, _g2_ar_o,
                    g0_indeksleri=_g0_o, g0_max_hata=_g0_max_o
                )
                _kilit_now_norm = kilit_ham_normalize_v213(
                    st.session_state.get("v21_mac_kilitleri_map") or {},
                    st.session_state.secilen_15_mac
                )
                _halk_now_sha = _v211_metin_sha256(st.session_state.get("v20_otopilot_halk_raw", ""))
                _iddaa_now_sha = _v211_metin_sha256(st.session_state.get("v21_iddaa_oran_raw", ""))
                _iddaa_mod_now = str(st.session_state.get("v21_iddaa_oran_mod", ""))

                _bayat_nedenler = []
                if not _ozet_o.get("v22_denetim"):
                    _bayat_nedenler.append("v21.4 arşivi: sonuç takibi için korunur, v22 üretimi için yeniden hesaplanmalı")
                if _guncel_o_imza != _ozet_o.get("imza"):
                    _bayat_nedenler.append("bütçe / birim fiyat / parametre")
                if _oto_rep.get("tarz") != otopilot_tarz:
                    _bayat_nedenler.append("haftalık tarz")
                if "kilit_ham_norm" in _oto_rep:
                    if _oto_rep.get("kilit_ham_norm", {}) != _kilit_now_norm:
                        _bayat_nedenler.append("kilitli maçlar")
                else:
                    _kilit_now_cmp = kilit_haritasi_coz_v21(
                        st.session_state.get("v21_mac_kilitleri_map") or {},
                        st.session_state.secilen_15_mac,
                        veriler=st.session_state.analiz_verisi
                    )
                    if _oto_rep.get("kilitli_secimler", {}) != _kilit_now_cmp:
                        _bayat_nedenler.append("kilitli maçlar")
                if bool(_oto_rep.get("kilit_kalkani_aktif", True)) != bool(v213_kilit_kalkani_aktif) and _kilit_now_norm:
                    _bayat_nedenler.append("Kilit Kalkanı ayarı")
                if bool(_oto_rep.get("g0_aktif", True)) != bool(v21_g0_aktif):
                    _bayat_nedenler.append("G0 çekirdek ayarı")
                if bool(_oto_rep.get("butce_yukselt_aktif", True)) != bool(v21_butce_yukselt):
                    _bayat_nedenler.append("2. geçiş yükseltici")
                if _oto_rep.get("halk_raw_sha256") != _halk_now_sha:
                    _bayat_nedenler.append("Halk yüzdesi metni")
                if _oto_rep.get("iddaa_raw_sha256") != _iddaa_now_sha or _oto_rep.get("iddaa_mod") != _iddaa_mod_now:
                    _bayat_nedenler.append("İddaa oranı / uygulama modu")
                if [int(m["id"]) for m in st.session_state.secilen_15_mac] != [int(x) for x in _ozet_o.get("mac_ids", [])]:
                    _bayat_nedenler.append("15 maç seçimi / sırası")

                _oto_bayat = bool(_bayat_nedenler)
                if not _oto_bayat:
                    guncel_uretim_imzasi = _guncel_o_imza
                else:
                    st.warning(
                        f"🟠 **Değişiklik algılandı ({', '.join(_bayat_nedenler)})!** "
                        "Güncel kuponları yeniden hesaplamak için yukarıdaki **🚀 TEK TIKLA 3'LÜ OTOPİLOTU BAŞLAT** düğmesine basın."
                    )

                if not _oto_bayat:
                    _tes_o = _oto_rep["bulten_teshis"]
                    _meta_o = _ozet_o.get("optimizasyon", {})
                    _maliyet_o = Decimal(len(_gar_o)) * Decimal(str(kolon_fiyati))
                    _bakiye_o = Decimal(str(hedef_butce_tl)) - _maliyet_o

                    with st.expander("v22.2 — Bağımsız denetim ve maç öncesi analiz kaydı"):
                        st.caption("Yalnız performans ölçümü. Canlı oynama onayı değildir; yerel kayıt bağımsız zaman damgası değildir.")
                        _v222_p = (st.session_state.get("v20_otopilot_paketler") or {}).get(int(garanti_derecesi))
                        if _v222_p is not None:
                            if st.button("Bağımsız matematik denetimini çalıştır",key="v222_audit_live"):
                                try: st.json(v222_independent(_v222_p,int(garanti_derecesi)))
                                except Exception as e: st.error(f"Bağımsız denetim doğrulanamadı: {e}")
                            if st.button("Maç öncesi analiz kaydı oluştur",key="v222_record_live"):
                                try:
                                    if not np.array_equal(np.asarray(_v222_p["garanti"]),np.asarray(_gar_o)): raise ValueError("Aktif paket farklı.")
                                    _record=v222_create_record(st.session_state.secilen_15_mac,st.session_state.analiz_verisi,_v222_p,int(garanti_derecesi),hedef_butce_tl,kolon_fiyati)
                                    st.session_state["v222_record"] = (_guncel_o_imza,_record)
                                except Exception as e: st.error(f"Kayıt oluşturulamadı: {e}")
                            _rec22=st.session_state.get("v222_record")
                            if _rec22 and _rec22[0]==_guncel_o_imza and _rec22[1]["payload"]["columns_sha256"]==v222_sha(v222_rows(_gar_o)):
                                st.download_button("Maç öncesi analiz kaydını indir (JSON)",json.dumps(_rec22[1],ensure_ascii=False,indent=2),file_name="SPOR_TOTO_V222_PREMATCH_ANALIZ.json",mime="application/json",key="v222_record_download")

                    st.markdown("#### 🏆 3'lü Otopilot Karar Paneli — 14 / 13 / 12 Garanti Seçimi")
                    st.info(f"**Bülten Teşhisi:** {_tes_o['sinif']}  •  Ort. Favori: **%{_tes_o['ort_fav']}** | Net Favori: **{_tes_o['net_fav']}** | Ortada Maç: **{_tes_o['ortada']}**")
                    if _tes_o.get("eksik_buro_maclar"):
                        st.error(
                            "🚨 **BÜRO ORANI EKSİK MAÇ ALARMI:** Aşağıdaki maç(lar)da Avrupa büro oranı bulunamadığı için yalnızca kaba API tahmini kullanıldı. "
                            "Adım 2 → **📊 İddaa 1-X-2 Oranı** sekmesinden bu maçların oranını girip Otopilotu yenilemeniz şiddetle önerilir:\n"
                            + "\n".join(f"- {x}" for x in _tes_o["eksik_buro_maclar"])
                        )
                    if _tes_o.get("ters_favoriler"):
                        st.error(
                            "🔄 **TERS FAVORİ / EV-DEPLASMAN UYARISI:** Aşağıdaki maç(lar)da Model ile Halk zıt takımı favori gösteriyor "
                            "(ev sahibi/deplasman ters veya halk satırı kaymış olabilir):\n"
                            + "\n".join(f"- {x}" for x in _tes_o["ters_favoriler"])
                        )

                    _kalkan_don = _oto_rep.get("kalkan_donusenler") or []
                    if _kalkan_don:
                        st.success(
                            f"🛡️ **Kilit Güvenlik Kalkanı Devreye Girdi ({len(_kalkan_don)} Riskli Banko Korundu):**\n"
                            + "\n".join(f"- {x}" for x in _kalkan_don)
                        )

                    _saf_son_ui = st.session_state.get("v213_saf_sonuc")
                    if isinstance(_saf_son_ui, dict) and (_oto_rep.get("kilit_ham_norm") or _oto_rep.get("kilitli_secimler")):
                        _akt_g_delta = int(st.session_state.get("v20_otopilot_secili_garanti") or _ozet_o["garanti_derecesi"])
                        _delta_ui = v213_delta_karsilastir(
                            {"paketler": st.session_state.get("v20_otopilot_paketler") or {}, "onerilen_garanti": _akt_g_delta},
                            _saf_son_ui,
                            secili_garanti=_akt_g_delta
                        )
                        if _delta_ui:
                            def _v213_saf_otopilota_gec():
                                _ss = st.session_state.get("v213_saf_sonuc")
                                if not isinstance(_ss, dict):
                                    return
                                _on_g = int(_ss["onerilen_garanti"])
                                st.session_state.v21_mac_kilitleri_map = {}
                                st.session_state.v213_kilit_versiyon = int(st.session_state.get("v213_kilit_versiyon", 0)) + 1
                                st.session_state.v20_otopilot_paketler = _ss["paketler"]
                                st.session_state.v20_otopilot_secili_garanti = _on_g
                                st.session_state["v201_garanti_secici_radio"] = _on_g
                                _rep_old = dict(st.session_state.get("v20_otopilot_raporu") or {})
                                _rep_old.update({
                                    "bulten_teshis": _ss["bulten_teshis"],
                                    "yarisma_tablosu": _ss["yarisma_tablosu"],
                                    "neden_secildi": _ss["neden_secildi"],
                                    "kazanan_ad": _ss["kazanan_ad"],
                                    "kazanan_sablon_str": _ss["kazanan_sablon_str"],
                                    "onerilen_garanti": _on_g,
                                    "aktif_garanti": _on_g,
                                    "kilitli_secimler": {},
                                    "kilit_ham_norm": {},
                                    "kalkan_donusenler": [],
                                })
                                st.session_state.v20_otopilot_raporu = _rep_old
                                st.session_state.v213_saf_sonuc = None
                                st.session_state.v213_delta_raporu = None
                                _v201_paket_aktive_et(_on_g)

                            _k_say_d = len(_oto_rep.get("kilit_ham_norm") or _oto_rep.get("kilitli_secimler") or {})
                            if _delta_ui["zararli"]:
                                st.warning(
                                    f"⚖️ **Otopilot vs. Benim Müdahalem ({_k_say_d} Kilit) — DİKKAT: Kilitleriniz Sistemi Zayıflattı!**\n"
                                    f"Efektif Çekirdek Riski: **%{_delta_ui['saf_risk']:.1f} → %{_delta_ui['kilitli_risk']:.1f} ({_delta_ui['d_risk']:+.1f}p)**  •  "
                                    f"İdeal 13+: **{_delta_ui['d_13']:+.1f}p**  •  "
                                    f"İdeal 14+: **{_delta_ui['d_14']:+.2f}p**  •  "
                                    f"Otopilot Skoru: **{_delta_ui['d_skor']:+.1f}**"
                                )
                                st.button(
                                    "↩️ Kilitleri Kaldır ve Saf Otopilot Paketine Geç (Anında — Tekrar Hesaplamaz)",
                                    key="v213_saf_oto_gec_btn",
                                    type="primary",
                                    use_container_width=True,
                                    on_click=_v213_saf_otopilota_gec
                                )
                            elif _delta_ui["faydali"]:
                                st.success(
                                    f"⚖️ **Otopilot vs. Benim Müdahalem ({_k_say_d} Kilit) — Kilitleriniz Sistemi Güçlendirdi!**  "
                                    f"Çekirdek Riski: **{_delta_ui['d_risk']:+.1f}p** | İdeal 13+: **{_delta_ui['d_13']:+.1f}p** | Skor: **{_delta_ui['d_skor']:+.1f}**"
                                )
                            else:
                                st.info(
                                    f"⚖️ **Otopilot vs. Benim Müdahalem ({_k_say_d} Kilit) — Nötr / Dengeli Etki:**  "
                                    f"Çekirdek Riski: **{_delta_ui['d_risk']:+.1f}p** | İdeal 13+: **{_delta_ui['d_13']:+.1f}p** | Skor: **{_delta_ui['d_skor']:+.1f}**"
                                )
                            with st.expander("⚖️ Önce–Sonra Karşılaştırma Tablosu (Saf Otopilot vs. Benim Kilitlerim)", expanded=_delta_ui["zararli"]):
                                st.dataframe(pd.DataFrame(_delta_ui["tablo"]), hide_index=True, use_container_width=True)
                                if not _delta_ui["zararli"]:
                                    st.button(
                                        "🔄 İsterseniz Saf Otopilot (0 Kilit) Paketine Anında Geçin",
                                        key="v213_saf_oto_gec_alt_btn",
                                        use_container_width=True,
                                        on_click=_v213_saf_otopilota_gec
                                    )

                    _paketler_o = st.session_state.get("v20_otopilot_paketler") or {}
                    _mevcut_tiers = [g for g in (14, 13, 12) if g in _paketler_o]
                    if len(_mevcut_tiers) >= 1:
                        st.caption("v22.2: 14G en çok 4, 13G/12G en çok 3 gerçek banko. Yüzdeler filtreli hedef içindir; gerçek sonuç garantisi değildir.")
                        _eksik22 = [str(g) for g in (14, 13, 12) if g not in _mevcut_tiers]
                        if _eksik22: st.warning("Bu koşullarda doğrulanmış paket bulunamadı: " + ", ".join(_eksik22) + " hedef. Bütçe veya banko sınırı otomatik aşılmadı.")
                        _onerilen_g_o = int(_oto_rep.get("onerilen_garanti", _ozet_o["garanti_derecesi"]))
                        _aktif_g_o = int(st.session_state.get("v20_otopilot_secili_garanti") or _ozet_o["garanti_derecesi"])
                        if _aktif_g_o not in _mevcut_tiers:
                            _aktif_g_o = _mevcut_tiers[0]

                        # 3'lü Görsel Karşılaştırma Kartları
                        _tier_cols = st.columns(len(_mevcut_tiers))
                        _madalya = {14: "🥇", 13: "🥈", 12: "🥉"}
                        for _tc, _gt in zip(_tier_cols, _mevcut_tiers):
                            _pk = _paketler_o[_gt]
                            _is_akt = (_gt == _aktif_g_o)
                            _is_on = (_gt == _onerilen_g_o)
                            _rozet = " ⭐ ÖNERİLEN" if _is_on else ""
                            _sec_etiket = " ✅ SEÇİLİ" if _is_akt else ""
                            with _tc:
                                with st.container(border=True):
                                    st.markdown(f"**{_madalya[_gt]} {_gt} Koşullu Hedef{_rozet}{_sec_etiket}**")
                                    st.caption(f"Şablon: **{_pk['sablon_str']}** ({_pk['kapali_say']} Kapalı)")
                                    st.metric("Kolon / Maliyet", f"{_pk['kolon_say']:,} K", f"{_pk['maliyet_tl']:,.0f} TL • %{_pk['kapsama_yuzde']:.0f}")
                                    _a22 = _pk.get("v22_denetim") or {}
                                    _m22 = _pk.get("v22_minimum") or {}
                                    if _a22:
                                        st.caption(f"Ham kapsama %{_a22['ham_kapsama']:.2f} • Filtreli %{_a22['filtreli_kapsama']:.2f} • Gerçek banko {_a22['gercek_banko']} • Gizli banko {_a22['gizli_banko'] or 'Yok'}")
                                        st.caption(f"Banko hata riski (bağımsız model) %{_a22['banko_riski']:.1f} • %65 altı bankolar {_a22['zayif_bankolar'] or 'Yok'}")
                                        _dis22 = _a22.get("dis_hata_denetimi", [])
                                        if _dis22:
                                            st.caption("Şablon dışı hata kapsaması (ağırlıksız): " + " • ".join(f"{r['dis_hata']} hata: %{r['kapsama']:.2f}" for r in _dis22 if r['kapsama'] is not None))
                                        st.caption(f"Korunan model kütlesi %{_a22['korunan_kutle']:.2f} • {_m22.get('durum', '')}")
                                        st.caption(f"Minimum araması: {_m22.get('ilk_kolon')} → {_m22.get('son_kolon')} kolon • Alt sınır: {_m22.get('alt_sinir') or 'hesaplanamadı'}")
                                    else:
                                        st.warning("v21.4 arşiv paketi; v22 kurallarıyla yeniden doğrulanmadı.")
                                    _yog_k = _pk.get("yogunluk_yuzde", round(100.0 * _pk["kolon_say"] / max(1, _pk["filtreli_adet"]), 2))
                                    st.caption(
                                        f"Yoğunluk: **%{_yog_k:.2f}** ({_pk['filtreli_adet']:,} evren)  •  "
                                        f"İdeal 13+/14+: **%{_pk['ideal_13p']:.1f} / %{_pk['ideal_14p']:.2f}**  •  "
                                        f"Çekirdek Riski: **%{_pk.get('efektif_cekirdek_riski', _pk['banko_risk']):.1f}**"
                                    )

                        # Tek Tıkla Anında Sistem Değiştirici (on_change ile bekletmeden günceller)
                        def _v201_lbl(g_val):
                            _pk_l = _paketler_o[g_val]
                            _tag = " ⭐ (Otopilot Önerisi)" if g_val == _onerilen_g_o else ""
                            return f"{_madalya[g_val]} {g_val} Koşullu Hedef — {_pk_l['sablon_str']} • {_pk_l['kolon_say']:,} Kolon ({_pk_l['maliyet_tl']:,.0f} TL){_tag}"

                        if st.session_state.get("v201_garanti_secici_radio") not in _mevcut_tiers:
                            st.session_state["v201_garanti_secici_radio"] = _aktif_g_o
                        st.radio(
                            "🎯 Oynamak / İndirmek İstediğiniz Sistemi Seçin (anında güncellenir, tekrar hesaplama beklemez):",
                            options=_mevcut_tiers,
                            format_func=_v201_lbl,
                            key="v201_garanti_secici_radio",
                            on_change=_v201_radio_degisti,
                            horizontal=False,
                        )

                    st.success(_oto_rep["neden_secildi"])

                    _k1, _k2, _k3, _k4 = st.columns(4)
                    _k1.metric("🎯 Aktif Şablon", _oto_rep["kazanan_sablon_str"], f"{_ozet_o['garanti_derecesi']} Garanti Sistemi")
                    _k2.metric("✅ Üretilen Nihai Kolon", f"{len(_gar_o):,}", f"Kapsama: %{_meta_o.get('kapsama_adet', 0.0):.1f}")
                    _k3.metric("💰 Toplam Maliyet", f"{_maliyet_o:,.0f} TL", f"Bakiye: {_bakiye_o:,.0f} TL")
                    _k4.metric("💎 Elenen Ucuz Kolon", f"{(_ozet_o.get('ikramiye_meta') or {}).get('elenen_ucuz_kolon', 0):,}", f"Evren: {_ozet_o['filtreli_adet']:,}")

                    with st.expander("🏁 14 / 13 / 12 Garanti Karşılaştırma Tablosu", expanded=False):
                        st.dataframe(pd.DataFrame(_oto_rep["yarisma_tablosu"]), hide_index=True, use_container_width=True)

                    if _tes_o.get("tuzaklar"):
                        st.warning("🚨 **Tespit Edilen Halk Tuzakları:** " + " | ".join(_tes_o["tuzaklar"]))

                    _stres_o = _ozet_o.get("stres_testi")
                    if _stres_o:
                        with st.expander("🌪️ Sürpriz Stres Testi (0–1 / 2–3 / 4–5 / 6+ Sürpriz Senaryoları)", expanded=True):
                            _os1, _os2, _os3, _os4 = st.columns(4)
                            _os1.metric("Ham Şablon 15 İhtimali", f"%{_stres_o['ham_sablon_15_yuzde']:.3f}")
                            _os2.metric("Hedef Evren 15 İhtimali", f"%{_stres_o['hedef_evren_15_yuzde']:.3f}")
                            _ef_r_o = (_paketler_o.get(_aktif_g_o) or {}).get("efektif_cekirdek_riski", _stres_o["banko_hata_riski_yuzde"]) if _paketler_o else _stres_o["banko_hata_riski_yuzde"]
                            _os3.metric("Efektif Çekirdek Riski", f"%{_ef_r_o:.1f}", f"Çıplak Banko: %{_stres_o['banko_hata_riski_yuzde']:.1f}", delta_color="off")
                            _os4.metric("Ort. En İyi İsabet", f"{_stres_o['ort_en_iyi_isabet']:.2f} / 15")
                            for _su_o in _stres_o["uyarilar"]:
                                if _su_o.startswith("✅"):
                                    st.success(_su_o)
                                else:
                                    st.warning(_su_o)
                            st.dataframe(pd.DataFrame(_stres_o["satirlar"]), hide_index=True, use_container_width=True)

                    with st.expander("📋 Otopilotun Kurduğu 15 Maç Şablonunu İncele", expanded=False):
                        _gor_satirlar = []
                        _g0_set_o = set(_ozet_o.get("g0_indeksleri") or [])
                        _kilit_set_o = set((_oto_rep.get("kilitli_secimler") or {}).keys())
                        for _gi, (_gv, _gs) in enumerate(zip(_sver_o, _sablon_o), 1):
                            if (_gi - 1) in _g0_set_o:
                                _tip_g = "🛡️ G0 Çekirdek (Maks 1 Hata)"
                            elif len(_gs) == 1:
                                _tip_g = "🔒 Banko"
                            elif len(_gs) == 2:
                                _tip_g = "✌️ Çifte"
                            else:
                                _tip_g = "🛡️ Kapalı (1-X-2)"
                            if int(_gv["id"]) in _kilit_set_o:
                                _tip_g = "📌 KİLİTLİ • " + _tip_g
                            _gor_satirlar.append({
                                "No": _gi, "Karşılaşma": _gv["mac"],
                                "Model (1/X/2)": f"%{_gv['1']} / %{_gv['X']} / %{_gv['2']}",
                                "Seçim": "-".join(_gs), "Tür": _tip_g
                            })
                        st.dataframe(pd.DataFrame(_gor_satirlar), hide_index=True, use_container_width=True)
                        st.caption("Şablondaki işaretleri elle değiştirmek isterseniz sol menüden **🔧 Uzman Modu**na geçebilirsiniz.")

                    # --- ADIM 4: TEK EKRANDA BÜLTEN ONAYI & DENETİMLİ İNDİRME ---
                    st.markdown("---")
                    st.markdown("#### 4️⃣ ADIM 4: Son Sıra Onayı ve Dosyaları İndir (A01–A10 Denetimli)")
                    if not v171_current_gate.get("ok"):
                        st.info("İndirme düğmelerini açmak için 15 maçın resmî sırasını aşağıdan tek tıkla onaylayın.")
                        _oto_onay_chk = st.checkbox(
                            "15 maçın tamamını ve sırasını kontrol ettim. Resmî doğrulama ve kapanış teyidi yapılmadığını, dosyanın analiz amaçlı olduğunu kabul ediyorum.",
                            value=False, key="v20_oto_onay_chk"
                        )
                        if st.button("✅ Onayla ve İndirme Dosyalarını Aç", type="primary", key="v20_oto_onay_btn"):
                            if not _oto_onay_chk:
                                st.error("Lütfen önce onay kutusunu işaretleyin.")
                            else:
                                st.session_state["v1802_attestation"] = {
                                    "declaration": V1802_BEYAN,
                                    "match_signature": v171_mac_imzasi(st.session_state.secilen_15_mac),
                                    "attested_at": pd.Timestamp.now(tz="UTC").isoformat(),
                                    "scope": "ANALYSIS_ONLY", "official_verified": False
                                }
                                st.rerun()
                    else:
                        _oto_kismi = bool(_ozet_o.get("esnetilenler")) or (not _meta_o.get("hedef_tam", False))
                        _oto_kismi_ok = False
                        if _oto_kismi:
                            _oto_kismi_ok = st.checkbox(
                                "⚠️ Bu üretim bütçe sınırı nedeniyle kısmi kapsama içeriyor; yine de analiz dosyalarını indir.",
                                value=False, key="v20_oto_kismi_ack"
                            )
                        try:
                            _raw20, _man20, _, _inf20 = v19_cached_paket_uret(
                                _gar_o, _ozet_o, guncel_uretim_imzasi,
                                st.session_state.secilen_mac_idleri, _ozet_o["s_veriler"],
                                kolon_fiyati, hedef_butce_tl, strict=(not _oto_kismi_ok)
                            )
                            _rep20 = v18_kabul_raporu(
                                _raw20, _man20, v171_current_gate,
                                st.session_state.secilen_15_mac, st.session_state.analiz_verisi,
                                guncel_uretim_imzasi, kolon_fiyati, hedef_butce_tl,
                                ozet=_ozet_o, allow_partial_user_accept=_oto_kismi_ok
                            )
                            if _rep20["analysis_package_eligible"]:
                                _zip20, _val20 = v19_cached_kabul_zip(_raw20, _man20, _rep20)
                                st.success(f"✅ **A01–A10 Denetimi Geçti!** `{_inf20['columns']:,}` benzersiz kolon, `15` maç, tam matematiksel kapsama doğrulandı.")
                                _dl1, _dl2, _dl3 = st.columns(3)
                                with _dl1:
                                    st.download_button(
                                        "📥 Spor Toto 1-0-2 TXT İndir",
                                        v171_toto_0_txt(_raw20),
                                        file_name=f"SPOR_TOTO_V271_{_ozet_o['garanti_derecesi']}G_102_{_inf20['columns']}K_{_val20['txt_sha256'][:10]}.txt",
                                        mime="text/plain", type="primary", use_container_width=True, key="v20_dl_102"
                                    )
                                with _dl2:
                                    st.download_button(
                                        "📥 Analiz 1-X-2 TXT İndir",
                                        _raw20,
                                        file_name=f"SPOR_TOTO_V271_{_ozet_o['garanti_derecesi']}G_1X2_{_inf20['columns']}K_{_val20['txt_sha256'][:10]}.txt",
                                        mime="text/plain", use_container_width=True, key="v20_dl_1x2"
                                    )
                                with _dl3:
                                    st.download_button(
                                        "📦 Tam Denetimli Paket (ZIP)",
                                        _zip20,
                                        file_name=f"SPOR_TOTO_V271_{_ozet_o['garanti_derecesi']}G_PAKET_{_val20['txt_sha256'][:10]}.zip",
                                        mime="application/zip", use_container_width=True, key="v20_dl_zip"
                                    )
                                st.caption(f"TXT SHA-256: `{_val20['txt_sha256']}` • Canlı bahis/ödeme otomasyonu kapalıdır.")
                            else:
                                st.error("🚫 Kabul denetimi tamamlanamadı: " + "; ".join(_rep20["failures"][:4]))
                        except Exception as _dl_exc:
                            st.warning(f"Dosya hazırlama bekliyor: {_dl_exc}")
        else:
            # ======================================================================
            # ADIM 2: PROFESYONEL SENDİKA KONTROL PANELİ (v16.1 MOTOR)
            # ======================================================================
            if st.session_state.analiz_verisi:
                veriler = st.session_state.analiz_verisi
                with st.expander("Kaynak kalitesi ve veri uyarıları",expanded=False):
                    st.dataframe(pd.DataFrame([{k:v.get(k) for k in ('mac','kaynak','buro_sayisi','snapshot_utc','veri_uyarilari')} for v in veriler]))
                _q17=v17_tahmin_kalitesi(veriler) + v172_source_quality(veriler)
                if _q17:
                    st.error(f"TAHMİN GÜNCELLİK/KAYNAK UYARISI: {len(_q17)} kontrol başarısız. "
                             "Bu uyarı eski oturum tahminleri veya eski API veri alımı nedeniyle olabilir; "
                             "analiz yapılabilir ama denetimli paket kapalıdır.")
                    with st.expander('⚠️ Uyarı ayrıntıları ve çözümü',expanded=False):
                        for issue in _q17[:30]:st.write('• '+issue)
                        st.caption('Tahmin snapshot’ı hesaplama saati; API alım saati ayrı kaydedilir. Yenileme API kotası tüketebilir.')
                    koru_sablon_yenile = st.checkbox(
                        "🛡️ Yenilerken mevcut şablon işaretlerimi (1/X/2, G1, G2) koru",
                        value=True, key="v19_refresh_keep_template"
                    )
                    if st.button('🔄 15 MAÇIN TAHMİNLERİNİ API’DEN YENİDEN ÇEK VE HESAPLA',
                                 key='v172_refresh_analysis',type='primary',use_container_width=True,
                                 disabled=(not api_key or len(st.session_state.secilen_15_mac)!=15)):
                        try:
                            tek_mac_analiz_cek.clear()
                            recalculated=hibrit_tahminleri_al(st.session_state.secilen_15_mac,api_key)
                            problems=v17_tahmin_kalitesi(recalculated, allow_missing_source=True)+v172_source_quality(recalculated, allow_missing_source=True)
                            if problems:raise ValueError('Yenileme hatalı/eksik: '+' | '.join(problems[:4]))
                        except Exception as exc:
                            st.error(f'Tahmin yenilenemedi, eski kayıtlar değiştirilmedi: {exc}')
                        else:
                            st.session_state.analiz_verisi=recalculated
                            if koru_sablon_yenile and st.session_state.tablo_df is not None:
                                eski_df = st.session_state.tablo_df.copy()
                                yeni_map = {int(v["id"]): v for v in recalculated}
                                for r_i, row in eski_df.iterrows():
                                    nv = yeni_map.get(int(row["ID"]))
                                    if nv:
                                        en_b_s = max(("1", "X", "2"), key=lambda k: nv[k])
                                        eski_df.at[r_i, "1 (%)"] = nv["1"]
                                        eski_df.at[r_i, "X (%)"] = nv["X"]
                                        eski_df.at[r_i, "2 (%)"] = nv["2"]
                                        eski_df.at[r_i, "Analiz"] = "; ".join(
                                            banko_risk16(nv, [en_b_s], p_threshold=risk_banko_p, gap_threshold=risk_gap, spread_threshold=risk_spread)["reasons"]
                                        ) or "Eşik uyarısı yok"
                                st.session_state.tablo_baz_df = eski_df.copy()
                                st.session_state.tablo_df = eski_df.copy()
                                st.session_state.v19_sablon_koru_bir_tur = True
                            else:
                                st.session_state.tablo_baz_df=None
                                st.session_state.tablo_df=None
                                st.session_state.v19_sablon_koru_bir_tur = False
                            st.session_state.tablo_versiyon+=1
                            st.session_state.uretilen_kuponlar=None
                            st.session_state.son_uretim_ozeti=None
                            st.session_state.son_param_imzasi=None
                            st.session_state.son_sol_menu_imzasi=None
                            st.session_state.v171_api_proof=None
                            st.session_state.v172_restore_notice=''
                            st.session_state.v19_ilk_uretim_yapildi=True
                            st.toast('Yeni API veri alımıyla 15 tahmin yenilendi. Eski kuponlar sıfırlandı; KAPSAMA HESAPLA ile yeniden üretin.')
                            st.rerun()
                on_limitler = tam_otonom_analiz(veriler, strateji_modu)

                # Mevcut tabloda kullanıcının girdiği Halk 1/X/2 oranları şablon yenilemelerinde korunur.
                _mevcut_halk_map = {}
                if st.session_state.tablo_df is not None and "Halk 1 (%)" in st.session_state.tablo_df.columns:
                    _mevcut_halk_map, _, _ = tablo_halk_verisi_derle_v191(st.session_state.tablo_df)

                # Template sync signature includes guarantee level, universe mode, banko cap & surprise closing.
                _oto_imza_ham = json.dumps({
                    "butce": str(hedef_butce_tl), "fiyat": str(kolon_fiyati),
                    "hedef_kolon": hedef_kolon_sayisi, "risk_politikasi": risk_politikasi,
                    "garanti": garanti_derecesi, "mutlak_sablon": mutlak_sablon_garantisi,
                    "hibrit_mod": hibrit_ekonomi_modu, "tuzak_koruma": tuzak_koruma,
                    "max_banko": max_banko_tavani, "surpriz_kapatma": surpriz_kapatma_odakli,
                    "ikramiye_aktif": ikramiye_filtre_aktif,
                    "banko_esikleri": (risk_banko_p, risk_gap, risk_spread),
                    "maclar": sorted(
                        (int(v.get("id", 0)), v.get("1"), v.get("X"), v.get("2"),
                         v.get("kaynak"), v.get("piyasa_std"), v.get("buro_sayisi"))
                        for v in veriler
                    ),
                }, sort_keys=True, default=str)
                _oto_imza = hashlib.sha256(_oto_imza_ham.encode("utf-8")).hexdigest()
                if st.session_state.get("v19_sablon_koru_bir_tur") and st.session_state.tablo_baz_df is not None:
                    st.session_state.v19_oto_sablon_imzasi = _oto_imza
                    st.session_state.v19_sablon_koru_bir_tur = False
                _onceki_oto_imza = st.session_state.get("v19_oto_sablon_imzasi")
                _ilk_sablon = st.session_state.tablo_baz_df is None
                _butce_ayari_degisti = (_onceki_oto_imza != _oto_imza)

                if _ilk_sablon or (butce_sablon_auto and _butce_ayari_degisti):
                    oto_durum = butceye_gore_sablon_optimize_et(
                        veriler, hedef_kolon_sayisi, garanti_derecesi,
                        mutlak_mod=mutlak_sablon_garantisi, hibrit_mod=hibrit_ekonomi_modu,
                        tuzak_aktif=tuzak_koruma, risk_politikasi=risk_politikasi,
                        max_banko=max_banko_tavani, surpriz_kapatma_odakli=surpriz_kapatma_odakli,
                        ikramiye_filtre_aktif=ikramiye_filtre_aktif, halk_map=_mevcut_halk_map
                    )
                    ilk_df = tablo_verisi_olustur(
                        veriler, on_limitler, tuzak_koruma, mod="butce_oto", ozel_durumlar=oto_durum,
                        risk_politikasi=risk_politikasi, halk_map=_mevcut_halk_map
                    )
                    st.session_state.tablo_baz_df = ilk_df.copy()
                    st.session_state.tablo_df = ilk_df.copy()
                    if not _ilk_sablon:
                        st.session_state.tablo_versiyon += 1
                        st.session_state.son_param_imzasi = None
                        st.session_state.uretilen_kuponlar = None
                        st.session_state.son_uretim_ozeti = None
                        st.session_state.v19_ilk_uretim_yapildi = True
                        st.toast("🔄 Bütçe/hedef/strateji ayarı değişti; şablon yeniden kuruldu. Eski nihai kolonlar temizlendi.")
                    st.session_state.v19_oto_sablon_imzasi = _oto_imza
                    st.session_state.v19_oto_sablon_raporu = {
                        **butceye_gore_sablon_optimize_et.meta,
                        "tablo_versiyon": st.session_state.tablo_versiyon,
                        "hedef_kolon": hedef_kolon_sayisi,
                        "butce": str(hedef_butce_tl), "fiyat": str(kolon_fiyati),
                    }

                st.markdown("#### 🎯 Kupon Şablonunu Oluştur")
                st.caption("Bütçe, strateji profili veya banko tavanı değişince şablon otomatik yenilenir (sol menüden kapatılabilir). 'KAPSAMA HESAPLA' nihai kolonları üretir.")
                if st.button(f"🎯 Bütçeme Göre Otomatik Kur ({hedef_butce_tl:,.0f} TL)", type="primary", use_container_width=True):
                    oto_durum = butceye_gore_sablon_optimize_et(
                        veriler, hedef_kolon_sayisi, garanti_derecesi,
                        mutlak_mod=mutlak_sablon_garantisi, hibrit_mod=hibrit_ekonomi_modu,
                        tuzak_aktif=tuzak_koruma, risk_politikasi=risk_politikasi,
                        max_banko=max_banko_tavani, surpriz_kapatma_odakli=surpriz_kapatma_odakli,
                        ikramiye_filtre_aktif=ikramiye_filtre_aktif, halk_map=_mevcut_halk_map
                    )
                    yeni_df = tablo_verisi_olustur(
                        veriler, on_limitler, tuzak_koruma, mod="butce_oto", ozel_durumlar=oto_durum,
                        risk_politikasi=risk_politikasi, halk_map=_mevcut_halk_map
                    )
                    st.session_state.tablo_baz_df = yeni_df.copy()
                    st.session_state.tablo_df = yeni_df.copy()
                    st.session_state.tablo_versiyon += 1
                    st.session_state.v19_oto_sablon_imzasi = _oto_imza
                    st.session_state.v19_oto_sablon_raporu = {
                        **butceye_gore_sablon_optimize_et.meta,
                        "tablo_versiyon": st.session_state.tablo_versiyon,
                        "hedef_kolon": hedef_kolon_sayisi,
                        "butce": str(hedef_butce_tl), "fiyat": str(kolon_fiyati),
                    }
                    st.session_state.son_param_imzasi = None
                    st.session_state.uretilen_kuponlar = None
                    st.session_state.son_uretim_ozeti = None
                    st.session_state.v19_ilk_uretim_yapildi = True
                    st.rerun()

                _oto_rapor = st.session_state.get("v19_oto_sablon_raporu")
                if (_oto_rapor and
                        _oto_rapor.get("tablo_versiyon") == st.session_state.tablo_versiyon and
                        _oto_rapor.get("hedef_kolon") == hedef_kolon_sayisi and
                        _oto_rapor.get("butce") == str(hedef_butce_tl) and
                        _oto_rapor.get("fiyat") == str(kolon_fiyati)):
                    _kati_alt = _oto_rapor.get("minimum_kati_ham", _oto_rapor["minimum_ham"])
                    if _oto_rapor["uygun"]:
                        _g_lbl = _oto_rapor.get("hedef_garanti", garanti_derecesi)
                        _est_lbl = _oto_rapor.get("tahmini_nihai", _oto_rapor["secim_ham"])
                        _ek_bilgi = (
                            f" | {_g_lbl} hedefinde tahmini nihai kolon: ~{_est_lbl:,}"
                            if _g_lbl < 15 else ""
                        )
                        st.success(
                            f"✅ **Bütçeye göre güncel HAM şablon:** "
                            f"{_oto_rapor['secim_ham']:,} kombinasyon{_ek_bilgi} (bütçe sınırı: "
                            f"{hedef_kolon_sayisi:,} kolon). "
                            "Nihai kolon ve kapsama sonucunu görmek için KAPSAMA HESAPLA'ya basın."
                        )
                        if _oto_rapor.get("banko_tavani_esnetildi"):
                            st.warning(
                                f"⚠️ **Banko Tavanı Esnetildi:** Maksimum **{_oto_rapor.get('max_banko')}** banko hedefi "
                                f"bu bütçe/hedef/evren kombinasyonuna sığmadığı için mümkün olan en az bankolu "
                                f"(**{_oto_rapor.get('secilen_banko')} banko**) şablon kuruldu. "
                                "Daha az banko ve daha geniş sürpriz koruması için sol menüden **13 Hedef + Filtreli Evren** profilini seçin."
                            )
                        _riskli_bankolar = _oto_rapor.get("uyarili_bankolar", [])
                        if _riskli_bankolar:
                            st.warning(
                                f"⚠️ **Dinamik bütçe uyarısı:** Bu ham şablonda "
                                f"**{len(_riskli_bankolar)} banko**, model risk incelemesinden geçmiyor. "
                                "Bütçe için bu bankolar tek seçilmiştir; **banko risk vetosu dinamik "
                                "modda esnetilmiştir.** Gerçek isabet/kazanç garantisi yoktur. "
                                "Katı koruma için sol menüde 'Dinamik bütçe şablonu'nu kapatabilirsiniz."
                            )
                            with st.expander(f"⚠️ Risk uyarılı {len(_riskli_bankolar)} bankoyu incele", expanded=False):
                                for _rb in _riskli_bankolar:
                                    st.write(f"{_rb['sira']}. {_rb['mac']}: " + ", ".join(_rb['nedenler']))
                        if _kati_alt > hedef_kolon_sayisi:
                            st.caption(
                                f"Katı banko vetosuyla en küçük ham şablon "
                                f"{_kati_alt:,} kolon olurdu. Dinamik mod bunu bütçeye sığdırmak "
                                "için bazı banko risk uyarılarını istisna olarak kabul ediyor."
                            )
                    else:
                        st.warning(
                            f"⚠️ **Katı banko sınırı:** Banko risk kontrolü "
                            f"{_oto_rapor['riskli_banko']} maçta bankoya izin vermiyor. "
                            f"En küçük ham şablon **{_oto_rapor['minimum_ham']:,} kombinasyon**. "
                            f"Bütçeniz **{hedef_kolon_sayisi:,} kolon** karşılıyor. "
                            "Katı koruma açıkken bütçe bu eşiğin altındaysa şablon "
                            "değişmez; KAPSAMA HESAPLA nihai kolonları yine bütçe içinde "
                            "arayabilir, fakat kapsama hedefi doğrulanmayabilir."
                        )
                with st.expander("⚙️ Diğer şablon yöntemleri (isteğe bağlı)", expanded=False):
                    tb1, tb2, tb3, tb4 = st.columns(4)
                    with tb1:
                        if st.button("🌱 Ekonomik (5B-6Ç-4K)", use_container_width=True):
                            yeni_df = tablo_verisi_olustur(veriler, on_limitler, tuzak_koruma, mod="super_eko_5b_6c_4k", halk_map=_mevcut_halk_map)
                            st.session_state.tablo_baz_df = yeni_df.copy()
                            st.session_state.tablo_df = yeni_df.copy()
                            st.session_state.tablo_versiyon += 1
                            st.session_state.son_param_imzasi = None
                            st.session_state.v19_ilk_uretim_yapildi = True
                            st.rerun()
                    with tb2:
                        if st.button("🤖 AI Dinamik (sabit banko yok)", use_container_width=True):
                            yeni_df = tablo_verisi_olustur(veriler, on_limitler, tuzak_koruma, mod="ai", halk_map=_mevcut_halk_map)
                            st.session_state.tablo_baz_df = yeni_df.copy()
                            st.session_state.tablo_df = yeni_df.copy()
                            st.session_state.tablo_versiyon += 1
                            st.session_state.son_param_imzasi = None
                            st.session_state.v19_ilk_uretim_yapildi = True
                            st.rerun()
                    with tb3:
                        if st.button("💎 Sendika (3B-6Ç-6K)", use_container_width=True):
                            yeni_df = tablo_verisi_olustur(veriler, on_limitler, tuzak_koruma, mod="sendika_3b_6c_6k", halk_map=_mevcut_halk_map)
                            st.session_state.tablo_baz_df = yeni_df.copy()
                            st.session_state.tablo_df = yeni_df.copy()
                            st.session_state.tablo_versiyon += 1
                            st.session_state.son_param_imzasi = None
                            st.session_state.v19_ilk_uretim_yapildi = True
                            st.rerun()
                    with tb4:
                        if st.button("🔒 Banko stres testi (risk veto)", use_container_width=True):
                            yeni_df = tablo_verisi_olustur(veriler, on_limitler, tuzak_koruma, mod="15_banko", halk_map=_mevcut_halk_map)
                            st.session_state.tablo_baz_df = yeni_df.copy()
                            st.session_state.tablo_df = yeni_df.copy()
                            st.session_state.tablo_versiyon += 1
                            st.session_state.son_param_imzasi = None
                            st.session_state.v19_ilk_uretim_yapildi = True
                            st.rerun()

                for _hc_e in ("Halk 1 (%)", "Halk X (%)", "Halk 2 (%)"):
                    if _hc_e not in st.session_state.tablo_baz_df.columns:
                        st.session_state.tablo_baz_df[_hc_e] = np.nan

                with st.expander("📊 İddaa 1-X-2 Oranları Yapıştır (Eksik Maç Yedeği / Türkiye Piyasası)", expanded=False):
                    st.caption("Eksik (`VERİ YOK`) maçları doldurmak veya Avrupa bürolarıyla İddaa oranlarını harmanlamak için 15 satır yapıştırın (atlanan maçlara `-` yazın).")
                    _uz_id_mod = st.radio(
                        "Uygulama Modu:",
                        [
                            "Yalnızca eksik (VERİ YOK) maçları doldur",
                            "Avrupa + İddaa oranlarını %50-%50 harmanla",
                            "Girilen tüm maçlarda İddaa oranını esas al"
                        ],
                        key="v21_uzman_iddaa_mod"
                    )
                    _uz_id_txt = st.text_area(
                        "15 Satır İddaa Oranı (1 X 2):",
                        key="v21_uzman_iddaa_txt",
                        height=120,
                        placeholder="1.45 3.60 4.80\n-\n2.10 3.10 2.75\n..."
                    )
                    if st.button("📥 İddaa Oranlarını Tabloya Uygula", key="v21_uzman_iddaa_btn", use_container_width=True):
                        try:
                            _id_p_u, _ = iddaa_oran_metni_coz_v21(_uz_id_txt)
                            _id_m_u = "eksik" if "eksik" in _uz_id_mod else ("harman" if "harman" in _uz_id_mod else "iddaa")
                            _yeni_v_u, _uyg_u = iddaa_oranlarini_uygula_v21(st.session_state.analiz_verisi, _id_p_u, mod=_id_m_u)
                            if _uyg_u == 0:
                                st.info("Seçilen moda göre güncellenecek maç bulunamadı.")
                            else:
                                st.session_state.analiz_verisi = _yeni_v_u
                                _udf = st.session_state.tablo_df.copy()
                                _vmap_u = {int(x["id"]): x for x in _yeni_v_u}
                                for _ri_u, _rr_u in _udf.iterrows():
                                    _nv_u = _vmap_u.get(int(_rr_u["ID"]))
                                    if _nv_u:
                                        _udf.at[_ri_u, "1 (%)"] = _nv_u["1"]
                                        _udf.at[_ri_u, "X (%)"] = _nv_u["X"]
                                        _udf.at[_ri_u, "2 (%)"] = _nv_u["2"]
                                st.session_state.tablo_baz_df = _udf.copy()
                                st.session_state.tablo_df = _udf.copy()
                                st.session_state.tablo_versiyon += 1
                                st.session_state.son_param_imzasi = None
                                st.session_state.v19_sablon_koru_bir_tur = True
                                st.toast(f"✅ {_uyg_u} maçın olasılıkları İddaa oranlarıyla güncellendi!")
                                st.rerun()
                        except Exception as _u_iexc:
                            st.error(f"İddaa oranları uygulanamadı: {_u_iexc}")

                with st.expander("📋 Hızlı Halk Yüzdesi Yapıştır (CSV Gerekmez — Nesine / İddaa Oynanma Oranları)", expanded=False):
                    st.caption("15 maçın halk oynanma yüzdelerini satır satır yapıştırın (örn. `68 19 13` veya `1. 68% - 19% - 13%`). İsterseniz aşağıdaki tablodaki **Halk 1% / X% / 2%** sütunlarına tek tek de yazabilirsiniz.")
                    _halk_paste_txt = st.text_area(
                        "15 Satır Halk Yüzdesi (1 X 2):",
                        key="v191_halk_hizli_yapistir",
                        height=130,
                        placeholder="68 19 13\n42 29 29\n55 25 20\n..."
                    )
                    _hc1, _hc2 = st.columns([2, 1])
                    with _hc1:
                        if st.button("📥 Halk Yüzdelerini Tabloya Aktar", key="v191_halk_aktar_btn", use_container_width=True):
                            try:
                                _cozulen_halk = halk_metni_coz_v191(_halk_paste_txt)
                                _guncel_df = st.session_state.tablo_df.copy() if st.session_state.tablo_df is not None else st.session_state.tablo_baz_df.copy()
                                _guncel_df = _guncel_df.sort_values("Sıra", kind="stable").reset_index(drop=True)
                                for _hi, (_h1v, _hxv, _h2v) in enumerate(_cozulen_halk):
                                    _guncel_df.at[_hi, "Halk 1 (%)"] = _h1v
                                    _guncel_df.at[_hi, "Halk X (%)"] = _hxv
                                    _guncel_df.at[_hi, "Halk 2 (%)"] = _h2v
                                st.session_state.tablo_baz_df = _guncel_df.copy()
                                st.session_state.tablo_df = _guncel_df.copy()
                                st.session_state.tablo_versiyon += 1
                                st.session_state.son_param_imzasi = None
                                st.session_state.v19_sablon_koru_bir_tur = True
                                st.toast("✅ 15 maçın halk oynanma yüzdeleri tabloya aktarıldı!")
                                st.rerun()
                            except Exception as _hexc:
                                st.error(f"Halk yüzdeleri okunamadı: {_hexc}")
                    with _hc2:
                        if st.button("🧹 Halk Sütunlarını Temizle", key="v191_halk_temizle_btn", use_container_width=True):
                            _guncel_df = st.session_state.tablo_df.copy() if st.session_state.tablo_df is not None else st.session_state.tablo_baz_df.copy()
                            for _hc_c in ("Halk 1 (%)", "Halk X (%)", "Halk 2 (%)"):
                                _guncel_df[_hc_c] = np.nan
                            st.session_state.tablo_baz_df = _guncel_df.copy()
                            st.session_state.tablo_df = _guncel_df.copy()
                            st.session_state.tablo_versiyon += 1
                            st.session_state.son_param_imzasi = None
                            st.session_state.v19_sablon_koru_bir_tur = True
                            st.rerun()

                df_edit = st.data_editor(
                    st.session_state.tablo_baz_df,
                    key=f"bulten_tablo_{st.session_state.tablo_versiyon}",
                    column_config={
                        "ID": None,
                        "Sıra": st.column_config.NumberColumn("No", min_value=1, max_value=15, step=1, width="small"),
                        "Lig": st.column_config.TextColumn("Lig", width="small"),
                        "Karşılaşma": st.column_config.TextColumn("Karşılaşma", width="medium"),
                        "1 (%)": st.column_config.NumberColumn("Ev %", min_value=1, max_value=98, step=1, format="%%%d", width="small"),
                        "X (%)": st.column_config.NumberColumn("Ber %", min_value=1, max_value=98, step=1, format="%%%d", width="small"),
                        "2 (%)": st.column_config.NumberColumn("Dep %", min_value=1, max_value=98, step=1, format="%%%d", width="small"),
                        "Halk 1 (%)": st.column_config.NumberColumn("Halk 1%", min_value=0.0, max_value=100.0, step=1.0, format="%.0f%%", width="small", help="İddaa/Nesine halk oynanma yüzdesi (isteğe bağlı)"),
                        "Halk X (%)": st.column_config.NumberColumn("Halk X%", min_value=0.0, max_value=100.0, step=1.0, format="%.0f%%", width="small", help="İddaa/Nesine halk beraberlik yüzdesi (isteğe bağlı)"),
                        "Halk 2 (%)": st.column_config.NumberColumn("Halk 2%", min_value=0.0, max_value=100.0, step=1.0, format="%.0f%%", width="small", help="İddaa/Nesine halk deplasman yüzdesi (isteğe bağlı)"),
                        "Halk (%)": None,
                        "Analiz": st.column_config.TextColumn("Teşhis", width="small"),
                        "1": st.column_config.CheckboxColumn("1", width="small"),
                        "X": st.column_config.CheckboxColumn("X", width="small"),
                        "2": st.column_config.CheckboxColumn("2", width="small"),
                        "🌟 G1": st.column_config.CheckboxColumn("🌟 G1", help="Ağır Favori Güvencesi", width="small"),
                        "🔥 G2": st.column_config.CheckboxColumn("🔥 G2", help="Plase/Sürpriz Grubu", width="small")
                    },
                    disabled=["Lig", "Karşılaşma", "Analiz"],
                    hide_index=True,
                    use_container_width=True,
                    height=560
                )
                st.session_state.tablo_df = df_edit.copy()

                girilen_siralar = [int(x) for x in df_edit["Sıra"].tolist() if pd.notna(x)]
                sira_hatasi_var = sorted(girilen_siralar) != list(range(1, 16))

                sirali = df_edit.sort_values("Sıra", kind="stable").reset_index(drop=True)
                yeni_ids = [int(x) for x in sirali["ID"].tolist()]
                if not sira_hatasi_var and yeni_ids != st.session_state.secilen_mac_idleri:
                    eski_ids = [int(x) for x in st.session_state.secilen_mac_idleri]
                    if len(eski_ids) == 15 and set(eski_ids) == set(yeni_ids):
                        eski_pos = {mid: i for i, mid in enumerate(eski_ids)}
                        st.session_state.canli_sonuclar = [st.session_state.canli_sonuclar[eski_pos[mid]] for mid in yeni_ids]
                        st.session_state.canli_sonuclar_baz = list(st.session_state.canli_sonuclar)
                        st.session_state.canli_skor_metni = [st.session_state.canli_skor_metni[eski_pos[mid]] for mid in yeni_ids]
                    else:
                        st.session_state.canli_sonuclar = ["⏳ Bekliyor"] * 15
                        st.session_state.canli_sonuclar_baz = ["⏳ Bekliyor"] * 15
                        st.session_state.canli_skor_metni = ["-"] * 15
                    st.session_state["skor_revision14"] = st.session_state.get("skor_revision14", 0) + 1
                    st.session_state.secilen_mac_idleri = yeni_ids
                    # secilen_15_mac ve analiz_verisi yeni bulten sirasina senkronize edilir (A04/A05 uyumu).
                    if len(st.session_state.secilen_15_mac) == 15 and {int(m["id"]) for m in st.session_state.secilen_15_mac} == set(yeni_ids):
                        sec_map = {int(m["id"]): m for m in st.session_state.secilen_15_mac}
                        st.session_state.secilen_15_mac = [sec_map[mid] for mid in yeni_ids]
                    if len(veriler) == 15 and {int(v["id"]) for v in veriler} == set(yeni_ids):
                        an_map = {int(v["id"]): dict(v) for v in veriler}
                        yeni_veriler = []
                        for b_no, mid in enumerate(yeni_ids, 1):
                            item = an_map[mid]
                            item["bulten_no"] = b_no
                            yeni_veriler.append(item)
                        st.session_state.analiz_verisi = yeni_veriler
                        veriler = yeni_veriler

                id_analiz_haritasi = {int(m["id"]): m for m in veriler}
                olasilik_hata_satirlari=[]
                for _, _pr in sirali.iterrows():
                    try:
                        _pv=np.asarray([float(_pr[c]) for c in ("1 (%)","X (%)","2 (%)")],float)
                        if not np.isfinite(_pv).all() or np.any(_pv < 1) or abs(_pv.sum()-100)>0.5:
                            olasilik_hata_satirlari.append(str(_pr["Sıra"]))
                    except (ValueError,TypeError):
                        olasilik_hata_satirlari.append(str(_pr["Sıra"]))
                oran_hatasi_var=bool(olasilik_hata_satirlari)
                if oran_hatasi_var:
                    st.error('Yüzde toplamı 100 olmayan maçlar: '+', '.join(olasilik_hata_satirlari)+' — değerleri düzeltmeden yeni kolon hesaplanamaz.')

                g_sablon, s_veriler, g1_indeksleri, g2_indeksleri = [], [], [], []
                banko_say, cifte_say, kapali_say = 0, 0, 0
                bos_mac_var = False

                for idx_r, r in sirali.iterrows():
                    sec = [k for k, b in [("1", bool(r["1"])), ("X", bool(r["X"])), ("2", bool(r["2"]))] if b]
                    if not sec:
                        bos_mac_var = True
                    elif len(sec) == 1:
                        banko_say += 1
                    elif len(sec) == 2:
                        cifte_say += 1
                    else:
                        kapali_say += 1

                    if bool(r["🌟 G1"]) and len(sec) > 1:
                        g1_indeksleri.append(idx_r)
                    if bool(r["🔥 G2"]) and len(sec) > 1:
                        g2_indeksleri.append(idx_r)

                    kaynak_m = id_analiz_haritasi.get(int(r["ID"]), {})
                    try:
                        _p1_in = float(r["1 (%)"]) if pd.notna(r["1 (%)"]) else float(kaynak_m.get("1", 34))
                        _px_in = float(r["X (%)"]) if pd.notna(r["X (%)"]) else float(kaynak_m.get("X", 33))
                        _p2_in = float(r["2 (%)"]) if pd.notna(r["2 (%)"]) else float(kaynak_m.get("2", 33))
                        if not np.isfinite([_p1_in, _px_in, _p2_in]).all():
                            raise ValueError("Sonlu değil")
                    except (ValueError, TypeError):
                        _p1_in, _px_in, _p2_in = float(kaynak_m.get("1", 34)), float(kaynak_m.get("X", 33)), float(kaynak_m.get("2", 33))
                    y1, yx, y2 = olasilik_yumusat(_p1_in, _px_in, _p2_in)
                    h1, hx, h2 = y1, yx, y2
                    piyasa_std_val = kaynak_m.get("piyasa_std", 0.0)
                    tuzak_farki_val = 0.0

                    g_sablon.append(sec if sec else ["1"])
                    s_veriler.append({
                        "id": int(r["ID"]),
                        "mac": r["Karşılaşma"],
                        "tarih": kaynak_m.get("tarih"), "saat": kaynak_m.get("saat"),
                        "1": y1, "X": yx, "2": y2,
                        "h1": h1, "hX": hx, "h2": h2,
                        "tuzak_farki": tuzak_farki_val,
                        "piyasa_std": piyasa_std_val
                    })

                _tablo_halk_map, _tablo_halk_hatalari, _tablo_public_ctx = tablo_halk_verisi_derle_v191(sirali)
                if _tablo_halk_hatalari:
                    st.warning("⚠️ Tablodaki bazı halk yüzdeleri eksik veya toplamı 100 değil (yoksayıldı): " + ", ".join(_tablo_halk_hatalari))

                # Tuzak Dedektörü: tablodan girilen halk oranlarını anında piyasa/model oranlarıyla kıyaslar
                if _tablo_halk_map:
                    _tuzak_satirlar = []
                    _kritik_tuzak_idleri = []
                    for _ti, (_tv, _ts) in enumerate(zip(s_veriler, g_sablon)):
                        _h_r = _tablo_halk_map.get(int(_tv["id"]))
                        _t_inf = tuzak_tespit_et_v191(_tv, _h_r, gap_esik=risk_gap)
                        if _h_r is not None:
                            _tv["h1"], _tv["hX"], _tv["h2"] = _h_r["h1"], _h_r["hx"], _h_r["h2"]
                            _tv["tuzak_farki"] = _t_inf["fark_puan"] if _t_inf else 0.0
                        if _t_inf and _t_inf["uyari_tuzak"]:
                            _seviye = "🚨 KRİTİK TUZAK" if _t_inf["kritik_tuzak"] else "⚠️ Şişkin Favori"
                            if _t_inf["kritik_tuzak"]:
                                _kritik_tuzak_idleri.append(int(_tv["id"]))
                            _oneri = "1-X-2 Kapat (Banko Riskli)" if len(_ts) == 1 else ("Kapatmayı Değerlendir" if len(_ts) == 2 else "Kapalı (Korumada)")
                            _tuzak_satirlar.append({
                                "No": _ti + 1,
                                "Maç": _tv["mac"],
                                "Şişen Tercih": _t_inf["halk_tercihi"],
                                "Halk %": _t_inf["halk_yuzde"],
                                "Model %": _t_inf["model_yuzde"],
                                "Fark (Puan)": f"+{_t_inf['fark_puan']:.1f}",
                                "Mevcut Seçim": "-".join(_ts),
                                "Durum": _seviye,
                                "Öneri": _oneri,
                            })
                    with st.expander(f"🚨 Tuzak Dedektörü — {len(_tablo_halk_map)}/15 Maç Halk Verisi | {len(_kritik_tuzak_idleri)} Kritik Tuzak", expanded=bool(_kritik_tuzak_idleri)):
                        if _tuzak_satirlar:
                            st.dataframe(pd.DataFrame(_tuzak_satirlar), hide_index=True, use_container_width=True)
                            if _kritik_tuzak_idleri:
                                _td1, _td2 = st.columns(2)
                                with _td1:
                                    if st.button(f"🔒 {len(_kritik_tuzak_idleri)} Kritik Tuzak Maçını 1-X-2 Kapat", key="v191_tuzak_kapat_btn", use_container_width=True):
                                        _tdf = st.session_state.tablo_df.copy()
                                        _m_k = _tdf["ID"].astype(int).isin(_kritik_tuzak_idleri)
                                        _tdf.loc[_m_k, ["1", "X", "2"]] = True
                                        _tdf.loc[_m_k, "🌟 G1"] = False
                                        _tdf.loc[_m_k, "🔥 G2"] = True
                                        st.session_state.tablo_baz_df = _tdf.copy()
                                        st.session_state.tablo_df = _tdf.copy()
                                        st.session_state.tablo_versiyon += 1
                                        st.session_state.son_param_imzasi = None
                                        st.session_state.v19_sablon_koru_bir_tur = True
                                        st.toast("✅ Kritik tuzak maçları 1-X-2 kapatıldı!")
                                        st.rerun()
                                with _td2:
                                    if st.button("🔄 Tuzak Bankoları Çifte Şansa Çevir", key="v191_tuzak_cifte_btn", use_container_width=True):
                                        _tdf = st.session_state.tablo_df.copy()
                                        _degisti = 0
                                        for _ri, _rr in _tdf.iterrows():
                                            if int(_rr["ID"]) in _kritik_tuzak_idleri:
                                                _sec_r = [k for k in ("1", "X", "2") if bool(_rr[k])]
                                                if len(_sec_r) == 1:
                                                    _v_row = next((x for x in s_veriler if int(x["id"]) == int(_rr["ID"])), None)
                                                    if _v_row:
                                                        _c_sec = akilli_cifte_sec(_v_row)
                                                        for _ck in ("1", "X", "2"):
                                                            _tdf.at[_ri, _ck] = (_ck in _c_sec)
                                                        _tdf.at[_ri, "🔥 G2"] = True
                                                        _degisti += 1
                                        if _degisti > 0:
                                            st.session_state.tablo_baz_df = _tdf.copy()
                                            st.session_state.tablo_df = _tdf.copy()
                                            st.session_state.tablo_versiyon += 1
                                            st.session_state.son_param_imzasi = None
                                            st.session_state.v19_sablon_koru_bir_tur = True
                                            st.toast(f"✅ {_degisti} tuzak bankosu çifte şansa alındı!")
                                            st.rerun()
                                        else:
                                            st.info("Banko bırakılmış kritik tuzak maçı yok.")
                        else:
                            st.success(f"Girilen {len(_tablo_halk_map)} maçta +{risk_gap} puan üzeri kritik halk tuzağı tespit edilmedi.")

                with st.expander("🧠 Banko Riski & Halk Tercihi — Sayısal İnceleme", expanded=False):
                    st.caption("Model olasılığı, halk tercihi ve matematiksel kapsama farklı kavramlardır. Tablodan doğrudan halk yüzdesi girebilir veya isteğe bağlı CSV yükleyebilirsiniz.")
                    public_file16=st.file_uploader("İsteğe bağlı halk tercihleri CSV (tablo yerine harici dosya)",type=["csv"],key="public16")
                    st.download_button("Halk verisi boş CSV şablonu", "fixture_id,h1,hx,h2,source,snapshot\n"+"".join(f"{v['id']},,,,,\n" for v in s_veriler), "halk_verisi_sablon.csv",mime="text/csv",key="public_template16")
                    public16=dict(_tablo_halk_map)
                    if public_file16 is not None:
                        try:
                            _csv_pub16 = halk_verisi_oku16(public_file16,[v['id'] for v in s_veriler])
                            public16.update(_csv_pub16)
                        except Exception as exc: st.error(f"Halk CSV verisi kullanılmadı: {exc}")
                    if public_file16 is not None:
                        try:
                            _kickoffs173=[]
                            _selected173={int(m['id']):m for m in st.session_state.secilen_15_mac}
                            for v in s_veriler:
                                _mm=_selected173[int(v['id'])]
                                _kickoffs173.append(pd.Timestamp(f"{_mm['tarih']}T{_mm['saat']}:00+03:00"))
                            public173_ctx=v173_halk_dogrula(public_file16.getvalue(),
                                [v['id'] for v in s_veriler],kickoff_times=_kickoffs173)
                        except Exception as exc:
                            public173_ctx={'ok':False,'issues':[str(exc)]}
                            st.warning('Anti-Public CSV doğrulaması başarısız: '+str(exc))
                    elif _tablo_public_ctx is not None:
                        public173_ctx = _tablo_public_ctx
                    if v173_opt_in and public173_ctx is not None and public173_ctx.get('ok'):
                        v173_active_weight=v173_weight
                        _kaynak_etiketi = "tablo halk girişi" if public173_ctx.get("provenance") == "USER_TABLE_DIRECT_ENTRY_UNVERIFIED" else "halk CSV dosyası"
                        st.success(f'15 maçlık {_kaynak_etiketi} hazır — Anti-Public puanlaması aktif (ağırlık: {v173_active_weight:.2f}). Kaynak bağımsız doğrulanmadı.')
                    elif v173_opt_in:
                        st.error(f'Anti-Public açık ancak tam 15 maçlık halk verisi yok (Tabloda {len(_tablo_halk_map)}/15 maç girili). Kalan maçları tabloya girin, CSV yükleyin veya sol menüden Anti-Public kutusunu kapatın.')
                    if not public16: st.info("Gerçek halk tercihi verisi yok. Farklar hesaplanmadı; tahmini halk yüzdeleri gerçek veri olarak gösterilmez.")
                    else: st.warning(f"{len(public16)}/15 maç için kullanıcının sağladığı oranlar var. Kaynak ve maç öncesi olma durumu bağımsız doğrulanmadı.")
                    risk_rows16=[]; banko_probs16=[]; cover_probs16=[]; fav_probs16=[]
                    for i,(v,selected) in enumerate(zip(s_veriler,g_sablon)):
                        src=id_analiz_haritasi.get(v['id'],{})
                        info=banko_risk16({**src,**v},selected,public16.get(v['id']),risk_banko_p,risk_gap,risk_spread)
                        if len(selected)==1: banko_probs16.append(info['p'])
                        cover_probs16.append(info['covered']);fav_probs16.append(float(max(info['p_all'])))
                        risk_rows16.append({"No":i+1,"Maç":v['mac'],"Seçimler":"/".join(selected),"İncelenen sonuç":info['incelenen'],"Model %":round(100*info['p'],1),"Halk %":None if info['halk'] is None else round(100*info['halk'],1),"Halk − model (puan)":None if info['gap'] is None else round(info['gap'],1),"Entropi":round(info['entropy'],3),"İlk iki farkı":round(info['margin'],1),"Şablon kapsamı %":round(100*info['covered'],1),"Kaynak":public16.get(v['id'],{}).get('source','—'),"Kayıt zamanı":public16.get(v['id'],{}).get('snapshot','—'),"İnceleme":"; ".join(info['reasons']) or "Eşik uyarısı yok"})
                    st.dataframe(pd.DataFrame(risk_rows16),hide_index=True,use_container_width=True)
                    bdist16=banko_hata_dagilimi16(banko_probs16)
                    a16,b16,c16=st.columns(3)
                    a16.metric("Seçili banko",len(banko_probs16)); b16.metric("En az bir banko hatası (model)",f"%{100*(1-bdist16[0]):.1f}" if banko_probs16 else "—")
                    c16.metric("Tüm şablonun model kütlesi",f"%{100*np.prod(cover_probs16):.3f}" if not bos_mac_var else "—")
                    fdist16=banko_hata_dagilimi16(fav_probs16)
                    with st.expander("Banko/favori hata olasılıkları — sayısal tablo", expanded=False):
                        hata_uzunlugu = max(len(bdist16), len(fdist16))
                        hata_tablosu = pd.DataFrame({
                            "Hata sayısı": range(hata_uzunlugu),
                            "Banko hatası model %": [round(100*bdist16[i],2) if i<len(bdist16) else None for i in range(hata_uzunlugu)],
                            "Favori dışı sonuç model %": [round(100*fdist16[i],2) if i<len(fdist16) else None for i in range(hata_uzunlugu)]
                        })
                        st.dataframe(hata_tablosu,hide_index=True,use_container_width=True,height=300)
                    st.caption("Tablo maçların bağımsız olduğu varsayımına dayanır; modeller kalibre edilmediyse yüzdeler gerçekleşme frekansı değildir. Halk oranı, beklenen kâr veya gerçek maç olasılığı garantisi değildir.")
                    st.download_button("Risk incelemesini indir (CSV)",pd.DataFrame(risk_rows16).to_csv(index=False).encode('utf-8-sig'),"SPOR_TOTO_V190_RISK.csv",mime="text/csv",key="risk_export16")

                if grup_guvence_aktif:
                    if otonom_grup_limiti:
                        g1_say = len(g1_indeksleri)
                        g2_say = len(g2_indeksleri)
                        g1_aralik = (0, max(1, int(math.ceil(g1_say * 0.65)))) if g1_say > 0 else (0, 15)
                        g2_aralik = (0, max(2, int(math.ceil(g2_say * 0.80)))) if g2_say > 0 else (0, 15)
                    else:
                        g1_aralik, g2_aralik = g1_manuel, g2_manuel
                else:
                    g1_aralik, g2_aralik = (0, 15), (0, 15)

                ham_kolon_sayisi = math.prod(len(s) for s in g_sablon)

                sol_menu_imza_ham = json.dumps({
                    "garanti": garanti_derecesi,
                    "mutlak_sablon": mutlak_sablon_garantisi,
                    "hibrit_mod": hibrit_ekonomi_modu,
                    "ortogonal": ortogonal_anahtar_aktif,
                    "kati_filtre": kati_filtre_kilidi,
                    "kapsama": hedef_kapsama_orani,
                    "max_k": max_kolon_limiti,
                    "uretim_modu": uretim_modu, "kolon_fiyati": kolon_fiyati,
                    "v173_public_sha":(public173_ctx or {}).get('sha256'),
                    "v173_opt_in":v173_opt_in,"v173_weight":v173_weight,
                    "strateji": strateji_modu,
                    "hamming": benzerlik_elemesi,
                    "akilli_merkez": akilli_merkez, "arama_derinligi": arama_derinligi,
                    "log_zarf": log_zarf_aktif,
                    "kademe": kademe_filtre_aktif,
                    "homojen": homojen_bulten,
                    "entropi": entropi_filtresi,
                    "ikramiye_filtre_aktif": ikramiye_filtre_aktif,
                    "ikramiye_max_fav": ikramiye_max_fav,
                    "ikramiye_min_fav_disi": ikramiye_min_fav_disi,
                    "ikramiye_min_agir_surp": ikramiye_min_agir_surp,
                    "ikramiye_z_ust_tavan": ikramiye_z_ust_tavan,
                    "ikramiye_populer_ele_yuzde": ikramiye_populer_ele_yuzde,
                    "ai_filtre": ai_filtre_modu,
                    "manuel_filtreler": None if ai_filtre_modu else {
                        "r1": range_1, "rx": range_x, "r2": range_2,
                        "rf": range_fav, "rp": range_plase, "rs": range_surpriz,
                        "a1": max_ardisik_1, "ax": max_ardisik_x, "a2": max_ardisik_2,
                        "bs": banko_siniri, "cs": cifte_sans_siniri
                    },
                    "grup_guvence": grup_guvence_aktif,
                    "g1_aralik": g1_aralik,
                    "g2_aralik": g2_aralik
                }, sort_keys=True)
                sol_menu_imzasi = hashlib.md5(sol_menu_imza_ham.encode("utf-8")).hexdigest()
                sol_menu_degisti = (st.session_state.get("son_sol_menu_imzasi") != sol_menu_imzasi)

                imza_ham = json.dumps({
                    "sablon": g_sablon,
                    "mac_ids":[v["id"] for v in s_veriler],
                    "oranlar": [(v["1"], v["X"], v["2"], v["h1"], v["hX"], v["h2"]) for v in s_veriler],
                    "g1_idx": g1_indeksleri,
                    "g2_idx": g2_indeksleri,
                    "sol_menu_imzasi": sol_menu_imzasi,
                    "v173_public_sha":(public173_ctx or {}).get('sha256'),
                    "v173_active_weight":v173_active_weight
                }, sort_keys=True)
                param_imzasi = hashlib.md5(imza_ham.encode("utf-8")).hexdigest()
                degisiklik_bekliyor = (st.session_state.get("son_param_imzasi") != param_imzasi)
                if not bos_mac_var and not sira_hatasi_var and not oran_hatasi_var and ham_kolon_sayisi <= 300_000:
                    guncel_uretim_imzasi = param_imzasi

                v173_blocked=bool(v173_opt_in and not (public173_ctx or {}).get('ok'))
                if v173_blocked:st.error('❌ Anti-Public modu etkin fakat geçerli 15 maç halk verisi yok: sistem yeni kolon üretmez.')
                col_ozet, col_buton = st.columns([2.2, 1.2])
                with col_ozet:
                    durum_etiketi = (
                        "🟠 **Şablon/Ayar Değişti ('⚡ KAPSAMA HESAPLA' Butonuna Basın)**"
                        if degisiklik_bekliyor else "🟢 **Kuponlar Güncel & Senkronize**"
                    )
                    evren_etiketi = "🛡️ %100 Kesin Şablon" if mutlak_sablon_garantisi else ("🧬 Akıllı Hibrit Ekonomi" if hibrit_ekonomi_modu else "📐 Filtreli Evren")
                    st.info(
                        f"{durum_etiketi} | **Mod:** {evren_etiketi} | **Şablon:** **{banko_say}** Banko, **{cifte_say}** Çifte, **{kapali_say}** Kapalı | "
                        f"**🌟 G1:** {len(g1_indeksleri)} Maç ({g1_aralik[0]}-{g1_aralik[1]}) | "
                        f"**🔥 G2:** {len(g2_indeksleri)} Maç ({g2_aralik[0]}-{g2_aralik[1]})\n\n"
                        f"🔒 **Aktif üretim sınırı:** {limit_metni}; gerçekleşen kapsama hesap sonrasında gösterilir."
                    )
                    st.caption(
                        f"📐 HAM ŞABLON (yalnızca teorik): **{ham_kolon_sayisi:,} kombinasyon** × "
                        f"{kolon_fiyati:,.2f} TL = **{ham_kolon_sayisi * kolon_fiyati:,.0f} TL**. "
                        "Bu sayı **üretilmiş kupon veya ödenecek tutar değildir**."
                    )
                    if butce_kilidi_aktif and ham_kolon_sayisi > hedef_kolon_sayisi:
                        st.warning(
                            f"⚠️ Teorik şablon bütçenizin üzerinde. Sistem yalnızca **{hedef_kolon_sayisi:,} nihai kolon** "
                            "sınırı içinde çözüm arar; hedef kapsama bu bütçeyle sağlanamayabilir."
                        )
                    elif not butce_kilidi_aktif:
                        st.error("🚨 Şu anda bütçesiz analizdesiniz. 7.500 TL gibi girilmiş bir tutar sonuç sayısını sınırlamaz.")
                with col_buton:
                    st.write("")
                    uretim_tetikle = st.button(
                        "⚡ KAPSAMA HESAPLA",
                        type="primary",
                        use_container_width=True,
                        disabled=(bos_mac_var or sira_hatasi_var or oran_hatasi_var or v173_blocked or ham_kolon_sayisi > 300_000)
                    )

                if sira_hatasi_var:
                    st.error("⚠️ **Bülten Sıra Hatası:** 'No' sütunundaki maç sıra numaraları 1'den 15'e kadar benzersiz olmalıdır!")
                elif bos_mac_var:
                    st.error("⚠️ Her maçta en az 1 tercih (1, X veya 2) işaretli olmalıdır.")
                elif ham_kolon_sayisi > 300_000:
                    st.warning(
                        "⚠️ **CPU Koruması:** Şablonunuz 300.000 kolonu aşıyor. "
                        "Lütfen yukarıdaki **'🎯 Bütçeme Göre Otomatik Kur'** veya **'🌱 Ekonomik'** butonuna basın."
                    )

                otomatik_hizli_yenile = (
                    aninda_otomatik_hesapla
                    and (degisiklik_bekliyor or sol_menu_degisti)
                    and not bos_mac_var
                    and not sira_hatasi_var
                    and not v173_blocked
                    and ham_kolon_sayisi <= 4000
                )
                ilk_acilis_uretim = (
                    not st.session_state.get("v19_ilk_uretim_yapildi", False)
                    and st.session_state.uretilen_kuponlar is None
                    and not bos_mac_var
                    and not sira_hatasi_var
                    and not v173_blocked
                    and ham_kolon_sayisi <= 4000
                )

                if degisiklik_bekliyor or bos_mac_var or sira_hatasi_var or oran_hatasi_var or v173_blocked or ham_kolon_sayisi > 300_000 or max_kolon_limiti == 0:
                    st.session_state.uretilen_kuponlar = None
                    st.session_state.son_uretim_ozeti = None
                if max_kolon_limiti == 0:
                    st.info("Sıfır bütçe: aktif kolon yok.")
                if max_kolon_limiti != 0 and not bos_mac_var and not sira_hatasi_var and not oran_hatasi_var and not v173_blocked and ham_kolon_sayisi<=300_000 and (uretim_tetikle or otomatik_hizli_yenile or ilk_acilis_uretim):
                    with st.spinner("⚡ Garantili kuponlar ve deterministik denetim hesaplanıyor..."):
                        if ai_filtre_modu:
                            limitler = tam_otonom_analiz(s_veriler, strateji_modu, aktif_sablon=g_sablon)
                        else:
                            limitler = {
                                "1": range_1, "X": range_x, "2": range_2,
                                "fav": range_fav, "plase": range_plase, "surpriz": range_surpriz,
                                "z_zarf": (-1.95, 2.25),
                                "ardisik_1": max_ardisik_1, "ardisik_x": max_ardisik_x, "ardisik_2": max_ardisik_2,
                                "banko_siniri": banko_siniri, "cifte_siniri": cifte_sans_siniri
                            }

                        (
                            mat, puanlar, kompozit_skor, esnetilenler,
                            ham_evren, ham_puanlar, ham_kompozit,
                            hibrit_evren, hibrit_puanlar, hibrit_kompozit
                        ) = vektorel_filtrele(
                            g_sablon, s_veriler, limitler,
                            g1_indeksleri=g1_indeksleri if grup_guvence_aktif else [],
                            g1_aralik=g1_aralik,
                            g2_indeksleri=g2_indeksleri if grup_guvence_aktif else [],
                            g2_aralik=g2_aralik,
                            log_zarf_aktif=log_zarf_aktif,
                            kademe_aktif=kademe_filtre_aktif,
                            entropi_aktif=entropi_filtresi,
                            homojen_aktif=homojen_bulten,
                            kati_filtre=kati_filtre_kilidi,
                            public_prob=(np.array([public173_ctx['data'][v['id']]['q'] for v in s_veriler],float)
                                         if public173_ctx and public173_ctx.get('ok') else None),
                            crowd_strength=v173_active_weight,
                            ikramiye_filtre_aktif=ikramiye_filtre_aktif,
                            ikramiye_max_fav=ikramiye_max_fav,
                            ikramiye_min_fav_disi=ikramiye_min_fav_disi,
                            ikramiye_min_agir_surp=ikramiye_min_agir_surp,
                            ikramiye_z_ust_tavan=ikramiye_z_ust_tavan,
                            ikramiye_populer_ele_yuzde=ikramiye_populer_ele_yuzde
                        )
                        ikramiye_meta_sonuc = dict(getattr(vektorel_filtrele, "meta", {}))

                        if mutlak_sablon_garantisi:
                            hedef_tam_kolonlar, hedef_tam_puanlar, hedef_tam_komp = ham_evren, ham_puanlar, ham_kompozit
                            denetlenecek_hedef_evren = ham_evren
                            aktif_esnetilenler = []
                        elif hibrit_ekonomi_modu:
                            hedef_tam_kolonlar, hedef_tam_puanlar, hedef_tam_komp = hibrit_evren, hibrit_puanlar, hibrit_kompozit
                            denetlenecek_hedef_evren = hibrit_evren
                            aktif_esnetilenler = [e for e in esnetilenler if "Hibrit" in e]
                        else:
                            hedef_tam_kolonlar, hedef_tam_puanlar, hedef_tam_komp = None, None, None
                            denetlenecek_hedef_evren = mat
                            aktif_esnetilenler = [e for e in esnetilenler if "Hibrit" not in e]

                        if len(denetlenecek_hedef_evren) > 0:
                            garanti, g_puan, kapsama, budanan_adet, swap_adet = gelismis_garanti_ve_budama_uygula(
                                mat, puanlar, kompozit_skor, garanti_derecesi,
                                max_k=max_kolon_limiti,
                                akilli_merkez=akilli_merkez,
                                min_fark=benzerlik_elemesi,
                                hedef_kapsama=hedef_kapsama_orani,
                                tam_evren_kolonlar=hedef_tam_kolonlar,
                                tam_evren_puanlar=hedef_tam_puanlar,
                                tam_evren_kompozit=hedef_tam_komp,
                                sablon=g_sablon,
                                ortogonal_aktif=ortogonal_anahtar_aktif,veriler=s_veriler,arama_derinligi=arama_derinligi
                            )
                            # Ek UI emniyet kapısı: motor/kapsama çıktısı bütçe sınırını aşarsa kaydetme.
                            if butce_kilidi_aktif and (
                                len(garanti) > hedef_kolon_sayisi or
                                Decimal(len(garanti)) * Decimal(str(kolon_fiyati)) > Decimal(str(hedef_butce_tl))
                            ):
                                st.error("🚫 BÜTÇE KORUMASI: Hesaplanan kolon sayısı üst sınırı aştı. "
                                         "Sonuç kaydedilmedi; parametrelerinizi kontrol edin.")
                                st.session_state.uretilen_kuponlar = None
                                st.session_state.son_uretim_ozeti = None
                                st.stop()
                            aktif_meta = dict(gelismis_garanti_ve_budama_uygula.meta)
                            karsilastirma = []
                            if uretim_modu.startswith("12–15"):
                                onceki = None
                                rows143 = []
                                for d in (15,14,13,12):
                                    if d == garanti_derecesi and hedef_kapsama_orani == 100 and benzerlik_elemesi == 1:
                                        sonuc, m = garanti, dict(aktif_meta)
                                    else:
                                        sonuc, _, _, _, _ = gelismis_garanti_ve_budama_uygula(mat,puanlar,kompozit_skor,d,max_k=None,akilli_merkez=akilli_merkez,min_fark=1,hedef_kapsama=100.,tam_evren_kolonlar=hedef_tam_kolonlar,tam_evren_puanlar=hedef_tam_puanlar,tam_evren_kompozit=hedef_tam_komp,sablon=g_sablon,veriler=s_veriler,baslangic=onceki if d < 14 else None,ortogonal_aktif=ortogonal_anahtar_aktif,arama_derinligi=arama_derinligi)
                                        m = dict(gelismis_garanti_ve_budama_uygula.meta)
                                    if onceki is not None and (not m['hedef_tam'] or len(onceki)<len(sonuc)):
                                        hits=_en_yakin_isabet(onceki,denetlenecek_hedef_evren)
                                        if np.all(hits>=d):
                                            sonuc=onceki.copy();m.update(hedef_tam=True,kapsama_adet=100.,kapsama_kutle=100.,optimal=(m.get('alt_sinir')==len(sonuc)),yontem='Üst garanti çözümünden doğrulanmış devralma',durum='HEDEF DOĞRULANDI')
                                    if m['hedef_tam']: onceki=sonuc
                                    if d==garanti_derecesi and hedef_kapsama_orani==100 and benzerlik_elemesi==1:
                                        garanti=sonuc;aktif_meta=dict(m);kapsama=float(m['kapsama_adet']);g_puan=np.sum(np.array([[v[k] for k in ('1','X','2')] for v in s_veriler])[np.arange(15),_kodla(garanti)],axis=1)
                                    rows143.append({"Hedef":d,"Kolon":len(sonuc),"Alt sınır":m.get('alt_sinir'),"Kapsama (%)":round(m['kapsama_adet'],4),"Optimum ispatı":m['optimal'],"Maliyet (TL)":len(sonuc)*kolon_fiyati})
                                karsilastirma=list(reversed(rows143))
                            mc = monte_carlo_simule_et(garanti, s_veriler, g_sablon)
                            stres_testi = surpriz_stres_testi_simule_et_v191(garanti, s_veriler, g_sablon, hedef_evren=denetlenecek_hedef_evren, n_sim=4000)
                            denetim_secili = deterministik_garanti_denetle(garanti, denetlenecek_hedef_evren)
                            denetim_ham = deterministik_garanti_denetle(garanti, ham_evren)
                            if len(garanti)==0: st.warning("Bütçe veya koşullar nedeniyle geçerli kolon üretilemedi.")
                            st.session_state.son_param_imzasi = param_imzasi
                            st.session_state.son_sol_menu_imzasi = sol_menu_imzasi
                            st.session_state.v19_ilk_uretim_yapildi = True
                            degisiklik_bekliyor = False
                            st.session_state.uretilen_kuponlar = garanti
                            st.session_state.son_uretim_ozeti = {
                                "optimizasyon":aktif_meta,
                                "karsilastirma":karsilastirma, "uretim_modu":uretim_modu, "kolon_fiyati":kolon_fiyati, "imza":param_imzasi,
                                "mac_ids":[v["id"] for v in s_veriler],
                                "filtreli_adet": len(denetlenecek_hedef_evren),
                                "saf_filtreli_adet": len(mat),
                                "ham_adet": ham_kolon_sayisi,
                                "garanti_derecesi": garanti_derecesi,
                                "mutlak_sablon": mutlak_sablon_garantisi,
                                "hibrit_mod": hibrit_ekonomi_modu,
                                "kapsama": kapsama,
                                "budanan_adet": budanan_adet,
                                "swap_adet": swap_adet,
                                "mc": mc,
                                "stres_testi": stres_testi,
                                "ikramiye_meta": ikramiye_meta_sonuc,
                                "denetim": denetim_secili,
                                "denetim_ham": denetim_ham,
                                "s_veriler": s_veriler,
                                "g_sablon": g_sablon,
                                "esnetilenler": aktif_esnetilenler,
                                "v173_public_sha256":(public173_ctx or {}).get('sha256') if v173_active_weight>0 else None,
                                "v173_crowd_weight":v173_active_weight,
                                "v173_note":"Crowd proxy is not payout, EV, or true joint popularity"
                            }
                        else:
                            st.session_state.uretilen_kuponlar = None
                            st.session_state.son_uretim_ozeti = None
                            st.session_state.son_param_imzasi = param_imzasi
                            st.session_state.son_sol_menu_imzasi = sol_menu_imzasi
                            st.warning("⚠️ Filtreler tüm kombinasyonları eledi; yeni çıktı yok.")

                if st.session_state.uretilen_kuponlar is not None and len(st.session_state.uretilen_kuponlar)>0 and st.session_state.son_uretim_ozeti is not None:
                    garanti = st.session_state.uretilen_kuponlar
                    ozet = st.session_state.son_uretim_ozeti
                    mc = ozet["mc"]
                    if ozet.get("karsilastirma"): st.dataframe(pd.DataFrame(ozet["karsilastirma"]),hide_index=True,use_container_width=True)
                    meta=ozet.get('optimizasyon',{})
                    # Ham şablon maliyeti ile GERÇEK üretilen nihai kolon tutarını ayır.
                    _son_maliyet = Decimal(len(garanti)) * Decimal(str(kolon_fiyati))
                    _kalan_butce = Decimal(str(hedef_butce_tl)) - _son_maliyet
                    _b1, _b2, _b3 = st.columns(3)
                    _b1.metric("✅ Üretilen NİHAİ kolon", f"{len(garanti):,}")
                    _b2.metric("💰 Nihai kolon maliyeti (varsayım)", f"{_son_maliyet:,.2f} TL")
                    _b3.metric("🔒 Girilen bütçe üst sınırı", f"{hedef_butce_tl:,.2f} TL")
                    if butce_kilidi_aktif and _kalan_butce >= 0 and not degisiklik_bekliyor:
                        st.success(f"✅ Bütçe sınırı aşılmadı. Hesaplanan bakiye: {_kalan_butce:,.2f} TL. "
                                   "Bu değer maliyet varsayımıdır, ödeme yapıldığı anlamına gelmez.")
                    elif not butce_kilidi_aktif:
                        st.warning("⚠️ Bu kolonlar BÜTÇESİZ ANALİZ modunda hesaplandı. "
                                   "Bu tutar bütçe içinde olma veya paket indirme onayı değildir.")
                    elif _kalan_butce < 0:
                        st.error("🚫 Girdiğiniz bütçe aşılıyor. Mevcut çıktıyı kullanmayın; bütçe kontrollü modda yeniden hesaplayın.")
                    if degisiklik_bekliyor or (max_kolon_limiti is not None and len(garanti)>max_kolon_limiti):
                        st.warning('Önceki üretim gösteriliyor; ayarlar/bütçe değişti. Yeniden hesaplayın.')
                    if not meta.get('hedef_tam',False): st.warning('İstenen kapsama hedefi doğrulanmadı veya eski rapor. Kesin garanti yok.')
                    elif not degisiklik_bekliyor: st.success('Tanımlı senaryo evreninde kapsama hedefi doğrulandı. Bu gerçek müsabaka sonucunu veya ikramiyeyi garanti etmez.')
                    if meta.get('alt_sinir') and meta.get('hedef_tam') and ozet.get('kapsama')==100.0:
                        st.caption(f"Alt sınır / çözüm: {meta['alt_sinir']} / {len(garanti)}; çözüm maliyetine göre ispatlanmamış fark üst sınırı: %{100*(len(garanti)-meta['alt_sinir'])/max(1,len(garanti)):.2f}")
                    st.write(f"Yöntem: {meta.get('yontem','eski sürüm')} | Optimalite ispatı: {'var' if meta.get('optimal') else 'yok'} | Alt sınır: {meta.get('alt_sinir')} | Adet kapsama: %{meta.get('kapsama_adet',0):.2f} | Koşullu kütle: %{meta.get('kapsama_kutle',0):.2f}")
                    if meta.get('alt_sinir') and max_kolon_limiti is not None and max_kolon_limiti < meta['alt_sinir'] and hedef_kapsama_orani == 100:
                        st.warning(f"Bütçe sınırı ({max_kolon_limiti:,}) teorik alt sınırdan ({meta['alt_sinir']:,}) düşük: bu şablonda yüzde 100 kapsama matematiksel olarak mümkün değil.")
                    st.caption(f"Modelin şablon olasılığı (bağımsızlık varsayımı): %{mc.get('sablon_kutlesi',0):.4f}")
                    denetim = ozet.get("denetim", {"tam_15": 0.0, "en_az_14": 0.0, "en_az_13": 0.0, "en_az_12": 0.0})
                    denetim_ham = ozet.get("denetim_ham", denetim)
                    ham_k = max(1, ozet["ham_adet"])
                    tasarruf_orani = (1.0 - (len(garanti) / ham_k)) * 100

                    if ozet.get("esnetilenler"):
                        st.caption(f"ℹ️ **Otonom Koruma:** Daralmaya karşı şu filtreler otomatik esnetildi: `{', '.join(ozet['esnetilenler'])}`")
                    if ozet.get("budanan_adet", 0) > 0 or ozet.get("swap_adet", 0) > 0:
                        st.caption(
                            f"✂️ **Ekonomik Sıkıştırma Kazancı:** Ters budama ile **{ozet.get('budanan_adet', 0)}** kolon, "
                            f"Ek yerel sıkıştırma ile **{ozet.get('swap_adet', 0)}** ekstra kolon "
                            f"hedef kapsama korunarak tasarruf edildi!"
                        )

                    hedef_anahtar = {15: "tam_15", 14: "en_az_14", 13: "en_az_13", 12: "en_az_12"}[ozet["garanti_derecesi"]]
                    if denetim_ham.get(hedef_anahtar, 0.0) < 100.0:
                        mod_adi = "Kesin Şablon" if ozet.get("mutlak_sablon") else ("Hibrit" if ozet.get("hibrit_mod") else "Filtreli Evren")
                        st.warning(
                            f"💡 **Önemli Garanti Bilgilendirmesi:** Şu an **'{mod_adi}'** modundasınız. "
                            f"Üretilen {len(garanti):,} kolon seçili hedef evrendeki {ozet['filtreli_adet']:,} senaryonun **%{denetim[hedef_anahtar]:.1f}**'ini örter; "
                            f"ancak aşırı sürpriz uç senaryolar dahil tüm ham şablonun ({ozet['ham_adet']:,} kolon) **%{denetim_ham[hedef_anahtar]:.1f}**'ini örter. "
                            f"Ham evrende tam kapsama doğrulanmamıştır; bütçe ve filtre koşullarını kontrol edin."
                        )

                    m1, m2, m3, m4, m5, m6 = st.columns([1, 1.1, 1.1, 1.1, 1.1, 1.1])
                    m1.metric("Ham -> Hedef Evren", f"{ozet['filtreli_adet']:,}", f"-%{100 - (ozet['filtreli_adet']*100/ham_k):.0f} Ön Eleme")
                    m2.metric(f"🎯 {ozet['garanti_derecesi']} isabet hedefi", f"{len(garanti):,} Kolon", f"%{tasarruf_orani:.1f} Toplam Tasarruf")
                    m3.metric("Kolon maliyeti (varsayılan fiyat)", f"{len(garanti) * kolon_fiyati:,.0f} TL", f"Kapsama: %{ozet.get('kapsama', 100):.1f}")
                    m4.metric("🥇 Şablon İçi 14+ Gücü", f"%{mc['sablon_14_arti']:.1f}", f"Tam 15: %{mc['sablon_15']:.1f}")
                    m5.metric("Simülasyon: 12+", f"%{mc['genel_12_arti']:.1f}", "Tahmin; gerçekleşmiş başarı değil")
                    with m6:
                        st.write("")
                        st.info('TXT + imza denetimi için 2. Dosyaları İndir bölümünü kullanın.')

                    st.caption(
                        f"🔬 **Deterministik Senaryo Kapsama Denetimi:** "
                        f"**Ham Şablon Evreni ({ozet['ham_adet']:,} senaryo):** "
                        f"Tam 15: **%{denetim_ham['tam_15']:.1f}** | En Az 14: **%{denetim_ham['en_az_14']:.1f}** | "
                        f"En Az 13: **%{denetim_ham['en_az_13']:.1f}** | En Az 12: **%{denetim_ham['en_az_12']:.1f}**  —  "
                        f"**Seçili Hedef Evren ({ozet['filtreli_adet']:,} senaryo):** "
                        f"Tam 15: **%{denetim['tam_15']:.1f}** | En Az 14: **%{denetim['en_az_14']:.1f}** | En Az 13: **%{denetim['en_az_13']:.1f}**"
                    )

                    _ikr_m = ozet.get("ikramiye_meta") or {}
                    if _ikr_m.get("aktif"):
                        if ozet.get("mutlak_sablon"):
                            st.info("💎 **İkramiye Bandı Filtresi notu:** Şu an 'Kesin Şablon Evreni' seçili olduğu için ucuz kolon elemesi devre dışı bırakıldı. İkramiye filtresini aktif kullanmak için sol menüden **Filtreli & Şartlı Evren** (veya Sürpriz & İkramiye Avcısı profilini) seçin.")
                        else:
                            _pop_ek = f" | Popüler halk kesimi: **{_ikr_m.get('populer_elenen', 0):,}**" if _ikr_m.get("populer_elenen", 0) > 0 else ""
                            st.success(
                                f"💎 **İkramiye Bandı Filtresi Uygulandı:** **{_ikr_m.get('elenen_ucuz_kolon', 0):,}** adet ucuz/kolay kolon elendi{_pop_ek} "
                                f"(Etkin sınırlar: Maks. {_ikr_m.get('eff_max_fav')} favori, Min. {_ikr_m.get('eff_min_fav_disi')} favori dışı, Min. {_ikr_m.get('eff_min_agir_surp')} ağır sürpriz)."
                            )
                            if _ikr_m.get("sablon_kisit_uyari"):
                                st.caption("ℹ️ " + " ".join(_ikr_m["sablon_kisit_uyari"]))

                    _stres = ozet.get("stres_testi")
                    if _stres:
                        with st.expander("🌪️ Sürpriz Stres Testi & Şablon Dışı Kalma Simülatörü (v19.1)", expanded=True):
                            _s1, _s2, _s3, _s4 = st.columns(4)
                            _s1.metric("Ham Şablon 15 İhtimali", f"%{_stres['ham_sablon_15_yuzde']:.3f}")
                            _s2.metric("Hedef Evren 15 İhtimali", f"%{_stres['hedef_evren_15_yuzde']:.3f}")
                            _s3.metric("Banko Patlama Riski", f"%{_stres['banko_hata_riski_yuzde']:.1f}")
                            _s4.metric("Genel Ort. En İyi İsabet", f"{_stres['ort_en_iyi_isabet']:.2f} / 15")
                            for _su in _stres["uyarilar"]:
                                if _su.startswith("✅"):
                                    st.success(_su)
                                else:
                                    st.warning(_su)
                            st.dataframe(pd.DataFrame(_stres["satirlar"]), hide_index=True, use_container_width=True)
                            st.caption(
                                f"Simülasyon ({_stres['n_sim']:,} hafta) model olasılıklarının bağımsız olduğu varsayımına dayanır; "
                                "gerçek müsabaka sonuçlarını veya ikramiye tutarını garanti etmez. "
                                f"Genel dağılım — 12+: %{_stres['genel_12_arti']:.1f} | 13+: %{_stres['genel_13_arti']:.1f} | "
                                f"14+: %{_stres['genel_14_arti']:.2f} | 15/15: %{_stres['genel_15']:.3f}."
                            )

                    with st.expander("Kuponların Maç Bazlı 1-X-2 Dağılımı — Sayısal Tablo", expanded=False):
                        toplam_k = len(garanti)
                        dagilim_satirlari = []
                        for m_i, v_m in enumerate(ozet["s_veriler"]):
                            sutun = garanti[:, m_i]
                            s1, sx, s2 = int(np.sum(sutun == "1")), int(np.sum(sutun == "X")), int(np.sum(sutun == "2"))
                            dagilim_satirlari.append({
                                "Maç No": m_i + 1,
                                "Karşılaşma": v_m["mac"],
                                "Şablon": "-".join(ozet["g_sablon"][m_i]),
                                "Kuponlarda 1 (%)": f"{s1} (%{s1*100/toplam_k:.0f}) | Model: %{v_m['1']}",
                                "Kuponlarda X (%)": f"{sx} (%{sx*100/toplam_k:.0f}) | Model: %{v_m['X']}",
                                "Kuponlarda 2 (%)": f"{s2} (%{s2*100/toplam_k:.0f}) | Model: %{v_m['2']}"
                            })
                        st.dataframe(pd.DataFrame(dagilim_satirlari), hide_index=True, use_container_width=True)

# ------------------------------------------------------------------------------
# SEKME 2: CANLI KUPON TAKİBİ & FİNANSAL SİGORTA (HEDGE / DUTCHING) ANALİZİ
# ------------------------------------------------------------------------------
with tab_takip:
    col_t1, col_t2 = st.columns([1.15, 1.65])
    with col_t1:
        kaynak = st.radio(
            "Takip Kaynağı:",
            ["📂 Dosya Yükle (.txt/.csv)", "⚡ Oturumdaki Kuponlar"],
            index=1 if st.session_state.uretilen_kuponlar is not None else 0,
            horizontal=True
        )
        if "Dosya" in kaynak:
            yuklenen_dosya = st.file_uploader("Kupon Dosyası:", type=["txt", "csv"])
            aktif_k = kupon_dosyasi_coz(yuklenen_dosya)
        else:
            aktif_k = st.session_state.uretilen_kuponlar
            if (st.session_state.son_uretim_ozeti or {}).get('mac_ids') != st.session_state.secilen_mac_idleri:
                aktif_k=None
                st.warning('Üretim bülteni sırasıyla takip sırası uyuşmuyor; yeniden üretin.')

        if api_key and len(st.session_state.secilen_mac_idleri) == 15:
            if st.button("🔄 Canlı Skorları API'den Çek (90-Dk Resmi Kural Korumalı)", type="primary", use_container_width=True):
                yeni_s, yeni_m = canli_skorlari_cek(
                    st.session_state.secilen_mac_idleri, api_key
                )
                st.session_state.canli_sonuclar = list(yeni_s)
                st.session_state.canli_sonuclar_baz = list(yeni_s)
                st.session_state.canli_skor_metni = list(yeni_m)
                st.session_state["skor_revision14"]=st.session_state.get("skor_revision14",0)+1
                st.rerun()

        if st.session_state.tablo_df is not None:
            m_isim = st.session_state.tablo_df.sort_values("Sıra", kind="stable")["Karşılaşma"].tolist()
        elif st.session_state.analiz_verisi:
            m_isim = [v["mac"] for v in st.session_state.analiz_verisi]
        else:
            m_isim = [f"{i}. Maç" for i in range(1, 16)]

        sonuc_df = st.data_editor(
            pd.DataFrame({
                "No": list(range(1, 16)),
                "Maç": m_isim,
                "Skor": st.session_state.canli_skor_metni,
                "Sonuç": st.session_state.canli_sonuclar_baz
            }),
            column_config={
                "Sonuç": st.column_config.SelectboxColumn(
                    "Sonuç",
                    options=["⏳ Bekliyor", "1", "X", "2", "🎲 Kura (1/X/2)"],
                    required=True
                )
            },
            key="sonuc14_"+hashlib.sha256(str((st.session_state.secilen_mac_idleri,st.session_state.get("skor_revision14",0))).encode()).hexdigest()[:12],
            disabled=["No", "Maç", "Skor"],
            hide_index=True,
            use_container_width=True,
            height=560
        )
        st.caption("⚠️ Erteleme/iptal, otomatik 'kura' değildir. Kura seçeneğini yalnızca resmî Spor Toto kararı doğrulandıktan sonra elle işaretleyin.")
        st.session_state.canli_sonuclar = sonuc_df["Sonuç"].tolist()

    with col_t2:
        if aktif_k is not None and len(aktif_k) > 0:
            if "Oturumdaki" in kaynak and st.session_state.get("v212_yedek_takip_modu"):
                st.info(f"♻️ **Yedekten Geri Yüklenen Kuponlar Aktif:** `{len(aktif_k):,} kolon` canlı sonuç takibi için hazır (ekstra .txt yüklemenize gerek yok).")
            if "Oturumdaki" in kaynak and st.session_state.son_uretim_ozeti is not None:
                ozet_bilgi = st.session_state.son_uretim_ozeti
                evren_turu = "🛡️ %100 Kesin Şablon" if ozet_bilgi.get("mutlak_sablon") else ("🧬 Akıllı Hibrit Ekonomi" if ozet_bilgi.get("hibrit_mod") else "📐 Filtreli Evren")
                st.caption(
                    f"📌 **Aktif Takip Edilen Kupon Seti:** `{len(aktif_k):,} Kolon` | "
                    f"**Hedef:** `{ozet_bilgi['garanti_derecesi']} Garanti` | "
                    f"**Evren:** `{evren_turu}` | **Ham Şablon:** `{ozet_bilgi['ham_adet']:,} Kolon`"
                )

            res = np.array(sonuc_df["Sonuç"].tolist())
            kesin_mask = np.isin(res, ["1", "X", "2"])
            kura_mask = (res == "🎲 Kura (1/X/2)")
            sonuclanan_mask = kesin_mask | kura_mask
            kura_sayisi = int(np.sum(kura_mask))
            oynanan = int(np.sum(sonuclanan_mask))

            if oynanan > 0:
                dogru_kesin = np.sum(aktif_k[:, kesin_mask] == res[kesin_mask], axis=1) if np.any(kesin_mask) else np.zeros(len(aktif_k), dtype=int)
                dogru = dogru_kesin + kura_sayisi
                hata = oynanan - dogru
                maks_h = 15 - hata

                if kura_sayisi > 0:
                    st.info(f"🎲 **{kura_sayisi} maç Kura (1/X/2) olarak işaretli:** Resmî kura varsayımıyla bu maç(lar) tüm kolonlarda doğru kabul edildi.")

                if "Oturumdaki" in kaynak and st.session_state.son_uretim_ozeti is not None:
                    aktif_sablon_list = st.session_state.son_uretim_ozeti.get("g_sablon", [])
                    sablon_disi_maclar = []
                    for m_idx in np.where(kesin_mask)[0]:
                        if m_idx < len(aktif_sablon_list) and res[m_idx] not in aktif_sablon_list[m_idx]:
                            sablon_disi_maclar.append(f"{m_idx + 1}. Maç ({m_isim[m_idx]}: Geldi '{res[m_idx]}', Şablon '{'-'.join(aktif_sablon_list[m_idx])}')")
                    if sablon_disi_maclar:
                        st.warning(
                            f"⚠️ **Şablon Dışı Sonuç Tespiti ({len(sablon_disi_maclar)} Maç):** "
                            f"1. Sekmedeki tablonuzda işaretlenmemiş sonuç gerçekleşti: `{'; '.join(sablon_disi_maclar)}`. "
                            f"Bu nedenle kuponlar en fazla **{15 - len(sablon_disi_maclar)}** derecesine ulaşabilir."
                        )

                st.markdown(f"### 🏆 Canlı İkramiye Potası ({oynanan} / 15 Maç Tamamlandı)")
                k1, k2, k3, k4 = st.columns(4)
                k1.metric("🥇 15'e Giden", f"{int(np.sum(maks_h == 15)):,}")
                k2.metric("🥈 14'e Giden", f"{int(np.sum(maks_h == 14)):,}")
                k3.metric("🥉 13'e Giden", f"{int(np.sum(maks_h == 13)):,}")
                k4.metric("🎯 12'ye Giden", f"{int(np.sum(maks_h == 12)):,}")

                en_yuksek_derece = int(np.max(maks_h))
                hedef_kuponlar = aktif_k[maks_h == en_yuksek_derece]
                bekleyen_indeksler = np.where(~sonuclanan_mask)[0]

                if len(bekleyen_indeksler) > 0 and len(hedef_kuponlar) > 0:
                    with st.expander(f"Kalan {len(bekleyen_indeksler)} Maç: {en_yuksek_derece} Adayı İçin Açık Sonuç Analizi", expanded=False):
                        hedge_satirlar = []
                        toplam_aday = len(hedef_kuponlar)
                        for b_idx in bekleyen_indeksler:
                            sutun_b = hedef_kuponlar[:, b_idx]
                            k_1 = int(np.sum(sutun_b == "1"))
                            k_x = int(np.sum(sutun_b == "X"))
                            k_2 = int(np.sum(sutun_b == "2"))
                            acik_risk = []
                            if k_1 == 0:
                                acik_risk.append("1")
                            if k_x == 0:
                                acik_risk.append("X")
                            if k_2 == 0:
                                acik_risk.append("2")
                            hedge_satirlar.append({
                                "Maç No": b_idx + 1,
                                "Karşılaşma": m_isim[b_idx],
                                "1 Gelirse": f"{k_1} (%{k_1*100/toplam_aday:.0f})",
                                "X Gelirse": f"{k_x} (%{k_x*100/toplam_aday:.0f})",
                                "2 Gelirse": f"{k_2} (%{k_2*100/toplam_aday:.0f})",
                                "Açık sonuç": ", ".join(acik_risk) if acik_risk else "Yok"
                            })
                        st.dataframe(pd.DataFrame(hedge_satirlar), hide_index=True, use_container_width=True)

                        st.caption("Bu tablo yalnızca açık sonuçları gösterir; ikramiye, net kâr veya finansal koruma garantisi değildir.")

                    # --- v21.0 SON MAÇLAR FİNANSAL SİGORTA (HEDGE / DUTCHING) HESAPLAYICISI ---
                    with st.expander("🛡️ Son Maçlar Finansal Sigorta (Hedge / Dutching) Hesaplayıcısı (v21.0)", expanded=(len(bekleyen_indeksler) <= 2 and en_yuksek_derece >= 14)):
                        st.caption("Son 1–2 maça 14 veya 15 adayı olarak girdiğinizde, kuponunuzda açıkta kalan (riskli) sonuca ne kadar sigorta oynarsanız **Eşit Net Kâr** veya **Sıfır Zarar** kilitleyeceğinizi hesaplar. Tüm ikramiye/oran değerleri kullanıcı varsayımıdır.")
                        _varsayilan_maliyet_h = float(len(aktif_k) * kolon_fiyati)
                        _sec_mac_ops = [int(b_i) for b_i in bekleyen_indeksler]
                        _sec_mac_h = st.selectbox(
                            "Sigorta hesaplanacak kalan maç:",
                            options=_sec_mac_ops,
                            format_func=lambda idx_h: f"{idx_h + 1}. Maç — {m_isim[idx_h]}",
                            key="v21_hedge_mac_sec"
                        )
                        _sut_h = hedef_kuponlar[:, _sec_mac_h]
                        _acik_h = [k for k in ("1", "X", "2") if int(np.sum(_sut_h == k)) == 0]
                        _kapali_h = [k for k in ("1", "X", "2") if int(np.sum(_sut_h == k)) > 0]
                        if not _acik_h:
                            st.success(f"✅ **{en_yuksek_derece} adaylarınız bu maçta 1-X-2'nin tamamını kapsıyor!** Bu maç için sigortaya gerek yok.")
                        else:
                            st.info(
                                f"📌 **{en_yuksek_derece} adayı ({len(hedef_kuponlar):,} kolon):** "
                                f"Kuponda kapsanan: **{' / '.join(_kapali_h)}**  •  "
                                f"Açıkta kalan (riskli) sonuç: **{' / '.join(_acik_h)}**"
                            )
                            _hc_in1, _hc_in2 = st.columns(2)
                            _tahmini_ikr_h = _hc_in1.number_input(
                                f"Tahmini {en_yuksek_derece} İkramiyesi (TL):",
                                min_value=100.0, max_value=50_000_000.0,
                                value=150000.0 if en_yuksek_derece == 15 else (25000.0 if en_yuksek_derece == 14 else 5000.0),
                                step=1000.0, key="v21_hedge_ikr"
                            )
                            _kupon_mal_h = _hc_in2.number_input(
                                "Toplam Yatırılan Kupon Maliyeti (TL):",
                                min_value=0.0, max_value=5_000_000.0,
                                value=_varsayilan_maliyet_h,
                                step=100.0, key="v21_hedge_mal"
                            )
                            _oran_cols = st.columns(len(_acik_h))
                            _acik_oranlar_h = []
                            _varsayilan_odd = {"1": 2.40, "X": 3.40, "2": 3.80}
                            for _oc_h, _ak in zip(_oran_cols, _acik_h):
                                _ov = _oc_h.number_input(
                                    f"Canlı '{_ak}' Oranı:",
                                    min_value=1.05, max_value=50.0,
                                    value=_varsayilan_odd.get(_ak, 3.20),
                                    step=0.05, key=f"v21_hedge_odd_{_sec_mac_h}_{_ak}"
                                )
                                _acik_oranlar_h.append((_ak, _ov))
                            try:
                                _h_sonuc = sigorta_hedge_hesapla_v21(_tahmini_ikr_h, _kupon_mal_h, _acik_oranlar_h)
                                if not _h_sonuc["mumkun"]:
                                    st.error("⚠️ " + _h_sonuc["neden"])
                                else:
                                    _ht1, _ht2 = st.tabs(["⚖️ Eşit Net Kâr Kilidi (Dutching)", "🛡️ Sıfır Zarar / Maliyet Kurtarma"])
                                    with _ht1:
                                        _ek = _h_sonuc["esit_kar"]
                                        _m_h1, _m_h2, _m_h3 = st.columns(3)
                                        _m_h1.metric("Toplam Sigorta Bahsi", f"{_ek['toplam_sigorta']:,.2f} TL")
                                        _m_h2.metric("Her Skorda Net Kâr", f"{_ek['garanti_net_kar']:,.2f} TL")
                                        _m_h3.metric("Net Getiri (ROI)", f"%{_ek['roi_yuzde']:.1f}")
                                        st.dataframe(pd.DataFrame(_ek["bahisler"]), hide_index=True, use_container_width=True)
                                        if _ek["garanti_net_kar"] <= 0:
                                            st.warning("Bu tahmini ikramiye ve oranlarla Eşit Net Kâr pozitif değil; Maliyet Kurtarma sekmesini inceleyebilirsiniz.")
                                    with _ht2:
                                        _mk = _h_sonuc["maliyet_kurtarma"]
                                        _m_k1, _m_k2, _m_k3 = st.columns(3)
                                        _m_k1.metric("Gerekli Sigorta Bahsi", f"{_mk['toplam_sigorta']:,.2f} TL")
                                        _m_k2.metric("Açık Sonuç Gelirse Net", "0.00 TL (Sıfır Zarar)")
                                        _m_k3.metric("Toto Tutarsa Net Kâr", f"{_mk['toto_gelirse_net']:,.2f} TL")
                                        st.dataframe(pd.DataFrame(_mk["bahisler"]), hide_index=True, use_container_width=True)
                            except Exception as _he_exc:
                                st.error(f"Sigorta hesaplanamadı: {_he_exc}")

                sirali_idx = np.argsort(maks_h)[::-1][:200]
                st.dataframe(
                    pd.DataFrame([{
                        "Kupon": f"#{i+1}",
                        "Durum": f"🏆 {int(maks_h[i])} Adayı" if maks_h[i] >= 12 else "❌ Elendi",
                        "Doğru": int(dogru[i]),
                        "Hata": int(hata[i]),
                        "Dizilim": " ".join(aktif_k[i])
                    } for i in sirali_idx]),
                    hide_index=True,
                    use_container_width=True,
                    height=340
                )
            else:
                st.info("👈 Sol tablodan maç sonuçlarını seçtiğiniz anda canlı kapsama analizi hesaplanır.")
        else:
            st.info("👈 Takip başlatmak için önce 1. Sekmeden kupon üretin veya kupon dosyası yükleyin.")

# ------------------------------------------------------------------------------
# SEKME 3: B SİSTEMİNDEN ENTEGRE EDİLEN GÜVENLİ & KOLAY OTOMATİK KUPON YATIRMA MERKEZİ
# ------------------------------------------------------------------------------
with tab_otomasyon:
    st.subheader('🛡️ v19.0 — Kupon İnceleme ve Kullanıcı İşlem Kayıtları')
    st.error('CANLI SİTE OTOMASYONU KAPALI. v16.1 bookmarklet / F12 tıklayıcı güvenli bulunmadığı için kaldırıldı. Bu ekran hiçbir sitede işaretleme, giriş, ödeme veya bahis gönderimi yapmaz.')
    st.caption('Kayıtlar yalnızca kullanıcı beyanıdır; gerçek satın alım ispatı değildir. Resmî makbuz doğrulaması yapılmaz.')
    output17=st.session_state.uretilen_kuponlar
    summary17=st.session_state.son_uretim_ozeti
    if output17 is None or len(output17)==0 or not isinstance(summary17,dict):
        st.info('Önce 1. sekmede analiz kuponlarını oluşturun.')
    else:
        try:
            _strict_preview = not bool(st.session_state.get("v19_partial_cov_ack", False))
            paket_raw17,paket_m17,paket_zip17,paket_info17=v19_cached_paket_uret(
                output17,summary17,guncel_uretim_imzasi,st.session_state.secilen_mac_idleri,
                summary17['s_veriler'],kolon_fiyati,hedef_butce_tl,strict=_strict_preview)
        except Exception as exc:
            st.warning(f'Doğrulanmış analiz paketi oluşturulamıyor: {exc}')
        else:
            st.success(f"Analiz paketi: {paket_info17['columns']} tekil kolon, {len(paket_info17['matches'])} maç. SHA-256: {paket_info17['txt_sha256'][:20]}…")
            st.info('v19.0: Bu sekme yalnız önizleme ve kullanıcı beyanı kayıtları içindir. Tüm kolon indirmeleri 2. Dosyaları İndir bölümündeki kabul kontrollerinden sonradır.')
            st.dataframe(pd.DataFrame([{'Sıra':x['order'],'Maç':x['match'],'API ID':x['fixture_id']} for x in paket_info17['matches']]),hide_index=True,use_container_width=True)
            st.info('v19.0: Denetimli ZIP ve tek TXT dosyaları yalnızca 2. Dosyaları İndir bölümünden indirilir.')
            st.info('Yatırma kararı veriyorsanız resmî site/işlem detaylarıyla 15 satır, her kolon, tutar ve misli manuel teyit edilmelidir. Bu uygulama işlemin kabul edildiğini iddia etmez.')
            with st.expander('🧾 Elle kaydedilen işlem referansları (doğrulanmamış)',expanded=False):
                receipt17=st.text_input('Resmî makbuz / işlem referansı (kendi kaydınız)',key='v17_receipt_input')
                amount17=st.number_input('Makbuzda görünen tutar (TL)',min_value=0.,value=0.,step=1.,key='v17_receipt_amount')
                if st.button('Kullanıcı beyanı olarak kaydet',key='v17_save_receipt'):
                    if not receipt17.strip(): st.error('Referans boş olamaz.')
                    elif amount17<=0: st.error('Makbuz tutarı pozitif olmalı.')
                    elif receipt17.strip() in st.session_state.v17_receipts: st.error('Mükerrer işlem referansı!')
                    else:
                        st.session_state.v17_receipts[receipt17.strip()]={'amount_tl':amount17,'file_sha256':paket_info17['txt_sha256'],'status':'UNVERIFIED_USER_ENTRY'}
                        st.success('Kullanıcı beyanı kaydedildi. İşlem resmî kaynaktan doğrulanmadı.')
                if st.session_state.v17_receipts:
                    st.dataframe(pd.DataFrame([{'Referans':k,**v} for k,v in st.session_state.v17_receipts.items()]),hide_index=True)

# ------------------------------------------------------------------------------
# SEKME 4: TEK DOSYADA BÜTÜN GÜNCEL KOLONLAR (v15.3)
# ------------------------------------------------------------------------------
with tab_txt153:
    st.subheader('📥 Analiz kolonları — Tek TXT + doğrulama paketi')
    st.warning('Yalnızca analiz çıktısıdır. Resmî bülten, kapanış, olasılık kalibrasyonu, site DOM ve ödeme teyidi bağımsız doğrulanmadığından canlı bahis için onaylı değildir.')
    txt17_ozet=st.session_state.son_uretim_ozeti
    if v171_current_gate.get('ok'):
        st.info('Kabul yöntemi: '+('Kullanıcının açık beyanı (resmî doğrulama yok).' if v171_current_gate.get('mode')=='USER_ATTESTED' else 'CSV/metin/API çapraz kontrolü (otantiklik doğrulanmadı).'))
    else:
        st.warning('Seçilen bülten kabul yöntemi tamamlanmadı. ANALİZ çıktıları için onay/kanıtları kontrol edin.')
    try:
        _strict_txt = not bool(st.session_state.get("v19_partial_cov_ack", False))
        raw17,manifest17,zip17,info17=v19_cached_paket_uret(
            st.session_state.uretilen_kuponlar,txt17_ozet,guncel_uretim_imzasi,
            st.session_state.secilen_mac_idleri,txt17_ozet['s_veriler'] if txt17_ozet else [],
            kolon_fiyati,hedef_butce_tl,strict=_strict_txt)
    except (ValueError,TypeError,KeyError,InvalidOperation) as exc:
        st.info('TXT üretimi durduruldu: '+str(exc))
    else:
        st.metric('Geçerli ve benzersiz kolon',f"{info17['columns']:,}")
        st.caption(f"Tahmini maliyet: {info17['cost_assumption_tl']} TL (birim fiyat kullanıcı varsayımı)")
        st.code('TXT SHA-256: '+info17['txt_sha256'])
        st.info('v19.0 güvenlik kuralı: Kolonların tek TXT veya ZIP indirmesi için 2. Dosyaları İndir bölümünde A01–A10 kabul raporunun başarılı olması gerekir. Bu sekme yalnız önizleme gösterir.')
        st.info('Tüm kolonların doğrulanmış 1X2/102 TXT ve ZIP çıktıları için 2. Dosyaları İndir sekmesini kullanın.')

        with st.expander('İlk 20 kolon',expanded=True):
            st.code('\n'.join(raw17.decode().splitlines()[:20]),language='text')
        with st.expander('15 maç sıra ve kimlik denetimi'):
            st.dataframe(pd.DataFrame(info17['matches']),hide_index=True,use_container_width=True)


# ------------------------------------------------------------------------------
# SEKME 5: v17.2 TARIHSEL TAHMIN DENETIMI -- yalnız gercek pre-match snapshot
# ------------------------------------------------------------------------------
with tab_backtest:
    st.subheader('🧪 v19.0 — Geçmiş Tahmin Başarısı & Kalibrasyon')
    st.warning('Gerçek sonuçlardan geriye dönük tahmin türetilmez. Yalnız maç başlamadan en az 30 dakika önce kaydedilmiş 1/X/2 olasılıkları değerlendirilir. CSV kullanıcı beyanıdır; sonuçlar ve snapshot kaynağı bağımsız doğrulanmaz.')
    st.caption('CSV zorunlu: match_id,kickoff_utc,snapshot_utc,league,result; kaynaklar için market_1,market_x,market_2 veya api_1,api_x,api_2 veya model_1,model_x,model_2 veya blend_1,blend_x,blend_2. Her kaynak yüzdeleri 100 etmeli. Sonuç normal süre 1/X/2 (0 kabul edilir). Saatler +03:00 veya Z içermeli.')
    tpl172='match_id,kickoff_utc,snapshot_utc,league,result,market_1,market_x,market_2,api_1,api_x,api_2,model_1,model_x,model_2,blend_1,blend_x,blend_2\n'
    st.download_button('⬇️ Boş tarihsel tahmin CSV şablonu',tpl172.encode('utf-8-sig'),
                       file_name='SPOR_TOTO_V190_BACKTEST_SABLONU.csv',mime='text/csv',key='v172_blank')
    # Güncel tahminleri maç başlamadan arşivleyin; 90dk sonuçlarını daha sonra doldurun.
    if st.session_state.analiz_verisi is not None:
        with st.expander('📥 Gelecek backtest için maç öncesi tahmin arşivi oluştur',expanded=False):
            try:
                ms=st.session_state.secilen_15_mac
                ps=st.session_state.analiz_verisi
                if len(ms)!=15 or len(ps)!=15 or [str(m['id']) for m in ms]!=[str(v['id']) for v in ps]:
                    raise ValueError('Tam 15 maç ve aynı sıradaki tahminler gerekli.')
                outrows=[]
                for m,v in zip(ms,ps):
                    kickoff=v17_utc(f"{m['tarih']}T{m['saat']}:00+03:00")
                    snap=v17_utc(v['source_fetched_at'])
                    if snap >= kickoff-pd.Timedelta(minutes=30) or kickoff-snap>pd.Timedelta(days=30):
                        raise ValueError(f"{m['karsilasma']}: geçerli maç öncesi API snapshot bulunmuyor.")
                    if v.get('source_provenance')!='API_REQUEST_AT':
                        raise ValueError(f"{m['karsilasma']}: API kaynaklı 1/X/2 bulunmuyor.")
                    outrows.append({'match_id':str(m['id']),'kickoff_utc':kickoff.isoformat(),
                        'snapshot_utc':snap.isoformat(),'league':str(m.get('lig','')),
                        'result':'','blend_1':v['1'],'blend_x':v['X'],'blend_2':v['2']})
                histcsv=pd.DataFrame(outrows).to_csv(index=False).encode('utf-8-sig')
                st.download_button('📥 Bu 15 maçın gerçek maç öncesi tahminlerini CSV indir',
                    histcsv,file_name='SPOR_TOTO_V190_ON_TAHMIN_15MAC.csv',mime='text/csv',key='v172_save_prematch')
                st.caption('Sonuç sütunu bilerek boş bırakılır. Maçlar bittikten sonra 90dk sonuçlarını resmî kayıtlara göre 1/X/2 girip bu arşivi Gelişmiş Araçlar > Geçmiş Tahmin Testleri bölümüne tekrar yükleyin. Blend, kalibre edilmemiş mevcut birleşik modeldir.')
            except (KeyError,TypeError,ValueError) as exc:
                st.info('Maç öncesi arşiv oluşturulamadı: '+str(exc))
    uploaded172=st.file_uploader('Geçmiş, maç öncesi tahmin kayıtları CSV',type=['csv'],key='v172_history_file')
    if uploaded172 is None:
        st.info('Henüz doğrulanabilir maç öncesi tahmin arşivi yüklenmedi; Brier/LogLoss veya model iyileştirme iddiası hesaplanmaz. Sonuç CSV’si tek başına yeterli değildir.')
    else:
        try:
            parsed172,sources172=v172_history_parse(uploaded172.getvalue())
            overview172,calib172,leagues172,paired172=v172_backtest_report(parsed172,sources172)
        except (ValueError,TypeError,KeyError,pd.errors.ParserError,OverflowError) as exc:
            st.error('Backtest başlatılmadı: '+str(exc))
        else:
            st.success(f'{len(parsed172)} benzersiz geçmiş maç, {len(sources172)} olasılık kaynağı okundu. Bu tarihsel verilerin doğruluğunu kullanıcı sağlamalıdır.')
            st.dataframe(pd.DataFrame(overview172),hide_index=True,use_container_width=True)
            st.caption('Brier ve LogLoss için düşük değer iyidir; ECE, en yüksek olasılıklı sınıfın kalibrasyon hatasıdır. Farklı maç kümelerinin skorları doğrudan sıralanmaz.')
            if paired172:
                st.markdown('#### Aynı maçlarda adil kaynak karşılaştırması')
                st.dataframe(pd.DataFrame(paired172),hide_index=True,use_container_width=True)
            else:st.info('Ortak en az 30 maç olmadığından kaynaklar arasında eşit örneklem karşılaştırması yok.')
            st.markdown('#### Kronolojik train/test ve sıcaklık kalibrasyonu (yalnız rapor)')
            tempview172=[]
            for c in calib172:
                row={'Kaynak':c['source'],'Durum':c['status'],'Toplam':c['total_n'],
                     'Train':c['train_n'],'Test':c['holdout_n']}
                if c['status']=='OUT_OF_TIME_TEST':
                    row.update({'Sicaklik':round(c['temperature'],3),
                                'Test_Orijinal_LogLoss':round(c['raw']['log_loss'],5),
                                'Test_Kalibre_LogLoss':round(c['calibrated']['log_loss'],5),
                                'Test_Baseline_LogLoss':round(c['baseline']['log_loss'],5)})
                tempview172.append(row)
            st.dataframe(pd.DataFrame(tempview172),hide_index=True,use_container_width=True)
            st.caption('Kronolojik ayırma ve en az 24 saat embargo uygulanır. Kalibrasyon en az 80 eğitim + 30 test maçı ve 20 farklı gün gerektirir. Sonuçlar otomatik olarak canlı tahminlere uygulanmaz.')
            if leagues172:
                with st.expander('Lig bazında sonuçlar (en az 10 maç)'):
                    st.dataframe(pd.DataFrame(leagues172),hide_index=True,use_container_width=True)
            report172={'version':'19.0 ANALYSIS ONLY','status':'HISTORICAL_USER_SUPPLIED_UNVERIFIED',
                'rows':len(parsed172),'sources':sources172,'metrics':overview172,
                'chronological_calibration':calib172,'leagues':leagues172,
                'paired':paired172,'input_sha256':hashlib.sha256(uploaded172.getvalue()).hexdigest(),
                'notes':['Backtest ile dogrulanan kaynak verisi kullaniciya aittir.',
                         'Bunlar gercek bahis karliligi veya gelecek mac basarisi garantisi degildir.',
                         'Kalibrasyon parametreleri canli tahmin motoruna uygulanmamistir.']}
            st.download_button('📄 Backtest raporunu JSON indir',
                json.dumps(report172,ensure_ascii=False,indent=2,default=str).encode('utf-8'),
                file_name='SPOR_TOTO_V190_BACKTEST_RAPORU.json',mime='application/json',key='v172_report_out')


# ------------------------------------------------------------------------------
# SEKME 6: v19.0 ANTI-PUBLIC PRO -- diagnoz + agirlik etkisi, grafik YOK
# ------------------------------------------------------------------------------
with tab_antipublic:
    st.subheader('🧠 v19.0 — Anti-Public & Portföy Çeşitliliği')
    st.warning('Halk tercihi veri seti size ait bir CSV kaydıdır. Kaynağın otantikliği, kayıt saatinin doğruluğu ve piyasa güncelliği bağımsız doğrulanmaz. '
               'Halk oranları tek-maç marjinalleridir; 15 maçlık ortak kupon dağılımı, ikramiye paylaşımı, net EV veya kazanç tahmini değildir.')
    st.caption('1. sekmede Banko Riski & Halk Tercihi bölümüne fixture_id,h1,hx,h2,source,snapshot dosyasını yükleyin. '
               'Tam 15 maç, HTTPS kaynak adresi, saat dilimli ve son 72 saatlik maç öncesi kayıt gereklidir. '
               'Deneysel ağırlığı sol menüden isteğe bağlı açabilirsiniz; varsayılan kapalıdır.')
    if public173_ctx is None:
        st.info('Tam halk CSV henüz yüklenmedi. Optimizasyon model ağırlıklı, Anti-Public etkisi sıfır.')
    elif not public173_ctx.get('ok'):
        st.error('Halk verisi doğrulaması başarısız: '+'; '.join(public173_ctx.get('issues',[])))
    else:
        st.success(f"15/15 kayıt biçimsel kontrolden geçti • Kullanıcı sağladı, otantiklik doğrulanmadı • En eski: {public173_ctx['max_age_hours']:.1f} saat")
        st.code('Kullanıcı halk CSV SHA-256: '+public173_ctx['sha256'])
        if not v173_opt_in:st.info('Deneysel optimizasyon kapalı; kamu verisi yalnız tanı amaçlı gösteriliyor.')
    if st.session_state.uretilen_kuponlar is None or st.session_state.son_uretim_ozeti is None:
        st.info('Portföy raporu için 1. sekmede 15 maçlık kupon setini hesaplayın.')
    elif guncel_uretim_imzasi is None or st.session_state.son_uretim_ozeti.get('imza')!=guncel_uretim_imzasi:
        st.warning('Şablon, halka açık veri veya ağırlık değişti: yeni kolonları hesaplamadan eski portföy raporu gösterilmiyor.')
    else:
        try:
            _sum173=st.session_state.son_uretim_ozeti
            _report173=v173_portfoy_raporu(st.session_state.uretilen_kuponlar,
                _sum173['s_veriler'],public173_ctx['data'] if public173_ctx and public173_ctx.get('ok') else None,
                _sum173.get('v173_crowd_weight',0))
            _sha173=_sum173.get('v173_public_sha256')
            if _sum173.get('v173_crowd_weight',0)>0 and _sha173!=(public173_ctx or {}).get('sha256'):
                raise ValueError('Halk veri SHA ile uretilen kuponlar uyusmuyor.')
            _k1,_k2,_k3=st.columns(3)
            _k1.metric('Kolon',str(_report173['count']))
            _k2.metric('Mükerrer kolon',str(_report173['duplicates']))
            _k3.metric('Örnek min. Hamming',str(_report173['min_pairwise_hamming_sample']))
            st.caption(f"Hamming mesafesi {int(_report173['sample_size'])} deterministik örnek kolon üzerinde hesaplanır; tam portföy ispatı değildir. "
                       f"Kullanılan halk ağırlığı: {_report173['weight']:.2f}. Bu sıralama kolonların içeriğini değiştirmez.")
            st.dataframe(pd.DataFrame(_report173['top_rows']),hide_index=True,use_container_width=True)
            st.download_button('📥 Anti-Public sıralama denetimini CSV indir',
                pd.DataFrame(_report173['top_rows']).to_csv(index=False).encode('utf-8-sig'),
                file_name='SPOR_TOTO_V190_ANTI_PUBLIC_INCELEME.csv',mime='text/csv')
            _audit173={k:v for k,v in _report173.items() if k!='top_rows'}
            _audit173.update({'model_version':'19.0 ANALYSIS ONLY','parameter_signature':guncel_uretim_imzasi,
                'public_csv_sha256':_sha173,'independent_authentication':False,
                'coverage_unchanged_by_report':True,'source':'user_supplied_csv'})
            st.download_button('📄 Anti-Public denetim özetini JSON indir',
                json.dumps(_audit173,ensure_ascii=False,indent=2).encode('utf-8'),
                file_name='SPOR_TOTO_V190_ANTI_PUBLIC_RAPOR.json',mime='application/json')
        except Exception as _exc173:
            st.error('Anti-Public portföy denetimi durduruldu: '+str(_exc173))


# ------------------------------------------------------------------------------
# SEKME 7: v18.0 ACCEPTANCE & RELIABILITY CENTER
# ------------------------------------------------------------------------------
with tab_acceptance:
    st.subheader('✅ v19.0 — Kabul ve Güvenilirlik Merkezi')
    st.error('GERÇEK PARAYLA OTOMATİK OYNAMA / ÖDEME YETKİSİ YOK. Bu sistem yalnızca analiz paketi ve doğrulama raporu üretir.')
    st.caption('Yazılım çekirdek testleri canlı bahis sitesi veya resmî veri otantikliği testi değildir. '
               'Tek başına CSV kaynağının URL bilgisi, resmî kaynağın gerçekten doğrulandığını kanıtlamaz.')
    v18_report=None
    if st.session_state.uretilen_kuponlar is None or not st.session_state.son_uretim_ozeti:
        st.warning('Önce 1. sekmeden güncel 15 maçın analizini ve kolonları oluşturun.')
    else:
        o18=st.session_state.son_uretim_ozeti
        _kismi_veya_esnek = bool(o18.get('esnetilenler')) or (not o18.get('optimizasyon',{}).get('hedef_tam',False))
        kismi_kapsama_onay = False
        if _kismi_veya_esnek:
            st.warning("⚠️ Bu üretim bütçe sınırı veya esnetilmiş filtreler nedeniyle tam kapsama hedefini (%100) sağlamıyor. Aşağıdaki onayı işaretlerseniz kısmi kapsama kaydıyla analiz dosyalarını indirebilirsiniz.")
            kismi_kapsama_onay = st.checkbox(
                "Kısmi kapsama / esnetilen filtre uyarısını okudum; analiz dosyalarını yine de oluştur.",
                value=False, key="v19_partial_cov_ack"
            )
        try:
            raw18,manifest18,_,info18=v19_cached_paket_uret(
                st.session_state.uretilen_kuponlar,o18,guncel_uretim_imzasi,
                st.session_state.secilen_mac_idleri,o18['s_veriler'],kolon_fiyati,hedef_butce_tl,
                strict=(not kismi_kapsama_onay))
        except (ValueError,TypeError,KeyError,OverflowError,InvalidOperation) as exc:
            st.error('Kabul testi için geçerli temel TXT paketi üretilemedi: '+str(exc))
        else:
            v18_report=v18_kabul_raporu(raw18,manifest18,v171_current_gate,
                st.session_state.secilen_15_mac,st.session_state.analiz_verisi,
                guncel_uretim_imzasi,kolon_fiyati,hedef_butce_tl,
                ozet=o18, allow_partial_user_accept=kismi_kapsama_onay)
            st.dataframe(pd.DataFrame([{'Kod':r['code'],'Kontrol':r['title'],
                                       'Durum':r['status'],'Ayrıntı':r['detail']}
                                      for r in v18_report['checks']]),hide_index=True,use_container_width=True)
            st.caption('PASS: yerel kontrol başarılı. USER_ACCEPTED: kullanıcı beyanına dayalı, bağımsız doğrulanmamış. FAIL: analiz paketini engeller. '
                       'NOT_VERIFIED: canlı/onaylı oyun için gereken bağımsız doğrulama henüz yapılmamış.')
            a02a03=[r for r in v18_report['checks'] if r['code'] in ('A02','A03') and r['status']=='FAIL']
            if a02a03:
                st.error('🚫 Bülten kabul kilidi (A02/A03): Kullanıcı beyanı veya seçilen üçlü karşılaştırma tamamlanmadı.')
                for check in a02a03:
                    st.warning(f"{check['code']} — {check['detail']}")
                st.info('ÇÖZÜM: 1. sekmede Kullanıcı onayı seçiliyse 15 maçın sırasını kontrol edip kutuyu işaretleyin ve onayı kaydedin. '
                        'Üçlü karşılaştırma seçiliyse CSV, maç metni ve API tekrar kontrolü gereklidir. '
                        'Resmî kaynak doğrulaması her iki yolda da yapılmış sayılmaz.')
            st.download_button('📄 Kabul raporu JSON olarak indir',
                json.dumps(v18_report,ensure_ascii=False,indent=2).encode('utf-8'),
                file_name='SPOR_TOTO_V19_KABUL_RAPORU.json',mime='application/json',key='v18_report_download')
            if v18_report['analysis_package_eligible']:
                st.success('YEREL ANALİZ KABULÜ: Zorunlu yazılım kontrolleri geçti. Kullanıcı beyanı ile resmî doğrulama aynı şey değildir; canlı oyun onayı yoktur.')
                try:
                    audit18, validate18 = v19_cached_kabul_zip(raw18, manifest18, v18_report)
                    st.download_button('📦 v19.0 DENETİMLİ ANALİZ PAKETİ (ZIP)',audit18,
                        file_name=f"SPOR_TOTO_V190_ANALIZ_KABUL_{validate18['txt_sha256'][:12]}.zip",
                        mime='application/zip',type='primary',use_container_width=True,key='v19_archive_download')
                    # Tek TXT indirme, yalnız AYNI kabul kapısından geçen dosya ile yapılır.
                    st.download_button('📥 Tüm kolonları TEK TXT indir (1-X-2, ANALİZ)',raw18,
                        file_name=f"SPOR_TOTO_V190_ANALIZ_{info18['columns']}K_{validate18['txt_sha256'][:12]}.txt",
                        mime='text/plain',use_container_width=True,key='v19_approved_txt')
                    st.download_button('📥 Spor Toto 1-0-2 TXT indir (ANALİZ)',v171_toto_0_txt(raw18),
                        file_name=f"SPOR_TOTO_V190_102_ANALIZ_{info18['columns']}K_{validate18['txt_sha256'][:12]}.txt",
                        mime='text/plain',use_container_width=True,key='v19_approved_102')
                    st.code(f"TXT SHA-256: {validate18['txt_sha256']}")
                except (ValueError,TypeError,KeyError,zipfile.BadZipFile) as exc:
                    st.error('Denetimli ZIP üretimi veya kendi kendine testi başarısız: '+str(exc))
            else:
                st.error('KABUL ENGELİ: Zorunlu koşullar geçilmedi. 1. sekmeden veri ve kolonları yenileyin.')
    st.markdown('#### 📂 Daha önce indirilmiş v19/v18 analiz ZIP dosyasını kontrol et')
    incoming18=st.file_uploader('Yalnızca v18 denetimli analiz ZIP',type=['zip'],key='v18_audit_upload')
    if incoming18 is not None:
        try:
            result18=v18_zip_kontrol(incoming18.getvalue())
            st.success(f"Çevrimdışı dosya bütünlüğü doğru: {result18['columns']} kolon, 15 maç. Resmî veya ödeme otantikliği doğrulanmadı.")
            st.code('TXT SHA-256: '+result18['txt_sha256'])
        except (ValueError,TypeError,KeyError,UnicodeError,zipfile.BadZipFile,OverflowError) as exc:
            st.error('ZIP kabul edilmedi: '+str(exc))
    st.markdown('#### Bağımsız testte halen açık kalan alanlar')
    st.info('Resmî maç listesi içeriğinin otantikliği • Gerçek API anahtarında canlı veri gecikmesi '
            '• Streamlit tarayıcı uçtan uca testi • Geçmiş gerçek maç öncesi tahminlerle istatistiksel kalibrasyon '
            '• Bahis sitesi işaretleme, fiş, fiyat ve ödeme sonucu (entegrasyon kapalı).')


# ------------------------------------------------------------------------------
# SEKME 8: v18.1 — HAM EVRENİN TAM VE BAĞIMSIZ HESABI
# ------------------------------------------------------------------------------
with tab_math181:
    st.subheader('🧮 v19.0 — Bağımsız Matematiksel Denetim')
    st.info('Bu modül üretim motorunu çağırmaz. Ham şablondaki HER senaryo için en yakın kolonun 0–15 isabetini tam olarak hesaplar. Resmî bülten veya kâr garantisi değildir.')
    live_summary=st.session_state.get('son_uretim_ozeti')
    live_columns=st.session_state.get('uretilen_kuponlar')
    if live_summary is not None and live_columns is not None:
        try:
            ids=live_summary.get('mac_ids',[])
            if ids != st.session_state.get('secilen_mac_idleri'):
                raise ValueError('Oturumdaki maç sırası ile üretim maçı uyuşmuyor.')
            if not guncel_uretim_imzasi or live_summary.get('imza') != guncel_uretim_imzasi:
                raise ValueError('Üretim ayarları değişmiş; yeniden üretim gerekli.')
            exact_raw,_=tum_kolonlar_txt153(live_columns,live_summary,guncel_uretim_imzasi,ids)
            exact_report=v19_cached_exact_audit(exact_raw,live_summary['g_sablon'],expected=live_summary.get('denetim_ham'))
            st.success(f"TAM MATEMATİK DENETİMİ: {exact_report['scenario_count']:,} senaryo, {exact_report['unique_columns']:,} tekil kolon.") if not exact_report['mismatches'] else st.error('Eski rapor yüzdeleri ile tam sayım uyuşmuyor; analiz paketini kullanmayın.')
            st.dataframe(pd.DataFrame([{'Hedef':k,'Karşılanan senaryo':exact_report['exact_count'][k],
                'Toplam':exact_report['scenario_count'],'Kapsama %':round(exact_report['exact_percent'][k],6)}
                for k in ('tam_15','en_az_14','en_az_13','en_az_12')]),hide_index=True,use_container_width=True)
            st.caption('En düşük en iyi isabet: '+str(exact_report['minimum_best_hits'])+' / 15. En zayıf senaryo örneği: '+exact_report['worst_case_example'])
            st.download_button('📄 Bağımsız tam matematik raporu (JSON)',json.dumps(exact_report,ensure_ascii=False,indent=2).encode('utf-8'),
                file_name='SPOR_TOTO_V190_BAGIMSIZ_MATEMATIK_RAPORU.json',mime='application/json',key='v181_session_report')
            st.download_button('📋 Orijinal 15 satırlık ham şablon (JSON)',json.dumps(exact_report['template'],ensure_ascii=False,indent=2).encode('utf-8'),
                file_name='SPOR_TOTO_V190_HAM_SABLON.json',mime='application/json',key='v181_template_export')
        except (ValueError,TypeError,KeyError,UnicodeError,OverflowError) as exc:
            st.error('Tam matematik denetimi başarısız: '+str(exc))
    else:
        st.warning('Oturumda kolon/ham şablon yok. Önce 1. sekmeden güncel kuponları üretin.')
    st.markdown('#### Dışa aktarılan analiz ZIP dosyasını tam sayım ile sınama')
    uploaded181=st.file_uploader('v19.0 veya eski v18.x denetimli analiz ZIP',type=['zip'],key='v181_audit_zip')
    old_template181=st.file_uploader('Yalnız eski ZIP için orijinal 15 satırlık ham şablon (JSON); yeni ZIP gerekmez',type=['json'],key='v181_template_json')
    if uploaded181 is not None:
        try:
            t181=json.loads(old_template181.getvalue().decode('utf-8-sig')) if old_template181 is not None else None
            out181=v181_audit_archive(uploaded181.getvalue(),external_template=t181)
            if out181['mismatches']:
                st.error('Ham kapsam tutarsızlığı bulundu; analiz doğrulanmadı.')
            else:
                st.success(f"Tam sayım: {out181['scenario_count']:,} senaryo; {out181['unique_columns']:,} kolon.")
                if out181['template_provenance']!='EMBEDDED_TEMPLATE_MANIFEST_BOUND':
                    st.warning('Bu eski ZIP için şablon haricen sağlandı: şablonun gerçekten orijinal olduğunu yalnız ZIP içinden doğrulayamıyoruz.')
                st.dataframe(pd.DataFrame([{'Hedef':k,'Kapsama %':round(out181['exact_percent'][k],6),'Senaryo':out181['exact_count'][k]}
                    for k in ('tam_15','en_az_14','en_az_13','en_az_12')]),hide_index=True,use_container_width=True)
            st.download_button('📄 Bu ZIP için bağımsız raporu indir',json.dumps(out181,ensure_ascii=False,indent=2).encode('utf-8'),
                file_name='SPOR_TOTO_V190_ZIP_DENETIM_RAPORU.json',mime='application/json',key='v181_zip_report')
        except (ValueError,TypeError,KeyError,UnicodeError,zipfile.BadZipFile,OverflowError) as exc:
            st.error('Denetim engellendi: '+str(exc))
    st.caption('Büyük evren tam sayımı 300.000 ham senaryoya kadar desteklenir. Kapsama yalnız şablon evrenindedir; bülten doğruluğunu, tahmin kalibrasyonunu veya ödeme sonucunu kanıtlamaz.')


with tab_v23:
    v27_panel(api_key,matches=st.session_state.secilen_15_mac)
