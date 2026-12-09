# SCALAR MODUL Studio

Editor gratuito para crear hojas de cálculo **MODUL** de SCALAR en Windows y Linux.
*Free editor to create SCALAR **MODUL** calculation sheets on Windows and Linux (English below).*

## Qué hace

- **Vista previa idéntica a la calculadora.** La pantalla de la derecha usa el mismo motor de hojas que el firmware de SCALAR (`src/sheet.c`, compilado como biblioteca), con la misma letra de 6×12 y las mismas figuras. Se puede navegar y calcular con el teclado como en la PicoCalc: ↑ ↓, Tab, Enter, F5, RePág/AvPág.
- **Comprobación al escribir.** Errores con su número de línea (clic para ir a ella), cálculo de prueba con los valores iniciales, y uso de los límites de la calculadora (12 KB, 120 elementos, 16 campos, 4 imágenes).
- **Menú Insertar** con cada orden del formato y una **referencia** (Ayuda).
- **Convertir imagen a BMP de 16 colores** (PNG/JPG → BMP de 4 bits de hasta 304 px, el que lee SCALAR). Necesita Pillow.
- **Enviar a la SCALAR por Wi-Fi**: sube la hoja y sus figuras por FTP a `/scalar/modules/` (en la SCALAR: WIFI ON y FTP; usuario y contraseña los de su configuración FTP).
- **Exportar paquete ZIP** con la hoja y sus figuras, para compartirla.
- **Comprobar una carpeta** entera de hojas. También sin ventana: `python modul_studio.py --check hojas/*.scalar` (código de salida 1 si hay problemas).
- Interfaz en español o inglés; textos del motor (avisos, pie) en el idioma de la hoja.

Las líneas `CAS` se resuelven en la PicoCalc; si tiene `sympy` instalado, la vista previa también las calcula.

## Uso

- **Windows:** `SCALAR_MODUL_Studio.exe` (no necesita instalar nada).
- **Desde el código (Windows o Linux):** Python 3.8 o posterior con Tk (`sudo apt install python3-tk` en Debian/Ubuntu) y `python3 modul_studio.py [hoja.scalar]`. Pillow es opcional (`pip install pillow`).

## Compilar

- Biblioteca del motor: `sh build_lib.sh` (Linux) o `sh build_lib.sh win` (DLL con mingw-w64).
- Ejecutable: `build_exe.ps1` (Windows) o `build_linux.sh` (Linux), con PyInstaller.

---

## English

- **Preview identical to the calculator**: it runs the firmware's own sheet engine, font and pictures. Click the screen and use ↑ ↓, Tab, Enter, F5, PgUp/PgDn as on the PicoCalc.
- **Live check**: errors with line numbers, a test calculation with the initial values, and the calculator's limits (12 KB, 120 items, 16 fields, 4 pictures).
- **Insert** menu for every command and a **command reference** (Help).
- **Convert a picture** to the 16-colour 4-bit BMP SCALAR reads (needs Pillow).
- **Send to SCALAR over Wi-Fi** (FTP to `/scalar/modules/`), **export a ZIP package**, **check a whole folder**, or `--check` from the command line.
- Windows: run `SCALAR_MODUL_Studio.exe`. From source: Python 3.8+ with Tk, `python3 modul_studio.py`.
