"""Stage 01 — pick_theme.

Picks the next unused theme for a channel and writes theme.json.

Two sources, chosen by config/<project_id>.json:
  * local (default): `themes_file` points to a JSON list of objects such as
    {"titulo": "...", "resumo": "...", "status": ""}. No account needed. The
    chosen entry is marked "usado" in the file unless --dry-run.
  * Google Sheets: set `sheet_id` (and optionally `sheet_tab`). Needs
    `pip install gspread google-auth-oauthlib` and one of
      GOOGLE_OAUTH_CLIENT_JSON         path to an OAuth "Desktop app" client JSON
      GOOGLE_SERVICE_ACCOUNT_JSON      path to a service-account key (sheet shared with it)
    The sheet needs a header row with at least: status, data_uso (and titulo, resumo
    for stage 02). Other columns are copied into theme.json verbatim.

Usage:
    python pick_theme.py <project_id> [--out PATH] [--dry-run]
"""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

STAGE_DIR = Path(__file__).parent
ROOT = STAGE_DIR.parent.parent.parent
USED_VALUES = {"usado", "used"}


def select_ready_row(rows: list[dict], ready_status: str) -> int | None:
    """Só linhas com status == ready_status entram; menor `prioridade`
    primeiro (1 = mais urgente, padrão 3)."""
    candidatos = [(int(r.get("prioridade") or 3), i) for i, r in enumerate(rows)
                  if str(r.get("status", "")).strip().lower() == ready_status]
    return min(candidatos)[1] if candidatos else None


def select_unused_row(rows: list[dict], project_id: str = "") -> int | None:
    """Return the index (into `rows`) of the row to use next, or None:
    the first row whose status isn't already "usado"/"used"."""
    for i, row in enumerate(rows):
        status = str(row.get("status", "")).strip().lower()
        if status not in USED_VALUES:
            return i
    return None


def _open_sheet(sheet_id: str, tab: str | None = None):
    import gspread

    oauth_client = os.environ.get("GOOGLE_OAUTH_CLIENT_JSON")
    sa_key = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON")

    if oauth_client:
        # Desktop-app OAuth: first call opens a browser for a one-time login as
        # the sheet's owner. The cached token lives outside the project tree, in a
        # stable path, so a stray copy/zip of the project never carries a live token.
        token_dir = Path.home() / ".shorts_autopilot_secrets"
        token_dir.mkdir(parents=True, exist_ok=True)
        client = gspread.oauth(
            credentials_filename=oauth_client,
            authorized_user_filename=str(token_dir / "google_authorized_user.json"),
            scopes=["https://www.googleapis.com/auth/spreadsheets"],
        )
    elif sa_key:
        from google.oauth2.service_account import Credentials

        creds = Credentials.from_service_account_file(
            sa_key, scopes=["https://www.googleapis.com/auth/spreadsheets"]
        )
        client = gspread.authorize(creds)
    else:
        raise RuntimeError(
            "missing credentials for Google Sheets: set GOOGLE_OAUTH_CLIENT_JSON (recommended) "
            "or GOOGLE_SERVICE_ACCOUNT_JSON, or use a local themes_file instead of sheet_id."
        )
    sh = client.open_by_key(sheet_id)
    return sh.worksheet(tab) if tab else sh.sheet1


def pick_theme(project_id: str, dry_run: bool = False) -> dict:
    config_path = ROOT / "config" / f"{project_id}.json"
    if not config_path.exists():
        raise RuntimeError(f"config/{project_id}.json not found (copy config/example-channel.json)")
    config = json.loads(config_path.read_text(encoding="utf-8"))

    themes_cfg = config.get("themes") or {}
    ready = themes_cfg.get("ready_status")
    marca = themes_cfg.get("in_progress_status", "usado")
    now = datetime.now(timezone.utc).isoformat()

    themes_file = config.get("themes_file")
    sheet_id = config.get("sheet_id")
    if themes_file:
        path = ROOT / themes_file
        if not path.exists():
            raise RuntimeError(f"themes_file {themes_file} not found")
        rows = json.loads(path.read_text(encoding="utf-8"))
        ws = None
    elif sheet_id:
        ws = _open_sheet(sheet_id, config.get("sheet_tab"))
        rows = ws.get_all_records()  # list[dict], keyed by header row
    else:
        raise RuntimeError(f"config/{project_id}.json needs `themes_file` (local JSON list) or `sheet_id` (Google Sheets)")
    if not rows:
        raise RuntimeError(f"theme list for {project_id} is empty.")

    idx = select_ready_row(rows, ready) if ready else select_unused_row(rows, project_id)
    if idx is None:
        raise RuntimeError(f"no themes left for {project_id} — no row "
                           + (f"with status '{ready}'." if ready else "unused (all marked used)."))

    row = rows[idx]
    if not dry_run:
        if ws is None:
            rows[idx] = {**row, "status": marca, "data_uso": now}
            path.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
        else:
            sheet_row_num = idx + 2  # +1 header, +1 to go from 0-index to 1-index
            header = ws.row_values(1)
            if "status" in header:
                ws.update_cell(sheet_row_num, header.index("status") + 1, marca)
            if "data_uso" in header:
                ws.update_cell(sheet_row_num, header.index("data_uso") + 1, now)

    theme = dict(row)
    theme["status"] = marca
    theme["data_uso"] = now
    theme["project_id"] = project_id
    theme["picked_at"] = now
    return theme


def main():
    if len(sys.argv) < 2:
        print("usage: python pick_theme.py <project_id> [--out PATH] [--dry-run]", file=sys.stderr)
        raise SystemExit(1)
    project_id = sys.argv[1]
    dry_run = "--dry-run" in sys.argv
    out_path = None
    if "--out" in sys.argv:
        out_path = Path(sys.argv[sys.argv.index("--out") + 1])

    theme = pick_theme(project_id, dry_run=dry_run)
    text = json.dumps(theme, indent=2, ensure_ascii=False)
    if out_path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text, encoding="utf-8")
        print(f"theme.json escrito em {out_path}")
    else:
        print(text)


if __name__ == "__main__":
    main()
