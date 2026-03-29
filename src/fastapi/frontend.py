from fastapi import FastAPI, Request, Form, UploadFile, File
from fastapi.responses import HTMLResponse, JSONResponse
import markdown
import io
from main import process_application
app = FastAPI()

LANDING_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Job Application LLM Processor</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 2em; }
        .container { max-width: 900px; margin: auto; }
        label { display: block; margin-top: 1em; }
        textarea, input[type="text"] { width: 100%; padding: 0.5em; }
        input[type="file"] { margin-top: 0.5em; }
        button { margin-top: 1.5em; padding: 0.7em 2em; font-size: 1em; }
        .response { margin-top: 2em; background: #f4f4f4; padding: 1em; border-radius: 5px; }
        .flex-row { display: flex; gap: 2em; }
        .flex-col { flex: 1; }
        .loading { display: none; margin-top: 1em; }
        .diff-del { color: #b30000; background: #ffd6d6; text-decoration: line-through; }
        .diff-add { color: #006600; background: #d6ffd6; font-weight: bold; }
        .section-title { font-weight: bold; margin-bottom: 0.5em; }
    </style>
</head>
<body>
<div class="container">
    <h1>Job Application LLM Processor</h1>
    <form id="appForm" enctype="multipart/form-data" method="post">
        <label>Job Title:
            <input type="text" name="job_title" required>
        </label>
        <label>Job Description:
            <textarea name="job_description" rows="4" required></textarea>
        </label>
        <label>Other Info (optional):
            <textarea name="job_other" rows="2"></textarea>
        </label>
        <label>Cover Letter (optional):
            <textarea name="cover_letter" id="cover_letter" rows="4"></textarea>
            <input type="file" name="cover_letter_file" id="cover_letter_file" accept=".txt,.pdf,.doc,.docx">
            <button type="button" id="remove_cover_letter" style="margin-top:0.5em;">Remove</button>
        </label>
        <label>CV/Resume (optional):
            <textarea name="cv" id="cv" rows="4"></textarea>
            <input type="file" name="cv_file" id="cv_file" accept=".txt,.pdf,.doc,.docx">
            <button type="button" id="remove_cv" style="margin-top:0.5em;">Remove</button>
        </label>
        <button type="submit" id="processBtn">Process</button>
        <div class="loading" id="loading">Processing... <span id="spinner">⏳</span></div>
    </form>
    <div class="response" id="response" style="display:none;"></div>
</div>
<script>

    // File to textarea loader: only show raw text in-browser for plain text files.
    // For binary documents (PDF, DOCX, DOC) show a placeholder and let the server
    // extract readable text on upload to avoid displaying raw binary characters.
    function fileToTextarea(fileInputId, textareaId) {
        const fileInput = document.getElementById(fileInputId);
        const textarea = document.getElementById(textareaId);
        fileInput.addEventListener('change', async function() {
            const file = fileInput.files[0];
            if (file) {
                const name = (file.name || '').toLowerCase();
                if (name.endsWith('.pdf') || name.endsWith('.docx') || name.endsWith('.doc')) {
                    // Show interim message while server extracts text
                    textarea.value = `Extracting text from ${file.name}...`;
                    try {
                        const fd = new FormData();
                        fd.append('file', file);
                        const resp = await fetch('/extract', { method: 'POST', body: fd });
                        const json = await resp.json();
                        if (json.text) {
                            textarea.value = json.text;
                        } else if (json.error) {
                            textarea.value = `[Error extracting ${file.name}]: ${json.error}`;
                        } else {
                            textarea.value = `[No extracted text for ${file.name}]`;
                        }
                    } catch (err) {
                        textarea.value = `[Extraction failed: ${err}]`;
                    }
                } else {
                    const reader = new FileReader();
                    reader.onload = function(e) {
                        textarea.value = e.target.result;
                    };
                    reader.readAsText(file);
                }
            }
        });
    }
    fileToTextarea('cover_letter_file', 'cover_letter');
    fileToTextarea('cv_file', 'cv');

    // Remove button logic for cover letter
    document.getElementById('remove_cover_letter').onclick = function() {
        document.getElementById('cover_letter').value = '';
        document.getElementById('cover_letter_file').value = '';
    };
    // Remove button logic for CV
    document.getElementById('remove_cv').onclick = function() {
        document.getElementById('cv').value = '';
        document.getElementById('cv_file').value = '';
    };

    document.getElementById('appForm').onsubmit = async function(e) {
        e.preventDefault();
        const form = e.target;
        const formData = new FormData(form);
        const responseDiv = document.getElementById('response');
        const loadingDiv = document.getElementById('loading');
        const processBtn = document.getElementById('processBtn');
        responseDiv.style.display = 'none';
        responseDiv.innerHTML = '';
        loadingDiv.style.display = 'block';
        processBtn.disabled = true;
        const resp = await fetch('/process', {
            method: 'POST',
            body: formData
        });
        const data = await resp.json();
        loadingDiv.style.display = 'none';
        processBtn.disabled = false;
        responseDiv.style.display = 'block';
        // Render two-column diff view if suggestions are present
        if (data.original && data.suggestions) {
            responseDiv.innerHTML = `
            <div class='flex-row'>
                <div class='flex-col'>
                    <div class='section-title'>Original Cover Letter</div>
                    <div style='white-space: pre-wrap;'>${data.original}</div>
                </div>
                <div class='flex-col'>
                    <div class='section-title'>Suggestions</div>
                    <div style='white-space: pre-wrap;'>${data.suggestions}</div>
                </div>
            </div>
            `;
        } else {
            responseDiv.innerHTML = '<b>LLM Response:</b><br>' + (data.result || data.error || 'No response');
        }
    };
</script>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
async def landing():
    return HTMLResponse(content=LANDING_HTML)

def read_upload_file(upload_file: UploadFile):
    if upload_file is None:
        return None
    content = upload_file.file.read()
    filename = (upload_file.filename or "").lower()

    # Try PDF extraction
    if filename.endswith('.pdf'):
        try:
            from PyPDF2 import PdfReader
            reader = PdfReader(io.BytesIO(content))
            texts = []
            for pg in reader.pages:
                try:
                    t = pg.extract_text() or ""
                    texts.append(t)
                except Exception:
                    continue
            extracted = "\n".join(texts).strip()
            if extracted:
                return extracted
        except Exception:
            pass

    # Try DOCX extraction
    if filename.endswith('.docx'):
        try:
            from docx import Document
            doc = Document(io.BytesIO(content))
            paragraphs = [p.text for p in doc.paragraphs if p.text]
            extracted = "\n".join(paragraphs).strip()
            if extracted:
                return extracted
        except Exception:
            pass

    # Best-effort for old .doc (binary) - fallback to latin-1 decode so text isn't raw PDF bytes
    if filename.endswith('.doc'):
        try:
            return content.decode('latin-1')
        except Exception:
            pass

    # Fallback: try utf-8, then common encodings, else return best-effort string with replacement
    for encoding in ("utf-8", "utf-16", "latin-1", "ascii"):
        try:
            return content.decode(encoding)
        except Exception:
            continue
    return content.decode("utf-8", errors="replace")

@app.post("/process")
async def process(
    job_title: str = Form(...),
    job_description: str = Form(...),
    job_other: str = Form(None),
    cover_letter: str = Form(""),
    cover_letter_file: UploadFile = File(None),
    cv: str = Form(""),
    cv_file: UploadFile = File(None)
):
    # Prefer uploaded file if present, else use text
    cover_letter_content = cover_letter
    if cover_letter_file and cover_letter_file.filename:
        cover_letter_content = read_upload_file(cover_letter_file) or cover_letter
    cv_content = cv
    if cv_file and cv_file.filename:
        cv_content = read_upload_file(cv_file) or cv

    # Compose payload for LLM
    payload = {
        "source": {
            "title": job_title,
            "description": job_description,
            "other": job_other,
        },
        "cover_letter": cover_letter_content,
        "cv": cv_content,
    }

    # --- LLM processing stub ---
    # Call main.py logic here
    try:
        response = process_application(payload)
    except Exception as e:
        return JSONResponse({"error": f"LLM ERROR: {e}"})

    # Render markdown as HTML (no diff)
    html_result = markdown.markdown(response)
    return JSONResponse({"result": html_result})


@app.post('/extract')
async def extract(file: UploadFile = File(...)):
    """Endpoint to extract readable text from uploaded binary documents (PDF/DOCX/DOC)."""
    try:
        text = read_upload_file(file)
        return JSONResponse({"text": text})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)