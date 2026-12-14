import sqlite3
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any

if getattr(sys, "frozen", False):
    _APP_ROOT = Path(sys.executable).resolve().parent
else:
    _APP_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_DB_PATH = _APP_ROOT / "data" / "beatrice.db"


class BeatriceDB:
    def __init__(self, db_path: Path = DEFAULT_DB_PATH):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._configure_pragmas()
        self._init_schema()

    def _configure_pragmas(self) -> None:
        cursor = self.conn.cursor()
        cursor.execute("PRAGMA journal_mode = WAL;")
        cursor.execute("PRAGMA synchronous = NORMAL;")
        cursor.execute("PRAGMA foreign_keys = ON;")
        cursor.execute("PRAGMA temp_store = MEMORY;")
        cursor.close()

    def _init_schema(self) -> None:
        cursor = self.conn.cursor()

        # Tabla de discos físicos (identificados por UUID)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS drives (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                uuid TEXT UNIQUE NOT NULL,
                label TEXT NOT NULL,
                total_bytes INTEGER DEFAULT 0,
                used_bytes INTEGER DEFAULT 0,
                file_count INTEGER DEFAULT 0,
                last_scan TEXT
            );
        """)

        # Tabla principal de archivos indexados
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                drive_id INTEGER NOT NULL,
                rel_path TEXT NOT NULL,
                filename TEXT NOT NULL,
                extension TEXT,
                category TEXT,
                size_bytes INTEGER NOT NULL,
                mtime REAL NOT NULL,
                FOREIGN KEY (drive_id) REFERENCES drives(id) ON DELETE CASCADE
            );
        """)

        cursor.execute("CREATE INDEX IF NOT EXISTS idx_files_drive ON files(drive_id);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_files_category ON files(category);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_files_ext ON files(extension);")

        # Índice FTS5 para búsquedas ultrarrápidas por nombre o ruta
        cursor.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS files_fts USING fts5(
                filename,
                rel_path,
                content='files',
                content_rowid='id',
                tokenize='unicode61 remove_diacritics 1'
            );
        """)

        # Triggers para mantener FTS5 sincronizado automáticamente
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS files_ai AFTER INSERT ON files BEGIN
                INSERT INTO files_fts(rowid, filename, rel_path)
                VALUES (new.id, new.filename, new.rel_path);
            END;
        """)

        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS files_ad AFTER DELETE ON files BEGIN
                INSERT INTO files_fts(files_fts, rowid, filename, rel_path)
                VALUES ('delete', old.id, old.filename, old.rel_path);
            END;
        """)

        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS files_au AFTER UPDATE ON files BEGIN
                INSERT INTO files_fts(files_fts, rowid, filename, rel_path)
                VALUES ('delete', old.id, old.filename, old.rel_path);
                INSERT INTO files_fts(rowid, filename, rel_path)
                VALUES (new.id, new.filename, new.rel_path);
            END;
        """)

        self.conn.commit()
        cursor.close()

    def upsert_drive(self, uuid: str, label: str, total_bytes: int = 0, used_bytes: int = 0) -> int:
        now = datetime.now().isoformat(timespec="seconds")
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO drives (uuid, label, total_bytes, used_bytes, last_scan)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(uuid) DO UPDATE SET
                label = excluded.label,
                total_bytes = excluded.total_bytes,
                used_bytes = excluded.used_bytes,
                last_scan = excluded.last_scan
            RETURNING id;
        """, (uuid, label, total_bytes, used_bytes, now))
        drive_id = cursor.fetchone()[0]
        self.conn.commit()
        cursor.close()
        return drive_id

    def clear_drive_files(self, drive_id: int) -> None:
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM files WHERE drive_id = ?;", (drive_id,))
        self.conn.commit()
        cursor.close()

    def bulk_insert_files(self, records: List[tuple]) -> None:
        """
        records: lista de tuplas (drive_id, rel_path, filename, extension, category, size_bytes, mtime)
        """
        cursor = self.conn.cursor()
        cursor.executemany("""
            INSERT INTO files (drive_id, rel_path, filename, extension, category, size_bytes, mtime)
            VALUES (?, ?, ?, ?, ?, ?, ?);
        """, records)
        self.conn.commit()
        cursor.close()

    def sync_drive_files(
        self,
        drive_id: int,
        scanned_records: List[tuple],
        scope_prefix: str = "",
    ) -> tuple[int, int, int]:
        """
        Sincroniza el catálogo de un disco o subcarpeta de forma diferencial:
        - Inserta archivos nuevos
        - Actualiza archivos modificados (tamaño o mtime cambiado)
        - Elimina registros huérfanos que ya no existen en el ámbito escaneado
        Retorna (added, updated, deleted).
        """
        cursor = self.conn.cursor()

        if scope_prefix:
            cursor.execute(
                """
                SELECT id, rel_path, filename, size_bytes, mtime, extension, category
                FROM files
                WHERE drive_id = ? AND (rel_path = ? OR rel_path LIKE ?);
                """,
                (drive_id, scope_prefix, f"{scope_prefix}/%"),
            )
        else:
            cursor.execute(
                """
                SELECT id, rel_path, filename, size_bytes, mtime, extension, category
                FROM files
                WHERE drive_id = ?;
                """,
                (drive_id,),
            )

        existing: Dict[tuple[str, str], tuple[int, int, float, str, str]] = {}
        for row_id, rel_path, filename, size_bytes, mtime, ext, cat in cursor.fetchall():
            existing[(rel_path, filename)] = (row_id, size_bytes, mtime, ext or "", cat or "")

        to_insert: List[tuple] = []
        to_update: List[tuple] = []
        seen_keys: set[tuple[str, str]] = set()

        for rec in scanned_records:
            # rec: (drive_id, rel_path, filename, extension, category, size_bytes, mtime)
            _, rel_path, filename, ext, cat, size_bytes, mtime = rec
            key = (rel_path, filename)
            seen_keys.add(key)

            prev = existing.get(key)
            if prev is None:
                to_insert.append(rec)
            else:
                row_id, prev_size, prev_mtime, prev_ext, prev_cat = prev
                if (
                    prev_size != size_bytes
                    or int(prev_mtime) != int(mtime)
                    or prev_ext != (ext or "")
                    or prev_cat != (cat or "")
                ):
                    to_update.append((ext, cat, size_bytes, mtime, row_id))

        to_delete = [(vals[0],) for key, vals in existing.items() if key not in seen_keys]

        if to_insert:
            cursor.executemany(
                """
                INSERT INTO files (drive_id, rel_path, filename, extension, category, size_bytes, mtime)
                VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                to_insert,
            )

        if to_update:
            cursor.executemany(
                """
                UPDATE files
                SET extension = ?, category = ?, size_bytes = ?, mtime = ?
                WHERE id = ?;
                """,
                to_update,
            )

        if to_delete:
            cursor.executemany("DELETE FROM files WHERE id = ?;", to_delete)

        self.conn.commit()
        cursor.close()
        return len(to_insert), len(to_update), len(to_delete)

    def update_drive_stats(self, drive_id: int) -> None:
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT COUNT(*), COALESCE(SUM(size_bytes), 0)
            FROM files WHERE drive_id = ?;
        """, (drive_id,))
        count, total_size = cursor.fetchone()
        cursor.execute("""
            UPDATE drives SET file_count = ?, used_bytes = ? WHERE id = ?;
        """, (count, total_size, drive_id))
        self.conn.commit()
        cursor.close()

    def get_drives(self) -> List[Dict[str, Any]]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM drives ORDER BY label ASC;")
        rows = [dict(r) for r in cursor.fetchall()]
        cursor.close()
        return rows

    def search_files(
        self,
        query: str = "",
        drive_id: Optional[int] = None,
        category: Optional[str] = None,
        limit: int = 500
    ) -> List[Dict[str, Any]]:
        cursor = self.conn.cursor()
        params: List[Any] = []
        where_clauses: List[str] = []

        if query.strip():
            # Prepara tokens para búsqueda por prefijo en FTS5 (ej: "hanasaku ir*")
            tokens = [t.replace('"', '""') for t in query.strip().split()]
            fts_query = " AND ".join(f'"{t}"*' for t in tokens)
            sql = """
                SELECT f.id, d.label AS drive_label, f.filename, f.rel_path,
                       f.extension, f.category, f.size_bytes, f.mtime
                FROM files_fts fts
                JOIN files f ON f.id = fts.rowid
                JOIN drives d ON d.id = f.drive_id
                WHERE files_fts MATCH ?
            """
            params.append(fts_query)
        else:
            sql = """
                SELECT f.id, d.label AS drive_label, f.filename, f.rel_path,
                       f.extension, f.category, f.size_bytes, f.mtime
                FROM files f
                JOIN drives d ON d.id = f.drive_id
                WHERE 1=1
            """

        if drive_id is not None:
            where_clauses.append("f.drive_id = ?")
            params.append(drive_id)

        if category and category != "Todas":
            where_clauses.append("f.category = ?")
            params.append(category)

        if where_clauses:
            sql += " AND " + " AND ".join(where_clauses)

        sql += " ORDER BY f.filename ASC LIMIT ?;"
        params.append(limit)

        cursor.execute(sql, params)
        results = [dict(r) for r in cursor.fetchall()]
        cursor.close()
        return results

    def find_duplicates(
        self,
        mode: str = "name_and_size",
        min_size_bytes: int = 1048576
    ) -> List[Dict[str, Any]]:
        """
        mode:
          - 'name_and_size': mismo nombre (sin importar mayúsculas) y tamaño exacto.
          - 'size_only': mismo tamaño exacto en bytes (detecta copias renombradas).
        """
        cursor = self.conn.cursor()
        if mode == "size_only":
            sql = """
                WITH dup_groups AS (
                    SELECT size_bytes, COUNT(*) AS cnt,
                           (COUNT(*) - 1) * size_bytes AS wasted_bytes
                    FROM files
                    WHERE size_bytes >= ?
                    GROUP BY size_bytes
                    HAVING COUNT(*) > 1
                )
                SELECT f.id, f.drive_id, d.label AS drive_label, f.filename,
                       f.rel_path, f.category, f.size_bytes, f.mtime,
                       g.cnt AS dup_count, g.wasted_bytes,
                       CAST(f.size_bytes AS TEXT) AS group_key
                FROM files f
                JOIN dup_groups g ON f.size_bytes = g.size_bytes
                JOIN drives d ON d.id = f.drive_id
                ORDER BY g.wasted_bytes DESC, f.size_bytes DESC, d.label ASC, f.filename ASC;
            """
            cursor.execute(sql, (min_size_bytes,))
        else:
            sql = """
                WITH dup_groups AS (
                    SELECT LOWER(filename) AS lname, size_bytes, COUNT(*) AS cnt,
                           (COUNT(*) - 1) * size_bytes AS wasted_bytes
                    FROM files
                    WHERE size_bytes >= ?
                    GROUP BY LOWER(filename), size_bytes
                    HAVING COUNT(*) > 1
                )
                SELECT f.id, f.drive_id, d.label AS drive_label, f.filename,
                       f.rel_path, f.category, f.size_bytes, f.mtime,
                       g.cnt AS dup_count, g.wasted_bytes,
                       (LOWER(f.filename) || '|' || CAST(f.size_bytes AS TEXT)) AS group_key
                FROM files f
                JOIN dup_groups g
                  ON LOWER(f.filename) = g.lname AND f.size_bytes = g.size_bytes
                JOIN drives d ON d.id = f.drive_id
                ORDER BY g.wasted_bytes DESC, f.filename ASC, d.label ASC;
            """
            cursor.execute(sql, (min_size_bytes,))

        rows = [dict(r) for r in cursor.fetchall()]
        cursor.close()
        return rows

    def delete_file_record(self, file_id: int) -> None:
        cursor = self.conn.cursor()
        cursor.execute("SELECT drive_id FROM files WHERE id = ?;", (file_id,))
        row = cursor.fetchone()
        if row:
            drive_id = row[0]
            cursor.execute("DELETE FROM files WHERE id = ?;", (file_id,))
            self.conn.commit()
            cursor.close()
            self.update_drive_stats(drive_id)
        else:
            cursor.close()

    def close(self) -> None:
        self.conn.close()
