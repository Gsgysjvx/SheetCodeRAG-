# SheetCodeRAG

Lightweight local RAG demo for Excel-like sales/product documents.

Stack:

- Frontend: vanilla HTML / CSS / JS
- Backend: Python `http.server`
- RAG: LangChain + RapidOCR + BM25 + TF-IDF rerank

## What Works

- Upload Excel / CSV / TXT / image files into the knowledge base
- OCR, chunking, retrieval, rerank
- Single-page frontend test UI
- DingTalk webhook push
- DingTalk bot bridge callback APIs

## Files You Should Keep In Git

- `server.py`
- `index.html`
- `app.js`
- `styles.css`
- `requirements.txt`
- `bootstrap.cmd`
- `serve-demo.cmd`
- `template.jpg`
- `template_based_test.xlsx`
- `README.md`
- `.gitignore`

## First-Time Setup On Another Computer

1. Clone the repo.
2. Open the project folder in terminal.
3. Run:

```bat
.\bootstrap.cmd
```

4. Start the app:

```bat
.\serve-demo.cmd
```

5. Open:

```text
http://127.0.0.1:4173
```

`serve-demo.cmd` will automatically use `.venv\Scripts\python.exe` if the local virtual environment exists.

## Included Test Assets

- `template.jpg`
- `template_based_test.xlsx`

You can directly upload `template_based_test.xlsx` in the frontend to test the RAG flow.

## Core APIs

### Query RAG

- `POST /api/rag/query`

Example:

```json
{
  "question": "我需要购买 RDS mysql 需要选择哪个 code？",
  "topK": 4
}
```

### Upload Knowledge Files

- `POST /api/upload`

Multipart field:

- `files`

### DingTalk Config

- `GET /api/dingtalk/config`
- `POST /api/dingtalk/config`

### Push Answer To DingTalk Group

- `POST /api/dingtalk/query`

### DingTalk Bot Bridge

- `POST /api/dingtalk/callback`
- `POST /api/dingtalk/invoke`
- `GET /api/dingtalk/bridge-info`

These endpoints return bot-friendly markdown reply payloads.

## DingTalk Integration Modes

### 1. Push Mode

Use webhook + secret to actively push the current answer to a DingTalk group.

### 2. Group Question -> RAG -> Group Reply

For real group bot interaction:

1. Use a DingTalk app bot or your own bridge service.
2. Configure DingTalk message events to call `POST /api/dingtalk/callback`.
3. Let this backend run the RAG query.
4. Return the generated markdown reply to the bot layer.

## Important Deployment Note

Current local address is:

```text
http://127.0.0.1:4173
```

This is fine for local testing, but DingTalk cloud services cannot call `127.0.0.1`.

To make “ask in DingTalk group and get live RAG answer” work on another computer or in production, you still need to deploy this service to a public HTTPS address and point the DingTalk bot or bridge to that URL.

## Recommended Git Flow

If this folder is not already a git repo:

```bat
git init
git add .
git commit -m "init SheetCodeRAG"
```

Then create a GitHub repo and push:

```bat
git remote add origin <your-github-repo-url>
git branch -M main
git push -u origin main
```
