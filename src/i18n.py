import json
import locale
import os
import sys
from pathlib import Path
from typing import Dict

if getattr(sys, "frozen", False):
    _APP_ROOT = Path(sys.executable).resolve().parent
else:
    _APP_ROOT = Path(__file__).resolve().parent.parent

CONFIG_PATH = _APP_ROOT / "data" / "config.json"

# Categorías canónicas almacenadas en SQLite (no modificar para mantener compatibilidad con beatrice.db)
CANONICAL_CATEGORIES = [
    "Todas",
    "Anime / Video",
    "Subtítulos",
    "Música / Audio",
    "E-books / Docs",
    "ISOs / Software",
    "Imágenes",
    "Comprimidos",
    "Varios",
]

TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "es": {
        "window_title": "Beatrice — Custodia de Archivos (400 años de registro, supongo)",
        "header_title": "Beatrice — Biblioteca Prohibida",
        "header_subtitle": "«Ningún archivo escapa a mis registros en estos 400 años, supongo.»",
        "lang_label": "Idioma:",
        "connected_drive": "Disco conectado:",
        "btn_refresh_tip": "Actualizar discos conectados",
        "btn_scan": "Indexar Disco",
        "btn_folder": "Carpeta...",
        "btn_cancel": "Cancelar",
        "chk_video_only": "Solo videos (prioriza carpeta Videos/)",
        "lbl_search": "Buscar:",
        "lbl_drive": "Disco:",
        "lbl_category": "Categoría:",
        "btn_clear": "Limpiar",
        "btn_duplicates": "Duplicados",
        "col_drive": "Disco",
        "col_filename": "Archivo",
        "col_category": "Categoría",
        "col_size": "Tamaño",
        "col_mtime": "Modificado",
        "col_rel_path": "Ruta en el disco",
        "ctx_copy_path": "Copiar ruta completa",
        "ctx_copy_name": "Copiar nombre de archivo",
        "ctx_open_folder": "Abrir carpeta (si el disco está montado)",
        "lbl_show": "Mostrar:",
        "limit_all": "Todos",
        "status_ready": "Listo. Esperando órdenes, supongo.",
        "no_external_drives": "Ningún disco externo montado",
        "all_drives": "Todos los discos",
        "files_unit": "archivos",
        "drives_unit": "discos",
        "catalog_stats": "Catálogo total: {drives} discos | {files} archivos | {size}",
        "warn_no_drives_title": "Sin discos",
        "warn_no_drives_msg": "No detecté ningún disco externo montado. Conecta uno o usa 'Carpeta...'.",
        "dlg_select_folder": "Selecciona la carpeta a indexar",
        "status_scanning_start": "Indexando '{label}' desde {root}...",
        "status_scanning_prog": "Indexando '{label}': {count} archivos... ({rel})",
        "status_cancelling": "Cancelando escaneo...",
        "status_scan_cancelled": "Escaneo de '{label}' cancelado.",
        "status_scan_done": "Listo: '{label}' sincronizado — {count} archivos (+{added} nuevos, ~{updated} actualizados, -{deleted} eliminados, errores: {errors}).",
        "status_scan_error": "Error durante el escaneo.",
        "err_scan_title": "Error de escaneo",
        "status_results": "Resultados mostrados: {count}{suffix}",
        "status_limit_suffix": " (límite activo: {limit})",
        "status_copied": "Copiado: {text}",
        "info_unmounted_title": "Disco desconectado",
        "info_unmounted_msg": "El disco '{drive}' no está montado en este momento.\n\nRuta registrada:\n{path}",
        # Categorías visibles
        "cat_Todas": "Todas",
        "cat_Anime / Video": "Anime / Video",
        "cat_Subtítulos": "Subtítulos",
        "cat_Música / Audio": "Música / Audio",
        "cat_E-books / Docs": "E-books / Docs",
        "cat_ISOs / Software": "ISOs / Software",
        "cat_Imágenes": "Imágenes",
        "cat_Comprimidos": "Comprimidos",
        "cat_Varios": "Varios",
        # Ventana de duplicados
        "dup_window_title": "Beatrice — Detector de Duplicados en la Biblioteca",
        "dup_criteria": "Criterio:",
        "dup_mode_safe": "Nombre y tamaño exacto (Seguro)",
        "dup_mode_size": "Solo tamaño exacto (Detecta renombrados)",
        "dup_btn_refresh": "Actualizar",
        "dup_col_group": "Grupo",
        "dup_summary": "Grupos: {groups} | Copias sobrantes: {extra} | Espacio recuperable: {size}",
        "dup_status_hint": "Clic derecho sobre una fila para abrir carpeta o eliminar copia.",
        "dup_status_done": "Análisis completado: {count} archivos involucrados en duplicados.",
        "dup_ctx_delete": "Eliminar copia del disco y del índice...",
        "dup_unmounted_msg": "Conecta el disco '{drive}' para abrir esta carpeta.\n\nRuta: {path}",
        "dup_del_unavailable_title": "Disco no disponible",
        "dup_del_unavailable_msg": "El disco '{drive}' no está montado o el archivo ya no existe en:\n{path}",
        "dup_del_confirm_title": "Confirmar eliminación",
        "dup_del_confirm_msg": (
            "¿Eliminar permanentemente esta copia?\n\n"
            "Disco: {drive}\n"
            "Archivo: {filename}\n"
            "Tamaño: {size}\n"
            "Ruta: {path}"
        ),
        "dup_status_deleted": "Eliminado: {filename}",
        "dup_err_delete_title": "Error al eliminar",
    },
    "en": {
        "window_title": "Beatrice — Forbidden Archive Custodian (400 years of records, I suppose)",
        "header_title": "Beatrice — Forbidden Library",
        "header_subtitle": "«No file escapes my records in these 400 years, I suppose.»",
        "lang_label": "Language:",
        "connected_drive": "Connected drive:",
        "btn_refresh_tip": "Refresh connected drives",
        "btn_scan": "Index Drive",
        "btn_folder": "Folder...",
        "btn_cancel": "Cancel",
        "chk_video_only": "Videos only (prioritizes Videos/ folder)",
        "lbl_search": "Search:",
        "lbl_drive": "Drive:",
        "lbl_category": "Category:",
        "btn_clear": "Clear",
        "btn_duplicates": "Duplicates",
        "col_drive": "Drive",
        "col_filename": "File",
        "col_category": "Category",
        "col_size": "Size",
        "col_mtime": "Modified",
        "col_rel_path": "Path on drive",
        "ctx_copy_path": "Copy full path",
        "ctx_copy_name": "Copy filename",
        "ctx_open_folder": "Open folder (if drive is mounted)",
        "lbl_show": "Show:",
        "limit_all": "All",
        "status_ready": "Ready. Awaiting orders, I suppose.",
        "no_external_drives": "No external drives mounted",
        "all_drives": "All drives",
        "files_unit": "files",
        "drives_unit": "drives",
        "catalog_stats": "Total catalog: {drives} drives | {files} files | {size}",
        "warn_no_drives_title": "No drives",
        "warn_no_drives_msg": "No external drives detected. Connect one or use 'Folder...'.",
        "dlg_select_folder": "Select folder to index",
        "status_scanning_start": "Indexing '{label}' from {root}...",
        "status_scanning_prog": "Indexing '{label}': {count} files... ({rel})",
        "status_cancelling": "Cancelling scan...",
        "status_scan_cancelled": "Scan of '{label}' cancelled.",
        "status_scan_done": "Done: '{label}' synced — {count} files (+{added} new, ~{updated} updated, -{deleted} removed, errors: {errors}).",
        "status_scan_error": "Error during scan.",
        "err_scan_title": "Scan error",
        "status_results": "Results shown: {count}{suffix}",
        "status_limit_suffix": " (active limit: {limit})",
        "status_copied": "Copied: {text}",
        "info_unmounted_title": "Drive disconnected",
        "info_unmounted_msg": "Drive '{drive}' is not mounted right now.\n\nRecorded path:\n{path}",
        # Visible categories
        "cat_Todas": "All",
        "cat_Anime / Video": "Anime / Video",
        "cat_Subtítulos": "Subtitles",
        "cat_Música / Audio": "Music / Audio",
        "cat_E-books / Docs": "E-books / Docs",
        "cat_ISOs / Software": "ISOs / Software",
        "cat_Imágenes": "Images",
        "cat_Comprimidos": "Archives",
        "cat_Varios": "Misc / Other",
        # Duplicates window
        "dup_window_title": "Beatrice — Library Duplicate Finder",
        "dup_criteria": "Criteria:",
        "dup_mode_safe": "Exact name & size (Safe)",
        "dup_mode_size": "Exact size only (Detects renamed copies)",
        "dup_btn_refresh": "Refresh",
        "dup_col_group": "Group",
        "dup_summary": "Groups: {groups} | Extra copies: {extra} | Recoverable space: {size}",
        "dup_status_hint": "Right-click a row to open its folder or delete a duplicate copy.",
        "dup_status_done": "Analysis complete: {count} files involved in duplicates.",
        "dup_ctx_delete": "Delete copy from drive and index...",
        "dup_unmounted_msg": "Connect drive '{drive}' to open this folder.\n\nPath: {path}",
        "dup_del_unavailable_title": "Drive unavailable",
        "dup_del_unavailable_msg": "Drive '{drive}' is not mounted or the file no longer exists at:\n{path}",
        "dup_del_confirm_title": "Confirm deletion",
        "dup_del_confirm_msg": (
            "Permanently delete this copy?\n\n"
            "Drive: {drive}\n"
            "File: {filename}\n"
            "Size: {size}\n"
            "Path: {path}"
        ),
        "dup_status_deleted": "Deleted: {filename}",
        "dup_err_delete_title": "Deletion error",
    },
}


def detect_system_language() -> str:
    env_lang = os.environ.get("LANG", "") or os.environ.get("LC_ALL", "")
    if env_lang.lower().startswith("es"):
        return "es"
    try:
        sys_loc = locale.getlocale()[0] or ""
        if sys_loc.lower().startswith("es"):
            return "es"
    except Exception:
        pass
    return "en"


def load_language() -> str:
    if CONFIG_PATH.exists():
        try:
            data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            lang = data.get("language", "").lower()
            if lang in TRANSLATIONS:
                return lang
        except Exception:
            pass
    return detect_system_language()


def save_language(lang: str) -> None:
    if lang not in TRANSLATIONS:
        return
    try:
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        CONFIG_PATH.write_text(json.dumps({"language": lang}, indent=2), encoding="utf-8")
    except Exception:
        pass


class I18N:
    def __init__(self, lang: str = ""):
        self.lang = lang if lang in TRANSLATIONS else load_language()

    def set_language(self, lang: str) -> None:
        if lang in TRANSLATIONS:
            self.lang = lang
            save_language(lang)

    def t(self, key: str, **kwargs) -> str:
        table = TRANSLATIONS.get(self.lang, TRANSLATIONS["en"])
        text = table.get(key, TRANSLATIONS["en"].get(key, key))
        return text.format(**kwargs) if kwargs else text

    def cat_label(self, canonical_cat: str) -> str:
        return self.t(f"cat_{canonical_cat}")
