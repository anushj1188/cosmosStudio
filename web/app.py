"""cosmosStudio dashboard — FastAPI + vanilla HTML.

Browse episodes, scaffold new ones, kick off renders via ./run.sh, stream the
log, play the finished mp4 inline.

Run:
    .venv/bin/python -m web.app          # http://localhost:3000
    PORT=3001 .venv/bin/python -m web.app
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any

import yaml
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent.parent
STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="cosmosStudio")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


# ---------------- model ----------------

def _channels() -> list[dict[str, Any]]:
    out = []
    for p in sorted((ROOT / "config/channels").glob("*.yaml")):
        cfg = yaml.safe_load(p.read_text())
        name = p.stem
        svg_dir = ROOT / "remotion/public/svg"
        svg_count = len(list(svg_dir.glob("*.svg"))) if svg_dir.exists() else 0
        episodes = _episodes(name)
        done = sum(1 for e in episodes if e["done"])
        out.append({
            "name": name,
            "niche": cfg.get("niche", ""),
            "svg_count": svg_count,
            "episode_count": len(episodes),
            "done_count": done,
        })
    return out


def _episodes(channel: str) -> list[dict[str, Any]]:
    cdir = ROOT / "content" / channel
    if not cdir.exists():
        return []
    out = []
    for d in sorted(cdir.iterdir()):
        if not d.is_dir() or d.name.startswith("_"):
            continue
        has_auth   = (d / "authored.yaml").exists()
        has_voice  = (d / "voice.wav").exists()
        has_rec    = (ROOT / f"remotion/public/recipes/{d.name}.json").exists()
        final      = d / "remotion.mp4"
        out.append({
            "id": d.name,
            "has_authored": has_auth,
            "has_recipe": has_rec,
            "has_voice": has_voice,
            "done": final.exists(),
            "final_size": final.stat().st_size if final.exists() else None,
        })
    return out


def _recipe_svgs() -> list[str]:
    svg_dir = ROOT / "remotion/public/svg"
    return sorted(p.stem for p in svg_dir.glob("*.svg")) if svg_dir.exists() else []


# ---------------- runs ----------------

_runs: dict[str, dict[str, Any]] = {}


class RunReq(BaseModel):
    episode_id: str


class NewReq(BaseModel):
    episode_id: str


def _spawn_render(episode_id: str) -> str:
    log_path = ROOT / "data" / "runs" / f"{episode_id}.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [str(ROOT / "run.sh"), episode_id]
    f = log_path.open("w")
    proc = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT, cwd=str(ROOT))
    _runs[episode_id] = {"pid": proc.pid, "log": str(log_path), "status": "running"}
    return episode_id


# ---------------- routes ----------------

@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return (STATIC_DIR / "index.html").read_text()


@app.get("/api/channels")
def api_channels() -> JSONResponse:
    return JSONResponse(_channels())


@app.get("/api/channels/{channel}/episodes")
def api_episodes(channel: str) -> JSONResponse:
    return JSONResponse(_episodes(channel))


@app.get("/api/channels/{channel}/svgs")
def api_svgs(channel: str) -> JSONResponse:
    return JSONResponse(_recipe_svgs())


@app.post("/api/new")
def api_new(req: NewReq) -> JSONResponse:
    r = subprocess.run([str(ROOT / "run.sh"), "new", req.episode_id],
                       capture_output=True, text=True, cwd=str(ROOT))
    if r.returncode != 0:
        raise HTTPException(400, r.stdout + r.stderr)
    return JSONResponse({"created": req.episode_id, "output": r.stdout})


@app.post("/api/render")
def api_render(req: RunReq) -> JSONResponse:
    try:
        _spawn_render(req.episode_id)
    except Exception as e:
        raise HTTPException(500, str(e))
    return JSONResponse({"episode_id": req.episode_id, **_runs[req.episode_id]})


@app.get("/api/runs")
def api_runs() -> JSONResponse:
    out = []
    for eid, r in list(_runs.items()):
        try:
            os.kill(r["pid"], 0)
            r["status"] = "running"
        except ProcessLookupError:
            r["status"] = "done"
        tail = ""
        p = Path(r["log"])
        if p.exists():
            with p.open("rb") as f:
                try:
                    f.seek(-4096, 2)
                except OSError:
                    f.seek(0)
                tail = f.read().decode("utf-8", errors="replace")
        out.append({"episode_id": eid, **r, "log_tail": tail})
    return JSONResponse(out)


@app.get("/files/{channel}/{episode_id}/{name}")
def api_file(channel: str, episode_id: str, name: str) -> FileResponse:
    p = ROOT / "content" / channel / episode_id / name
    if not p.exists():
        raise HTTPException(404, str(p))
    return FileResponse(str(p))


def main() -> None:
    import uvicorn
    print(f"\n   cosmosStudio dashboard → http://localhost:{os.environ.get('PORT', '3000')}\n")
    uvicorn.run("web.app:app", host="127.0.0.1", port=int(os.environ.get("PORT", "3000")),
                reload=False)


if __name__ == "__main__":
    main()
