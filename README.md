# AI Chat Application

## Overview

This project provides a FastAPI backend and a Streamlit frontend for a multi-threaded AI chat application with persistent SQLite storage and Gemini-powered responses.

## Setup

1. Create a Python environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Copy `.env.example` to `.env` and set your `GEMINI_API_KEY`.

## Run Backend

```bash
uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

## Run Frontend

```bash
streamlit run frontend/app.py
```

## Features

- Multiple chat threads
- Thread switching in sidebar
- Universal memory across all threads
- Cross-thread search
- Persistent SQLite chat history
- Gemini API responses
- Streamlit chat UI
- Automatic SQLite creation
- CORS enabled
