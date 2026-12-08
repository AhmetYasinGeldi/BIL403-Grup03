"""H10: görevlinin kaydettiği eşyanın bilgilerini düzenlemesi."""
from datetime import date, timedelta

import pytest

from app import db
from app.models import Esya, EsyaDurumu
from tests.test_esya_kayit import esya_kaydet, esya_verisi


@pytest.fixture
def esya_id(app, gorevli_istemci):
    esya_kaydet(gorevli_istemci)
    with app.app_context():
        return db.session.execute(db.select(Esya.id)).scalar_one()


def duzenle(istemci, esya_id, **degisen):
    return istemci.post(f"/gorevli/esya/{esya_id}/duzenle", data=esya_verisi(**degisen))


def esya_getir(app, esya_id):
    with app.app_context():
        return db.session.get(Esya, esya_id)


def test_duzenleme_formu_mevcut_bilgilerle_acilir(gorevli_istemci, esya_id):
    metin = gorevli_istemci.get(f"/gorevli/esya/{esya_id}/duzenle").get_data(as_text=True)
    assert "Merkez kütüphane 2. kat" in metin
    assert "Lacivert fermuarlı hırka" in metin


def test_teslim_edilmemis_esya_duzenlenir(app, gorevli_istemci, esya_id):
    """H10-1"""
    yanit = duzenle(gorevli_istemci, esya_id, bulundugu_yer="Yemekhane girişi",
                    kategori="semsiye", gizli_detay="")
    assert yanit.status_code == 302
    esya = esya_getir(app, esya_id)
    assert esya.bulundugu_yer == "Yemekhane girişi"
    assert esya.kategori == "semsiye"
    assert esya.gizli_detay is None
    assert esya.durum == EsyaDurumu.BEKLIYOR


def test_suresi_dolmus_esya_da_duzenlenebilir(app, gorevli_istemci, esya_id):
    with app.app_context():
        db.session.get(Esya, esya_id).durum = EsyaDurumu.SURESI_DOLDU
        db.session.commit()
    duzenle(gorevli_istemci, esya_id, aciklama="Gri hırka")
    assert esya_getir(app, esya_id).aciklama == "Gri hırka"


def test_teslim_edilmis_esya_duzenlenemez(app, gorevli_istemci, esya_id):
    with app.app_context():
        db.session.get(Esya, esya_id).durum = EsyaDurumu.TESLIM_EDILDI
        db.session.commit()
    yanit = duzenle(gorevli_istemci, esya_id, aciklama="Değişmemeli")
    assert yanit.status_code == 302
    assert esya_getir(app, esya_id).aciklama == "Lacivert fermuarlı hırka"
    assert gorevli_istemci.get(f"/gorevli/esya/{esya_id}/duzenle").status_code == 302


@pytest.mark.parametrize("degisen", [
    {"aciklama": ""},
    {"bulundugu_yer": "  "},
    {"kategori": "uydurma"},
    {"bulunma_tarihi": (date.today() + timedelta(days=1)).isoformat()},
])
def test_kayit_kurallari_duzenlemede_de_gecerli(app, gorevli_istemci, esya_id, degisen):
    """H10-2: H2'deki doğrulama kuralları düzenlemede de geçerlidir."""
    yanit = duzenle(gorevli_istemci, esya_id, **degisen)
    assert yanit.status_code == 200
    esya = esya_getir(app, esya_id)
    assert esya.aciklama == "Lacivert fermuarlı hırka"
    assert esya.bulunma_tarihi == date.today()


def test_olmayan_esya_404(gorevli_istemci):
    assert gorevli_istemci.get("/gorevli/esya/999/duzenle").status_code == 404
