<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/scalar_logo_white.png">
    <img src="assets/scalar_logo.png" alt="SCALAR" width="420">
  </picture>
</p>

# SCALAR MODUL – community modules

Calculation sheets (MODUL) for **SCALAR**, the scientific calculator firmware for the ClockworkPi PicoCalc, created and shared by the community.

**New to SCALAR?** Get it on itch.io: [scalarcalc.itch.io/scalar](https://scalarcalc.itch.io/scalar)

## Get modules

- **On the calculator (Wi-Fi):** turn Wi-Fi on (`WIFI ON`) and open `COMMUNITY` (or FILE → GITHUB). The list shows the sheets in the calculator's language; SPACE marks a sheet, A marks the missing ones, and ENTER downloads them, checking the size and SHA-256 of every file.
- **SCALAR MODUL Studio** (Windows/Linux): *Tools → Community modules*. Pick the sheets, then *Send to SCALAR* (Wi-Fi, FTP) or *Download*.
- **By hand:** copy `modules/<lang>/*.scalar` and the pictures they use (`img/`) to `/scalar/modules/` on the SD card.

`modules/en/` holds the English sheets and `modules/es/` the Spanish ones. `index.json` lists every sheet with its checksum.

The English sheets and pictures have English file names. When the calculator downloads a renamed sheet, it deletes the copy with the old Spanish name, but only if that copy has not been changed.

## SCALAR MODUL Studio

A free editor for MODUL sheets: live checking, a preview that uses the calculator's own engine, test calculations, picture conversion and upload over Wi-Fi.

- Windows: [releases/SCALAR_MODUL_Studio_1.0_Windows.zip](releases/SCALAR_MODUL_Studio_1.0_Windows.zip)
- Linux x64: [releases/SCALAR_MODUL_Studio_1.0_Linux_x64.tar.gz](releases/SCALAR_MODUL_Studio_1.0_Linux_x64.tar.gz)
- Source code: [tools/studio/](tools/studio/)

## Contribute

See [CONTRIBUTING.md](CONTRIBUTING.md).

---

# SCALAR MODUL – módulos de la comunidad

Hojas de cálculo MODUL para **SCALAR**, el firmware de calculadora científica para la ClockworkPi PicoCalc, creadas y compartidas por la comunidad.

**¿No conoces SCALAR?** Consíguelo en itch.io: [scalarcalc.itch.io/scalar](https://scalarcalc.itch.io/scalar)

## Descargar módulos

- **En la calculadora (Wi-Fi):** activa el Wi-Fi (`WIFI ON`) y abre `COMUNIDAD` (o FILE → GITHUB). La lista muestra las hojas en el idioma de la calculadora. ESPACIO marca una hoja, A marca las que faltan y ENTER las descarga, comprobando el tamaño y el SHA-256 de cada archivo.
- **SCALAR MODUL Studio** (Windows/Linux): *Herramientas → Módulos de la comunidad*. Elige las hojas y pulsa *Enviar a la SCALAR* (Wi-Fi, FTP) o *Descargar*.
- **A mano:** copia `modules/<idioma>/*.scalar` y las imágenes que usan (`img/`) en `/scalar/modules/` de la tarjeta SD.

`modules/es/` contiene las hojas en español y `modules/en/` las hojas en inglés. `index.json` enumera todas las hojas con su suma de comprobación.

Las hojas en inglés y sus imágenes tienen nombres de archivo en inglés. Cuando la calculadora descarga una hoja renombrada, borra la copia con el nombre antiguo en español, pero solo si esa copia no se ha modificado.

## SCALAR MODUL Studio

Editor gratuito de hojas MODUL: comprobación mientras escribes, vista previa con el mismo motor de la calculadora, cálculo de prueba, conversión de imágenes y envío por Wi-Fi.

- Windows: [releases/SCALAR_MODUL_Studio_1.0_Windows.zip](releases/SCALAR_MODUL_Studio_1.0_Windows.zip)
- Linux x64: [releases/SCALAR_MODUL_Studio_1.0_Linux_x64.tar.gz](releases/SCALAR_MODUL_Studio_1.0_Linux_x64.tar.gz)
- Código fuente: [tools/studio/](tools/studio/)

## Contribuir

Consulta [CONTRIBUTING.md](CONTRIBUTING.md).

---

<p align="center">
  <a href="https://www.paypal.me/scalarsoft">
    <img src="https://img.shields.io/badge/Donate%20%2F%20Donar-PayPal-0070ba?logo=paypal&logoColor=white&style=for-the-badge" alt="Donate with PayPal / Donar con PayPal">
  </a>
</p>

<p align="center">
  Support SCALAR with PayPal: choose <i>Friends and family</i> (scalarcalc@gmail.com)<br>
  Apoya SCALAR con PayPal: elige <i>Amigos y familiares</i> (scalarcalc@gmail.com)
</p>
