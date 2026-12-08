"""KampüsEmanet Flask uygulaması."""
import os

from flask import Flask, render_template
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

from app.config import Config

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()

login_manager.login_view = "auth.giris"
login_manager.login_message = "Bu sayfayı görmek için giriş yapın."
login_manager.login_message_category = "warning"
# Oturum çerezi başka bir tarayıcıya taşınırsa oturum geçersiz sayılır.
login_manager.session_protection = "strong"


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError(
            "SECRET_KEY tanımlı değil. .env.example dosyasını .env olarak "
            "kopyalayıp doldurun."
        )
    if not app.config.get("TESTING"):
        _gizli_degerleri_denetle(app)

    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        os.makedirs(app.instance_path, exist_ok=True)
        db_path = os.path.join(app.instance_path, "kampusemanet.db")
        app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{db_path}"

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    from app import models  # noqa: F401  (tabloların create_all'dan önce tanınması için)
    from app.auth import bp as auth_bp
    from app.esya import bp as esya_bp
    from app.routes import bp as main_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(esya_bp)

    _hata_sayfalarini_kaydet(app)

    with app.app_context():
        db.create_all()

    return app


def _gizli_degerleri_denetle(app):
    """.env.example içindeki örnek değerlerle ya da kısa bir anahtarla çalışılmaz."""
    anahtar = app.config["SECRET_KEY"]
    davet = app.config.get("STAFF_INVITE_CODE") or ""
    if anahtar.startswith("buraya-") or len(anahtar) < 32:
        raise RuntimeError(
            "SECRET_KEY örnek değerde ya da çok kısa (en az 32 karakter). Yeni bir değer için: "
            'python -c "import secrets; print(secrets.token_hex(32))"'
        )
    if davet.startswith("buraya-"):
        raise RuntimeError("STAFF_INVITE_CODE örnek değerde; .env içinde değiştirin.")


def _hata_sayfalarini_kaydet(app):
    @app.errorhandler(403)
    def yetkisiz(_hata):
        return render_template("hatalar/403.html"), 403

    @app.errorhandler(404)
    def bulunamadi(_hata):
        return render_template("hatalar/404.html"), 404
