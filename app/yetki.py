"""Rol yetkisi denetimi (N2, R6).

Bütün rol kontrolü bu dekoratörden geçer. Görevli sayfaları ve işlemleri
şöyle korunur:

    @bp.route("/gorevli/esya/yeni", methods=["GET", "POST"])
    @rol_gerekli(Rol.GOREVLI)
    def esya_kaydet():
        ...

Giriş yapmamış kullanıcı giriş sayfasına yönlenir; giriş yapmış ama rolü
uymayan kullanıcı 403 alır.
"""
from functools import wraps

from flask import abort
from flask_login import current_user, login_required


def rol_gerekli(rol):
    def dekorator(view):
        @wraps(view)
        @login_required
        def sarmal(*args, **kwargs):
            if current_user.rol != rol:
                abort(403)
            return view(*args, **kwargs)

        # Yetki testleri, korunan bütün uçları bu işaretten bulur.
        sarmal.gerekli_rol = rol
        return sarmal

    return dekorator
