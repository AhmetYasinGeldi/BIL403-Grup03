from flask import Blueprint, redirect, render_template, url_for
from flask_login import current_user

from app.models import Rol
from app.yetki import rol_gerekli

bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    """Giriş yapan kullanıcı rolünün ana sayfasına yönlenir (H1-3)."""
    if not current_user.is_authenticated:
        return render_template("index.html")
    if current_user.gorevli_mi:
        return redirect(url_for("main.gorevli_ana"))
    return redirect(url_for("main.ogrenci_ana"))


@bp.route("/ogrenci")
@rol_gerekli(Rol.OGRENCI)
def ogrenci_ana():
    return render_template("ogrenci/ana.html")


@bp.route("/gorevli")
@rol_gerekli(Rol.GOREVLI)
def gorevli_ana():
    return render_template("gorevli/ana.html")
