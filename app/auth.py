"""Kayıt, giriş ve çıkış (H1)."""
from urllib.parse import urlsplit

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy.exc import IntegrityError

from app import db
from app.formlar import GirisFormu, KayitFormu
from app.models import Kullanici

bp = Blueprint("auth", __name__)


def _guvenli_mi(hedef):
    """Yalnızca uygulama içindeki göreli adreslere yönlendirilir (açık yönlendirme önlemi)."""
    if not hedef:
        return False
    parcalar = urlsplit(hedef)
    return not parcalar.scheme and not parcalar.netloc and hedef.startswith("/") \
        and not hedef.startswith("//") and "\\" not in hedef


def _oturum_ac(kullanici):
    # Oturum sabitleme saldırısına karşı eski oturum verisi temizlenir.
    session.clear()
    login_user(kullanici)
    # PERMANENT_SESSION_LIFETIME sonunda işlem yapılmazsa oturum kapanır.
    session.permanent = True


@bp.route("/kayit", methods=["GET", "POST"])
def kayit():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    form = KayitFormu()
    if form.validate_on_submit():
        kullanici = Kullanici(eposta=form.eposta.data, ad=form.ad.data, rol=form.rol.data)
        kullanici.parola_ayarla(form.parola.data)
        db.session.add(kullanici)
        try:
            db.session.commit()
        except IntegrityError:
            # Aynı anda gelen iki kayıt isteğinde benzersizlik kısıtı devreye girer.
            db.session.rollback()
            form.eposta.errors.append("Bu e-posta adresiyle zaten bir hesap var.")
        else:
            _oturum_ac(kullanici)
            flash("Kaydınız oluşturuldu.", "success")
            return redirect(url_for("main.index"))

    return render_template("auth/kayit.html", form=form)


@bp.route("/giris", methods=["GET", "POST"])
def giris():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    form = GirisFormu()
    if form.validate_on_submit():
        kullanici = db.session.execute(
            db.select(Kullanici).filter_by(eposta=form.eposta.data)
        ).scalar_one_or_none()
        if kullanici is None or not kullanici.parola_dogru_mu(form.parola.data):
            # Hangi bilginin yanlış olduğu söylenmez.
            flash("E-posta ya da parola hatalı.", "danger")
        else:
            _oturum_ac(kullanici)
            hedef = request.args.get("next")
            if _guvenli_mi(hedef):
                return redirect(hedef)
            return redirect(url_for("main.index"))

    return render_template("auth/giris.html", form=form)


@bp.route("/cikis", methods=["POST"])
@login_required
def cikis():
    logout_user()
    session.clear()
    flash("Çıkış yaptınız.", "info")
    return redirect(url_for("auth.giris"))
