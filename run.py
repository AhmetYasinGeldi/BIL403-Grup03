import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    # Hata ayıklayıcı yalnızca FLASK_DEBUG=1 iken açılır.
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
