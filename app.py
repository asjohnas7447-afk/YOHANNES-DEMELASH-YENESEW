import io
import json
import os
import uuid
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from pydantic import BaseModel

load_dotenv()
app = FastAPI(title="Excel AI", version="0.1.0")
WORKBOOKS: dict[str, bytes] = {}
MAX_UPLOAD = 15 * 1024 * 1024


class AskRequest(BaseModel):
    workbook_id: str
    question: str


class FormulaRequest(BaseModel):
    description: str
    cell_context: str = ""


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
    return {"status": "ok", "app": "Excel AI", "ai_configured": bool(os.getenv("OPENAI_API_KEY"))}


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


@app.post("/api/ask")
def ask_ai(req: AskRequest):
    if not req.question.strip():
        raise HTTPException(status_code=400, detail="Enter a question first.")
    wb = workbook_for(req.workbook_id)
    context = []
    for ws in wb.worksheets[:8]:
        preview = sheet_preview(ws, 12)
        context.append(preview)
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return {
            "answer": "AI is not connected yet. Add your OpenAI API key to enable workbook questions. Your workbook is uploaded and can still be previewed and downloaded.",
            "ai_configured": False,
        }
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        response = client.responses.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
            input=[
                {"role": "system", "content": "You are Excel AI, a careful Excel expert. Answer clearly and practically. The workbook preview is partial, so say when you need more data. Do not claim to have edited the workbook. Give formulas with cell references when possible."},
                {"role": "user", "content": "Workbook preview:\n" + json.dumps(context, ensure_ascii=False, default=str) + "\n\nQuestion: " + req.question},
            ],
        )
        return {"answer": response.output_text, "ai_configured": True}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"AI request failed: {str(exc)}")


@app.post("/api/formula")
def formula_help(req: FormulaRequest):
    if not req.description.strip():
        raise HTTPException(status_code=400, detail="Describe what the formula should do.")
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=503, detail="AI is not configured. Add OPENAI_API_KEY to enable formula generation.")
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        response = client.responses.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
            input="Create the best Excel formula for this request. Return the formula first, then a short explanation. Do not use markdown code fences. Request: " + req.description + "\nCell context: " + req.cell_context,
        )
        return {"result": response.output_text}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"AI request failed: {str(exc)}")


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
