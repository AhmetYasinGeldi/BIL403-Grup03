import pytest

from app import create_app, db
from app.config import TestConfig

OGRENCI = {"ad": "Deneme Öğrenci", "eposta": "ogrenci@ornek.edu.tr", "parola": "ogrenci-parola-1"}
GOREVLI = {"ad": "Deneme Görevli", "eposta": "gorevli@ornek.edu.tr", "parola": "gorevli-parola-1"}


@pytest.fixture
def app():
    app = create_app(TestConfig)
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def kayit_ol(client, ad, eposta, parola, rol="ogrenci", davet_kodu="", parola_tekrar=None,
             follow_redirects=False):
    return client.post(
        "/kayit",
        data={
            "ad": ad,
            "eposta": eposta,
            "parola": parola,
            "parola_tekrar": parola if parola_tekrar is None else parola_tekrar,
            "rol": rol,
            "davet_kodu": davet_kodu,
        },
        follow_redirects=follow_redirects,
    )


def giris_yap(client, eposta, parola, next_url=None):
    adres = "/giris" if next_url is None else f"/giris?next={next_url}"
    return client.post(adres, data={"eposta": eposta, "parola": parola})


@pytest.fixture
def ogrenci_istemci(app):
    """Kayıt olmuş ve oturum açmış bir öğrenci."""
    istemci = app.test_client()
    kayit_ol(istemci, **OGRENCI)
    return istemci


@pytest.fixture
def gorevli_istemci(app):
    """Davet koduyla kayıt olmuş ve oturum açmış bir görevli."""
    istemci = app.test_client()
    kayit_ol(istemci, **GOREVLI, rol="gorevli", davet_kodu=app.config["STAFF_INVITE_CODE"])
    return istemci
