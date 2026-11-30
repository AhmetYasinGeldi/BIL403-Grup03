from datetime import date

import pytest
from sqlalchemy.exc import IntegrityError

from app import db
from app.models import Esya, EsyaDurumu, Kullanici, Rol, Talep, TalepDurumu, Teslim


def _kullanici(eposta, rol=Rol.OGRENCI):
    k = Kullanici(eposta=eposta, ad="Ad", rol=rol)
    k.parola_ayarla("parola-1234")
    db.session.add(k)
    return k


def test_eposta_benzersiz(app):
    with app.app_context():
        _kullanici("a@ornek.edu.tr")
        db.session.commit()
        _kullanici("a@ornek.edu.tr")
        with pytest.raises(IntegrityError):
            db.session.commit()


def test_gecersiz_rol_veritabaninda_reddedilir(app):
    with app.app_context():
        _kullanici("a@ornek.edu.tr", rol="admin")
        with pytest.raises(IntegrityError):
            db.session.commit()


def test_esya_talep_teslim_iliskileri(app):
    with app.app_context():
        gorevli = _kullanici("g@ornek.edu.tr", Rol.GOREVLI)
        ogrenci = _kullanici("o@ornek.edu.tr")
        esya = Esya(kategori="semsiye", bulundugu_yer="Kütüphane girişi",
                    bulunma_tarihi=date(2026, 11, 20), aciklama="Siyah şemsiye",
                    gizli_detay="Sapında beyaz bant var", kaydeden=gorevli)
        talep = Talep(esya=esya, ogrenci=ogrenci, ayirt_edici_ozellik="Sapında beyaz bant")
        db.session.add_all([esya, talep])
        db.session.commit()

        assert esya.durum == EsyaDurumu.BEKLIYOR
        assert esya.kategori_etiketi == "Şemsiye"
        assert talep.durum == TalepDurumu.BEKLEMEDE
        assert esya.talepler == [talep]

        talep.durum = TalepDurumu.ONAYLANDI
        teslim = Teslim(esya=esya, talep=talep, teslim_alan=ogrenci, teslim_eden=gorevli)
        esya.durum = EsyaDurumu.TESLIM_EDILDI
        db.session.add(teslim)
        db.session.commit()

        assert esya.teslim.teslim_alan.eposta == "o@ornek.edu.tr"
        assert esya.teslim.teslim_zamani is not None


def test_bir_esya_iki_kez_teslim_edilemez(app):
    with app.app_context():
        gorevli = _kullanici("g@ornek.edu.tr", Rol.GOREVLI)
        ogrenci = _kullanici("o@ornek.edu.tr")
        esya = Esya(kategori="giyim", bulundugu_yer="Amfi", bulunma_tarihi=date(2026, 11, 20),
                    aciklama="Gri hırka", kaydeden=gorevli)
        t1 = Talep(esya=esya, ogrenci=ogrenci, ayirt_edici_ozellik="İç cebi yırtık")
        t2 = Talep(esya=esya, ogrenci=ogrenci, ayirt_edici_ozellik="İç cebi yırtık, gri")
        db.session.add_all([esya, t1, t2])
        db.session.commit()
        db.session.add(Teslim(esya=esya, talep=t1, teslim_alan=ogrenci, teslim_eden=gorevli))
        db.session.commit()
        db.session.add(Teslim(esya_id=esya.id, talep_id=t2.id, teslim_alan_id=ogrenci.id,
                              teslim_eden_id=gorevli.id))
        with pytest.raises(IntegrityError):
            db.session.commit()
