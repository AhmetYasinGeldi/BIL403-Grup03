"""H2: görevlinin bulunan eşyayı kaydetmesi."""
from datetime import date, timedelta

import pytest

from app import db
from app.models import Esya, EsyaDurumu

GIZLI = "gizli-detay-ic-cepte-kirmizi-toka"


def esya_verisi(**degisen):
    veri = {
        "kategori": "giyim",
        "bulundugu_yer": "Merkez kütüphane 2. kat",
        "bulunma_tarihi": date.today().isoformat(),
        "aciklama": "Lacivert fermuarlı hırka",
        "gizli_detay": GIZLI,
    }
    veri.update(degisen)
    return veri


def esya_kaydet(istemci, **degisen):
    return istemci.post("/gorevli/esya/yeni", data=esya_verisi(**degisen))


def esya_sayisi(app):
    with app.app_context():
        return db.session.scalar(db.select(db.func.count(Esya.id)))


def test_form_sayfasi_acilir(gorevli_istemci):
    yanit = gorevli_istemci.get("/gorevli/esya/yeni")
    assert yanit.status_code == 200
    assert "Bulunan eşyayı kaydet" in yanit.get_data(as_text=True)


def test_gecerli_esya_kaydedilir(app, gorevli_istemci):
    yanit = esya_kaydet(gorevli_istemci)
    assert yanit.status_code == 302
    assert yanit.headers["Location"].endswith("/gorevli/esyalar")

    with app.app_context():
        esya = db.session.execute(db.select(Esya)).scalar_one()
        assert esya.kategori == "giyim"
        assert esya.bulunma_tarihi == date.today()
        assert esya.gizli_detay == GIZLI
        assert esya.kaydeden.eposta == "gorevli@ornek.edu.tr"


@pytest.mark.parametrize("alan", ["kategori", "bulundugu_yer", "bulunma_tarihi", "aciklama"])
def test_zorunlu_alanlar_bos_birakilamaz(app, gorevli_istemci, alan):
    """H2-1: kategori, yer, tarih ve açıklama zorunludur."""
    yanit = esya_kaydet(gorevli_istemci, **{alan: ""})
    assert yanit.status_code == 200
    assert "is-invalid" in yanit.get_data(as_text=True)
    assert esya_sayisi(app) == 0


def test_yalnizca_bosluk_iceren_alan_bos_sayilir(app, gorevli_istemci):
    esya_kaydet(gorevli_istemci, bulundugu_yer="   ", aciklama="  ")
    assert esya_sayisi(app) == 0


def test_gizli_detay_istege_baglidir(app, gorevli_istemci):
    """H2-1: gizli detay boş bırakılabilir ve NULL olarak saklanır."""
    yanit = esya_kaydet(gorevli_istemci, gizli_detay="  ")
    assert yanit.status_code == 302
    with app.app_context():
        assert db.session.execute(db.select(Esya)).scalar_one().gizli_detay is None


def test_gecersiz_kategori_reddedilir(app, gorevli_istemci):
    esya_kaydet(gorevli_istemci, kategori="uydurma")
    assert esya_sayisi(app) == 0


def test_gelecek_tarihli_kayit_reddedilir(app, gorevli_istemci):
    """H2-2"""
    yarin = (date.today() + timedelta(days=1)).isoformat()
    yanit = esya_kaydet(gorevli_istemci, bulunma_tarihi=yarin)
    assert yanit.status_code == 200
    assert "bugünden ileri olamaz" in yanit.get_data(as_text=True)
    assert esya_sayisi(app) == 0


def test_bugun_ve_gecmis_tarih_kabul_edilir(app, gorevli_istemci):
    esya_kaydet(gorevli_istemci)
    esya_kaydet(gorevli_istemci, bulunma_tarihi=(date.today() - timedelta(days=30)).isoformat())
    assert esya_sayisi(app) == 2


def test_uzun_yer_reddedilir(app, gorevli_istemci):
    esya_kaydet(gorevli_istemci, bulundugu_yer="x" * 121)
    assert esya_sayisi(app) == 0


def test_kaydedilen_esya_bekliyor_durumuyla_listede_gorunur(app, gorevli_istemci):
    """H2-3"""
    yanit = esya_kaydet(gorevli_istemci)
    liste = gorevli_istemci.get(yanit.headers["Location"]).get_data(as_text=True)
    assert "Lacivert fermuarlı hırka" in liste
    assert "Sahiplenilmeyi bekliyor" in liste
    with app.app_context():
        assert db.session.execute(db.select(Esya)).scalar_one().durum == EsyaDurumu.BEKLIYOR


def test_liste_duruma_gore_filtrelenir(gorevli_istemci):
    esya_kaydet(gorevli_istemci)
    bekleyen = gorevli_istemci.get("/gorevli/esyalar?durum=bekliyor").get_data(as_text=True)
    teslim = gorevli_istemci.get("/gorevli/esyalar?durum=teslim_edildi").get_data(as_text=True)
    assert "Lacivert fermuarlı hırka" in bekleyen
    assert "Lacivert fermuarlı hırka" not in teslim


def test_gecersiz_durum_filtresi_404(gorevli_istemci):
    assert gorevli_istemci.get("/gorevli/esyalar?durum=yok").status_code == 404


def test_gizli_detay_gorevli_listesinde_gorunur(gorevli_istemci):
    esya_kaydet(gorevli_istemci)
    assert GIZLI in gorevli_istemci.get("/gorevli/esyalar").get_data(as_text=True)


def _ogrencinin_acabildigi_sayfalar(app, esya_id):
    """Uygulamadaki bütün GET adresleri; parametreli olanlarda kaydedilen eşyanın numarası."""
    adresler = []
    for kural in app.url_map.iter_rules():
        if "GET" not in kural.methods or kural.endpoint == "static":
            continue
        adres = kural.rule
        for arg in kural.arguments:
            adres = adres.replace(f"<int:{arg}>", str(esya_id)).replace(f"<{arg}>", str(esya_id))
        adresler.append(adres)
    return adresler


def test_gizli_detay_ogrenci_ekranlarinda_hic_gorunmez(app, gorevli_istemci, ogrenci_istemci):
    """H2-4: öğrencinin açabildiği hiçbir sayfa gizli detayı içermez.

    Test bütün GET adreslerini kendiliğinden tarar; H3 arama, H4 talep ve H7 talep
    durumu sayfaları eklendiğinde onları da denetler.
    """
    esya_kaydet(gorevli_istemci)
    with app.app_context():
        esya_id = db.session.execute(db.select(Esya.id)).scalar_one()

    adresler = _ogrencinin_acabildigi_sayfalar(app, esya_id)
    acilan = 0
    for adres in adresler:
        yanit = ogrenci_istemci.get(adres, follow_redirects=True)
        if yanit.status_code == 200:
            acilan += 1
        assert GIZLI not in yanit.get_data(as_text=True), adres
    # Test boşuna geçmesin: öğrenci en az kendi ana sayfasını açabilmeli.
    assert acilan >= 1
