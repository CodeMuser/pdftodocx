import argparse
import asyncio
import shutil
import tempfile
import threading
import webbrowser
import zipfile
from pathlib import Path
from typing import List, Optional

import uvicorn
from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from pdf2docx import Converter

app = FastAPI(title="Local PDF to DOCX Converter")

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>PDF to DOCX Converter</title>
  <style>
    * { box-sizing: border-box; font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }
    body {
      margin: 0; min-height: 100vh; display: grid; place-items: center;
      background: #f1f5f9; color: #0f172a; padding: 20px;
    }
    .card {
      width: 100%; max-width: 560px; background: #ffffff; padding: 30px;
      border-radius: 14px; box-shadow: 0 10px 28px rgba(15, 23, 42, 0.08);
    }
    .header { display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 6px; }
    h1 { margin: 0; font-size: 1.4rem; letter-spacing: -0.01em; }
    .badge {
      font-size: 0.72rem; font-weight: 600; color: #0369a1;
      background: #e0f2fe; padding: 3px 8px; border-radius: 999px;
    }
    p.sub { margin: 0 0 22px; color: #64748b; font-size: 0.9rem; line-height: 1.45; }
    .dropzone {
      border: 2px dashed #cbd5e1; border-radius: 10px; padding: 34px 18px;
      text-align: center; cursor: pointer; transition: 0.15s ease; background: #f8fafc;
    }
    .dropzone:hover, .dropzone.dragover { border-color: #2563eb; background: #eff6ff; }
    .dropzone strong { color: #1e293b; }
    .dropzone .hint { display: block; margin-top: 6px; font-size: 0.82rem; color: #64748b; }
    .file-list { margin: 14px 0 0; display: flex; flex-direction: column; gap: 6px; }
    .file-item {
      display: flex; justify-content: space-between; align-items: center;
      background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px;
      padding: 8px 12px; font-size: 0.85rem;
    }
    .file-meta { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; margin-right: 10px; }
    .file-size { color: #64748b; font-size: 0.78rem; margin-left: 6px; }
    .remove-btn {
      background: none; border: none; color: #94a3b8; font-size: 1rem;
      cursor: pointer; padding: 0 4px; width: auto; line-height: 1;
    }
    .remove-btn:hover { color: #dc2626; background: none; }
    .list-actions {
      display: flex; justify-content: flex-end; margin-top: 6px;
    }
    .clear-link {
      background: none; border: none; color: #64748b; font-size: 0.8rem;
      cursor: pointer; padding: 2px 4px; width: auto; text-decoration: underline;
    }
    .clear-link:hover { color: #0f172a; background: none; }
    .row { display: flex; gap: 12px; margin: 18px 0; }
    .field { flex: 1; }
    label { display: block; font-size: 0.8rem; font-weight: 500; color: #475569; margin-bottom: 5px; }
    input[type="number"] {
      width: 100%; padding: 9px 11px; border: 1px solid #cbd5e1; border-radius: 8px;
      font-size: 0.9rem; outline: none;
    }
    input[type="number"]:focus { border-color: #2563eb; box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12); }
    button.primary {
      width: 100%; padding: 12px; border: none; border-radius: 9px;
      background: #2563eb; color: #fff; font-size: 0.95rem; font-weight: 600;
      cursor: pointer; transition: 0.15s ease;
    }
    button.primary:hover:not(:disabled) { background: #1d4ed8; }
    button.primary:disabled { background: #93c5fd; cursor: not-allowed; }
    #status { margin-top: 14px; font-size: 0.88rem; min-height: 20px; }
    .err { color: #dc2626; }
    .ok { color: #16a34a; }
    .info { color: #475569; }
  </style>
</head>
<body>
  <div class="card">
    <div class="header">
      <h1>PDF to DOCX Converter</h1>
      <span class="badge">100% Local</span>
    </div>
    <p class="sub">Drop a single PDF to download a <strong>.docx</strong> file, or multiple PDFs to download a <strong>.zip</strong> archive.</p>

    <div id="dropzone" class="dropzone">
      <strong>Click to choose PDF(s)</strong> or drag and drop here
      <span class="hint">Files stay completely on your PC</span>
      <input id="fileInput" type="file" accept=".pdf,application/pdf" multiple hidden />
    </div>

    <div id="fileList" class="file-list"></div>
    <div id="listActions" class="list-actions" style="display:none;">
      <button id="clearBtn" type="button" class="clear-link">Clear all</button>
    </div>

    <div class="row">
      <div class="field">
        <label for="startPage">Start Page (optional, 1-based)</label>
        <input id="startPage" type="number" min="1" placeholder="1" />
      </div>
      <div class="field">
        <label for="endPage">End Page (optional)</label>
        <input id="endPage" type="number" min="1" placeholder="Last" />
      </div>
    </div>

    <button id="convertBtn" type="button" class="primary" disabled>Convert to DOCX</button>
    <div id="status"></div>
  </div>

  <script>
    const dropzone = document.getElementById("dropzone");
    const fileInput = document.getElementById("fileInput");
    const fileList = document.getElementById("fileList");
    const listActions = document.getElementById("listActions");
    const clearBtn = document.getElementById("clearBtn");
    const convertBtn = document.getElementById("convertBtn");
    const statusEl = document.getElementById("status");
    let selectedFiles = [];

    function formatBytes(bytes) {
      if (bytes < 1024) return bytes + " B";
      if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
      return (bytes / (1024 * 1024)).toFixed(2) + " MB";
    }

    function renderFiles() {
      fileList.innerHTML = "";
      selectedFiles.forEach((file, index) => {
        const item = document.createElement("div");
        item.className = "file-item";

        const meta = document.createElement("div");
        meta.className = "file-meta";
        meta.title = file.name;
        meta.textContent = file.name;

        const size = document.createElement("span");
        size.className = "file-size";
        size.textContent = `(${formatBytes(file.size)})`;
        meta.appendChild(size);

        const rm = document.createElement("button");
        rm.type = "button";
        rm.className = "remove-btn";
        rm.title = "Remove";
        rm.textContent = "×";
        rm.onclick = () => {
          selectedFiles.splice(index, 1);
          renderFiles();
        };

        item.appendChild(meta);
        item.appendChild(rm);
        fileList.appendChild(item);
      });

      listActions.style.display = selectedFiles.length > 1 ? "flex" : "none";
      convertBtn.disabled = selectedFiles.length === 0;
      convertBtn.textContent = selectedFiles.length > 1
        ? `Convert ${selectedFiles.length} PDFs to ZIP`
        : "Convert to DOCX";
    }

    function addFiles(files) {
      const incoming = Array.from(files).filter(f => f.name.toLowerCase().endsWith(".pdf"));
      if (incoming.length === 0) {
        statusEl.className = "err";
        statusEl.textContent = "Please select valid .pdf files.";
        return;
      }
      selectedFiles = selectedFiles.concat(incoming);
      statusEl.textContent = "";
      renderFiles();
    }

    dropzone.onclick = () => {
      fileInput.value = "";
      fileInput.click();
    };
    fileInput.onchange = e => addFiles(e.target.files);
    clearBtn.onclick = () => {
      selectedFiles = [];
      statusEl.textContent = "";
      renderFiles();
    };

    dropzone.ondragover = e => { e.preventDefault(); dropzone.classList.add("dragover"); };
    dropzone.ondragleave = () => dropzone.classList.remove("dragover");
    dropzone.ondrop = e => {
      e.preventDefault();
      dropzone.classList.remove("dragover");
      addFiles(e.dataTransfer.files);
    };

    function parseFilename(contentDisposition, fallback) {
      if (!contentDisposition) return fallback;
      const utf8Match = contentDisposition.match(/filename\*=UTF-8''([^;]+)/i);
      if (utf8Match) return decodeURIComponent(utf8Match[1]);
      const asciiMatch = contentDisposition.match(/filename="?([^";]+)"?/i);
      if (asciiMatch) return asciiMatch[1];
      return fallback;
    }

    convertBtn.onclick = async () => {
      const formData = new FormData();
      selectedFiles.forEach(f => formData.append("files", f));
      const startPage = document.getElementById("startPage").value.trim();
      const endPage = document.getElementById("endPage").value.trim();
      if (startPage) formData.append("start_page", startPage);
      if (endPage) formData.append("end_page", endPage);

      convertBtn.disabled = true;
      statusEl.className = "info";
      statusEl.textContent = "Converting... please wait.";

      try {
        const res = await fetch("/convert", { method: "POST", body: formData });
        if (!res.ok) {
          const err = await res.json().catch(() => ({ detail: "Conversion failed." }));
          throw new Error(err.detail || "Conversion failed.");
        }
        const blob = await res.blob();
        const fallback = selectedFiles.length === 1
          ? selectedFiles[0].name.replace(/\.pdf$/i, ".docx")
          : "converted_docx_files.zip";
        const filename = parseFilename(res.headers.get("Content-Disposition"), fallback);

        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);

        statusEl.className = "ok";
        statusEl.textContent = `Done! Downloaded ${filename}`;
      } catch (err) {
        statusEl.className = "err";
        statusEl.textContent = err.message;
      } finally {
        convertBtn.disabled = selectedFiles.length === 0;
      }
    };
  </script>
</body>
</html>
"""


def convert_single_pdf(
    pdf_path: Path,
    docx_path: Path,
    start_page: Optional[int],
    end_page: Optional[int],
) -> None:
    start_idx = max(start_page - 1, 0) if start_page else 0
    end_idx = end_page if end_page else None  # pdf2docx end is 0-based exclusive
    cv = Converter(str(pdf_path))
    try:
        cv.convert(str(docx_path), start=start_idx, end=end_idx)
    finally:
        cv.close()


@app.get("/", response_class=HTMLResponse)
def index():
    return HTML_PAGE


@app.post("/convert")
async def convert_pdfs(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    start_page: Optional[int] = Form(None),
    end_page: Optional[int] = Form(None),
):
    if not files:
        raise HTTPException(status_code=400, detail="No PDF files uploaded.")
    if start_page is not None and start_page < 1:
        raise HTTPException(status_code=400, detail="Start page must be at least 1.")
    if start_page and end_page and end_page < start_page:
        raise HTTPException(status_code=400, detail="End page must be >= start page.")

    tmp_dir = Path(tempfile.mkdtemp(prefix="pdf2docx_"))
    background_tasks.add_task(shutil.rmtree, tmp_dir, True)

    converted_files: List[tuple[Path, str]] = []
    used_names: dict[str, int] = {}

    try:
        for idx, upload in enumerate(files):
            orig_name = Path(upload.filename or f"document_{idx + 1}.pdf").name
            if not orig_name.lower().endswith(".pdf"):
                raise HTTPException(status_code=400, detail=f"Not a PDF: {orig_name}")

            stem = Path(orig_name).stem
            count = used_names.get(stem.lower(), 0) + 1
            used_names[stem.lower()] = count
            clean_docx_name = f"{stem}.docx" if count == 1 else f"{stem}_{count}.docx"

            pdf_path = tmp_dir / f"{idx}_{orig_name}"
            docx_path = tmp_dir / f"{idx}_{clean_docx_name}"

            content = await upload.read()
            pdf_path.write_bytes(content)

            await asyncio.to_thread(
                convert_single_pdf, pdf_path, docx_path, start_page, end_page
            )
            converted_files.append((docx_path, clean_docx_name))
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Conversion error: {exc}") from exc

    if len(converted_files) == 1:
        out_path, out_name = converted_files[0]
        return FileResponse(
            path=out_path,
            filename=out_name,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )

    zip_path = tmp_dir / "converted_docx_files.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for docx_file, clean_name in converted_files:
            zf.write(docx_file, arcname=clean_name)

    return FileResponse(
        path=zip_path,
        filename=zip_path.name,
        media_type="application/zip",
    )


def main():
    parser = argparse.ArgumentParser(description="Run local PDF-to-DOCX web app.")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Port (default: 8000)")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open browser")
    args = parser.parse_args()

    url = f"http://{args.host}:{args.port}"
    if not args.no_browser:
        threading.Timer(1.2, lambda: webbrowser.open(url)).start()

    print("============================================================")
    print(f" PDF to DOCX Web App running at: {url}")
    print(" Press Ctrl+C in this window to stop the server.")
    print("============================================================")
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
