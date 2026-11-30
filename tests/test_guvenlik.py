"""Güvenlik ayarları: CSRF koruması ve oturum çerezi."""
import pytest

from app import create_app, db
from app.config import TestConfig


class CsrfAcikConfig(TestConfig):
    WTF_CSRF_ENABLED = True


@pytest.fixture
def csrf_app():
    app = create_app(CsrfAcikConfig)
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()


def test_csrf_belirteci_olmayan_form_reddedilir(csrf_app):
    yanit = csrf_app.test_client().post("/giris", data={"eposta": "a@b.co", "parola": "x" * 8})
    assert yanit.status_code == 400


def test_formlarda_csrf_belirteci_var(csrf_app):
    metin = csrf_app.test_client().get("/kayit").get_data(as_text=True)
    assert 'name="csrf_token"' in metin


def test_oturum_cerezi_ayarlari(app):
    assert app.config["SESSION_COOKIE_HTTPONLY"] is True
    assert app.config["SESSION_COOKIE_SAMESITE"] == "Lax"


def test_uzun_eposta_girdisi_hizli_reddedilir(client):
    """ReDoS önlemi: çok uzun ve bozuk e-posta girdisi sunucuyu kilitlememeli."""
    import time

    basla = time.perf_counter()
    yanit = client.post("/kayit", data={
        "ad": "Ad", "eposta": "a@" + "." * 50000 + "@", "parola": "parola-1234",
        "parola_tekrar": "parola-1234", "rol": "ogrenci",
    })
    assert time.perf_counter() - basla < 1
    assert yanit.status_code == 200


@pytest.mark.parametrize("eposta,gecerli", [
    ("a@b.co", True),
    ("ad.soyad@ogr.ornek.edu.tr", True),
    ("adsiz@alan", False),
    ("a@.com", False),
    ("a@b..com", False),
])
def test_eposta_bicimi(client, app, eposta, gecerli):
    from app.models import Kullanici

    client.post("/kayit", data={
        "ad": "Ad", "eposta": eposta, "parola": "parola-1234",
        "parola_tekrar": "parola-1234", "rol": "ogrenci",
    })
    with app.app_context():
        var_mi = db.session.query(Kullanici).filter_by(eposta=eposta).count() == 1
    assert var_mi is gecerli


@pytest.mark.parametrize("anahtar,davet", [
    ("buraya-uzun-rastgele-bir-deger-yazin", "gercek-davet-kodu-123"),
    ("kisa-anahtar", "gercek-davet-kodu-123"),
    ("x" * 64, "buraya-gorevli-davet-kodu-yazin"),
])
def test_ornek_gizli_degerlerle_uygulama_baslamaz(anahtar, davet):
    from app.config import Config

    class OrnekDegerler(Config):
        SECRET_KEY = anahtar
        STAFF_INVITE_CODE = davet
        SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"

    with pytest.raises(RuntimeError):
        create_app(OrnekDegerler)
