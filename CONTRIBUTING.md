# Contributing a module / Contribuir con un módulo

1. Write the sheet with **SCALAR MODUL Studio**; the check panel must say *Sheet OK*.
2. Add two header lines with your name and version (the calculator ignores them):
   ```
   #AUTHOR: your name or GitHub user
   #VERSION: 1
   ```
3. Put the file in `modules/es/` or `modules/en/` (lower case name, no spaces, ending in `.scalar`), and its 4-bit BMP pictures in `modules/<lang>/img/`. Picture names must not clash with existing ones.
4. Run `python tools/build_index.py` and commit the updated `index.json`.
5. Open a pull request. The automatic check runs every sheet with the calculator's own engine.

Rules: one topic per sheet, results with units, values checked against a reference, no copyrighted pictures. Sheets are published under the licence of this repository.

---

1. Escriba la hoja con **SCALAR MODUL Studio**; el panel de comprobación debe decir *Hoja correcta*.
2. Añada `#AUTHOR:` y `#VERSION:` en la cabecera (la calculadora las ignora).
3. Archivo en `modules/es/` o `modules/en/` (minúsculas, sin espacios, `.scalar`); figuras BMP de 4 bits en `modules/<idioma>/img/` sin repetir nombres.
4. Ejecute `python tools/build_index.py` y suba el `index.json` actualizado.
5. Abra una pull request: la comprobación automática ejecuta cada hoja con el motor de la calculadora.
