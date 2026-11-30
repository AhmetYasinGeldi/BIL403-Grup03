"""Veritabanı modelleri: kullanıcı, eşya, sahiplenme talebi ve teslim kaydı."""
from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app import db, login_manager


def simdi():
    """Veritabanına yazılan zamanlar UTC tutulur."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Rol:
    OGRENCI = "ogrenci"
    GOREVLI = "gorevli"
    HEPSI = (OGRENCI, GOREVLI)


class EsyaDurumu:
    BEKLIYOR = "bekliyor"            # sahiplenilmeyi bekliyor
    TESLIM_EDILDI = "teslim_edildi"
    SURESI_DOLDU = "suresi_doldu"
    HEPSI = (BEKLIYOR, TESLIM_EDILDI, SURESI_DOLDU)
    ETIKET = {
        BEKLIYOR: "Sahiplenilmeyi bekliyor",
        TESLIM_EDILDI: "Teslim edildi",
        SURESI_DOLDU: "Süresi doldu",
    }


class TalepDurumu:
    BEKLEMEDE = "beklemede"
    ONAYLANDI = "onaylandi"
    REDDEDILDI = "reddedildi"
    GERI_CEKILDI = "geri_cekildi"
    HEPSI = (BEKLEMEDE, ONAYLANDI, REDDEDILDI, GERI_CEKILDI)
    ETIKET = {
        BEKLEMEDE: "Beklemede",
        ONAYLANDI: "Onaylandı",
        REDDEDILDI: "Reddedildi",
        GERI_CEKILDI: "Geri çekildi",
    }


# Gereksinim toplamada en sık görülen eşya türlerinden türetilen kategori listesi.
KATEGORILER = (
    ("giyim", "Giyim"),
    ("kart_cuzdan", "Kart ve cüzdan"),
    ("semsiye", "Şemsiye"),
    ("elektronik", "Elektronik"),
    ("kitap_kirtasiye", "Kitap ve kırtasiye"),
    ("diger", "Diğer"),
)


class Kullanici(UserMixin, db.Model):
    __tablename__ = "kullanici"

    id = db.Column(db.Integer, primary_key=True)
    eposta = db.Column(db.String(254), unique=True, nullable=False, index=True)
    ad = db.Column(db.String(100), nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    rol = db.Column(db.String(20), nullable=False, default=Rol.OGRENCI)
    olusturma_zamani = db.Column(db.DateTime, nullable=False, default=simdi)

    __table_args__ = (
        db.CheckConstraint(f"rol IN {Rol.HEPSI}", name="ck_kullanici_rol"),
    )

    def parola_ayarla(self, parola):
        self.password_hash = generate_password_hash(parola)

    def parola_dogru_mu(self, parola):
        return check_password_hash(self.password_hash, parola)

    @property
    def gorevli_mi(self):
        return self.rol == Rol.GOREVLI

    @property
    def ogrenci_mi(self):
        return self.rol == Rol.OGRENCI

    def __repr__(self):
        return f"<Kullanici {self.id} {self.rol}>"


class Esya(db.Model):
    __tablename__ = "esya"

    id = db.Column(db.Integer, primary_key=True)
    kategori = db.Column(db.String(30), nullable=False, index=True)
    bulundugu_yer = db.Column(db.String(120), nullable=False, index=True)
    bulunma_tarihi = db.Column(db.Date, nullable=False, index=True)
    aciklama = db.Column(db.Text, nullable=False)
    # Yalnızca görevli ekranlarında gösterilir (H2-4).
    gizli_detay = db.Column(db.Text, nullable=True)
    durum = db.Column(db.String(20), nullable=False, default=EsyaDurumu.BEKLIYOR, index=True)
    olusturma_zamani = db.Column(db.DateTime, nullable=False, default=simdi)
    kaydeden_id = db.Column(db.Integer, db.ForeignKey("kullanici.id"), nullable=False)

    kaydeden = db.relationship("Kullanici", foreign_keys=[kaydeden_id])
    talepler = db.relationship(
        "Talep", back_populates="esya", order_by="Talep.olusturma_zamani",
        cascade="all, delete-orphan",
    )
    teslim = db.relationship("Teslim", back_populates="esya", uselist=False)

    __table_args__ = (
        db.CheckConstraint(f"durum IN {EsyaDurumu.HEPSI}", name="ck_esya_durum"),
    )

    @property
    def durum_etiketi(self):
        return EsyaDurumu.ETIKET.get(self.durum, self.durum)

    @property
    def kategori_etiketi(self):
        return dict(KATEGORILER).get(self.kategori, self.kategori)

    def __repr__(self):
        return f"<Esya {self.id} {self.kategori} {self.durum}>"


class Talep(db.Model):
    """Öğrencinin bir eşya için gönderdiği sahiplenme talebi."""
    __tablename__ = "talep"

    id = db.Column(db.Integer, primary_key=True)
    esya_id = db.Column(db.Integer, db.ForeignKey("esya.id"), nullable=False, index=True)
    ogrenci_id = db.Column(db.Integer, db.ForeignKey("kullanici.id"), nullable=False, index=True)
    # Öğrencinin yazdığı ayırt edici özellik (H4).
    ayirt_edici_ozellik = db.Column(db.Text, nullable=False)
    durum = db.Column(db.String(20), nullable=False, default=TalepDurumu.BEKLEMEDE, index=True)
    ret_gerekcesi = db.Column(db.String(500), nullable=True)
    olusturma_zamani = db.Column(db.DateTime, nullable=False, default=simdi)
    karar_zamani = db.Column(db.DateTime, nullable=True)
    karar_veren_id = db.Column(db.Integer, db.ForeignKey("kullanici.id"), nullable=True)

    esya = db.relationship("Esya", back_populates="talepler")
    ogrenci = db.relationship("Kullanici", foreign_keys=[ogrenci_id])
    karar_veren = db.relationship("Kullanici", foreign_keys=[karar_veren_id])

    __table_args__ = (
        db.CheckConstraint(f"durum IN {TalepDurumu.HEPSI}", name="ck_talep_durum"),
    )

    @property
    def durum_etiketi(self):
        return TalepDurumu.ETIKET.get(self.durum, self.durum)

    def __repr__(self):
        return f"<Talep {self.id} esya={self.esya_id} {self.durum}>"


class Teslim(db.Model):
    """Onaylanan talep üzerine eşyanın sahibine verildiği kayıt (H6)."""
    __tablename__ = "teslim"

    id = db.Column(db.Integer, primary_key=True)
    esya_id = db.Column(db.Integer, db.ForeignKey("esya.id"), nullable=False, unique=True)
    talep_id = db.Column(db.Integer, db.ForeignKey("talep.id"), nullable=False, unique=True)
    teslim_alan_id = db.Column(db.Integer, db.ForeignKey("kullanici.id"), nullable=False)
    teslim_eden_id = db.Column(db.Integer, db.ForeignKey("kullanici.id"), nullable=False)
    teslim_zamani = db.Column(db.DateTime, nullable=False, default=simdi)

    esya = db.relationship("Esya", back_populates="teslim")
    talep = db.relationship("Talep")
    teslim_alan = db.relationship("Kullanici", foreign_keys=[teslim_alan_id])
    teslim_eden = db.relationship("Kullanici", foreign_keys=[teslim_eden_id])

    def __repr__(self):
        return f"<Teslim esya={self.esya_id}>"


@login_manager.user_loader
def kullanici_yukle(kullanici_id):
    return db.session.get(Kullanici, int(kullanici_id))
