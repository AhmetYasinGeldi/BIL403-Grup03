"""Görevlinin bulunan eşyayı kaydetmesi (H2), düzenlemesi (H10) ve eşya listesi."""
from datetime import date

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user
from flask_wtf import FlaskForm
from wtforms import (
    DateField, SelectChoice, SelectField, StringField, SubmitField, TextAreaField,
)
from wtforms.validators import DataRequired, Length, Optional, ValidationError

from app import db
from app.models import KATEGORILER, Esya, EsyaDurumu, Rol
from app.yetki import rol_gerekli

bp = Blueprint("esya", __name__, url_prefix="/gorevli")


def _kirp(deger):
    return deger.strip() if isinstance(deger, str) else deger


def _bos_ise_none(deger):
    """Boş bırakılan isteğe bağlı alan veritabanına boş metin değil NULL olarak yazılır."""
    deger = _kirp(deger)
    return deger or None


class EsyaFormu(FlaskForm):
    """Eşya kaydı ve düzenlemesi aynı formu kullanır; doğrulama kuralları ortaktır."""

    kategori = SelectField(
        "Kategori",
        choices=[SelectChoice("", "Kategori seçin")]
        + [SelectChoice(kod, etiket) for kod, etiket in KATEGORILER],
        validators=[DataRequired("Bir kategori seçin.")],
    )
    bulundugu_yer = StringField(
        "Bulunduğu yer",
        filters=[_kirp],
        validators=[
            DataRequired("Eşyanın bulunduğu yeri yazın."),
            Length(max=120, message="Yer en fazla 120 karakter olabilir."),
        ],
    )
    bulunma_tarihi = DateField(
        "Bulunma tarihi",
        validators=[DataRequired("Bulunma tarihini girin.")],
    )
    aciklama = TextAreaField(
        "Açıklama",
        filters=[_kirp],
        validators=[
            DataRequired("Eşyayı kısaca tarif edin."),
            Length(max=1000, message="Açıklama en fazla 1000 karakter olabilir."),
        ],
    )
    gizli_detay = TextAreaField(
        "Gizli ayırt edici detay",
        filters=[_bos_ise_none],
        validators=[
            Optional(),
            Length(max=500, message="Gizli detay en fazla 500 karakter olabilir."),
        ],
    )
    gonder = SubmitField("Kaydet")

    def validate_kategori(self, alan):
        if alan.data not in dict(KATEGORILER):
            raise ValidationError("Geçerli bir kategori seçin.")

    def validate_bulunma_tarihi(self, alan):
        if alan.data and alan.data > date.today():
            raise ValidationError("Bulunma tarihi bugünden ileri olamaz.")

    def esyaya_yaz(self, esya):
        esya.kategori = self.kategori.data
        esya.bulundugu_yer = self.bulundugu_yer.data
        esya.bulunma_tarihi = self.bulunma_tarihi.data
        esya.aciklama = self.aciklama.data
        esya.gizli_detay = self.gizli_detay.data


@bp.route("/esya/yeni", methods=["GET", "POST"])
@rol_gerekli(Rol.GOREVLI)
def esya_kaydet():
    form = EsyaFormu()
    if request.method == "GET":
        form.bulunma_tarihi.data = date.today()
    if form.validate_on_submit():
        esya = Esya(durum=EsyaDurumu.BEKLIYOR, kaydeden_id=current_user.id)
        form.esyaya_yaz(esya)
        db.session.add(esya)
        db.session.commit()
        flash("Eşya kaydedildi.", "success")
        return redirect(url_for("esya.esya_listesi"))
    return render_template(
        "gorevli/esya_form.html", form=form, baslik="Bulunan eşyayı kaydet", today=date.today()
    )


@bp.route("/esyalar")
@rol_gerekli(Rol.GOREVLI)
def esya_listesi():
    durum = request.args.get("durum") or None
    if durum is not None and durum not in EsyaDurumu.HEPSI:
        abort(404)

    sorgu = db.select(Esya).order_by(Esya.olusturma_zamani.desc(), Esya.id.desc())
    if durum:
        sorgu = sorgu.filter_by(durum=durum)
    esyalar = db.session.execute(sorgu).scalars().all()
    return render_template(
        "gorevli/esyalar.html", esyalar=esyalar, secili_durum=durum,
        durumlar=EsyaDurumu.ETIKET,
    )


@bp.route("/esya/<int:esya_id>/duzenle", methods=["GET", "POST"])
@rol_gerekli(Rol.GOREVLI)
def esya_duzenle(esya_id):
    """H10: teslim edilmemiş eşyanın bilgileri, kayıttaki kurallarla düzeltilir."""
    esya = db.get_or_404(Esya, esya_id)
    if esya.durum == EsyaDurumu.TESLIM_EDILDI:
        flash("Teslim edilmiş eşyanın bilgileri değiştirilemez.", "warning")
        return redirect(url_for("esya.esya_listesi"))

    form = EsyaFormu(obj=esya)
    if form.validate_on_submit():
        form.esyaya_yaz(esya)
        db.session.commit()
        flash("Eşya bilgileri güncellendi.", "success")
        return redirect(url_for("esya.esya_listesi"))
    return render_template(
        "gorevli/esya_form.html", form=form, baslik=f"Eşya #{esya.id} düzenle",
        today=date.today(),
    )
