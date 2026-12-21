# Lector de ofertas de Instagram

Cada 3 horas (9:17 a 21:17, hora de Chile) GitHub corre `leer.py`:

1. Para cada local de `locales.csv`, pide sus últimos 12 posts a la API oficial de Meta
   (Business Discovery), desde la cuenta de empresa @comilon.cl. Solo sirve para cuentas
   de empresa o creador.
2. Cada post de los últimos 7 días pasa por `extract.py`, que decide si es oferta y saca
   título, precio o descuento, días, horario, vencimiento, antojo y comidas.
   Con `ANTHROPIC_API_KEY` lo lee una IA; sin ella, reglas.
3. Las ofertas vigentes quedan en `ofertas.json` → https://comilon.cl/ofertas.json

Secretos del repositorio: `META_TOKEN`, `IG_USER_ID` y, opcional, `ANTHROPIC_API_KEY`.

Agregar un local: una fila en `locales.csv` con su usuario de Instagram, nombre, comuna,
dirección, coordenadas, antojo y mantel (corto/medio/largo).

`prueba_extractor.py` prueba el extractor con textos de ejemplo.
