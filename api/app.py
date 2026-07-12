from pathlib import Path

try:
    from fastapi import FastAPI, HTTPException
    from fastapi.responses import FileResponse
except ModuleNotFoundError as exc:
    raise RuntimeError(
        "FastAPI interface requires optional dependencies: pip install fastapi uvicorn"
    ) from exc

from src.config import DEFAULT_OUTPUT_DIR
from src.pipeline import load_run_summary, run_pipeline


app = FastAPI(title="Web Log Analysis API", version="1.0.0")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/run-analysis")
def run_analysis():
    return run_pipeline(clean_output=True)


@app.get("/summary")
def summary():
    return load_run_summary()


@app.get("/charts")
def charts():
    charts_dir = DEFAULT_OUTPUT_DIR / "charts"
    if not charts_dir.exists():
        return {"charts": []}
    return {
        "charts": [
            {"filename": path.name, "path": str(path)}
            for path in sorted(charts_dir.glob("*.png"))
        ]
    }


@app.get("/outputs/{filename}")
def output_file(filename: str):
    output_root = DEFAULT_OUTPUT_DIR.resolve()
    candidates = list(output_root.rglob(filename))
    if not candidates:
        raise HTTPException(status_code=404, detail="Output file not found")

    path = Path(candidates[0]).resolve()
    if output_root not in path.parents and path != output_root:
        raise HTTPException(status_code=400, detail="Invalid output path")
    return FileResponse(path)
