# Local PDF to DOCX Web App

A lightweight, 100% offline local web application to convert PDF files into editable Word (`.docx`) documents directly on your PC.

## Quick Start (Windows)

1. Extract this ZIP folder anywhere on your PC (e.g., `C:\Tools\pdf2docx-web`).
2. Open a terminal in that folder and run:
   ```cmd
   run.bat
   ```
   *(Or double-click `run.bat` directly.)*
3. On the **first run**, `run.bat` automatically creates a `.venv` virtual environment and installs the required Python packages. Subsequent runs start immediately.
4. Your browser will automatically open at `http://127.0.0.1:8000`.
5. Press `Ctrl+C` in the terminal window when you are done to stop the server.

## Quick Start (macOS / Linux / WSL)

```bash
chmod +x run.sh
./run.sh
```

## Optional Command-Line Arguments

You can pass flags directly to `run.bat` or `./run.sh`:

- Change the port (useful if port 8000 is busy):
  ```cmd
  run.bat --port 8080
  ```
- Start without auto-opening a browser tab:
  ```cmd
  run.bat --no-browser
  ```
- Allow access from other devices on your local Wi-Fi/LAN:
  ```cmd
  run.bat --host 0.0.0.0 --port 8000
  ```

## Features

- **Single PDF** converts and downloads directly as `.docx`.
- **Multiple PDFs** convert as a batch and download in a single `.zip` archive.
- **Optional Page Range** lets you convert only specific pages (1-based).
- **100% Local & Private** — temporary files are deleted automatically after each download.

## Note on Scanned PDFs

`pdf2docx` works best on digital PDFs (documents with selectable text, tables, and images). Scanned image-only PDFs will be placed into the `.docx` as images unless pre-processed with an OCR tool.
