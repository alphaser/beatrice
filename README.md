# Beatrice — Biblioteca Prohibida

> *«Ningún archivo escapa a mis registros en estos 400 años, supongo.»*

**Beatrice** es un indexador de discos externos y gestor de catálogos *offline* escrito en Python con interfaz gráfica en `Tkinter` / `ttk` y motor de búsqueda instantánea basado en **SQLite FTS5**, diseñado para GNU/Linux.

Permite catalogar colecciones distribuidas en múltiples discos duros externos (USB/SATA), realizar búsquedas en milisegundos sin tener las unidades conectadas y detectar archivos duplicados entre distintos discos o carpetas.

---

## Características principales

- **Identificación por UUID (`lsblk -J`):** Reconoce cada disco físico de forma inequívoca sin importar el orden o punto de montaje en `/run/media/` o `/media/`.
- **Búsqueda instantánea (`SQLite FTS5` + `WAL`):** Índice de texto completo con tokenización Unicode para filtrar decenas de miles de rutas y archivos en tiempo real.
- **Modo de indexación selectiva:** Prioriza carpetas de video (`Videos/`, `Anime/`) y filtra por extensión o categoría, evitando indexar archivos temporales o directorios del sistema.
- **Detector de duplicados cruzado:**
  - *Nombre y tamaño exacto:* Localiza copias idénticas repartidas entre distintos discos o carpetas.
  - *Solo tamaño exacto:* Detecta archivos duplicados que fueron renombrados.
  - Cálculo automático de espacio recuperable y eliminación segura (solo con el disco montado y doble confirmación).
- **Cero dependencias externas pesadas:** Utiliza únicamente la librería estándar de Python 3 (`sqlite3`, `tkinter`, `pathlib`, `threading`) y utilidades nativas de Linux (`lsblk`, `xdg-open`).

---

## Estructura del proyecto

```text
beatrice/
├── assets/
│   └── beatrice.png      # Avatar e ícono de la aplicación
├── data/                 # Base de datos SQLite local (ignorada por Git)
├── src/
│   ├── __init__.py
│   ├── db.py             # Esquema SQLite, modo WAL, triggers FTS5 y consultas de duplicados
│   ├── scanner.py        # Detección de discos con lsblk y recorrido rápido con os.scandir
│   └── gui.py            # Interfaz gráfica principal y ventana de duplicados
├── .gitignore
├── main.py               # Punto de entrada de la aplicación
└── README.md

```

---

## Requisitos e instalación en GNU/Linux (Debian / Ubuntu)

Asegúrate de tener instalados Python 3 y soporte para Tkinter:

    sudo apt install python3 python3-tk util-linux

Clona el repositorio y ejecútalo:

    git clone https://github.com/alphaser/beatrice.git
    cd beatrice
    python3 main.py

---

## Licencia

Proyecto desarrollado por **Rafael Chávez (`alphaser`)** bajo licencia MIT.
