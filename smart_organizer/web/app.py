import os
from pathlib import Path
from typing import Optional, List
from fastapi import FastAPI, Request, Query
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel

from smart_organizer.core.scanner import scan_directory, format_size
from smart_organizer.core.hasher import find_duplicates
from smart_organizer.core.organizer import FileOrganizer
from smart_organizer.core.history import HistoryManager

app = FastAPI(title="SmartOrganizer Web Dashboard", version="1.0.0")


class OrganizeRequest(BaseModel):
    path: str
    smart_rename: bool = True
    recursive: bool = False
    dry_run: bool = True


class CleanDuplicatesRequest(BaseModel):
    path: str
    recursive: bool = True


class UndoRequest(BaseModel):
    session_id: Optional[str] = None


@app.get("/api/scan")
def api_scan(path: str = Query(..., description="Chemin du dossier"), recursive: bool = False):
    target = Path(path).expanduser().resolve()
    if not target.exists() or not target.is_dir():
        return JSONResponse(status_code=400, content={"error": f"Le dossier {path} n'existe pas."})

    stats = scan_directory(target, recursive=recursive)
    duplicates, wasted_bytes = find_duplicates(target, recursive=recursive)

    return {
        "stats": stats,
        "duplicates_count": len(duplicates),
        "wasted_bytes": wasted_bytes,
        "wasted_formatted": format_size(wasted_bytes)
    }


@app.post("/api/organize/plan")
def api_organize_plan(req: OrganizeRequest):
    target = Path(req.path).expanduser().resolve()
    if not target.exists():
        return JSONResponse(status_code=400, content={"error": "Dossier introuvable."})

    organizer = FileOrganizer(target)
    plan = organizer.plan_organization(recursive=req.recursive, smart_rename=req.smart_rename)
    return {"plan": plan, "total_actions": len(plan)}


@app.post("/api/organize/execute")
def api_organize_execute(req: OrganizeRequest):
    target = Path(req.path).expanduser().resolve()
    if not target.exists():
        return JSONResponse(status_code=400, content={"error": "Dossier introuvable."})

    organizer = FileOrganizer(target)
    plan = organizer.plan_organization(recursive=req.recursive, smart_rename=req.smart_rename)
    result = organizer.execute_plan(plan)
    return result


@app.get("/api/duplicates")
def api_duplicates(path: str = Query(...), recursive: bool = True):
    target = Path(path).expanduser().resolve()
    if not target.exists():
        return JSONResponse(status_code=400, content={"error": "Dossier introuvable."})

    duplicates, wasted_bytes = find_duplicates(target, recursive=recursive)
    formatted_dups = []
    for h, paths in duplicates.items():
        formatted_dups.append({
            "hash": h,
            "size_formatted": format_size(paths[0].stat().st_size) if paths[0].exists() else "0 o",
            "files": [str(p.resolve()) for p in paths]
        })

    return {
        "duplicates": formatted_dups,
        "total_wasted_bytes": wasted_bytes,
        "total_wasted_formatted": format_size(wasted_bytes)
    }


@app.post("/api/duplicates/clean")
def api_clean_duplicates(req: CleanDuplicatesRequest):
    target = Path(req.path).expanduser().resolve()
    if not target.exists():
        return JSONResponse(status_code=400, content={"error": "Dossier introuvable."})

    duplicates, wasted_bytes = find_duplicates(target, recursive=req.recursive)
    freed = 0
    deleted_files = 0

    for paths in duplicates.values():
        for p in paths[1:]:  # Garder le premier, supprimer le reste
            try:
                sz = p.stat().st_size
                p.unlink()
                freed += sz
                deleted_files += 1
            except Exception:
                pass

    return {
        "deleted_count": deleted_files,
        "freed_bytes": freed,
        "freed_formatted": format_size(freed)
    }


@app.get("/api/history")
def api_history():
    history = HistoryManager()
    sessions = history.get_recent_sessions(limit=20)
    return {"sessions": sessions}


@app.post("/api/undo")
def api_undo(req: UndoRequest):
    history = HistoryManager()
    results = history.rollback_session(req.session_id)
    success_count = sum(1 for r in results if r["success"])
    return {
        "results": results,
        "total": len(results),
        "success_count": success_count
    }


@app.get("/", response_class=HTMLResponse)
def index():
    html_file = Path(__file__).parent / "templates" / "index.html"
    if html_file.exists():
        return html_file.read_text(encoding="utf-8")
    return "<h1>SmartOrganizer Dashboard</h1>"
