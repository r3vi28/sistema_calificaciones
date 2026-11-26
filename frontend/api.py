import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

API = "http://127.0.0.1:8000"
token = None


def llamar(metodo, ruta, datos=None):
    cuerpo = json.dumps(datos).encode() if datos is not None else None
    peticion = Request(API + ruta, cuerpo, {"Content-Type": "application/json", "Authorization": token or ""}, method=metodo)
    try:
        with urlopen(peticion, timeout=5) as r:
            return json.load(r)
    except HTTPError as e:
        raise ValueError(json.load(e)["error"]) from None
    except URLError:
        raise ValueError("Sin conexión con el servidor") from None
