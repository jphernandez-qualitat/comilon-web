"""Textos de ejemplo escritos para probar el extractor (no son posts reales)."""
from datetime import datetime
from extract import reglas, CL

pub = datetime(2026, 12, 21, 11, 0, tzinfo=CL)  # lunes
casos = [
    ("🍕 ¡2x1 en pizzas medianas todos los martes! Solo en el local. Av. O'Higgins 650", True, "2x1", [2]),
    ("Menú del día $5.990: cazuela de vacuno + postre + jugo. De lunes a viernes de 12:30 a 15:30 hrs", True, "menú del día", [1,2,3,4,5]),
    ("HAPPY HOUR 🍻 schop a $2.500 de 18 a 21 hrs. ¡Te esperamos!", True, "happy hour", []),
    ("Solo hoy 30% de descuento en todos nuestros rolls 🍣", True, "descuento", []),
    ("Así quedó nuestro nuevo lomo saltado 😍 ¿Quién se anima?", False, None, []),
    ("Hoy abrimos de 9 a 20 hrs. ¡Feliz domingo!", False, None, []),
    ("Promo brunch para dos $14.990 este fin de semana ☕🥐", True, "precio especial", [5,6,7]),
    ("Café + medialuna a 3 lucas hasta el 31 de diciembre", True, None, []),
]
ok = 0
for txt, es, tipo, dias in casos:
    r = reglas(txt, pub)
    bien = r["es_oferta"] == es and (tipo is None or r["tipo"] == tipo) and (not dias or r["dias"] == dias)
    ok += bien
    print("✔" if bien else "✖", txt[:45].ljust(45), "|", r["titulo"], "|", r["tipo"], r["dias"], r["horario"], r["vence"][:10], r["antojo"], r["comidas"])
print(f"{ok}/{len(casos)}")
