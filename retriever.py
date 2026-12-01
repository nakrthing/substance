"""
retriever.py - Corpus chunking, saved index, and F1 retrieval (TF-IDF, BM25, Embeddings, Hybrid RRF).

Supports two corpus sources under data/corpus/:
  1. Blender Manual (.rst) shader node docs:
     - Strips noisy figure/image-table directives and RST markup
     - Chunks by RST section headings (==== / ----)
  2. Blender 5.3 Python API (.html) docs (ShaderNode, gotchas, quickstart):
     - Extracts only <article> using BeautifulSoup
     - Chunks by <section> / <h2>-<h3> headings

Saves reusable index artifacts under data/index/:
  - chunks.json         : chunk text + metadata (source, category, doc_title, node_id, section, file_path)
  - lexical_index.json  : tokenized corpus, document frequencies, doc lengths for TF-IDF & BM25
  - embeddings.npy      : L2-normalized Gemini embedding matrix
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import time
import warnings
from collections import Counter
from pathlib import Path
from typing import Any, Optional

import numpy as np
from bs4 import BeautifulSoup
from dotenv import load_dotenv

warnings.filterwarnings("ignore")
from google import genai
from google.genai import types

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

CORPUS_DIR = ROOT_DIR / "data" / "corpus"
INDEX_DIR = ROOT_DIR / "data" / "index"
EMBED_CACHE_PATH = ROOT_DIR / ".cache" / "query_embeddings.json"

CHUNKS_PATH = INDEX_DIR / "chunks.json"
LEXICAL_PATH = INDEX_DIR / "lexical_index.json"
EMBEDDINGS_PATH = INDEX_DIR / "embeddings.npy"

EMBED_MODEL = "gemini-embedding-001"
MAX_CHUNK_CHARS = 1500
CHUNK_OVERLAP = 150
MIN_CHUNK_CHARS = 45

_TOKEN_RE = re.compile(r"[a-z0-9_]+(?:-[a-z0-9_]+)*")
_EMBED_CLIENT = None
_LOADED_INDEX: Optional[dict[str, Any]] = None


# ---------------------------------------------------------------------------
# Tokenization & text helpers
# ---------------------------------------------------------------------------

def tokenize(text: str) -> list[str]:
    """Lowercase tokenizer preserving underscores and internal hyphens (e.g., ShaderNodeTexVoronoi, DISTANCE_TO_EDGE)."""
    return _TOKEN_RE.findall(text.lower())


def _split_long_text(text: str, max_chars: int = MAX_CHUNK_CHARS, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """Split a long section on paragraph/line boundaries so chunks stay readable and bounded."""
    text = text.strip()
    if len(text) <= max_chars:
        return [text] if text else []

    paragraphs = [p.strip() for p in re.split(r"\n{2,}", text) if p.strip()]
    pieces: list[str] = []
    current = ""

    for para in paragraphs:
        if len(para) > max_chars:
            # Flush current buffer first, then hard-split oversized paragraph on lines/chars
            if current:
                pieces.append(current)
                current = ""
            start = 0
            while start < len(para):
                end = min(len(para), start + max_chars)
                pieces.append(para[start:end].strip())
                if end == len(para):
                    break
                start = max(start + 1, end - overlap)
            continue

        candidate = f"{current}\n\n{para}" if current else para
        if len(candidate) <= max_chars:
            current = candidate
        else:
            if current:
                pieces.append(current)
            tail = current[-overlap:].strip() if current and overlap > 0 else ""
            current = f"{tail}\n\n{para}" if tail and len(tail) + len(para) + 2 <= max_chars else para

    if current:
        pieces.append(current)
    return pieces


# ---------------------------------------------------------------------------
# 1. Blender Manual (.rst) parser & heading chunker
# ---------------------------------------------------------------------------

def _clean_rst_text(raw: str) -> str:
    """Strip figure/image/toctree directives and simplify inline RST roles."""
    lines = raw.splitlines()
    cleaned: list[str] = []
    skip_indent: Optional[int] = None

    skip_directives = (
        ".. figure::",
        ".. image::",
        ".. list-table::",
        ".. toctree::",
        ".. include::",
        ".. ---",
    )

    for line in lines:
        stripped = line.lstrip()
        indent = len(line) - len(stripped)

        if skip_indent is not None:
            if stripped == "" or indent > skip_indent:
                continue
            skip_indent = None

        if any(stripped.startswith(d) for d in skip_directives):
            skip_indent = indent
            continue

        # Skip pure reference anchor targets like `.. _bpy.types.ShaderNodeBump:`
        if re.match(r"^\.\.\s+_[^:]+:\s*$", stripped):
            continue

        # Keep admonition headers readable (`.. note::` -> `Note:`)
        m_adm = re.match(r"^\.\.\s+(note|tip|warning|important|seealso)::\s*(.*)$", stripped, re.I)
        if m_adm:
            label = m_adm.group(1).capitalize()
            rest = m_adm.group(2).strip()
            cleaned.append(f"{label}: {rest}" if rest else f"{label}:")
            continue

        cleaned.append(line)

    text = "\n".join(cleaned)
    # Inline RST roles: :ref:`Label <target>` -> Label, :term:`IOR` -> IOR, :abbr:`BSDF (...)` -> BSDF (...)
    text = re.sub(r":[a-zA-Z0-9_-]+:`([^`<]+?)\s*<[^>]+>`", r"\1", text)
    text = re.sub(r":[a-zA-Z0-9_-]+:`([^`]+)`", r"\1", text)
    # External links `Label <https://...>`__ -> Label
    text = re.sub(r"`([^`<]+?)\s*<https?://[^>]+>`__?", r"\1", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_rst_file(path: Path) -> list[dict[str, Any]]:
    """Parse a Blender Manual .rst file and chunk it by RST section headings (==== / ----)."""
    raw = path.read_text(encoding="utf-8", errors="ignore")

    # Extract Blender node bl_idname if present on anchor line
    node_match = re.search(r"bpy\.types\.(ShaderNode\w+)", raw)
    node_id = node_match.group(1) if node_match else ""

    # Determine category from folder under shader_nodes/
    rel = path.relative_to(CORPUS_DIR)
    parts = rel.parts
    if "shader_nodes" in parts:
        idx = parts.index("shader_nodes")
        category = parts[idx + 1] if idx + 2 < len(parts) else "general"
    else:
        category = "manual"

    # Extract document title (often bounded by *** or ===)
    title_match = re.search(r"^\*{3,}\n(.+?)\n\*{3,}$", raw, re.M)
    doc_title = title_match.group(1).strip() if title_match else path.stem.replace("_", " ").title()

    cleaned = _clean_rst_text(raw)
    # Remove the top title banner so it doesn't become an empty section
    cleaned = re.sub(r"^\*{3,}\n.+?\n\*{3,}\s*", "", cleaned, count=1, flags=re.M)

    lines = cleaned.splitlines()
    sections: list[tuple[str, list[str]]] = []
    current_heading = "Overview"
    current_lines: list[str] = []

    i = 0
    while i < len(lines):
        if (
            i + 1 < len(lines)
            and lines[i].strip()
            and re.match(r"^[=\-~^]{3,}\s*$", lines[i + 1])
            and len(lines[i + 1].strip()) >= min(3, len(lines[i].strip()))
        ):
            if current_lines:
                sections.append((current_heading, current_lines))
            current_heading = lines[i].strip()
            current_lines = []
            i += 2
            continue
        current_lines.append(lines[i])
        i += 1

    if current_lines:
        sections.append((current_heading, current_lines))

    chunks: list[dict[str, Any]] = []
    for sec_name, sec_lines in sections:
        body = "\n".join(sec_lines).strip()
        if len(body) < MIN_CHUNK_CHARS:
            continue
        header = f"[{doc_title}" + (f" ({node_id})" if node_id else "") + f" — {sec_name}]"
        for part_idx, piece in enumerate(_split_long_text(body)):
            sec_label = f"{sec_name} (part {part_idx + 1})" if part_idx > 0 else sec_name
            chunks.append({
                "file_path": str(rel),
                "source": "blender_manual",
                "category": category,
                "doc_title": doc_title,
                "node_id": node_id,
                "section": sec_label,
                "text": f"{header}\n{piece}",
            })
    return chunks


# ---------------------------------------------------------------------------
# 2. Blender 5.3 Python API (.html) parser & heading chunker
# ---------------------------------------------------------------------------

def chunk_html_file(path: Path) -> list[dict[str, Any]]:
    """Extract only <article> using BeautifulSoup and chunk by <section> / <h2>-<h3> headings."""
    raw = path.read_text(encoding="utf-8", errors="ignore")
    soup = BeautifulSoup(raw, "html.parser")

    article = soup.find("article") or soup.find("main") or soup.body
    if article is None:
        return []

    # Strip non-content tags and Sphinx permalink icons ('¶')
    for tag in article.find_all(["script", "style", "img", "svg", "nav"]):
        tag.decompose()
    for a in article.find_all("a", class_="headerlink"):
        a.decompose()

    rel = path.relative_to(CORPUS_DIR)
    stem = path.stem

    # Determine category and node_id from path/filename
    if "ShaderNode" in rel.parts:
        category = "ShaderNode"
    elif stem.startswith("info_gotchas_"):
        category = "gotchas"
    elif stem == "info_quickstart":
        category = "quickstart"
    else:
        category = "python_api"

    node_match = re.search(r"(ShaderNode\w+|InlineShaderNodes)", stem)
    node_id = node_match.group(1) if node_match else ""

    h1 = article.find("h1")
    doc_title = h1.get_text(" ", strip=True) if h1 else stem

    # Collect leaf/inner <section> blocks or split by h2/h3 headings
    sections_data: list[tuple[str, str]] = []
    all_sections = article.find_all("section")

    if all_sections:
        for sec in all_sections:
            heading_tag = sec.find(["h1", "h2", "h3"], recursive=False)
            sec_title = heading_tag.get_text(" ", strip=True) if heading_tag else "Overview"

            # Extract only direct text content belonging to this section (excluding nested <section>s)
            parts: list[str] = []
            for child in sec.children:
                if getattr(child, "name", None) in ("section", "h1", "h2", "h3"):
                    continue
                if hasattr(child, "get_text"):
                    txt = child.get_text("\n", strip=True)
                else:
                    txt = str(child).strip()
                if txt:
                    parts.append(txt)

            body = "\n\n".join(parts).strip()
            body = re.sub(r"\n{3,}", "\n\n", body)
            if len(body) >= MIN_CHUNK_CHARS:
                sections_data.append((sec_title, body))
    else:
        full_text = article.get_text("\n", strip=True)
        if len(full_text) >= MIN_CHUNK_CHARS:
            sections_data.append(("Overview", full_text))

    chunks: list[dict[str, Any]] = []
    for sec_name, body in sections_data:
        header = f"[{doc_title}" + (f" ({node_id})" if node_id and node_id not in doc_title else "") + f" — {sec_name}]"
        for part_idx, piece in enumerate(_split_long_text(body)):
            sec_label = f"{sec_name} (part {part_idx + 1})" if part_idx > 0 else sec_name
            chunks.append({
                "file_path": str(rel),
                "source": "python_api",
                "category": category,
                "doc_title": doc_title,
                "node_id": node_id,
                "section": sec_label,
                "text": f"{header}\n{piece}",
            })
    return chunks


def load_corpus_chunks(corpus_dir: Path = CORPUS_DIR) -> list[dict[str, Any]]:
    """Walk corpus_dir recursively and chunk all .rst and .html documents."""
    chunks: list[dict[str, Any]] = []
    for path in sorted(corpus_dir.rglob("*")):
        if not path.is_file():
            continue
        suffix = path.suffix.lower()
        if suffix == ".rst":
            chunks.extend(chunk_rst_file(path))
        elif suffix == ".html":
            chunks.extend(chunk_html_file(path))

    for idx, chunk in enumerate(chunks):
        chunk["chunk_id"] = idx
    return chunks


# ---------------------------------------------------------------------------
# 3. Gemini Embeddings helper (batched + cached)
# ---------------------------------------------------------------------------

def _get_embed_client():
    global _EMBED_CLIENT
    if _EMBED_CLIENT is None:
        key = os.environ.get("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("Set GEMINI_API_KEY in .env to compute embeddings.")
        _EMBED_CLIENT = genai.Client(api_key=key)
    return _EMBED_CLIENT


def _embed_texts(texts: list[str], task_type: str = "RETRIEVAL_DOCUMENT", batch_size: int = 80) -> np.ndarray:
    """Embed a list of texts via Gemini and return L2-normalized float32 vectors."""
    client = _get_embed_client()
    all_vecs: list[list[float]] = []

    for start in range(0, len(texts), batch_size):
        batch = texts[start : start + batch_size]
        for attempt in range(6):
            try:
                resp = client.models.embed_content(
                    model=EMBED_MODEL,
                    contents=batch,
                    config=types.EmbedContentConfig(task_type=task_type),
                )
                all_vecs.extend([e.values for e in resp.embeddings])
                break
            except Exception as err:
                msg = str(err)
                if ("429" in msg or "RESOURCE_EXHAUSTED" in msg) and attempt < 5:
                    time.sleep(min(40, 4 * (2 ** attempt)))
                    continue
                raise RuntimeError(f"Embedding call failed: {msg[:180]}")

    mat = np.array(all_vecs, dtype=np.float32)
    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1.0, norms)
    return mat / norms


def _embed_query(query: str) -> np.ndarray:
    """Embed a single search query (with local disk cache for speed and quota savings)."""
    cache_key = hashlib.sha256(f"{EMBED_MODEL}|QUERY|{query}".encode()).hexdigest()
    cache: dict[str, list[float]] = {}
    if EMBED_CACHE_PATH.exists():
        try:
            cache = json.loads(EMBED_CACHE_PATH.read_text())
        except Exception:
            cache = {}

    if cache_key in cache:
        return np.array(cache[cache_key], dtype=np.float32)

    vec = _embed_texts([query], task_type="RETRIEVAL_QUERY", batch_size=1)[0]
    cache[cache_key] = vec.tolist()
    EMBED_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    EMBED_CACHE_PATH.write_text(json.dumps(cache))
    return vec


# ---------------------------------------------------------------------------
# 4. Build, save, and load reusable search index
# ---------------------------------------------------------------------------

def build_index(force: bool = False, include_embeddings: bool = True) -> dict[str, Any]:
    """Build and save chunks.json, lexical_index.json, and embeddings.npy under data/index/."""
    global _LOADED_INDEX
    INDEX_DIR.mkdir(parents=True, exist_ok=True)

    if not force and CHUNKS_PATH.exists() and LEXICAL_PATH.exists() and (not include_embeddings or EMBEDDINGS_PATH.exists()):
        return load_index()

    chunks = load_corpus_chunks(CORPUS_DIR)
    tokenized_docs = [tokenize(c["text"]) for c in chunks]
    doc_lens = [len(toks) for toks in tokenized_docs]
    avgdl = sum(doc_lens) / max(1, len(doc_lens))

    df: Counter[str] = Counter()
    tf_docs: list[dict[str, int]] = []
    for toks in tokenized_docs:
        counts = Counter(toks)
        tf_docs.append(dict(counts))
        for term in counts:
            df[term] += 1

    CHUNKS_PATH.write_text(json.dumps(chunks, indent=2), encoding="utf-8")
    LEXICAL_PATH.write_text(
        json.dumps({
            "num_docs": len(chunks),
            "avgdl": avgdl,
            "doc_lens": doc_lens,
            "df": dict(df),
            "tf_docs": tf_docs,
        }),
        encoding="utf-8",
    )

    embeddings: Optional[np.ndarray] = None
    if include_embeddings:
        embeddings = _embed_texts([c["text"] for c in chunks], task_type="RETRIEVAL_DOCUMENT")
        np.save(EMBEDDINGS_PATH, embeddings)

    _LOADED_INDEX = {
        "chunks": chunks,
        "num_docs": len(chunks),
        "avgdl": avgdl,
        "doc_lens": doc_lens,
        "df": dict(df),
        "tf_docs": tf_docs,
        "embeddings": embeddings,
    }
    return _LOADED_INDEX


def load_index() -> dict[str, Any]:
    """Load the saved search index from disk (building lexical index automatically if missing)."""
    global _LOADED_INDEX
    if _LOADED_INDEX is not None:
        return _LOADED_INDEX

    if not CHUNKS_PATH.exists() or not LEXICAL_PATH.exists():
        return build_index(force=True, include_embeddings=False)

    chunks = json.loads(CHUNKS_PATH.read_text(encoding="utf-8"))
    lex = json.loads(LEXICAL_PATH.read_text(encoding="utf-8"))
    embeddings = np.load(EMBEDDINGS_PATH) if EMBEDDINGS_PATH.exists() else None

    _LOADED_INDEX = {
        "chunks": chunks,
        "num_docs": lex["num_docs"],
        "avgdl": lex["avgdl"],
        "doc_lens": lex["doc_lens"],
        "df": lex["df"],
        "tf_docs": lex["tf_docs"],
        "embeddings": embeddings,
    }
    return _LOADED_INDEX


# ---------------------------------------------------------------------------
# 5. Field filtering & Retrieval methods (TF-IDF, BM25, Embeddings, Hybrid RRF)
# ---------------------------------------------------------------------------

def _matches_filters(chunk: dict[str, Any], filters: Optional[dict[str, str]]) -> bool:
    if not filters:
        return True
    for field, expected in filters.items():
        if not expected:
            continue
        val = str(chunk.get(field, "")).lower()
        exp = str(expected).lower()
        if field in ("node_id", "section", "doc_title"):
            if exp not in val:
                return False
        elif val != exp:
            return False
    return True


def _candidate_indices(index: dict[str, Any], filters: Optional[dict[str, str]]) -> list[int]:
    return [i for i, c in enumerate(index["chunks"]) if _matches_filters(c, filters)]


def search_tfidf(
    query: str,
    top_k: int = 5,
    filters: Optional[dict[str, str]] = None,
) -> list[dict[str, Any]]:
    """Rank chunks using TF-IDF cosine similarity."""
    index = load_index()
    q_tokens = tokenize(query)
    if not q_tokens:
        return []

    N = index["num_docs"]
    df = index["df"]
    tf_docs = index["tf_docs"]
    q_counts = Counter(q_tokens)

    # Smooth IDF: log((N + 1) / (df + 1)) + 1
    q_weights = {t: (1 + math.log(c)) * (math.log((N + 1) / (df.get(t, 0) + 1)) + 1.0) for t, c in q_counts.items()}
    q_norm = math.sqrt(sum(w * w for w in q_weights.values())) or 1.0

    scored: list[tuple[float, int]] = []
    for idx in _candidate_indices(index, filters):
        doc_tf = tf_docs[idx]
        dot = 0.0
        for term, qw in q_weights.items():
            tf = doc_tf.get(term, 0)
            if tf > 0:
                idf = math.log((N + 1) / (df.get(term, 0) + 1)) + 1.0
                dot += qw * (1 + math.log(tf)) * idf
        if dot <= 0:
            continue
        d_norm = math.sqrt(
            sum(((1 + math.log(tf)) * (math.log((N + 1) / (df.get(t, 0) + 1)) + 1.0)) ** 2 for t, tf in doc_tf.items())
        ) or 1.0
        scored.append((dot / (q_norm * d_norm), idx))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [{**index["chunks"][idx], "score": round(score, 4)} for score, idx in scored[:top_k]]


def search_bm25(
    query: str,
    top_k: int = 5,
    filters: Optional[dict[str, str]] = None,
    k1: float = 1.5,
    b: float = 0.75,
    exact_boost: bool = False,
) -> list[dict[str, Any]]:
    """Rank chunks using Okapi BM25, with optional exact identifier/phrase boost."""
    index = load_index()
    q_tokens = tokenize(query)
    if not q_tokens:
        return []

    N = index["num_docs"]
    avgdl = index["avgdl"] or 1.0
    doc_lens = index["doc_lens"]
    df = index["df"]
    tf_docs = index["tf_docs"]
    q_lower = query.strip().lower()

    scored: list[tuple[float, int]] = []
    for idx in _candidate_indices(index, filters):
        doc_tf = tf_docs[idx]
        dl = doc_lens[idx]
        score = 0.0
        for term in q_tokens:
            tf = doc_tf.get(term, 0)
            if tf == 0:
                continue
            n_q = df.get(term, 0)
            idf = math.log((N - n_q + 0.5) / (n_q + 0.5) + 1.0)
            score += idf * (tf * (k1 + 1.0)) / (tf + k1 * (1.0 - b + b * dl / avgdl))

        if exact_boost:
            chunk = index["chunks"][idx]
            if q_lower and q_lower == chunk.get("node_id", "").lower():
                score += 10.0
            elif q_lower and q_lower in chunk["text"].lower():
                score += 3.0

        if score > 0:
            scored.append((score, idx))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [{**index["chunks"][idx], "score": round(score, 4)} for score, idx in scored[:top_k]]


def search_embeddings(
    query: str,
    top_k: int = 5,
    filters: Optional[dict[str, str]] = None,
) -> list[dict[str, Any]]:
    """Rank chunks using cosine similarity over saved Gemini embeddings."""
    index = load_index()
    embeddings: Optional[np.ndarray] = index.get("embeddings")
    if embeddings is None:
        raise RuntimeError("Embeddings index not built yet. Run `python3 retriever.py --build` first.")

    q_vec = _embed_query(query)
    candidates = _candidate_indices(index, filters)
    if not candidates:
        return []

    cand_vecs = embeddings[candidates]
    sims = cand_vecs @ q_vec
    order = np.argsort(sims)[::-1][:top_k]

    results: list[dict[str, Any]] = []
    for pos in order:
        chunk_idx = candidates[int(pos)]
        results.append({**index["chunks"][chunk_idx], "score": round(float(sims[pos]), 4)})
    return results


def search_hybrid(
    query: str,
    top_k: int = 5,
    filters: Optional[dict[str, str]] = None,
    rrf_k: int = 60,
) -> list[dict[str, Any]]:
    """Combine BM25 word search and dense embedding search using Reciprocal Rank Fusion (RRF)."""
    index = load_index()
    pool_k = max(top_k * 4, 20)

    bm25_hits = search_bm25(query, top_k=pool_k, filters=filters, exact_boost=True)
    if index.get("embeddings") is None:
        return bm25_hits[:top_k]

    emb_hits = search_embeddings(query, top_k=pool_k, filters=filters)

    rrf_scores: dict[int, float] = {}
    for rank, item in enumerate(bm25_hits, start=1):
        cid = item["chunk_id"]
        rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (rrf_k + rank)
    for rank, item in enumerate(emb_hits, start=1):
        cid = item["chunk_id"]
        rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (rrf_k + rank)

    ranked = sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)[:top_k]
    return [{**index["chunks"][cid], "score": round(score, 5)} for cid, score in ranked]


# ---------------------------------------------------------------------------
# 6. Agent-facing tool functions (`search` and `retrieve`)
# ---------------------------------------------------------------------------

def _format_results(results: list[dict[str, Any]], query: str) -> str:
    if not results:
        return f"No matching documentation found for query: {query!r}"

    blocks: list[str] = []
    for i, r in enumerate(results, start=1):
        meta = f"{r['source']} | {r['category']} | {r['file_path']} | score={r['score']}"
        blocks.append(f"--- Result {i} ({meta}) ---\n{r['text']}")
    return "\n\n".join(blocks)


def search(
    query: str,
    source: Optional[str] = None,
    category: Optional[str] = None,
    top_k: int = 5,
) -> str:
    """Exact/lexical keyword search (BM25 + exact identifier boost) over the Blender shader corpus.

    Use this for exact node names (e.g. 'ShaderNodeTexVoronoi'), socket names
    (e.g. 'Specular IOR Level'), enum constants (e.g. 'DISTANCE_TO_EDGE'), or Python error terms.
    Optional filters: source ('blender_manual' | 'python_api'), category ('shader', 'textures',
    'displacement', 'color', 'input', 'output', 'utilities', 'ShaderNode', 'gotchas', 'quickstart').
    """
    filters = {k: v for k, v in {"source": source, "category": category}.items() if v}
    results = search_bm25(query, top_k=top_k, filters=filters or None, exact_boost=True)
    return _format_results(results, query)


def retrieve(
    query: str,
    source: Optional[str] = None,
    category: Optional[str] = None,
    top_k: int = 5,
) -> str:
    """Hybrid semantic + keyword retrieval (Gemini embeddings + BM25 via RRF) over the Blender shader corpus.

    Use this for conceptual/descriptive questions (e.g. 'how to create procedural rust or bump detail',
    'blending two shaders with fresnel reflections', 'avoiding crashes in headless bpy scripts').
    Optional filters: source ('blender_manual' | 'python_api'), category ('shader', 'textures',
    'displacement', 'color', 'input', 'output', 'utilities', 'ShaderNode', 'gotchas', 'quickstart').
    """
    filters = {k: v for k, v in {"source": source, "category": category}.items() if v}
    results = search_hybrid(query, top_k=top_k, filters=filters or None)
    return _format_results(results, query)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Build or query the Blender shader RAG index.")
    parser.add_argument("--build", action="store_true", help="Rebuild the saved index from data/corpus.")
    parser.add_argument("--no-embeddings", action="store_true", help="Skip Gemini embeddings when building.")
    parser.add_argument("--mode", choices=["tfidf", "bm25", "embeddings", "hybrid"], default="hybrid")
    parser.add_argument("--query", type=str, default=None, help="Run a test query.")
    parser.add_argument("--source", type=str, default=None)
    parser.add_argument("--category", type=str, default=None)
    parser.add_argument("--top-k", type=int, default=5)
    args = parser.parse_args()

    if args.build:
        t0 = time.time()
        idx = build_index(force=True, include_embeddings=not args.no_embeddings)
        emb_shape = idx["embeddings"].shape if idx["embeddings"] is not None else None
        print(f"Built index: {idx['num_docs']} chunks, embeddings={emb_shape} in {time.time() - t0:.2f}s")

    if args.query:
        filters = {k: v for k, v in {"source": args.source, "category": args.category}.items() if v} or None
        fn = {
            "tfidf": search_tfidf,
            "bm25": search_bm25,
            "embeddings": search_embeddings,
            "hybrid": search_hybrid,
        }[args.mode]
        t0 = time.time()
        hits = fn(args.query, top_k=args.top_k, filters=filters)
        print(f"[{args.mode}] {len(hits)} hits in {(time.time() - t0)*1000:.1f}ms")
        print(_format_results(hits, args.query))
