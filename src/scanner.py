import os
import json
import shutil
import subprocess
import threading
from pathlib import Path
from typing import List, Dict, Any, Optional, Callable, Set
from src.db import BeatriceDB

VIDEO_EXTENSIONS: Set[str] = {
    ".mkv", ".mp4", ".avi", ".webm", ".mov", ".wmv", ".flv", ".m4v", ".ts", ".vob", ".mpg", ".mpeg", ".ogm"
}

CATEGORY_MAP = {
    # Anime / Video
    ".mkv": "Anime / Video",
    ".mp4": "Anime / Video",
    ".avi": "Anime / Video",
    ".webm": "Anime / Video",
    ".mov": "Anime / Video",
    ".wmv": "Anime / Video",
    ".flv": "Anime / Video",
    ".m4v": "Anime / Video",
    ".ts": "Anime / Video",
    ".vob": "Anime / Video",
    ".mpg": "Anime / Video",
    ".mpeg": "Anime / Video",
    ".ogm": "Anime / Video",
    # Subtítulos
    ".ass": "Subtítulos",
    ".ssa": "Subtítulos",
    ".srt": "Subtítulos",
    ".sub": "Subtítulos",
    ".vtt": "Subtítulos",
    # Música / Audio
    ".flac": "Música / Audio",
    ".mp3": "Música / Audio",
    ".aac": "Música / Audio",
    ".ogg": "Música / Audio",
    ".opus": "Música / Audio",
    ".wav": "Música / Audio",
    ".m4a": "Música / Audio",
    ".wma": "Música / Audio",
    ".ape": "Música / Audio",
    # E-books / Documentos
    ".pdf": "E-books / Docs",
    ".epub": "E-books / Docs",
    ".mobi": "E-books / Docs",
    ".azw3": "E-books / Docs",
    ".djvu": "E-books / Docs",
    ".cbz": "E-books / Docs",
    ".cbr": "E-books / Docs",
    ".txt": "E-books / Docs",
    ".md": "E-books / Docs",
    ".doc": "E-books / Docs",
    ".docx": "E-books / Docs",
    ".xlsx": "E-books / Docs",
    ".csv": "E-books / Docs",
    # ISOs / Software / Instaladores
    ".iso": "ISOs / Software",
    ".img": "ISOs / Software",
    ".bin": "ISOs / Software",
    ".cue": "ISOs / Software",
    ".deb": "ISOs / Software",
    ".exe": "ISOs / Software",
    ".msi": "ISOs / Software",
    ".appimage": "ISOs / Software",
    ".sh": "ISOs / Software",
    ".py": "ISOs / Software",
    # Imágenes
    ".jpg": "Imágenes",
    ".jpeg": "Imágenes",
    ".png": "Imágenes",
    ".webp": "Imágenes",
    ".gif": "Imágenes",
    ".bmp": "Imágenes",
    ".svg": "Imágenes",
    # Comprimidos
    ".zip": "Comprimidos",
    ".rar": "Comprimidos",
    ".7z": "Comprimidos",
    ".tar": "Comprimidos",
    ".gz": "Comprimidos",
    ".xz": "Comprimidos",
    ".zst": "Comprimidos",
}

IGNORED_DIRS = {
    "$RECYCLE.BIN",
    "System Volume Information",
    ".Trash-1000",
    ".git",
    "__pycache__",
    "lost+found",
}

SYSTEM_MOUNTS = {"/", "/boot", "/boot/efi", "/home", "/var", "/usr", "/tmp", "/opt"}


def classify_extension(ext: str) -> str:
    return CATEGORY_MAP.get(ext.lower(), "Varios")


def _get_mounted_drives_windows(include_system: bool = False) -> List[Dict[str, Any]]:
    """
    Detecta unidades lógicas montadas en Windows usando Win32 API (ctypes) sin dependencias externas.
    """
    import ctypes

    drives: List[Dict[str, Any]] = []
    kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
    bitmask = kernel32.GetLogicalDrives()
    sys_drive = os.environ.get("SystemDrive", "C:").upper().rstrip("\\")

    # DRIVE_REMOVABLE = 2, DRIVE_FIXED = 3, DRIVE_REMOTE = 4, DRIVE_CDROM = 5, DRIVE_RAMDISK = 6
    drive_type_names = {
        2: "usb/extraible",
        3: "fijo/local",
        4: "red",
        5: "optico",
        6: "ramdisk",
    }

    for idx in range(26):
        if not (bitmask & (1 << idx)):
            continue
        letter = chr(ord("A") + idx)
        root = f"{letter}:\\"
        dtype = kernel32.GetDriveTypeW(ctypes.c_wchar_p(root))
        if dtype not in (2, 3, 4):
            continue

        if not include_system and f"{letter}:" == sys_drive:
            continue

        vol_name_buf = ctypes.create_unicode_buffer(261)
        fs_name_buf = ctypes.create_unicode_buffer(261)
        serial_num = ctypes.c_uint32(0)
        max_comp_len = ctypes.c_uint32(0)
        fs_flags = ctypes.c_uint32(0)

        ok = kernel32.GetVolumeInformationW(
            ctypes.c_wchar_p(root),
            vol_name_buf,
            len(vol_name_buf),
            ctypes.byref(serial_num),
            ctypes.byref(max_comp_len),
            ctypes.byref(fs_flags),
            fs_name_buf,
            len(fs_name_buf),
        )
        if not ok:
            continue

        try:
            usage = shutil.disk_usage(root)
            total_b, used_b = usage.total, usage.used
        except OSError:
            total_b, used_b = 0, 0

        label = vol_name_buf.value.strip() or f"DISCO_{letter}"
        fstype = fs_name_buf.value.strip().lower() or "desconocido"
        raw_serial = serial_num.value
        uuid = (
            f"{(raw_serial >> 16) & 0xFFFF:04X}-{raw_serial & 0xFFFF:04X}"
            if raw_serial
            else f"win:{letter}"
        )

        drives.append({
            "name": f"{letter}:",
            "label": label,
            "uuid": uuid,
            "mountpoint": root,
            "fstype": fstype,
            "tran": drive_type_names.get(dtype, "desconocido"),
            "total_bytes": total_b,
            "used_bytes": used_b,
        })

    return drives


def get_mounted_drives(include_system: bool = False) -> List[Dict[str, Any]]:
    """
    Detecta particiones físicas montadas en Linux (lsblk -J) o unidades en Windows (Win32 API).
    """
    if os.name == "nt":
        return _get_mounted_drives_windows(include_system=include_system)

    drives: List[Dict[str, Any]] = []
    try:
        cmd = ["lsblk", "-J", "-o", "NAME,LABEL,UUID,MOUNTPOINT,SIZE,FSTYPE,RM,TRAN"]
        res = subprocess.run(cmd, capture_output=True, text=True, check=True)
        data = json.loads(res.stdout)
    except Exception:
        return drives

    def _walk_devices(devices: List[Dict[str, Any]], parent_tran: Optional[str] = None) -> None:
        for dev in devices:
            tran = dev.get("tran") or parent_tran
            name = dev.get("name", "")
            fstype = (dev.get("fstype") or "").lower()
            mp = dev.get("mountpoint")
            if mp and not mp.startswith("["):
                if not name.startswith(("loop", "zram")) and fstype not in {"squashfs", "tmpfs", "overlay"}:
                    if include_system or mp not in SYSTEM_MOUNTS:
                        try:
                            usage = shutil.disk_usage(mp)
                            total_b, used_b = usage.total, usage.used
                        except OSError:
                            total_b, used_b = 0, 0

                        label = dev.get("label") or Path(mp).name or name or "SIN_ETIQUETA"
                        uuid = dev.get("uuid") or f"path:{mp}"
                        drives.append({
                            "name": name,
                            "label": label,
                            "uuid": uuid,
                            "mountpoint": mp,
                            "fstype": fstype,
                            "tran": tran or "desconocido",
                            "total_bytes": total_b,
                            "used_bytes": used_b,
                        })
            if "children" in dev:
                _walk_devices(dev["children"], tran)

    _walk_devices(data.get("blockdevices", []))
    return drives


def resolve_drive_for_path(target_path: Path) -> Dict[str, str]:
    """
    Si el usuario elige una subcarpeta (ej. /run/media/alphaser/KUMIKO/Videos),
    asocia el escaneo al disco físico padre (KUMIKO) y su punto de montaje raíz.
    """
    resolved = target_path.resolve()
    drives = get_mounted_drives(include_system=True)
    best_match = None
    best_len = -1

    for d in drives:
        mp = Path(d["mountpoint"]).resolve()
        if resolved == mp or mp in resolved.parents:
            if len(str(mp)) > best_len:
                best_match = d
                best_len = len(str(mp))

    if best_match:
        return {
            "mountpoint": str(Path(best_match["mountpoint"]).resolve()),
            "uuid": best_match["uuid"],
            "label": best_match["label"],
        }

    return {
        "mountpoint": str(resolved),
        "uuid": f"path:{resolved}",
        "label": resolved.name or "CARPETA",
    }


def scan_drive(
    db: BeatriceDB,
    scan_root: str,
    drive_mountpoint: str,
    uuid: str,
    label: str,
    video_only: bool = True,
    progress_callback: Optional[Callable[[int, str], None]] = None,
    cancel_event: Optional[threading.Event] = None,
    batch_size: int = 2000,
) -> Dict[str, Any]:
    """
    Escanea scan_root (puede ser todo el disco o solo una subcarpeta como Videos/)
    y guarda las rutas relativas respecto a drive_mountpoint.
    """
    scan_path = Path(scan_root).resolve()
    base_mount = Path(drive_mountpoint).resolve()

    if not scan_path.exists() or not scan_path.is_dir():
        raise FileNotFoundError(f"La ruta no existe o no está montada: {scan_root}")

    try:
        usage = shutil.disk_usage(base_mount)
        total_bytes, used_bytes = usage.total, usage.used
    except OSError:
        total_bytes, used_bytes = 0, 0

    drive_id = db.upsert_drive(uuid=uuid, label=label, total_bytes=total_bytes, used_bytes=used_bytes)

    scanned_records: List[tuple] = []
    total_indexed = 0
    errors = 0

    def _scandir_recursive(current_dir: Path) -> None:
        nonlocal total_indexed, errors
        if cancel_event and cancel_event.is_set():
            return

        try:
            entries = os.scandir(current_dir)
        except (PermissionError, OSError):
            errors += 1
            return

        with entries:
            for entry in entries:
                if cancel_event and cancel_event.is_set():
                    return

                try:
                    if entry.is_dir(follow_symlinks=False):
                        if entry.name in IGNORED_DIRS:
                            continue
                        _scandir_recursive(Path(entry.path))
                    elif entry.is_file(follow_symlinks=False):
                        filename = entry.name
                        ext = Path(filename).suffix.lower()

                        if video_only and ext not in VIDEO_EXTENSIONS:
                            continue

                        stat = entry.stat(follow_symlinks=False)
                        category = classify_extension(ext)
                        try:
                            rel_path = Path(entry.path).parent.relative_to(base_mount).as_posix()
                        except ValueError:
                            rel_path = Path(entry.path).parent.relative_to(scan_path).as_posix()

                        if rel_path == ".":
                            rel_path = "/"

                        scanned_records.append((
                            drive_id,
                            rel_path,
                            filename,
                            ext,
                            category,
                            stat.st_size,
                            stat.st_mtime,
                        ))
                        total_indexed += 1

                        if total_indexed % batch_size == 0 and progress_callback:
                            progress_callback(total_indexed, rel_path)
                except (PermissionError, OSError):
                    errors += 1

    _scandir_recursive(scan_path)

    cancelled = bool(cancel_event and cancel_event.is_set())
    added = updated = deleted = 0

    if not cancelled:
        try:
            rel_scope = scan_path.relative_to(base_mount).as_posix()
            scope_prefix = "" if rel_scope == "." else rel_scope
        except ValueError:
            scope_prefix = ""

        added, updated, deleted = db.sync_drive_files(
            drive_id=drive_id,
            scanned_records=scanned_records,
            scope_prefix=scope_prefix,
        )
        db.update_drive_stats(drive_id)

    if progress_callback:
        progress_callback(total_indexed, "Completado")

    return {
        "drive_id": drive_id,
        "label": label,
        "indexed": total_indexed,
        "added": added,
        "updated": updated,
        "deleted": deleted,
        "errors": errors,
        "cancelled": cancelled,
    }
