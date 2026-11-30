"""H1: rol seçerek kayıt olma ve giriş. Testler kabul ölçütlerine göre gruplanmıştır."""
from app import db
from app.models import Kullanici, Rol
from tests.conftest import GOREVLI, OGRENCI, giris_yap, kayit_ol


def _kullanici(eposta):
    return db.session.execute(db.select(Kullanici).filter_by(eposta=eposta)).scalar_one_or_none()


# (1) E-posta, ad ve en az 8 karakterli parolayla kayıt olunur;
#     aynı e-postayla ikinci kayıt reddedilir.

def test_kayit_sayfasi_aciliyor(client):
    yanit = client.get("/kayit")
    assert yanit.status_code == 200
    assert "Kayıt ol" in yanit.get_data(as_text=True)


def test_ogrenci_kayit_olur(client, app):
    yanit = kayit_ol(client, **OGRENCI)
    assert yanit.status_code == 302
    with app.app_context():
        kullanici = _kullanici(OGRENCI["eposta"])
        assert kullanici is not None
        assert kullanici.ad == OGRENCI["ad"]
        assert kullanici.rol == Rol.OGRENCI


def test_eposta_kucuk_harfe_cevrilir(client, app):
    kayit_ol(client, "Ad", "  Buyuk.Harf@Ornek.EDU.tr ", "parola-1234")
    with app.app_context():
        assert _kullanici("buyuk.harf@ornek.edu.tr") is not None


def test_ayni_eposta_ile_ikinci_kayit_reddedilir(app):
    kayit_ol(app.test_client(), **OGRENCI)
    ikinci = app.test_client()
    yanit = kayit_ol(ikinci, "Başka Ad", OGRENCI["eposta"].upper(), "baska-parola-1")
    assert yanit.status_code == 200
    assert "zaten bir hesap var" in yanit.get_data(as_text=True)
    with app.app_context():
        assert db.session.query(Kullanici).count() == 1


def test_kisa_parola_reddedilir(client, app):
    yanit = kayit_ol(client, "Ad", "kisa@ornek.edu.tr", "1234567")
    assert yanit.status_code == 200
    assert "en az 8 karakter" in yanit.get_data(as_text=True)
    with app.app_context():
        assert _kullanici("kisa@ornek.edu.tr") is None


def test_sekiz_karakterli_parola_kabul_edilir(client, app):
    kayit_ol(client, "Ad", "sekiz@ornek.edu.tr", "12345678")
    with app.app_context():
        assert _kullanici("sekiz@ornek.edu.tr") is not None


def test_parolalar_uyusmazsa_reddedilir(client, app):
    yanit = kayit_ol(client, "Ad", "uyusma@ornek.edu.tr", "parola-1234",
                     parola_tekrar="parola-9999")
    assert "Parolalar aynı değil" in yanit.get_data(as_text=True)
    with app.app_context():
        assert _kullanici("uyusma@ornek.edu.tr") is None


def test_ad_ve_eposta_zorunlu(client, app):
    yanit = kayit_ol(client, "", "gecersiz-eposta", "parola-1234")
    metin = yanit.get_data(as_text=True)
    assert "Adınızı yazın" in metin
    assert "Geçerli bir e-posta" in metin
    with app.app_context():
        assert db.session.query(Kullanici).count() == 0


def test_parola_acik_metin_saklanmaz(client, app):
    """N2: veritabanında açık metin parola bulunmaz."""
    kayit_ol(client, **OGRENCI)
    with app.app_context():
        kullanici = _kullanici(OGRENCI["eposta"])
        assert kullanici.password_hash != OGRENCI["parola"]
        assert OGRENCI["parola"] not in kullanici.password_hash
        assert kullanici.parola_dogru_mu(OGRENCI["parola"])


# (2) Görevli rolü yalnızca doğru davet koduyla seçilebilir.

def test_dogru_davet_koduyla_gorevli_kayit_olur(client, app):
    kayit_ol(client, **GOREVLI, rol="gorevli", davet_kodu=app.config["STAFF_INVITE_CODE"])
    with app.app_context():
        assert _kullanici(GOREVLI["eposta"]).rol == Rol.GOREVLI


def test_yanlis_davet_koduyla_gorevli_olunamaz(client, app):
    yanit = kayit_ol(client, **GOREVLI, rol="gorevli", davet_kodu="yanlis-kod")
    assert "Davet kodu hatalı" in yanit.get_data(as_text=True)
    with app.app_context():
        assert _kullanici(GOREVLI["eposta"]) is None


def test_bos_davet_koduyla_gorevli_olunamaz(client, app):
    yanit = kayit_ol(client, **GOREVLI, rol="gorevli", davet_kodu="")
    assert "Davet kodu hatalı" in yanit.get_data(as_text=True)
    with app.app_context():
        assert _kullanici(GOREVLI["eposta"]) is None


def test_davet_kodu_tanimli_degilse_kimse_gorevli_olamaz(client, app):
    app.config["STAFF_INVITE_CODE"] = None
    kayit_ol(client, **GOREVLI, rol="gorevli", davet_kodu="")
    with app.app_context():
        assert _kullanici(GOREVLI["eposta"]) is None


def test_gecersiz_rol_reddedilir(client, app):
    kayit_ol(client, **OGRENCI, rol="admin")
    with app.app_context():
        assert _kullanici(OGRENCI["eposta"]) is None


# (3) Girişten sonra kullanıcı rolünün ana sayfasına yönlenir.

def test_ogrenci_giristen_sonra_ogrenci_sayfasina_yonlenir(app):
    kayit_ol(app.test_client(), **OGRENCI)
    istemci = app.test_client()
    yanit = giris_yap(istemci, OGRENCI["eposta"], OGRENCI["parola"])
    assert yanit.status_code == 302
    yanit = istemci.get(yanit.headers["Location"])
    assert yanit.headers["Location"].endswith("/ogrenci")


def test_gorevli_giristen_sonra_gorevli_sayfasina_yonlenir(app):
    kayit_ol(app.test_client(), **GOREVLI, rol="gorevli",
             davet_kodu=app.config["STAFF_INVITE_CODE"])
    istemci = app.test_client()
    yanit = giris_yap(istemci, GOREVLI["eposta"], GOREVLI["parola"])
    yanit = istemci.get(yanit.headers["Location"], follow_redirects=True)
    assert yanit.request.path == "/gorevli"
    assert yanit.status_code == 200


def test_kayittan_sonra_oturum_acilir(client):
    kayit_ol(client, **OGRENCI)
    yanit = client.get("/", follow_redirects=True)
    assert yanit.request.path == "/ogrenci"


def test_yanlis_parolayla_giris_yapilamaz(app):
    kayit_ol(app.test_client(), **OGRENCI)
    istemci = app.test_client()
    yanit = giris_yap(istemci, OGRENCI["eposta"], "yanlis-parola")
    assert yanit.status_code == 200
    assert "E-posta ya da parola hatalı" in yanit.get_data(as_text=True)
    assert istemci.get("/ogrenci").status_code == 302


def test_olmayan_kullanici_ayni_mesaji_alir(client):
    yanit = giris_yap(client, "yok@ornek.edu.tr", "herhangi-parola")
    assert "E-posta ya da parola hatalı" in yanit.get_data(as_text=True)


def test_next_ile_uygulama_icine_yonlenir(app):
    kayit_ol(app.test_client(), **OGRENCI)
    yanit = giris_yap(app.test_client(), OGRENCI["eposta"], OGRENCI["parola"], next_url="/ogrenci")
    assert yanit.headers["Location"] == "/ogrenci"


def test_disari_yonlendirme_yapilmaz(app):
    kayit_ol(app.test_client(), **OGRENCI)
    for hedef in ("https://kotu.example.com", "//kotu.example.com", "/\\kotu.example.com"):
        yanit = giris_yap(app.test_client(), OGRENCI["eposta"], OGRENCI["parola"], next_url=hedef)
        assert "kotu.example.com" not in yanit.headers["Location"]


def test_oturum_suresi_ayarlaniyor(client, app):
    kayit_ol(client, **OGRENCI)
    with client.session_transaction() as oturum:
        assert oturum.permanent is True
    assert app.permanent_session_lifetime.total_seconds() > 0


def test_cikis_yapinca_oturum_kapanir(ogrenci_istemci):
    yanit = ogrenci_istemci.post("/cikis")
    assert yanit.status_code == 302
    assert ogrenci_istemci.get("/ogrenci").status_code == 302


def test_cikis_get_ile_yapilamaz(ogrenci_istemci):
    assert ogrenci_istemci.get("/cikis").status_code == 405


# (4) Öğrenci bir görevli sayfasını ya da işlemini çağırırsa 403 alır.

def test_ogrenci_gorevli_sayfasinda_403_alir(ogrenci_istemci):
    yanit = ogrenci_istemci.get("/gorevli")
    assert yanit.status_code == 403
    assert "erişim yetkiniz yok" in yanit.get_data(as_text=True)


def test_gorevli_ogrenci_sayfasinda_403_alir(gorevli_istemci):
    assert gorevli_istemci.get("/ogrenci").status_code == 403


def test_giris_yapmayan_giris_sayfasina_yonlenir(client):
    yanit = client.get("/gorevli")
    assert yanit.status_code == 302
    assert "/giris" in yanit.headers["Location"]
