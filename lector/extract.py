"""Convierte el texto de un post de Instagram en una oferta ordenada.

Dos caminos:
- Con ANTHROPIC_API_KEY: una IA lee el post y devuelve la oferta (más preciso).
- Sin clave: reglas para los formatos típicos de locales chilenos.
"""
import json
import os
import re
import unicodedata
from datetime import datetime, timedelta, timezone

CL = timezone(timedelta(hours=-3))

DIAS = {
    "lunes": 1, "martes": 2, "miercoles": 3, "jueves": 4, "viernes": 5, "sabado": 6, "domingo": 7,
}

ANTOJOS = {
    "Café y pastelería": ["cafe", "capuccino", "cappuccino", "latte", "torta", "kuchen", "pasteleria", "brunch", "desayuno", "medialuna", "croissant", "once"],
    "Sushi": ["sushi", "roll", "handroll", "gyozas", "nikkei", "tabla de sushi"],
    "Pizza e italiana": ["pizza", "pasta", "lasagna", "ravioli", "italian", "fettuccine", "noquis", "ñoquis"],
    "Hamburguesa y completos": ["hamburguesa", "burger", "completo", "italiano", "churrasco", "barros", "sandwich", "sanguche", "chacarero", "lomito"],
    "Peruana": ["ceviche", "lomo saltado", "aji de gallina", "peruan", "causa", "anticucho", "chaufa"],
    "Asiática": ["wok", "ramen", "chino", "thai", "coreano", "arroz chaufa", "pad thai", "bao"],
    "Mexicana": ["taco", "burrito", "quesadilla", "nachos", "mexican", "fajita"],
    "Saludable": ["bowl", "ensalada", "vegano", "vegetariano", "poke", "fit", "saludable", "veggie"],
    "Picoteo y tragos": ["happy hour", "schop", "chop", "cerveza", "pisco sour", "mojito", "tragos", "coctel", "terremoto", "tabla para compartir", "papas fritas", "chorrillana"],
    "Comida casera": ["menu del dia", "menú del día", "almuerzo", "colacion", "cazuela", "porotos", "pastel de choclo", "charquican", "casero", "plato del dia"],
}


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def _precio(txt: str):
    """Precios en pesos: $5.990, 5990, $ 4.500, 3 lucas."""
    out = []
    for m in re.finditer(r"\$\s?(\d{1,3}(?:[.\s]\d{3})+|\d{3,6})", txt):
        v = int(re.sub(r"[.\s]", "", m.group(1)))
        if 500 <= v <= 200000:
            out.append(v)
    for m in re.finditer(r"(\d{1,3})\s?lucas?", txt):
        out.append(int(m.group(1)) * 1000)
    return out


def reglas(caption: str, publicado: datetime) -> dict:
    t = _norm(caption or "")
    oferta_tipo = None
    pct = None
    m = re.search(r"(\d{1,2})\s?%\s?(?:de\s)?(?:dcto|descuento|off|menos)", t) or re.search(r"(?:dcto|descuento)\s?(?:del?\s)?(\d{1,2})\s?%", t)
    if m:
        pct = int(m.group(1))
        oferta_tipo = "descuento"
    if re.search(r"\b2\s?x\s?1\b|\bdos por uno\b|\b3\s?x\s?2\b", t):
        oferta_tipo = "2x1" if re.search(r"2\s?x\s?1|dos por uno", t) else "3x2"
    if re.search(r"happy\s?hour", t):
        oferta_tipo = oferta_tipo or "happy hour"
    if re.search(r"menu del dia|plato del dia|menu ejecutivo|colacion|almuerzo del dia", t):
        oferta_tipo = oferta_tipo or "menú del día"
    precios = _precio(t)
    promo_palabras = re.search(r"\bpromo|oferta|descuento|precio especial|solo hoy|solo por hoy|imperdible|aprovecha|liquidacion|\bgratis\b", t)
    precio_rebajado = re.search(r"\ba\s?\$\s?\d|\ba\s?\d{1,3}\s?lucas|\bhasta el \d", t)
    if not oferta_tipo and precios and (promo_palabras or precio_rebajado):
        oferta_tipo = "precio especial"
    if not oferta_tipo and promo_palabras and re.search(r"\bgratis\b", t):
        oferta_tipo = "regalo"

    es_oferta = oferta_tipo is not None

    # Días y vigencia
    dias = sorted({n for d, n in DIAS.items() if re.search(rf"\b{d}(?:es)?\b", t)})
    if re.search(r"lunes a viernes", t):
        dias = [1, 2, 3, 4, 5]
    elif re.search(r"lunes a sabado", t):
        dias = [1, 2, 3, 4, 5, 6]
    elif re.search(r"todos los dias|toda la semana", t):
        dias = [1, 2, 3, 4, 5, 6, 7]
    pub = publicado.astimezone(CL)
    if re.search(r"solo hoy|solo por hoy|\bhoy\b", t) and not dias:
        vence = pub.replace(hour=23, minute=59)
    elif re.search(r"este fin de semana|finde", t):
        dias = dias or [5, 6, 7]
        vence = (pub + timedelta(days=(7 - pub.isoweekday()))).replace(hour=23, minute=59)
    elif re.search(r"esta semana", t):
        vence = (pub + timedelta(days=(7 - pub.isoweekday()))).replace(hour=23, minute=59)
    else:
        m = re.search(r"hasta el (\d{1,2})(?: de (\w+))?", t)
        meses = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
        vence = None
        if m:
            dia = int(m.group(1))
            mes = meses.index(m.group(2)) + 1 if m.group(2) in meses else pub.month
            año = pub.year + (1 if mes < pub.month else 0)
            try:
                vence = datetime(año, mes, dia, 23, 59, tzinfo=CL)
            except ValueError:
                vence = None
        if vence is None:
            # Sin fecha: si nombra días, dura una semana; si no, 2 días.
            vence = (pub + timedelta(days=7 if dias else 2)).replace(hour=23, minute=59)

    horario = None
    m = re.search(r"(?:de|desde las?)\s?(\d{1,2})(?::(\d{2}))?\s?(?:a|hasta las?|-)\s?(\d{1,2})(?::(\d{2}))?\s?(?:hrs|h|horas)?", t)
    if m:
        horario = f"{int(m.group(1)):02d}:{m.group(2) or '00'}-{int(m.group(3)):02d}:{m.group(4) or '00'}"

    # Antojo y momento
    puntos = {k: sum(1 for w in ws if _norm(w) in t) for k, ws in ANTOJOS.items()}
    antojo = max(puntos, key=puntos.get) if max(puntos.values()) > 0 else None
    comidas = []
    if re.search(r"desayuno|brunch|\bcafe\b|once\b", t) or antojo == "Café y pastelería":
        comidas.append("desayuno")
    if re.search(r"almuerzo|menu del dia|colacion|mediodia|plato del dia", t) or antojo == "Comida casera":
        comidas.append("almuerzo")
    if re.search(r"cena|noche|happy hour|after|tragos|schop", t) or antojo in ("Picoteo y tragos", "Sushi", "Pizza e italiana"):
        comidas.append("cena")
    if not comidas:
        comidas = ["almuerzo", "cena"]

    titulo = None
    if es_oferta:
        if oferta_tipo == "descuento" and pct:
            titulo = f"{pct}% de descuento"
        elif oferta_tipo in ("2x1", "3x2"):
            titulo = oferta_tipo
        elif oferta_tipo == "menú del día":
            titulo = "Menú del día" + (f" ${precios[0]:,}".replace(",", ".") if precios else "")
        elif oferta_tipo == "happy hour":
            titulo = "Happy hour"
        elif precios:
            titulo = f"Desde ${min(precios):,}".replace(",", ".")
        else:
            titulo = "Promoción"

    return {
        "es_oferta": es_oferta,
        "tipo": oferta_tipo,
        "titulo": titulo,
        "descuento_pct": pct,
        "precio": min(precios) if precios else None,
        "dias": dias,
        "horario": horario,
        "vence": vence.isoformat(),
        "antojo": antojo,
        "comidas": comidas,
        "metodo": "reglas",
    }


PROMPT = """Eres el lector de ofertas de Comilón, una app chilena que muestra ofertas de comida.
Recibes el texto de un post de Instagram de un local de comida, publicado el {fecha} (hora de Chile, {dia_semana}).
Decide si el post anuncia una oferta concreta para el cliente (descuento, 2x1, menú del día con precio, happy hour, precio especial, regalo con compra).
Un post que solo muestra un plato, un horario de atención o un saludo NO es oferta.
Responde SOLO un JSON con estas claves:
es_oferta (bool), tipo (descuento|2x1|3x2|menú del día|happy hour|precio especial|regalo|null),
titulo (máx 40 caracteres, en español de Chile, ej. "2x1 en pizzas medianas"),
descuento_pct (entero o null), precio (entero en pesos o null),
dias (lista 1=lunes..7=domingo en que aplica; [] si no lo dice),
horario ("HH:MM-HH:MM" o null), vence (fecha ISO 8601 con zona -03:00 en que termina; si no lo dice, estima: "hoy" = hoy 23:59, sin fecha = 2 días después),
antojo (uno de: {antojos}; o null), comidas (lista de: desayuno, almuerzo, cena).

Post:
\"\"\"{caption}\"\"\""""


def ia(caption: str, publicado: datetime) -> dict | None:
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return None
    import requests
    pub = publicado.astimezone(CL)
    dias_n = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
    body = {
        "model": os.environ.get("COMILON_MODELO", "claude-haiku-5-5"),
        "max_tokens": 400,
        "messages": [{"role": "user", "content": PROMPT.format(
            fecha=pub.strftime("%Y-%m-%d %H:%M"), dia_semana=dias_n[pub.weekday()],
            antojos=", ".join(ANTOJOS), caption=(caption or "")[:2000])}],
    }
    try:
        r = requests.post("https://api.anthropic.com/v1/messages", json=body, timeout=40, headers={
            "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
        r.raise_for_status()
        txt = r.json()["content"][0]["text"]
        j = json.loads(txt[txt.index("{"): txt.rindex("}") + 1])
        j["metodo"] = "ia"
        return j
    except Exception as e:  # si falla la IA, quedan las reglas
        print("IA no disponible:", e)
        return None


def leer_post(caption: str, publicado: datetime) -> dict:
    return ia(caption, publicado) or reglas(caption, publicado)
