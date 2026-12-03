# Power Sentinal AI — Transformer Monitoring & Predictive Maintenance

This repository contains the **Transformer Monitoring & Predictive Maintenance System** built around the frozen LSTM Autoencoder in `models/`.

- **Main Application:** [`transformer_system/`](transformer_system/)
- **Full Setup, x86_64 / ARM64 Guide & Documentation:** [`transformer_system/README.md`](transformer_system/README.md)
- **Live Frontend URL (when running):** `http://localhost:5173/`
- **Live Backend API (when running):** `http://127.0.0.1:8000` (`http://127.0.0.1:8000/docs`)

## Quick Start (x86_64 & ARM64)

### 1. Start Backend (Port `8000`)
```powershell
cd transformer_system\backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\python.exe verify_model.py
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
```

### 2. Start Frontend (`http://localhost:5173/`)
```powershell
cd transformer_system\frontend
npm install
npm run dev
```

See [`transformer_system/README.md`](transformer_system/README.md) for Linux/macOS commands, x86_64 TensorFlow vs ARM64 details, API documentation, testing commands, and the full 3-layer detection overview.
