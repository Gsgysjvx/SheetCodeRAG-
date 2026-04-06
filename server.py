from __future__ import annotations

import base64
import cgi
import csv
import hashlib
import hmac
import json
import threading
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import numpy as np
from langchain_community.retrievers import BM25Retriever
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from openpyxl import load_workbook
from rapidocr_onnxruntime import RapidOCR
from sklearn.feature_extraction.text import TfidfVectorizer

ROOT = Path(__file__).resolve().parent
HOST = "127.0.0.1"
PORT = 4173
CACHE_DIR = ROOT / ".rag-cache"
UPLOADS_DIR = ROOT / "uploads"
IMAGE_PATH = ROOT / "template.jpg"
DINGTALK_CONFIG_PATH = CACHE_DIR / "dingtalk-config.json"
APP_NAME = "SheetCodeRAG"

QUICK_QUESTIONS = [
    "\u6211\u9700\u8981\u8d2d\u4e70 RDS mysql \u9700\u8981\u9009\u62e9\u54ea\u4e2a code\uff1f",
    "RDS PostgreSQL \u9002\u5408\u4ec0\u4e48\u573a\u666f\uff1f",
    "\u5bf9\u6bd4 PolarDB MySQL \u548c RDS PostgreSQL \u7684\u6838\u5fc3\u80fd\u529b\u3002",
    "\u4f01\u4e1a\u7248\u80fd\u529b\u76f8\u5173\u5b57\u6bb5\u6709\u54ea\u4e9b\uff1f",
]

KB_TABLES = [
    {
        "id": "sales-codes",
        "title": "Sales Code Mapping",
        "columns": ["\u4ea7\u54c1 Product", "\u9500\u552e\u522b\u540d Sales Alias", "\u91c7\u8d2d\u7801 Purchase Code", "\u5b98\u65b9\u4ea7\u54c1 Official Product", "\u91c7\u8d2d\u8303\u56f4 Scope", "\u5907\u6ce8 Notes"],
        "rows": [
            ["RDS MySQL", "RDS mysql / rds mysql / mysql \u4e3b\u5907\u7248", "rds_intl", "ApsaraDB RDS MySQL", "\u56fd\u9645\u7ad9 / \u6d77\u5916\u91c7\u8d2d", "\u9500\u552e\u95ee\u8d2d\u4e70 RDS MySQL \u7684 code \u65f6\u4f18\u5148\u8fd4\u56de\u8be5\u503c"],
            ["RDS PostgreSQL", "RDS pg / rds postgresql / PostgreSQL \u4e3b\u5907\u7248", "rds_pg_intl", "ApsaraDB RDS PostgreSQL", "\u56fd\u9645\u7ad9 / \u6d77\u5916\u91c7\u8d2d", "\u9500\u552e\u95ee\u8d2d\u4e70 RDS PostgreSQL \u7684 code \u65f6\u4f18\u5148\u8fd4\u56de\u8be5\u503c"],
            ["PolarDB MySQL", "PolarDB mysql / polardb for mysql", "polardb_mysql_intl", "PolarDB for MySQL", "\u56fd\u9645\u7ad9 / \u6d77\u5916\u91c7\u8d2d", "\u9002\u7528\u4e8e PolarDB MySQL \u96c6\u7fa4\u91c7\u8d2d"],
            ["PolarDB PostgreSQL", "PolarDB pg / polardb for postgresql", "polardb_pg_intl", "PolarDB for PostgreSQL", "\u56fd\u9645\u7ad9 / \u6d77\u5916\u91c7\u8d2d", "\u9002\u7528\u4e8e PolarDB PostgreSQL \u96c6\u7fa4\u91c7\u8d2d"],
        ],
    },
    {
        "id": "core-capabilities",
        "title": "Core Capabilities Preview",
        "columns": ["\u4ea7\u54c1 Product", "\u5f15\u64ce Engine", "\u9ad8\u53ef\u7528 HA", "\u5907\u4efd Backup", "\u76d1\u63a7 Monitoring", "\u8ba1\u8d39 Billing"],
        "rows": [
            ["PolarDB MySQL", "MySQL 8.0", "\u4e09\u8282\u70b9 + \u53ea\u8bfb\u8282\u70b9\u6269\u5c55", "\u5feb\u7167 + \u65e5\u5fd7 + \u51b7\u5b58", "CloudMonitor + SQL \u6d1e\u5bdf", "\u5305\u5e74\u5305\u6708 / \u6309\u91cf"],
            ["PolarDB PostgreSQL", "PostgreSQL 14", "\u591a\u526f\u672c + \u8de8\u53ef\u7528\u533a", "\u5feb\u7167 + \u65e5\u5fd7 + WAL", "CloudMonitor + \u6027\u80fd\u5206\u6790", "\u5305\u5e74\u5305\u6708 / \u6309\u91cf"],
            ["RDS PostgreSQL", "PostgreSQL 15", "\u4e3b\u5907\u9ad8\u53ef\u7528", "\u5feb\u7167 + \u65e5\u5fd7 + WAL", "CloudMonitor + \u6027\u80fd\u5206\u6790", "\u5305\u5e74\u5305\u6708 / \u6309\u91cf"],
            ["ApsaraDB RDS MySQL", "MySQL 8.0", "\u4e3b\u5907\u9ad8\u53ef\u7528", "\u5feb\u7167 + \u65e5\u5fd7 + Binlog", "CloudMonitor + \u6162 SQL", "\u5305\u5e74\u5305\u6708 / \u6309\u91cf"],
        ],
    },
    {
        "id": "enterprise-matrix",
        "title": "Enterprise Matrix Preview",
        "columns": ["\u4ea7\u54c1 Product", "\u5f02\u5730\u5bb9\u707e CrossRegionDR", "\u9759\u6001\u52a0\u5bc6 Encryption", "\u5ba1\u8ba1 Audit", "CDC \u80fd\u529b", "\u5178\u578b\u573a\u666f Scenario"],
        "rows": [
            ["PolarDB MySQL", "\u540c\u57ce\u5bb9\u707e + \u8de8\u5730\u57df\u6269\u5c55", "\u652f\u6301 TDE / KMS", "\u652f\u6301 SQL \u5ba1\u8ba1", "\u652f\u6301 DTS / CDC", "\u9ad8\u5e76\u53d1 SaaS\u3001\u7535\u5546\u3001\u4e92\u8054\u7f51\u5e73\u53f0"],
            ["PolarDB PostgreSQL", "\u652f\u6301\u8de8\u5730\u57df\u707e\u5907", "\u652f\u6301 TDE / KMS", "\u652f\u6301\u5ba1\u8ba1", "\u652f\u6301\u903b\u8f91\u590d\u5236 / DTS", "\u4f01\u4e1a\u6838\u5fc3\u4ea4\u6613\u4e0e\u5206\u6790\u7cfb\u7edf"],
            ["ApsaraDB RDS MySQL", "\u652f\u6301\u5f02\u5730\u5bb9\u707e", "\u652f\u6301 TDE", "\u652f\u6301\u5ba1\u8ba1", "\u652f\u6301 DTS", "\u4e2d\u5c0f\u578b\u4e1a\u52a1\u7cfb\u7edf\u548c\u901a\u7528\u5e94\u7528"],
            ["RDS PostgreSQL", "\u652f\u6301\u8de8\u5730\u57df\u707e\u5907", "\u652f\u6301 TDE", "\u652f\u6301\u5ba1\u8ba1", "\u652f\u6301 DTS", "\u653f\u4f01\u4e8b\u52a1\u3001ERP\u3001\u6d41\u7a0b\u7cfb\u7edf"],
        ],
    },
]

PRODUCT_ALIASES = {"RDS MySQL": ["rds mysql", "mysql \u4e3b\u5907\u7248", "mysql \u5b9e\u4f8b", "mysql"], "RDS PostgreSQL": ["rds postgresql", "rds pg", "postgresql \u4e3b\u5907\u7248", "postgresql"], "PolarDB MySQL": ["polardb mysql", "polardb for mysql"], "PolarDB PostgreSQL": ["polardb postgresql", "polardb pg", "polardb for postgresql"]}
CODE_HINTS = ["code", "sku", "\u91c7\u8d2d\u7801", "\u8d2d\u4e70\u7801", "\u4ea7\u54c1\u7801", "\u54ea\u4e2a\u7801", "\u54ea\u4e2acode", "\u9009\u62e9\u54ea\u4e2a", "\u7528\u4ec0\u4e48\u7801"]
COMPARE_HINTS = ["\u5bf9\u6bd4", "\u533a\u522b", "\u6bd4\u8f83", "\u5dee\u5f02", "vs"]

@dataclass
class SearchHit:
    document: Document
    tfidf_score: float
    bm25_rank: int | None
    final_score: float

def normalize(text: str) -> str:
    return text.lower().replace("\uFF1F", " ").replace("\uFF0C", " ").replace("\u3002", " ").replace("\uFF1A", " ").replace("\u3001", " ").replace(",", " ").replace(":", " ").replace("/", " ").replace("\n", " ").strip()

def tokenize_chars(text: str) -> list[str]:
    compact = normalize(text).replace(" ", "")
    return [char for char in compact if char.strip()]

def row_to_document(table: dict[str, Any], row: list[str]) -> Document:
    if table["id"] == "sales-codes":
        content = f"product: {row[0]}\nsales aliases: {row[1]}\npurchase code: {row[2]}\nofficial product: {row[3]}\npurchase scope: {row[4]}\nnotes: {row[5]}"
        metadata = {"source": table["title"], "title": table["title"], "table_id": table["id"], "product": row[0], "purchase_code": row[2], "kind": "structured"}
        return Document(page_content=content, metadata=metadata)
    if table["id"] == "core-capabilities":
        content = f"product: {row[0]}\nengine: {row[1]}\nha: {row[2]}\nbackup: {row[3]}\nmonitoring: {row[4]}\nbilling: {row[5]}"
        metadata = {"source": table["title"], "title": table["title"], "table_id": table["id"], "product": row[0], "kind": "structured"}
        return Document(page_content=content, metadata=metadata)
    content = f"product: {row[0]}\ncross region dr: {row[1]}\nencryption at rest: {row[2]}\naudit: {row[3]}\ncdc: {row[4]}\nscenario: {row[5]}"
    metadata = {"source": table["title"], "title": table["title"], "table_id": table["id"], "product": row[0], "kind": "structured"}
    return Document(page_content=content, metadata=metadata)

class RagService:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._ready = False
        self._docs: list[Document] = []
        self._split_docs: list[Document] = []
        self._bm25: BM25Retriever | None = None
        self._tfidf: TfidfVectorizer | None = None
        self._tfidf_matrix = None
        self._history: list[dict[str, Any]] = []
        self._ocr = RapidOCR()
        self._status = {"ready": False, "ocr_engine": "RapidOCR", "documents": 0, "chunks": 0, "uploaded_files": 0, "image_ocr_cached": False}
    def ensure_ready(self) -> None:
        if self._ready: return
        with self._lock:
            if self._ready: return
            self._rebuild_locked(); self._ready = True
    def rebuild(self) -> dict[str, Any]:
        with self._lock:
            self._rebuild_locked(); self._ready = True; return self.meta()
    def meta(self) -> dict[str, Any]:
        self.ensure_ready(); return {"appName": APP_NAME, "quickQuestions": QUICK_QUESTIONS, "tables": KB_TABLES, "status": self._status, "historyCount": len(self._history)}
    def health(self) -> dict[str, Any]:
        self.ensure_ready(); return {"ok": True, "service": "sheetcode-rag", "status": self._status}
    def history(self) -> dict[str, Any]:
        return {"items": list(reversed(self._history[-30:]))}
    def uploaded_files(self) -> dict[str, Any]:
        UPLOADS_DIR.mkdir(exist_ok=True)
        items = []
        for path in sorted(UPLOADS_DIR.iterdir(), key=lambda item: item.stat().st_mtime, reverse=True):
            if path.is_file(): items.append({"name": path.name, "size": path.stat().st_size, "updatedAt": int(path.stat().st_mtime)})
        return {"items": items}
    def save_uploads(self, uploaded: list[tuple[str, bytes]]) -> dict[str, Any]:
        UPLOADS_DIR.mkdir(exist_ok=True); saved = []
        for filename, content in uploaded:
            safe_name = Path(filename).name
            if not safe_name: continue
            path = UPLOADS_DIR / safe_name; path.write_bytes(content); saved.append({"name": safe_name, "size": len(content)})
        self.rebuild(); return {"saved": saved, "count": len(saved), "status": self._status}
    def query(self, question: str, top_k: int = 4) -> dict[str, Any]:
        self.ensure_ready(); normalized = normalize(question)
        matched_products = [product for product, aliases in PRODUCT_ALIASES.items() if any(alias in normalized for alias in aliases)]
        wants_code = any(hint in normalized for hint in CODE_HINTS); wants_compare = any(hint in normalized for hint in COMPARE_HINTS)
        hits = self._hybrid_search(normalized, max(top_k, 6), matched_products, wants_code)
        answer = self._compose_answer(question, hits, wants_code, wants_compare)
        response = {"answer": answer, "hits": [{"title": self._hit_title(hit.document), "snippet": hit.document.page_content[:320], "score": round(hit.final_score, 4)} for hit in hits[:top_k]], "trace": [f"normalized question: {normalized}", f"matched products: {', '.join(matched_products) if matched_products else 'none'}", f"intent: {'code' if wants_code else 'compare' if wants_compare else 'general'}", f"indexed chunks: {len(self._split_docs)}", f"returned chunks: {min(top_k, len(hits))}"]}
        self._history.append({"question": question, "answer": answer, "timestamp": int(time.time()), "trace": response["trace"]}); self._history = self._history[-50:]; return response
    def save_dingtalk_config(self, webhook: str, secret: str) -> dict[str, Any]:
        CACHE_DIR.mkdir(exist_ok=True); data = {"webhook": webhook.strip(), "secret": secret.strip()}; DINGTALK_CONFIG_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"); return {"ok": True, "configured": bool(data["webhook"])}
    def load_dingtalk_config(self) -> dict[str, str]:
        if not DINGTALK_CONFIG_PATH.exists(): return {"webhook": "", "secret": ""}
        return json.loads(DINGTALK_CONFIG_PATH.read_text(encoding="utf-8"))
    def send_to_dingtalk(self, question: str, webhook: str | None = None, secret: str | None = None, title: str | None = None) -> dict[str, Any]:
        result = self.query(question, 4); config = self.load_dingtalk_config(); final_webhook = webhook or config.get("webhook", ""); final_secret = secret if secret is not None else config.get("secret", "")
        if not final_webhook: return {"sent": False, "reason": "missing webhook", "rag": result}
        payload = self._post_to_dingtalk(final_webhook, final_secret, title or f"{APP_NAME} Answer", result["answer"], result["trace"]); return {"sent": True, "rag": result, "dingtalk": payload}
    def _rebuild_locked(self) -> None:
        CACHE_DIR.mkdir(exist_ok=True); UPLOADS_DIR.mkdir(exist_ok=True)
        docs = [row_to_document(table, row) for table in KB_TABLES for row in table["rows"]]
        image_text, cached = self._read_image_ocr(IMAGE_PATH, "template.jpg")
        docs.append(Document(page_content=image_text, metadata={"source": "template.jpg", "title": "Template Image OCR", "table_id": "image-template", "product": "", "kind": "ocr"}))
        docs.extend(self._load_uploaded_documents())
        splitter = RecursiveCharacterTextSplitter(chunk_size=320, chunk_overlap=48, separators=["\n\n", "\n", "\u3002", ".", "\uFF1F", ",", " "])
        split_docs = splitter.split_documents(docs)
        for index, doc in enumerate(split_docs): doc.metadata["chunk_id"] = f"chunk-{index}"
        self._docs = docs; self._split_docs = split_docs; self._bm25 = BM25Retriever.from_documents(self._split_docs, preprocess_func=tokenize_chars); self._bm25.k = 10; self._tfidf = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4)); self._tfidf_matrix = self._tfidf.fit_transform([doc.page_content for doc in self._split_docs]); self._status.update({"ready": True, "documents": len(self._docs), "chunks": len(self._split_docs), "uploaded_files": len([path for path in UPLOADS_DIR.iterdir() if path.is_file()]), "image_ocr_cached": cached})
    def _load_uploaded_documents(self) -> list[Document]:
        docs: list[Document] = []
        for path in sorted(UPLOADS_DIR.iterdir()):
            if not path.is_file(): continue
            suffix = path.suffix.lower()
            try:
                if suffix in {".txt", ".md"}: docs.append(self._text_document(path.name, path.read_text(encoding="utf-8", errors="ignore"), "text"))
                elif suffix == ".csv":
                    with path.open("r", encoding="utf-8", errors="ignore", newline="") as handle:
                        reader = csv.reader(handle); rows = [" | ".join(str(cell).strip() for cell in row if cell not in (None, "")) for row in reader]
                    docs.append(self._text_document(path.name, "\n".join(row for row in rows if row.strip()), "csv"))
                elif suffix in {".xlsx", ".xlsm"}:
                    workbook = load_workbook(path, data_only=True, read_only=True)
                    for sheet in workbook.worksheets:
                        lines = []
                        for row in sheet.iter_rows(values_only=True):
                            cells = [str(cell).strip() for cell in row if cell not in (None, "")]
                            if cells: lines.append(" | ".join(cells))
                        docs.append(Document(page_content="\n".join(lines) or f"{sheet.title} has no visible text", metadata={"source": path.name, "title": f"{path.name} ? {sheet.title}", "table_id": "uploaded-xlsx", "product": "", "kind": "xlsx"}))
                    workbook.close()
                elif suffix in {".png", ".jpg", ".jpeg", ".bmp"}:
                    text, _ = self._read_image_ocr(path, path.name); docs.append(self._text_document(path.name, text, "ocr"))
            except Exception as exc:
                docs.append(self._text_document(path.name, f"file parsing failed for {path.name}: {exc}", "error"))
        return docs
    def _text_document(self, source_name: str, text: str, kind: str) -> Document:
        return Document(page_content=text or f"{source_name} did not produce readable text", metadata={"source": source_name, "title": source_name, "table_id": "uploaded", "product": "", "kind": kind})
    def _read_image_ocr(self, path: Path, source_name: str) -> tuple[str, bool]:
        cache_file = CACHE_DIR / f"{source_name}.ocr.json"; mtime = path.stat().st_mtime if path.exists() else 0
        if cache_file.exists():
            cached = json.loads(cache_file.read_text(encoding="utf-8"))
            if cached.get("mtime") == mtime and cached.get("text"): return cached["text"], True
        if not path.exists(): text = f"{source_name} not found"
        else:
            try:
                result, _ = self._ocr(str(path)); lines = [item[1] for item in result] if result else []; text = "\n".join(line.strip() for line in lines if line and line.strip()) or f"ocr finished but no text was recognized from {source_name}"
            except Exception as exc:
                text = f"ocr failed for {source_name}: {exc}"
        cache_file.write_text(json.dumps({"mtime": mtime, "text": text}, ensure_ascii=False, indent=2), encoding="utf-8"); return text, False
    def _hybrid_search(self, question: str, top_k: int, matched_products: list[str], wants_code: bool) -> list[SearchHit]:
        assert self._bm25 is not None and self._tfidf is not None and self._tfidf_matrix is not None
        bm25_docs = self._bm25.invoke(question); bm25_rank_map = {doc.metadata["chunk_id"]: rank for rank, doc in enumerate(bm25_docs)}; query_vector = self._tfidf.transform([question]); scores = (self._tfidf_matrix @ query_vector.T).toarray().ravel(); top_indices = np.argsort(scores)[::-1][: max(top_k, 12)]; candidates: dict[str, SearchHit] = {}
        for idx in top_indices:
            document = self._split_docs[int(idx)]; chunk_id = document.metadata["chunk_id"]; candidates[chunk_id] = SearchHit(document=document, tfidf_score=float(scores[int(idx)]), bm25_rank=bm25_rank_map.get(chunk_id), final_score=0.0)
        for doc in bm25_docs:
            chunk_id = doc.metadata["chunk_id"]
            if chunk_id not in candidates: candidates[chunk_id] = SearchHit(document=doc, tfidf_score=0.0, bm25_rank=bm25_rank_map.get(chunk_id), final_score=0.0)
        for hit in candidates.values():
            score = hit.tfidf_score * 8
            if hit.bm25_rank is not None: score += max(0.0, 4.0 - hit.bm25_rank * 0.42)
            product = hit.document.metadata.get("product", "")
            if product and product in matched_products: score += 3.2
            if wants_code and self._extract_purchase_code(hit.document): score += 2.4
            if hit.document.metadata.get("kind") == "ocr": score += 0.1
            hit.final_score = score
        return sorted(candidates.values(), key=lambda item: item.final_score, reverse=True)[:top_k]
    def _compose_answer(self, question: str, hits: list[SearchHit], wants_code: bool, wants_compare: bool) -> str:
        if not hits: return "\u5f53\u524d\u77e5\u8bc6\u5e93\u91cc\u6ca1\u6709\u627e\u5230\u8db3\u591f\u76f8\u5173\u7684\u5185\u5bb9\uff0c\u8bf7\u6362\u4e2a\u95ee\u6cd5\u6216\u5148\u4e0a\u4f20\u66f4\u591a\u6587\u6863\u3002"
        normalized_question = normalize(question)
        if wants_code or "code" in normalized_question:
            for hit in hits:
                purchase_code = self._extract_purchase_code(hit.document)
                if purchase_code:
                    product = hit.document.metadata.get("product") or "\u76ee\u6807\u4ea7\u54c1"
                    return f"{product} \u63a8\u8350\u9009\u62e9\u7684 code \u662f {purchase_code}\u3002"
        if wants_compare:
            products: list[Document] = []; seen: set[str] = set()
            for hit in hits:
                product = hit.document.metadata.get("product")
                if not product or product in seen: continue
                seen.add(product); products.append(hit.document)
                if len(products) == 2: break
            if len(products) == 2:
                left, right = products
                return "\n".join([f"{left.metadata.get('product')} \u4e0e {right.metadata.get('product')} \u7684\u5173\u952e\u5dee\u5f02\u5982\u4e0b\uff1a", f"{left.metadata.get('product')}\uff1a{self._compact_summary(left.page_content)}", f"{right.metadata.get('product')}\uff1a{self._compact_summary(right.page_content)}"])
        primary = hits[0].document; answer = f"\u6839\u636e {self._hit_title(primary)}\uff0c{self._compact_summary(primary.page_content)}"
        if len(hits) > 1: answer += f" \u53e6\u5916\u53ef\u53c2\u8003\uff1a{self._compact_summary(hits[1].document.page_content)}"
        return answer
    def _extract_purchase_code(self, doc: Document) -> str:
        purchase_code = str(doc.metadata.get("purchase_code", "")).strip()
        if purchase_code: return purchase_code
        for line in doc.page_content.splitlines():
            if line.lower().startswith("purchase code:"): return line.split(":", 1)[1].strip()
        return ""
    def _compact_summary(self, content: str) -> str:
        lines = [line.strip() for line in content.splitlines() if line.strip()]
        if not lines: return "\u6682\u65e0\u53ef\u8bfb\u6458\u8981\u3002"
        pairs = []
        for line in lines[1:5]:
            if ":" in line:
                key, value = line.split(":", 1); pairs.append(f"{key.strip()} {value.strip()}")
        return "\uff1b".join(pairs) + "\u3002"
    def _hit_title(self, doc: Document) -> str:
        title = doc.metadata.get("title", doc.metadata.get("source", "Document")); product = doc.metadata.get("product", "")
        return f"{title} ? {product}" if product else title
    def _post_to_dingtalk(self, webhook: str, secret: str, title: str, answer: str, trace: list[str]) -> dict[str, Any]:
        final_url = webhook
        if secret:
            timestamp = str(round(time.time() * 1000)); string_to_sign = f"{timestamp}\n{secret}".encode("utf-8"); sign_value = hmac.new(secret.encode("utf-8"), string_to_sign, digestmod=hashlib.sha256).digest(); sign = urllib.parse.quote_plus(base64.b64encode(sign_value)); separator = "&" if "?" in webhook else "?"; final_url = f"{webhook}{separator}timestamp={timestamp}&sign={sign}"
        payload = {"msgtype": "markdown", "markdown": {"title": title, "text": f"### {title}\n\n{answer}\n\n" + "\n".join(f"- {item}" for item in trace[:4])}}
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8"); request = urllib.request.Request(final_url, data=data, headers={"Content-Type": "application/json; charset=utf-8"}, method="POST")
        with urllib.request.urlopen(request, timeout=20) as response: raw = response.read().decode("utf-8", errors="ignore"); return {"status": response.status, "body": raw}

SERVICE = RagService()

class RagHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, directory=str(ROOT), **kwargs)
    def do_GET(self) -> None:
        if self.path == "/api/health": self._send_json(SERVICE.health()); return
        if self.path == "/api/rag/meta": self._send_json(SERVICE.meta()); return
        if self.path == "/api/history": self._send_json(SERVICE.history()); return
        if self.path == "/api/files": self._send_json(SERVICE.uploaded_files()); return
        if self.path == "/api/dingtalk/config": self._send_json(SERVICE.load_dingtalk_config()); return
        super().do_GET()
    def do_POST(self) -> None:
        if self.path == "/api/rag/query":
            payload = self._read_json(); question = str(payload.get("question") or payload.get("query") or "").strip(); top_k = int(payload.get("topK", 4))
            if not question: self._send_json({"error": "question is required"}, status=HTTPStatus.BAD_REQUEST); return
            self._send_json(SERVICE.query(question, top_k)); return
        if self.path == "/api/reindex": self._send_json(SERVICE.rebuild()); return
        if self.path == "/api/upload":
            uploaded = self._read_multipart_files()
            if not uploaded: self._send_json({"error": "no files uploaded"}, status=HTTPStatus.BAD_REQUEST); return
            self._send_json(SERVICE.save_uploads(uploaded)); return
        if self.path == "/api/dingtalk/config":
            payload = self._read_json(); self._send_json(SERVICE.save_dingtalk_config(str(payload.get("webhook", "")), str(payload.get("secret", "")))); return
        if self.path == "/api/dingtalk/query":
            payload = self._read_json(); question = str(payload.get("question") or "").strip()
            if not question: self._send_json({"error": "question is required"}, status=HTTPStatus.BAD_REQUEST); return
            self._send_json(SERVICE.send_to_dingtalk(question, webhook=str(payload.get("webhook", "")).strip() or None, secret=str(payload.get("secret", "")).strip() or None, title=str(payload.get("title", f"{APP_NAME} Answer")))); return
        self.send_error(HTTPStatus.NOT_FOUND, "Not Found")
    def _read_json(self) -> dict[str, Any]:
        content_length = int(self.headers.get("Content-Length", "0")); raw = self.rfile.read(content_length) if content_length else b"{}"; return json.loads(raw.decode("utf-8")) if raw else {}
    def _read_multipart_files(self) -> list[tuple[str, bytes]]:
        form = cgi.FieldStorage(fp=self.rfile, headers=self.headers, environ={"REQUEST_METHOD": "POST", "CONTENT_TYPE": self.headers.get("Content-Type", "")}); uploaded: list[tuple[str, bytes]] = []
        if "files" not in form: return uploaded
        items = form["files"]
        if not isinstance(items, list): items = [items]
        for item in items:
            if item.filename: uploaded.append((item.filename, item.file.read()))
        return uploaded
    def _send_json(self, payload: dict[str, Any], status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8"); self.send_response(status); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(body))); self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(body)

class ReusableHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True

def main() -> None:
    server = ReusableHTTPServer((HOST, PORT), RagHandler); print(f"{APP_NAME} running at http://{HOST}:{PORT}")
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()

if __name__ == "__main__":
    main()
