**Español** | [English](README_EN.md)

# Beatrice — Biblioteca Prohibida

> *«Ningún archivo escapa a mis registros en estos 400 años, supongo.»*

Indexador y buscador local de archivos multimedia y discos externos con interfaz gráfica, respaldo en **SQLite (FTS5)** y detección automática de unidades montadas en **Linux** y **Windows**.

---

## Características principales

* **Indexación rápida por disco o carpeta:** Escanea unidades externas completas o directorios específicos, con filtro opcional para priorizar archivos de video (`Videos/`).
- **Sincronización diferencial inteligente:** Re-escanear una unidad o subcarpeta ya registrada inserta solo archivos nuevos, actualiza los modificados y purga registros huérfanos eliminados del disco, conservando intacto el catálogo previo si cancelas el proceso.
* **Búsqueda instantánea sin conexión:** Localiza archivos por nombre, disco registrado o categoría sin necesidad de tener la unidad externa conectada en ese momento.
* **Detección de duplicados:** Identifica archivos repetidos a lo largo de toda tu colección de discos registrados y calcula el espacio recuperable.
* **Apertura directa en el explorador:** Doble clic sobre cualquier resultado abre su ruta directamente en el gestor de archivos del sistema (`xdg-open` en Linux, Explorador de archivos en Windows).
* **Base de datos portable:** Almacena todo el catálogo en un único archivo local `data/beatrice.db` con soporte completo para caracteres Unicode (Kanji, Kana, acentos y símbolos) sin mover ni modificar un solo archivo de tus discos.
* **Interfaz bilingüe (Español / Inglés):** Detecta automáticamente el idioma del sistema operativo en el primer arranque y permite cambiar en caliente (`ES` / `EN`) desde la barra superior.

---

## Capturas de pantalla

### Catálogo multi-disco en Linux
![Interfaz principal en Linux](assets/screenshots/Beako_relacion_de_videos.png)

### Detector de archivos duplicados
![Detector de duplicados](assets/screenshots/Beako_duplicados.png)

### Versión portable en Windows 10 / 11
![Ejecución nativa en Windows](assets/screenshots/Beako_Windows_10.png)

---

## Instalación y ejecución

### Opción A: Windows 10 / 11 (Ejecutable portable — sin instalar Python)

1. Descarga **`Beatrice-Windows-x64.zip`** desde la sección **[Releases](https://github.com/alphaser/beatrice/releases)** de este repositorio.
2. Extrae el contenido en una carpeta local con permisos de escritura (por ejemplo, `C:\Beatrice\`).
3. Ejecuta **`Beatrice.exe`**.
   * *Nota:* Si Windows SmartScreen muestra una advertencia por tratarse de un ejecutable independiente sin firma comercial, haz clic en **Más información → Ejecutar de todas formas**.

### Opción B: Linux (Debian / Ubuntu / Mint)

1. Clona el repositorio y entra a la carpeta del proyecto:

       git clone https://github.com/alphaser/beatrice.git
       cd beatrice

2. Asegúrate de tener Python 3 con soporte gráfico (`python3-tk` en sistemas basados en Debian/Ubuntu):

       sudo apt install python3-tk

3. Inicia la aplicación:

       python3 main.py

---

## Estructura del proyecto

    beatrice/
    ├── main.py              # Punto de entrada de la aplicación
    ├── build_windows.bat    # Script de compilación con PyInstaller para Windows
    ├── assets/              # Iconos, recursos gráficos y capturas de pantalla
    ├── src/                 # Código fuente modular (interfaz, escáner, base de datos SQLite e i18n)
    ├── README.md            # Documentación en español
    ├── README_EN.md         # Documentación en inglés
    └── data/
        ├── beatrice.db      # Base de datos SQLite generada automáticamente en el primer arranque
        └── config.json      # Preferencia de idioma guardada

---

## Historial de cambios (Changelog)

### v1.2.0 (2026-12-14)
- **Sincronización diferencial y purga de huérfanos:** Al re-escanear una unidad o subcarpeta ya registrada (`sync_drive_files`), inserta únicamente archivos nuevos, actualiza los modificados (tamaño/`mtime`) y elimina los registros que ya no existen en disco.
- **Integridad del índice FTS5 y cancelación segura:** Añadido el trigger `AFTER UPDATE` (`files_au`) en SQLite FTS5 y preservación intacta del catálogo previo si se cancela el escaneo antes de finalizar.

### v1.1.0 (2026-12-10)
* **Interfaz bilingüe (Español / Inglés):** Nuevo módulo `src/i18n.py` con detección automática del idioma del sistema, guardado de preferencia (`data/config.json`) y cambio instantáneo `ES` / `EN` sin reiniciar.
* **Corrección en Linux:** Corregida la apertura de carpetas mediante `xdg-open` al hacer doble clic o usar el menú contextual.

### v1.0.0 (2026-12-10)
* **Soporte multiplataforma completo:** Detección nativa de puntos de montaje en Linux (`/media`, `/mnt`) y unidades lógicas en Windows (`D:\`, `E:\`, etc.).
* **Empaquetado portable para Windows (64-bit):** Compilación independiente mediante PyInstaller (`Beatrice.exe`) validada en entorno limpio de Windows 10 sin dependencias externas.
* **Catalogación y búsqueda Unicode:** Soporte completo para nombres de archivo en japonés (Kanji, Hiragana, Katakana) y caracteres especiales.

---

## Reporte de errores y sugerencias

Si encuentras algún fallo, comportamiento inesperado o tienes ideas para mejorar **Beatrice**, puedes abrir un ticket en la sección **[Issues](https://github.com/alphaser/beatrice/issues)** de este repositorio:

1. **Para reportar un error:** Indica tu sistema operativo (por ejemplo, Debian Sid, Ubuntu 24.04 o Windows 10/11), la versión de Beatrice utilizada y los pasos para reproducir el problema.
2. **Para solicitar una nueva característica:** Describe la función propuesta y el caso de uso en el que te resultaría útil.

---

## Licencia

Distribuido bajo la **Licencia MIT**. Eres libre de usar, copiar, modificar, fusionar, publicar y distribuir este software siempre que se mantenga el aviso de derechos de autor y este permiso en todas las copias o partes sustanciales del software.
