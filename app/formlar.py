"""Formlar (Flask-WTF). Her form CSRF belirteci taşır."""
import hmac

from flask import current_app
from flask_wtf import FlaskForm
from wtforms import PasswordField, RadioField, SelectChoice, StringField, SubmitField
from wtforms.validators import DataRequired, EqualTo, Length, Regexp, ValidationError

from app import db
from app.models import Kullanici, Rol

# Alan adı kısmı tek bir biçimde eşleşir; geri izleme patlaması (ReDoS) olmaz.
EPOSTA_DESENI = r"^[^@\s]+@[^@\s.]+(?:\.[^@\s.]+)+$"


def _kirp(deger):
    return deger.strip() if isinstance(deger, str) else deger


def _eposta_duzelt(deger):
    if not isinstance(deger, str):
        return deger
    # Aşırı uzun girdi doğrulamaya hiç sokulmaz; 254 karakter sınırı yine de hata verir.
    return deger.strip().lower()[:255]


class KayitFormu(FlaskForm):
    ad = StringField(
        "Ad soyad",
        filters=[_kirp],
        validators=[DataRequired("Adınızı yazın."), Length(max=100)],
    )
    eposta = StringField(
        "E-posta",
        filters=[_eposta_duzelt],
        validators=[
            DataRequired("E-posta adresinizi yazın."),
            Length(max=254),
            Regexp(EPOSTA_DESENI, message="Geçerli bir e-posta adresi yazın."),
        ],
    )
    parola = PasswordField(
        "Parola",
        validators=[
            DataRequired("Bir parola belirleyin."),
            Length(min=8, max=128, message="Parola en az 8 karakter olmalı."),
        ],
    )
    parola_tekrar = PasswordField(
        "Parola (tekrar)",
        validators=[
            DataRequired("Parolayı tekrar yazın."),
            EqualTo("parola", message="Parolalar aynı değil."),
        ],
    )
    rol = RadioField(
        "Rol",
        choices=[SelectChoice(Rol.OGRENCI, "Öğrenci"), SelectChoice(Rol.GOREVLI, "Görevli")],
        default=Rol.OGRENCI,
        validators=[DataRequired("Bir rol seçin.")],
    )
    davet_kodu = PasswordField(
        "Görevli davet kodu",
        filters=[_kirp],
    )
    gonder = SubmitField("Kayıt ol")

    def validate_eposta(self, alan):
        var_mi = db.session.execute(
            db.select(Kullanici.id).filter_by(eposta=alan.data)
        ).first()
        if var_mi:
            raise ValidationError("Bu e-posta adresiyle zaten bir hesap var.")

    def validate_davet_kodu(self, alan):
        if self.rol.data != Rol.GOREVLI:
            return
        beklenen = current_app.config.get("STAFF_INVITE_CODE") or ""
        girilen = alan.data or ""
        # Davet kodu tanımlı değilse kimse görevli olarak kayıt olamaz.
        if not beklenen or not hmac.compare_digest(girilen.encode(), beklenen.encode()):
            raise ValidationError("Davet kodu hatalı.")


class GirisFormu(FlaskForm):
    eposta = StringField(
        "E-posta",
        filters=[_eposta_duzelt],
        validators=[DataRequired("E-posta adresinizi yazın.")],
    )
    parola = PasswordField("Parola", validators=[DataRequired("Parolanızı yazın.")])
    gonder = SubmitField("Giriş yap")
