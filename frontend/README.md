# FOLIO â€” Frontend

The frontend for **FOLIO â€” A Space for Thoughtful Research**, a research-document assistant built with React, TypeScript, and Vite.

FOLIO provides a focused interface for managing research documents and asking questions against their contents. It communicates with the FastAPI backend for document uploads, retrieval, and answer generation.

## Features

- **Overview** â€” A central starting point for the research workspace.
- **Documents** â€” Upload and view research documents.
- **Research Workspace** â€” Ask questions about uploaded documents and review answers with source references.
- **Responsive interface** â€” A clean, editorial-style layout designed for focused research.
- **Markdown rendering** â€” Supports formatted answers and GitHub Flavored Markdown.

## Technology Stack

| Technology | Purpose |
|---|---|
| React 19 | UI framework |
| TypeScript | Type-safe application development |
| Vite | Development server and build tooling |
| Tailwind CSS 4 | Styling |
| React Router | Client-side navigation |
| Axios | Backend HTTP requests |
| React Markdown | Markdown rendering |
| Remark GFM | GitHub Flavored Markdown support |
| Lucide React | Icons |

## Project Structure

```text
frontend/
â”œâ”€â”€ public/
â”œâ”€â”€ src/
â”‚   â”œâ”€â”€ App.tsx
â”‚   â”œâ”€â”€ App.css
â”‚   â”œâ”€â”€ DocumentsPage.tsx
â”‚   â”œâ”€â”€ ResearchWorkspace.tsx
â”‚   â”œâ”€â”€ index.css
â”‚   â””â”€â”€ main.tsx
â”œâ”€â”€ index.html
â”œâ”€â”€ package.json
â”œâ”€â”€ package-lock.json
â”œâ”€â”€ vite.config.ts
â””â”€â”€ ...
```

## Prerequisites

Before running the frontend, ensure you have:

- Node.js installed
- npm installed
- The FOLIO backend configured and available

## Getting Started

### 1. Navigate to the frontend directory

From the project root:

```powershell
cd frontend
```

### 2. Install dependencies

```powershell
npm install
```

### 3. Start the development server

```powershell
npm run dev -- --host=127.0.0.1
```

Open the application at:

```text
http://localhost:5173/
```

The frontend requires the FastAPI backend to be running for document uploads and research queries.

## Running the Backend

Open a separate terminal at the project root and run:

```powershell
python -m uvicorn app.api.main:app --reload --host 127.0.0.1 --port 8000
```

The backend will be available at:

```text
http://127.0.0.1:8000
```

During development, the Vite configuration proxies `/api` and `/health` requests to the backend.

## Available Scripts

Run these commands from the `frontend/` directory.

| Command | Description |
|---|---|
| `npm run dev` | Starts the Vite development server |
| `npm run build` | Builds the production frontend |
| `npm run lint` | Runs ESLint |
| `npm run format` | Formats frontend files using Prettier |
| `npm run format:check` | Checks frontend formatting |
| `npm run preview` | Previews the production build locally |

### Production Build

To create a production build:

```powershell
npm run build
```

The generated files are placed in the `dist/` directory.

### Linting

To check the frontend code:

```powershell
npm run lint
```

## Backend Integration

The frontend communicates with the FastAPI backend for its core functionality.

| Backend endpoint | Purpose |
|---|---|
| `GET /health` | Checks backend availability |
| `POST /api/v1/documents/upload` | Uploads and processes research documents |
| `POST /api/v1/query` | Submits research questions and retrieves grounded answers |

The backend is responsible for document ingestion, persistent storage, retrieval, answer generation, and source attribution.

## Development Notes

- Run the backend and frontend in separate terminals.
- Keep backend configuration in the root `.env` file.
- Do not place backend secrets or API keys in frontend environment variables.
- The frontend development proxy is configured in `vite.config.ts`.
- The frontend build output is generated in `dist/` and should not be committed to Git.

## Project Status

The FOLIO frontend currently includes three primary destinations:

1. Overview
2. Documents
3. Research Workspace

The frontend is integrated with the FastAPI backend for document uploads and research queries.

Further work can focus on deployment, production hardening, accessibility, and refinements to the research workflow.
