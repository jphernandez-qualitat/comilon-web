"""Lector de ofertas de Comilón.

Lee los posts recientes de los locales con la API oficial de Instagram (Business Discovery),
desde la cuenta de empresa @comilon.cl, y publica las ofertas vigentes en ../ofertas.json
(servido en https://comilon.cl/ofertas.json para la app).

Variables de entorno:
  META_TOKEN       token de acceso de larga duración de la app de Meta de Comilón
  IG_USER_ID       id de la cuenta de Instagram de empresa @comilon.cl
  ANTHROPIC_API_KEY  (opcional) para leer los posts con IA; sin ella se usan reglas
"""
import csv
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

from extract import CL, leer_post

AQUI = Path(__file__).parent
SALIDA = AQUI.parent / "ofertas.json"
CACHE = AQUI / "cache.json"
API = "https://graph.facebook.com/v25.0"
CAMPOS = ("business_discovery.username({u}){{username,name,profile_picture_url,"
          "media.limit(12){{id,caption,media_type,media_url,thumbnail_url,permalink,timestamp}}}}")
DIAS_ATRAS = 7


def locales():
    with open(AQUI / "locales.csv", encoding="utf-8") as f:
        for fila in csv.DictReader(f):
            u = (fila.get("instagram") or "").strip().lstrip("@").lower()
            if u and not u.startswith("#"):
                yield u, fila


def posts_de(usuario: str, token: str, ig_id: str):
    r = requests.get(f"{API}/{ig_id}", params={"fields": CAMPOS.format(u=usuario), "access_token": token}, timeout=30)
    j = r.json()
    if "error" in j:
        raise RuntimeError(j["error"].get("message", str(j["error"])))
    bd = j["business_discovery"]
    return bd, bd.get("media", {}).get("data", [])


def main():
    token, ig_id = os.environ.get("META_TOKEN"), os.environ.get("IG_USER_ID")
    if not token or not ig_id:
        sys.exit("Faltan META_TOKEN e IG_USER_ID.")
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    ahora = datetime.now(CL)
    desde = ahora - timedelta(days=DIAS_ATRAS)
    ofertas, errores, leidos = [], [], 0
    vistos = set()

    for usuario, fila in locales():
        try:
            perfil, media = posts_de(usuario, token, ig_id)
        except Exception as e:
            errores.append({"local": usuario, "error": str(e)[:200]})
            print(f"✖ @{usuario}: {e}")
            continue
        for m in media:
            pub = datetime.fromisoformat(m["timestamp"].replace("+0000", "+00:00"))
            if pub < desde:
                continue
            leidos += 1
            vistos.add(m["id"])
            if m["id"] not in cache:
                cache[m["id"]] = leer_post(m.get("caption") or "", pub)
            o = cache[m["id"]]
            if not o.get("es_oferta"):
                continue
            if o.get("vence") and datetime.fromisoformat(o["vence"]) < ahora:
                continue
            ofertas.append({
                "id": m["id"],
                **{k: o.get(k) for k in ("tipo", "titulo", "descuento_pct", "precio", "dias", "horario", "vence", "antojo", "comidas")},
                "texto": (m.get("caption") or "")[:600],
                "publicado": pub.astimezone(CL).isoformat(),
                "post": m.get("permalink"),
                "imagen": m.get("thumbnail_url") if m.get("media_type") == "VIDEO" else m.get("media_url"),
                "local": {
                    "instagram": usuario,
                    "nombre": fila.get("nombre") or perfil.get("name") or usuario,
                    "foto": perfil.get("profile_picture_url"),
                    "comuna": fila.get("comuna"),
                    "direccion": fila.get("direccion"),
                    "lat": float(fila["lat"]) if fila.get("lat") else None,
                    "lng": float(fila["lng"]) if fila.get("lng") else None,
                    "antojo": fila.get("antojo") or None,
                    "mantel": fila.get("mantel") or None,
                },
            })
        time.sleep(1)

    # El caché guarda solo los posts que siguen en la ventana de lectura.
    cache = {k: v for k, v in cache.items() if k in vistos}
    CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1))
    ofertas.sort(key=lambda o: o["publicado"], reverse=True)
    SALIDA.write_text(json.dumps({
        "actualizado": ahora.isoformat(),
        "fuente": "Instagram (cuentas de empresa públicas, vía API oficial de Meta)",
        "posts_leidos": leidos,
        "ofertas": ofertas,
        "errores": errores,
    }, ensure_ascii=False, indent=1))
    print(f"Listo: {leidos} posts leídos, {len(ofertas)} ofertas vigentes, {len(errores)} cuentas con error.")


if __name__ == "__main__":
    main()
