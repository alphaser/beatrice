import os
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any, List

from src.db import BeatriceDB
from src.scanner import get_mounted_drives, scan_drive, resolve_drive_for_path

_BASE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
ASSETS_DIR = _BASE_DIR / "assets"


def open_in_os_file_manager(folder: Path) -> None:
    if os.name == "nt":
        os.startfile(str(folder))  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(folder)])
    else:
        open_in_os_file_manager(folder)
CATEGORIES = [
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


def format_size(size_bytes: int) -> str:
    if size_bytes <= 0:
        return "0 B"
    units = ["B", "KB", "MB", "GB", "TB"]
    idx = 0
    val = float(size_bytes)
    while val >= 1024 and idx < len(units) - 1:
        val /= 1024.0
        idx += 1
    return f"{val:.2f} {units[idx]}" if idx >= 2 else f"{val:.0f} {units[idx]}"


class BeatriceApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Beatrice — Custodia de Archivos (400 años de registro, supongo)")
        self.geometry("1280x740")
        self.minsize(980, 600)

        self.db = BeatriceDB()
        self.mounted_drives: List[Dict[str, Any]] = []
        self.indexed_drives: List[Dict[str, Any]] = []
        self.scan_thread: Optional[threading.Thread] = None
        self.cancel_event = threading.Event()
        self.search_after_id: Optional[str] = None
        self.avatar_img: Optional[tk.PhotoImage] = None

        self._setup_theme()
        self._build_ui()
        self.refresh_drives_lists()
        self.perform_search()

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _setup_theme(self) -> None:
        self.bg_main = "#181825"
        self.bg_panel = "#1e1e2e"
        self.bg_input = "#313244"
        self.fg_text = "#cdd6f4"
        self.fg_muted = "#a6adc8"
        self.accent = "#f9e2af"      # Dorado característico de Beako
        self.accent_alt = "#f38ba8"  # Rosa lazo

        self.configure(bg=self.bg_main)

        style = ttk.Style(self)
        style.theme_use("clam")

        style.configure("TFrame", background=self.bg_main)
        style.configure("Panel.TFrame", background=self.bg_panel)
        style.configure("TLabel", background=self.bg_main, foreground=self.fg_text, font=("Sans", 10))
        style.configure("Panel.TLabel", background=self.bg_panel, foreground=self.fg_text, font=("Sans", 10))
        style.configure("Title.TLabel", background=self.bg_panel, foreground=self.accent, font=("Sans", 15, "bold"))
        style.configure("Sub.TLabel", background=self.bg_panel, foreground=self.fg_muted, font=("Sans", 9, "italic"))

        style.configure(
            "TButton",
            background=self.bg_input,
            foreground=self.fg_text,
            borderwidth=0,
            padding=(12, 6),
            font=("Sans", 10, "bold"),
        )
        style.map("TButton", background=[("active", "#45475a")])

        style.configure(
            "Accent.TButton",
            background=self.accent,
            foreground="#11111b",
            padding=(14, 6),
            font=("Sans", 10, "bold"),
        )
        style.map("Accent.TButton", background=[("active", "#f5c2e7")])

        style.configure(
            "TEntry",
            fieldbackground=self.bg_input,
            foreground=self.fg_text,
            insertcolor=self.fg_text,
            borderwidth=0,
            padding=6,
        )
        style.configure(
            "TCombobox",
            fieldbackground=self.bg_input,
            background=self.bg_input,
            foreground=self.fg_text,
            arrowcolor=self.accent,
            borderwidth=0,
            padding=5,
        )
        style.map("TCombobox", fieldbackground=[("readonly", self.bg_input)])

        style.configure(
            "Treeview",
            background=self.bg_panel,
            foreground=self.fg_text,
            fieldbackground=self.bg_panel,
            rowheight=27,
            borderwidth=0,
            font=("Sans", 10),
        )
        style.configure(
            "Treeview.Heading",
            background=self.bg_input,
            foreground=self.accent,
            font=("Sans", 10, "bold"),
            borderwidth=0,
        )
        style.map("Treeview", background=[("selected", "#45475a")], foreground=[("selected", self.accent)])

        style.configure(
            "Horizontal.TProgressbar",
            troughcolor=self.bg_input,
            background=self.accent,
            borderwidth=0,
            thickness=8,
        )

    def _load_avatar(self, parent: ttk.Frame) -> None:
        png_path = ASSETS_DIR / "beatrice.png"
        if png_path.exists():
            try:
                img = tk.PhotoImage(file=str(png_path))
                # Redimensionar si es muy grande (objetivo ~56x56 px)
                w, h = img.width(), img.height()
                factor = max(w // 56, h // 56, 1)
                if factor > 1:
                    img = img.subsample(factor, factor)
                self.avatar_img = img
                self.iconphoto(True, img)
                lbl = tk.Label(parent, image=self.avatar_img, bg=self.bg_panel, bd=0)
                lbl.pack(side=tk.LEFT, padx=(0, 12))
                return
            except Exception:
                pass

        # Emblema de respaldo si aún no se coloca assets/beatrice.png
        canvas = tk.Canvas(parent, width=52, height=52, bg=self.bg_panel, highlightthickness=0)
        canvas.create_oval(4, 4, 48, 48, fill="#313244", outline=self.accent, width=2)
        canvas.create_text(26, 26, text="B", fill=self.accent, font=("Serif", 20, "bold"))
        canvas.pack(side=tk.LEFT, padx=(0, 12))

    def _build_ui(self) -> None:
        # --- CABECERA Y PANEL DE ESCANEO ---
        header = ttk.Frame(self, style="Panel.TFrame", padding=(16, 12))
        header.pack(fill=tk.X)

        left_brand = ttk.Frame(header, style="Panel.TFrame")
        left_brand.pack(side=tk.LEFT)
        self._load_avatar(left_brand)

        title_box = ttk.Frame(left_brand, style="Panel.TFrame")
        title_box.pack(side=tk.LEFT)
        ttk.Label(title_box, text="Beatrice — Biblioteca Prohibida", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            title_box,
            text="«Ningún archivo escapa a mis registros en estos 400 años, supongo.»",
            style="Sub.TLabel",
        ).pack(anchor="w")

        # Controles de escaneo a la derecha
        scan_box = ttk.Frame(header, style="Panel.TFrame")
        scan_box.pack(side=tk.RIGHT)

        ttk.Label(scan_box, text="Disco conectado:", style="Panel.TLabel").grid(row=0, column=0, padx=(0, 6), sticky="e")
        self.mounted_combo = ttk.Combobox(scan_box, state="readonly", width=26)
        self.mounted_combo.grid(row=0, column=1, padx=4)

        self.btn_refresh = ttk.Button(scan_box, text="↻", width=3, command=self.refresh_drives_lists)
        self.btn_refresh.grid(row=0, column=2, padx=2)

        self.btn_scan = ttk.Button(scan_box, text="Indexar Disco", style="Accent.TButton", command=self.start_scan)
        self.btn_scan.grid(row=0, column=3, padx=(6, 4))

        self.btn_folder = ttk.Button(scan_box, text="Carpeta...", command=self.scan_custom_folder)
        self.btn_folder.grid(row=0, column=4, padx=2)

        self.btn_cancel = ttk.Button(scan_box, text="Cancelar", command=self.cancel_scan, state=tk.DISABLED)
        self.btn_cancel.grid(row=0, column=5, padx=(4, 0))

        self.video_only_var = tk.BooleanVar(value=True)
        self.chk_video = tk.Checkbutton(
            scan_box,
            text="Solo videos (prioriza carpeta Videos/)",
            variable=self.video_only_var,
            bg=self.bg_panel,
            fg=self.accent,
            selectcolor=self.bg_input,
            activebackground=self.bg_panel,
            activeforeground=self.accent,
            font=("Sans", 9, "bold"),
        )
        self.chk_video.grid(row=1, column=1, columnspan=4, sticky="w", pady=(4, 0))

        # --- BARRA DE BÚSQUEDA Y FILTROS ---
        filter_bar = ttk.Frame(self, padding=(16, 12))
        filter_bar.pack(fill=tk.X)

        ttk.Label(filter_bar, text="Buscar:").pack(side=tk.LEFT, padx=(0, 8))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", self._on_search_changed)
        self.search_entry = ttk.Entry(filter_bar, textvariable=self.search_var, width=18)
        self.search_entry.pack(side=tk.LEFT, padx=(0, 8))
        self.search_entry.focus_set()

        ttk.Label(filter_bar, text="Disco:").pack(side=tk.LEFT, padx=(0, 4))
        self.filter_drive_combo = ttk.Combobox(filter_bar, state="readonly", width=13)
        self.filter_drive_combo.pack(side=tk.LEFT, padx=(0, 8))
        self.filter_drive_combo.bind("<<ComboboxSelected>>", lambda e: self.perform_search())

        ttk.Label(filter_bar, text="Categoría:").pack(side=tk.LEFT, padx=(0, 4))
        self.filter_cat_combo = ttk.Combobox(filter_bar, state="readonly", values=CATEGORIES, width=12)
        self.filter_cat_combo.current(0)
        self.filter_cat_combo.pack(side=tk.LEFT, padx=(0, 8))
        self.filter_cat_combo.bind("<<ComboboxSelected>>", lambda e: self.perform_search())

        self.btn_clear = ttk.Button(filter_bar, text="Limpiar", command=self.clear_filters)
        self.btn_clear.pack(side=tk.LEFT)

        self.btn_dups = ttk.Button(
            filter_bar,
            text="Duplicados",
            style="Accent.TButton",
            command=self.open_duplicates_window,
        )
        self.btn_dups.pack(side=tk.LEFT, padx=(10, 0))

        self.stats_label = ttk.Label(filter_bar, text="", foreground=self.accent)
        self.stats_label.pack(side=tk.RIGHT)

        # --- TABLA DE RESULTADOS ---
        table_frame = ttk.Frame(self, padding=(16, 0, 16, 8))
        table_frame.pack(fill=tk.BOTH, expand=True)

        columns = ("drive", "filename", "category", "size", "mtime", "rel_path")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")

        self.tree.heading("drive", text="Disco", command=lambda: self._sort_column("drive", False))
        self.tree.heading("filename", text="Archivo", command=lambda: self._sort_column("filename", False))
        self.tree.heading("category", text="Categoría", command=lambda: self._sort_column("category", False))
        self.tree.heading("size", text="Tamaño", command=lambda: self._sort_column("size", False))
        self.tree.heading("mtime", text="Modificado", command=lambda: self._sort_column("mtime", False))
        self.tree.heading("rel_path", text="Ruta en el disco", command=lambda: self._sort_column("rel_path", False))

        self.tree.column("drive", width=110, minwidth=80, stretch=False, anchor="w")
        self.tree.column("filename", width=480, minwidth=180, stretch=False, anchor="w")
        self.tree.column("category", width=135, minwidth=100, stretch=False, anchor="w")
        self.tree.column("size", width=105, minwidth=80, stretch=False, anchor="e")
        self.tree.column("mtime", width=140, minwidth=110, stretch=False, anchor="center")
        self.tree.column("rel_path", width=450, minwidth=180, stretch=False, anchor="w")

        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        # Menú contextual (clic derecho)
        self.context_menu = tk.Menu(self, tearoff=0, bg=self.bg_input, fg=self.fg_text)
        self.context_menu.add_command(label="Copiar ruta completa", command=self._copy_full_path)
        self.context_menu.add_command(label="Copiar nombre de archivo", command=self._copy_filename)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Abrir carpeta (si el disco está montado)", command=self._open_in_file_manager)

        self.tree.bind("<Button-3>", self._show_context_menu)
        self.tree.bind("<Double-1>", lambda e: self._open_in_file_manager())

        # --- BARRA DE ESTADO INFERIOR ---
        status_bar = ttk.Frame(self, style="Panel.TFrame", padding=(16, 6))
        status_bar.pack(fill=tk.X)

        self.status_var = tk.StringVar(value="Listo. Esperando órdenes, supongo.")
        ttk.Label(status_bar, textvariable=self.status_var, style="Panel.TLabel").pack(side=tk.LEFT)

        self.progress = ttk.Progressbar(status_bar, mode="indeterminate", length=220)
        self.progress.pack(side=tk.RIGHT)

        self.limit_combo = ttk.Combobox(
            status_bar,
            state="readonly",
            values=("1,000", "5,000", "Todos"),
            width=8,
        )
        self.limit_combo.current(0)
        self.limit_combo.pack(side=tk.RIGHT, padx=(6, 14))
        self.limit_combo.bind("<<ComboboxSelected>>", lambda e: self.perform_search())

        ttk.Label(status_bar, text="Mostrar:", style="Panel.TLabel").pack(side=tk.RIGHT)

    def refresh_drives_lists(self) -> None:
        # 1. Discos físicamente montados ahora
        self.mounted_drives = get_mounted_drives(include_system=False)
        mounted_labels = [
            f"{d['label']} ({format_size(d['total_bytes'])}) — {d['mountpoint']}"
            for d in self.mounted_drives
        ]
        self.mounted_combo["values"] = mounted_labels
        if mounted_labels:
            self.mounted_combo.current(0)
        else:
            self.mounted_combo.set("Ningún disco externo montado")

        # 2. Discos ya indexados en SQLite
        self.indexed_drives = self.db.get_drives()
        total_files = sum(d["file_count"] for d in self.indexed_drives)
        total_bytes = sum(d["used_bytes"] for d in self.indexed_drives)

        filter_values = ["Todos los discos"] + [
            f"{d['label']} ({d['file_count']:,} archivos)" for d in self.indexed_drives
        ]
        current_idx = self.filter_drive_combo.current()
        self.filter_drive_combo["values"] = filter_values
        if 0 <= current_idx < len(filter_values):
            self.filter_drive_combo.current(current_idx)
        else:
            self.filter_drive_combo.current(0)

        self.stats_label.config(
            text=f"Catálogo total: {len(self.indexed_drives)} discos | {total_files:,} archivos | {format_size(total_bytes)}"
        )

    def start_scan(self) -> None:
        if not self.mounted_drives:
            messagebox.showwarning("Sin discos", "No detecté ningún disco externo montado. Conecta uno o usa 'Carpeta...'.")
            return
        idx = self.mounted_combo.current()
        if idx < 0 or idx >= len(self.mounted_drives):
            return
        drive = self.mounted_drives[idx]
        base_mp = Path(drive["mountpoint"])
        scan_target = base_mp

        if self.video_only_var.get():
            for candidate in ("Videos", "Video", "VIDEOS", "Anime", "ANIME"):
                cand_path = base_mp / candidate
                if cand_path.is_dir():
                    scan_target = cand_path
                    break

        self._launch_scan_worker(
            scan_root=str(scan_target),
            drive_mountpoint=str(base_mp),
            uuid=drive["uuid"],
            label=drive["label"],
        )

    def scan_custom_folder(self) -> None:
        initial_dir = self.mounted_drives[0]["mountpoint"] if self.mounted_drives else str(Path.home())
        folder = filedialog.askdirectory(
            initialdir=initial_dir,
            title="Selecciona la carpeta de videos a indexar",
        )
        if not folder:
            return
        info = resolve_drive_for_path(Path(folder))
        self._launch_scan_worker(
            scan_root=str(Path(folder).resolve()),
            drive_mountpoint=info["mountpoint"],
            uuid=info["uuid"],
            label=info["label"],
        )

    def _launch_scan_worker(self, scan_root: str, drive_mountpoint: str, uuid: str, label: str) -> None:
        if self.scan_thread and self.scan_thread.is_alive():
            return

        video_only = self.video_only_var.get()
        self.cancel_event.clear()
        self.btn_scan.config(state=tk.DISABLED)
        self.btn_folder.config(state=tk.DISABLED)
        self.btn_cancel.config(state=tk.NORMAL)
        self.progress.start(12)
        self.status_var.set(f"Indexando '{label}' desde {scan_root}...")

        def _progress_cb(count: int, current_rel: str) -> None:
            self.after(0, lambda: self.status_var.set(f"Indexando '{label}': {count:,} videos... ({current_rel[:55]})"))

        def _worker() -> None:
            try:
                result = scan_drive(
                    db=self.db,
                    scan_root=scan_root,
                    drive_mountpoint=drive_mountpoint,
                    uuid=uuid,
                    label=label,
                    video_only=video_only,
                    progress_callback=_progress_cb,
                    cancel_event=self.cancel_event,
                )
                self.after(0, lambda: self._on_scan_finished(result))
            except Exception as exc:
                self.after(0, lambda: self._on_scan_error(str(exc)))

        self.scan_thread = threading.Thread(target=_worker, daemon=True)
        self.scan_thread.start()

    def cancel_scan(self) -> None:
        self.cancel_event.set()
        self.status_var.set("Cancelando escaneo...")

    def _on_scan_finished(self, result: Dict[str, Any]) -> None:
        self.progress.stop()
        self.btn_scan.config(state=tk.NORMAL)
        self.btn_folder.config(state=tk.NORMAL)
        self.btn_cancel.config(state=tk.DISABLED)

        self.refresh_drives_lists()
        self.perform_search()

        if result["cancelled"]:
            self.status_var.set(f"Escaneo de '{result['label']}' cancelado.")
        else:
            self.status_var.set(
                f"Listo: '{result['label']}' indexado con {result['indexed']:,} archivos (errores de permiso: {result['errors']})."
            )

    def _on_scan_error(self, error_msg: str) -> None:
        self.progress.stop()
        self.btn_scan.config(state=tk.NORMAL)
        self.btn_folder.config(state=tk.NORMAL)
        self.btn_cancel.config(state=tk.DISABLED)
        self.status_var.set("Error durante el escaneo.")
        messagebox.showerror("Error de escaneo", error_msg)

    def _on_search_changed(self, *args: Any) -> None:
        if self.search_after_id:
            self.after_cancel(self.search_after_id)
        self.search_after_id = self.after(180, self.perform_search)

    def clear_filters(self) -> None:
        self.search_var.set("")
        self.filter_drive_combo.current(0)
        self.filter_cat_combo.current(0)
        self.perform_search()

    def perform_search(self) -> None:
        query = self.search_var.get()
        drive_idx = self.filter_drive_combo.current()
        drive_id = None
        if drive_idx > 0 and (drive_idx - 1) < len(self.indexed_drives):
            drive_id = self.indexed_drives[drive_idx - 1]["id"]

        category = self.filter_cat_combo.get()
        limit_choice = self.limit_combo.get()
        limit_val = -1 if limit_choice == "Todos" else int(limit_choice.replace(",", ""))
        rows = self.db.search_files(query=query, drive_id=drive_id, category=category, limit=limit_val)

        self.tree.delete(*self.tree.get_children())
        for r in rows:
            dt_str = datetime.fromtimestamp(r["mtime"]).strftime("%Y-%m-%d %H:%M")
            self.tree.insert(
                "",
                tk.END,
                values=(
                    r["drive_label"],
                    r["filename"],
                    r["category"],
                    format_size(r["size_bytes"]),
                    dt_str,
                    r["rel_path"],
                ),
                tags=(str(r["size_bytes"]),),
            )

        suffix = f" (límite activo: {limit_choice})" if limit_val != -1 and len(rows) == limit_val else ""
        self.status_var.set(f"Resultados mostrados: {len(rows):,}{suffix}")

    def _sort_column(self, col: str, reverse: bool) -> None:
        items = [(self.tree.set(k, col), k) for k in self.tree.get_children("")]
        if col == "size":
            items.sort(key=lambda t: int(self.tree.item(t[1], "tags")[0]), reverse=reverse)
        else:
            items.sort(key=lambda t: t[0].lower(), reverse=reverse)

        for idx, (_, k) in enumerate(items):
            self.tree.move(k, "", idx)
        self.tree.heading(col, command=lambda: self._sort_column(col, not reverse))

    def _get_selected_row(self) -> Optional[Dict[str, str]]:
        sel = self.tree.selection()
        if not sel:
            return None
        vals = self.tree.item(sel[0], "values")
        return {
            "drive": vals[0],
            "filename": vals[1],
            "category": vals[2],
            "size": vals[3],
            "mtime": vals[4],
            "rel_path": vals[5],
        }

    def _resolve_mounted_path(self, row: Dict[str, str], folder_only: bool = False) -> Optional[Path]:
        for d in self.mounted_drives:
            if d["label"] == row["drive"]:
                base = Path(d["mountpoint"])
                target = base if row["rel_path"] == "/" else base / row["rel_path"]
                return target if folder_only else target / row["filename"]
        return None

    def _show_context_menu(self, event: tk.Event) -> None:
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self.context_menu.tk_popup(event.x_root, event.y_root)

    def _copy_full_path(self) -> None:
        row = self._get_selected_row()
        if not row:
            return
        mounted = self._resolve_mounted_path(row, folder_only=False)
        text = str(mounted) if mounted else f"[{row['drive']}]/{row['rel_path']}/{row['filename']}"
        self.clipboard_clear()
        self.clipboard_append(text)
        self.status_var.set(f"Copiado: {text}")

    def _copy_filename(self) -> None:
        row = self._get_selected_row()
        if not row:
            return
        self.clipboard_clear()
        self.clipboard_append(row["filename"])
        self.status_var.set(f"Copiado: {row['filename']}")

    def _open_in_file_manager(self) -> None:
        row = self._get_selected_row()
        if not row:
            return
        folder = self._resolve_mounted_path(row, folder_only=True)
        if folder and folder.exists():
            open_in_os_file_manager(folder)
        else:
            messagebox.showinfo(
                "Disco desconectado",
                f"El disco '{row['drive']}' no está montado en este momento.\n\nRuta registrada:\n{row['rel_path']}/{row['filename']}",
            )

    def open_duplicates_window(self) -> None:
        DuplicatesWindow(self)

    def _on_close(self) -> None:
        self.cancel_event.set()
        self.db.close()
        self.destroy()


class DuplicatesWindow(tk.Toplevel):
    def __init__(self, master: BeatriceApp):
        super().__init__(master)
        self.app = master
        self.title("Beatrice — Detector de Duplicados en la Biblioteca")
        self.geometry("1180x660")
        self.minsize(920, 520)
        self.configure(bg=self.app.bg_main)

        self.rows_by_iid: Dict[str, Dict[str, Any]] = {}
        self._build_ui()
        self.load_duplicates()

    def _build_ui(self) -> None:
        top = ttk.Frame(self, style="Panel.TFrame", padding=(16, 12))
        top.pack(fill=tk.X)

        ttk.Label(top, text="Criterio:", style="Panel.TLabel").pack(side=tk.LEFT, padx=(0, 6))
        self.mode_combo = ttk.Combobox(
            top,
            state="readonly",
            width=38,
            values=[
                "Nombre y tamaño exacto (Seguro)",
                "Solo tamaño exacto (Detecta renombrados)",
            ],
        )
        self.mode_combo.current(0)
        self.mode_combo.pack(side=tk.LEFT, padx=(0, 12))
        self.mode_combo.bind("<<ComboboxSelected>>", lambda e: self.load_duplicates())

        ttk.Button(top, text="Actualizar", command=self.load_duplicates).pack(side=tk.LEFT)

        self.summary_label = ttk.Label(
            top,
            text="",
            background=self.app.bg_panel,
            foreground=self.app.accent,
            font=("Sans", 10, "bold"),
        )
        self.summary_label.pack(side=tk.RIGHT)

        table_frame = ttk.Frame(self, padding=(16, 12, 16, 8))
        table_frame.pack(fill=tk.BOTH, expand=True)

        cols = ("group", "drive", "filename", "size", "mtime", "rel_path")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings", selectmode="browse")

        self.tree.heading("group", text="Grupo")
        self.tree.heading("drive", text="Disco")
        self.tree.heading("filename", text="Archivo")
        self.tree.heading("size", text="Tamaño")
        self.tree.heading("mtime", text="Modificado")
        self.tree.heading("rel_path", text="Ruta en el disco")

        self.tree.column("group", width=75, minwidth=60, stretch=False, anchor="center")
        self.tree.column("drive", width=110, minwidth=80, stretch=False, anchor="w")
        self.tree.column("filename", width=480, minwidth=180, stretch=False, anchor="w")
        self.tree.column("size", width=105, minwidth=80, stretch=False, anchor="e")
        self.tree.column("mtime", width=140, minwidth=110, stretch=False, anchor="center")
        self.tree.column("rel_path", width=450, minwidth=180, stretch=False, anchor="w")

        self.tree.tag_configure("even_grp", background="#1e1e2e")
        self.tree.tag_configure("odd_grp", background="#26263a")

        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        self.menu = tk.Menu(self, tearoff=0, bg=self.app.bg_input, fg=self.app.fg_text)
        self.menu.add_command(label="Abrir carpeta (si el disco está montado)", command=self._open_folder)
        self.menu.add_command(label="Copiar ruta completa", command=self._copy_path)
        self.menu.add_separator()
        self.menu.add_command(label="Eliminar copia del disco y del índice...", command=self._delete_selected)

        self.tree.bind("<Button-3>", self._show_menu)
        self.tree.bind("<Double-1>", lambda e: self._open_folder())

        bottom = ttk.Frame(self, style="Panel.TFrame", padding=(16, 6))
        bottom.pack(fill=tk.X)
        self.status_var = tk.StringVar(value="Clic derecho sobre una fila para abrir carpeta o eliminar copia.")
        ttk.Label(bottom, textvariable=self.status_var, style="Panel.TLabel").pack(side=tk.LEFT)

    def load_duplicates(self) -> None:
        self.tree.delete(*self.tree.get_children())
        self.rows_by_iid.clear()

        mode = "size_only" if self.mode_combo.current() == 1 else "name_and_size"
        rows = self.app.db.find_duplicates(mode=mode, min_size_bytes=1048576)

        group_num = 0
        last_key = None
        wasted_total = 0
        extra_copies = 0

        for r in rows:
            if r["group_key"] != last_key:
                group_num += 1
                last_key = r["group_key"]
                wasted_total += r["wasted_bytes"]
                extra_copies += r["dup_count"] - 1

            tag = "even_grp" if group_num % 2 == 0 else "odd_grp"
            dt_str = datetime.fromtimestamp(r["mtime"]).strftime("%Y-%m-%d %H:%M")
            iid = self.tree.insert(
                "",
                tk.END,
                values=(
                    f"#{group_num}",
                    r["drive_label"],
                    r["filename"],
                    format_size(r["size_bytes"]),
                    dt_str,
                    r["rel_path"],
                ),
                tags=(tag,),
            )
            self.rows_by_iid[iid] = r

        self.summary_label.config(
            text=f"Grupos: {group_num:,} | Copias sobrantes: {extra_copies:,} | Espacio recuperable: {format_size(wasted_total)}"
        )
        self.status_var.set(f"Análisis completado: {len(rows):,} archivos involucrados en duplicados.")

    def _selected_record(self) -> Optional[Dict[str, Any]]:
        sel = self.tree.selection()
        if not sel:
            return None
        return self.rows_by_iid.get(sel[0])

    def _resolve_path(self, rec: Dict[str, Any], folder_only: bool = False) -> Optional[Path]:
        for d in self.app.mounted_drives:
            if d["label"] == rec["drive_label"]:
                base = Path(d["mountpoint"])
                target = base if rec["rel_path"] == "/" else base / rec["rel_path"]
                return target if folder_only else target / rec["filename"]
        return None

    def _show_menu(self, event: tk.Event) -> None:
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self.menu.tk_popup(event.x_root, event.y_root)

    def _copy_path(self) -> None:
        rec = self._selected_record()
        if not rec:
            return
        full = self._resolve_path(rec, folder_only=False)
        text = str(full) if full else f"[{rec['drive_label']}]/{rec['rel_path']}/{rec['filename']}"
        self.clipboard_clear()
        self.clipboard_append(text)
        self.status_var.set(f"Copiado: {text}")

    def _open_folder(self) -> None:
        rec = self._selected_record()
        if not rec:
            return
        folder = self._resolve_path(rec, folder_only=True)
        if folder and folder.exists():
            open_in_os_file_manager(folder)
        else:
            messagebox.showinfo(
                "Disco desconectado",
                f"Conecta el disco '{rec['drive_label']}' para abrir esta carpeta.\n\nRuta: {rec['rel_path']}",
                parent=self,
            )

    def _delete_selected(self) -> None:
        rec = self._selected_record()
        if not rec:
            return
        full_path = self._resolve_path(rec, folder_only=False)
        if not full_path or not full_path.exists():
            messagebox.showwarning(
                "Disco no disponible",
                f"El disco '{rec['drive_label']}' no está montado o el archivo ya no existe en:\n{rec['rel_path']}",
                parent=self,
            )
            return

        confirm = messagebox.askyesno(
            "Confirmar eliminación",
            f"¿Eliminar permanentemente esta copia?\n\n"
            f"Disco: {rec['drive_label']}\n"
            f"Archivo: {rec['filename']}\n"
            f"Tamaño: {format_size(rec['size_bytes'])}\n"
            f"Ruta: {full_path}",
            icon="warning",
            parent=self,
        )
        if not confirm:
            return

        try:
            os.remove(full_path)
            self.app.db.delete_file_record(rec["id"])
            self.app.refresh_drives_lists()
            self.app.perform_search()
            self.load_duplicates()
            self.status_var.set(f"Eliminado: {rec['filename']}")
        except OSError as exc:
            messagebox.showerror("Error al eliminar", str(exc), parent=self)
