"""N2 ve R6: görevli uçlarının tamamı öğrenci oturumuna 403 döner.

Bu test, @rol_gerekli(Rol.GOREVLI) ile işaretlenmiş bütün uçları kendiliğinden
bulur. Yeni bir görevli sayfası eklendiğinde ayrıca test yazmaya gerek kalmaz;
dekoratör unutulursa uç bu listede görünmez, o yüzden uç sayısının alt sınırı
da denetlenir.
"""
import pytest

from app import create_app
from app.config import TestConfig
from app.models import Rol


def _korunan_uclar(rol):
    app = create_app(TestConfig)
    uclar = []
    for kural in app.url_map.iter_rules():
        view = app.view_functions[kural.endpoint]
        if getattr(view, "gerekli_rol", None) != rol:
            continue
        # Parametreli adreslerde var olmayan bir kayıt numarası kullanılır;
        # yetki denetimi kayda bakılmadan önce yapıldığı için yine 403 beklenir.
        degerler = {arg: 999 for arg in kural.arguments}
        adres = kural.rule
        for arg, deger in degerler.items():
            adres = adres.replace(f"<int:{arg}>", str(deger)).replace(f"<{arg}>", str(deger))
        for yontem in sorted(kural.methods - {"HEAD", "OPTIONS"}):
            uclar.append((yontem, adres))
    return uclar


GOREVLI_UCLARI = _korunan_uclar(Rol.GOREVLI)


def test_en_az_bir_gorevli_ucu_var():
    assert len(GOREVLI_UCLARI) >= 1


@pytest.mark.parametrize("yontem,adres", GOREVLI_UCLARI)
def test_ogrenci_gorevli_ucunda_403_alir(ogrenci_istemci, yontem, adres):
    yanit = ogrenci_istemci.open(adres, method=yontem)
    assert yanit.status_code == 403


@pytest.mark.parametrize("yontem,adres", GOREVLI_UCLARI)
def test_anonim_kullanici_gorevli_ucuna_giremez(client, yontem, adres):
    yanit = client.open(adres, method=yontem)
    assert yanit.status_code in (302, 401)
