# Excel AI

A lightweight AI assistant for Excel workbooks.

## Features
- Upload and inspect .xlsx workbooks
- Preview worksheet data
- Ask questions about the uploaded workbook
- Generate Excel formulas and explanations
- Download the uploaded workbook

## Run locally
1. Install Python 3.11+
2. Run `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and add your OpenAI API key
4. Run `uvicorn app:app --reload`
5. Open http://127.0.0.1:8000

Without an API key, workbook upload, preview, and download still work. AI assistance requires OPENAI_API_KEY.

## Deployment
This repository includes a Render blueprint in `render.yaml`. Create a new Web Service from this GitHub repository on Render. Set OPENAI_API_KEY as a secret environment variable in Render.

## Security note
This is an MVP, not yet production-hardened. Do not upload confidential or sensitive workbooks. Uploaded files are held temporarily in the service process and are not designed for long-term storage.
