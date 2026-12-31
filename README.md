# Excel AI

A free-first Excel assistant. Spreadsheet previews are served by a lightweight FastAPI app; AI inference runs in each visitor's browser using the open-source WebLLM runtime and a small Qwen model. No OpenAI API key or per-request AI bill is required.

## Current features
- Upload and inspect .xlsx workbooks (up to 15 MB)
- Preview worksheet data
- Ask questions about the visible workbook data with local browser AI
- Generate and explain Excel formulas with local browser AI
- Download the original workbook

## AI requirements
- A modern browser with WebGPU support (Chrome or Edge recommended)
- First AI use downloads and compiles the model (hundreds of MB; exact size depends on model/runtime)
- The model is cached by the browser after download
- AI speed and quality depend on the visitor's device; smaller models are less capable than hosted large models
- The workbook preview is sent to the app server for rendering; AI prompts are then processed in the browser

## Run locally
1. Install Python 3.11+
2. Run `pip install -r requirements.txt`
3. Run `uvicorn app:app --reload`
4. Open http://127.0.0.1:8000

No OpenAI API key is required.

## Deployment
This repository includes a Render blueprint. Connect this GitHub repository to a Render Web Service and deploy the `main` branch.

## Limitations and safety
This is an early MVP, not production-hardened. Uploaded workbooks are held temporarily in the service process and may be lost when the service restarts. The current AI sees worksheet previews only, not every cell in large workbooks. Do not upload confidential or sensitive workbooks.
