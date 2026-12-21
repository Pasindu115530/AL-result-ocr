# Sri Lankan A/L ICT Results Extraction System

A full-stack web application that extracts student examination data from Sri Lankan G.C.E. (A/L) result screenshots using **PaddleOCR**, displays the extracted records in a dashboard, skips duplicate student names, and exports the results to a formatted **Excel (`.xlsx`)** sheet.

## Features

- **Batch Image Upload**: Upload multiple `.jpg`, `.jpeg`, or `.png` result sheets at once.
- **Automatic OCR Extraction**: Extracts Student Name, NIC, Index Number, ICT Grade (`N/A` if not taken), Subject 1 & Mark 1, Subject 2 & Mark 2 (excluding Common General Test & General English), Island Rank, District Rank, District, and Z-Score.
- **Duplicate Name Prevention**: Automatically skips duplicate student names on upload and export.
- **Excel Export**: Downloads a formatted `.xlsx` file with exact columns:
  `Count | Name | NIC | Index | ICT | Subject 1 | Mark 1 | Subject 2 | Mark 2 | Island Rank | District Rank | District | Z-Score`
- **Clear Data**: One-click reset to clear all stored records and uploaded images.

## Project Structure

```text
Alict/
├── backend/                # FastAPI + PaddleOCR + SQLite + OpenPyXL
│   ├── app/
│   │   ├── main.py         # API endpoints
│   │   ├── ocr.py          # PaddleOCR preprocessing & grade badge recognition
│   │   ├── extractor.py    # Field & subject extraction logic
│   │   └── excel.py        # Excel workbook generator
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/               # Next.js + React + Tailwind CSS
│   ├── src/
│   │   ├── app/
│   │   ├── components/
│   │   └── lib/
│   └── Dockerfile
└── docker-compose.yml
```

---

## Option 1: Run with Docker (Recommended)

### Prerequisites
- [Docker Desktop](https://www.docker.com/products/docker-desktop/)

### Start the Application
From the project root directory:

```bash
docker compose up --build
```

> **Note:** On the first run, PaddleOCR downloads its English OCR models (~20 MB) before the backend starts listening on port `8000`. Wait until `Uvicorn running on http://0.0.0.0:8000` appears in the logs.

### Access the App
- **Frontend:** http://localhost:3000
- **Backend API Docs:** http://localhost:8000/docs

### Stop the Application
```bash
docker compose down
```

---

## Option 2: Run Locally (Without Docker)

### Prerequisites
- **Python 3.10** (recommended for `paddlepaddle==2.6.2`)
- **Node.js 20+**

### 1. Start the Backend
```bash
cd backend
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 2. Start the Frontend
Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:3000** in your browser.

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Health check |
| `POST` | `/api/upload` | Upload one or more result images (`files`) for OCR extraction |
| `GET` | `/api/results` | Fetch all extracted student records |
| `DELETE` | `/api/results` | Clear all extracted records and uploaded images |
| `GET` | `/api/dashboard` | Fetch summary counts and ICT grade distribution |
| `GET` | `/api/export` | Download the formatted Excel (`.xlsx`) file |
