import io
import uuid
from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

app = FastAPI(title="Excel AI", version="0.2.0")
WORKBOOKS: dict[str, bytes] = {}
MAX_UPLOAD = 15 * 1024 * 1024


def workbook_for(workbook_id: str):
    data = WORKBOOKS.get(workbook_id)
    if data is None:
        raise HTTPException(status_code=404, detail="Workbook not found. Please upload it again.")
    try:
        return load_workbook(io.BytesIO(data))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not read workbook: {exc}")


def sheet_preview(ws, limit: int = 30):
    rows = []
    for row in ws.iter_rows(min_row=1, max_row=min(ws.max_row or 1, limit), values_only=True):
        rows.append([cell if isinstance(cell, (str, int, float, bool)) or cell is None else str(cell) for cell in row[:15]])
    return {"name": ws.title, "max_row": ws.max_row, "max_column": ws.max_column, "rows": rows}


@app.get("/", response_class=HTMLResponse)
def home():
    with open("static/index.html", "r", encoding="utf-8") as f:
        return f.read()


@app.get("/api/health")
def health():
    return {"status": "ok", "app": "Excel AI", "ai_mode": "browser-local", "api_key_required": False}


@app.post("/api/upload")
async def upload_workbook(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="Please upload an .xlsx Excel file.")
    data = await file.read()
    if len(data) > MAX_UPLOAD:
        raise HTTPException(status_code=413, detail="File is too large. Maximum size is 15 MB.")
    try:
        wb = load_workbook(io.BytesIO(data), data_only=False)
    except Exception:
        raise HTTPException(status_code=400, detail="This file could not be opened as a valid .xlsx workbook.")
    workbook_id = str(uuid.uuid4())
    WORKBOOKS[workbook_id] = data
    return {
        "workbook_id": workbook_id,
        "filename": file.filename,
        "sheets": [sheet_preview(ws) for ws in wb.worksheets],
        "sheet_names": wb.sheetnames,
    }


@app.get("/api/download/{workbook_id}")
def download_workbook(workbook_id: str):
    data = WORKBOOKS.get(workbook_id)
    if data is None:
        raise HTTPException(status_code=404, detail="Workbook not found. Please upload it again.")
    filename = f"excel-ai-workbook-{workbook_id[:8]}.xlsx"
    path = f"/tmp/{filename}"
    with open(path, "wb") as f:
        f.write(data)
    return FileResponse(path, filename=filename, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


app.mount("/static", StaticFiles(directory="static"), name="static")
