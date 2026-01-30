from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

import chromadb
from chromadb.api.models.Collection import Collection

# NOTE: Chroma's default Windows wheels rely on native (Rust/C++) extensions.
# In some workshop environments those wheels can't be imported (DLL load failed)
# or can't be built (no MSVC build tools). We fall back to a lightweight,
# pure-Python in-memory implementation so the rest of the app can run.

from support_bot.embeddings import EmbeddingsClient


def _product_to_document(p: Dict[str, Any]) -> str:
    """Create an embedding document for a product.

    This is intentionally simple and workshop-friendly.
    """

    parts = [
        f"Name: {p.get('name', '')}",
        f"Brand: {p.get('brand', '')}",
        f"Category: {p.get('category', '')}",
        f"Description: {p.get('description', '')}",
        f"Warranty: {p.get('warranty', '')}",
    ]
    return "\n".join([s for s in parts if s.strip()])


@dataclass
class RetrievedProduct:
    product: Dict[str, Any]
    score: float


@dataclass
class ProductVectorStore:
    """Chroma-backed local vector store for products.

    - Persists to disk in `persist_dir`.
    - Uses OpenAI embeddings (via EmbeddingsClient) for deterministic embedding.
    """

    embeddings: EmbeddingsClient
    products_path: Path = Path("products.json")
    persist_dir: Path = Path(".chroma")
    collection_name: str = "products"

    def __post_init__(self) -> None:
        self.persist_dir.mkdir(parents=True, exist_ok=True)

        # Try persistent Chroma first.
        try:
            self._client = chromadb.PersistentClient(path=str(self.persist_dir))
            self._collection: Collection = self._client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"},
            )
            self._fallback_in_memory = False
            return
        except Exception as e:
            # DLL load failures (chromadb_rust_bindings) and missing build tools are
            # common on Windows. Fall back to in-memory search.
            self._fallback_in_memory = True
            self._fallback_reason = repr(e)
            self._mem_ids: List[str] = []
            self._mem_vectors: List[List[float]] = []
            self._mem_metas: List[Dict[str, Any]] = []
            self._mem_docs: List[str] = []
            return

    def _log(self, msg: str) -> None:
        if os.getenv("SUPPORT_BOT_DEBUG") == "1":
            print(f"[rag] {msg}")

    def _cosine_similarity(self, a: Sequence[float], b: Sequence[float]) -> float:
        # Simple cosine similarity; avoids numpy dependency.
        dot = 0.0
        na = 0.0
        nb = 0.0
        for x, y in zip(a, b):
            dot += float(x) * float(y)
            na += float(x) * float(x)
            nb += float(y) * float(y)
        if na <= 0.0 or nb <= 0.0:
            return 0.0
        return dot / ((na ** 0.5) * (nb ** 0.5))

    def _load_products(self) -> List[Dict[str, Any]]:
        try:
            data = json.loads(self.products_path.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return [d for d in data if isinstance(d, dict)]
            return []
        except FileNotFoundError:
            return []
        except json.JSONDecodeError:
            return []

    def ensure_index(self) -> None:
        """Ensure products are embedded and stored.

        Strategy:
        - Use product id as document id.
        - Rebuild if product count changes OR a force flag is set.
        """

        products = self._load_products()
        ids = [str(p.get("id")) for p in products if p.get("id")]

        if not ids:
            self._log("index.ensure empty_products")
            return

        docs = [_product_to_document(p) for p in products if p.get("id")]
        metas = [
            {
                "id": str(p.get("id")),
                "name": p.get("name"),
                "category": p.get("category"),
                "brand": p.get("brand"),
            }
            for p in products
            if p.get("id")
        ]

        # In-memory fallback
        if getattr(self, "_fallback_in_memory", False):
            force = os.getenv("RAG_REBUILD_INDEX") == "1"
            existing_count = len(getattr(self, "_mem_ids", []))
            if (not force) and existing_count == len(ids):
                self._log(f"index.ensure ok(in-memory) existing_count={existing_count}")
                return

            self._log(
                "index.rebuild(in-memory) "
                + f"force={force} existing_count={existing_count} new_count={len(ids)} reason={getattr(self, '_fallback_reason', '')}"
            )

            vectors = self.embeddings.embed_texts(docs)
            self._mem_ids = ids
            self._mem_vectors = vectors
            self._mem_metas = metas
            self._mem_docs = docs
            self._log(f"index.built(in-memory) count={len(self._mem_ids)} dim={len(vectors[0]) if vectors else 0}")
            return

        # Chroma-backed store
        existing_count = self._collection.count()
        force = os.getenv("RAG_REBUILD_INDEX") == "1"

        if (not force) and existing_count == len(ids):
            self._log(f"index.ensure ok existing_count={existing_count}")
            return

        self._log(f"index.rebuild force={force} existing_count={existing_count} new_count={len(ids)}")

        # Clear + rebuild
        try:
            if existing_count:
                self._collection.delete(where={})
        except Exception:
            # In case delete(where={}) isn't supported in some environments,
            # fall back to deleting by ids.
            try:
                current = self._collection.get(include=[])
                if current and current.get("ids"):
                    self._collection.delete(ids=current["ids"])
            except Exception:
                pass

        vectors = self.embeddings.embed_texts(docs)
        self._collection.add(ids=ids, documents=docs, embeddings=vectors, metadatas=metas)

        self._log(f"index.built count={self._collection.count()} dim={len(vectors[0]) if vectors else 0}")

    def query(self, query_text: str, top_k: int = 5) -> List[RetrievedProduct]:
        self.ensure_index()

        products = {str(p.get("id")): p for p in self._load_products() if p.get("id")}
        if not products:
            return []

        q_vec = self.embeddings.embed_texts([query_text])[0]

        # In-memory fallback query
        if getattr(self, "_fallback_in_memory", False):
            scored_mem: List[Tuple[str, float]] = []
            for pid, vec in zip(self._mem_ids, self._mem_vectors):
                sim = self._cosine_similarity(q_vec, vec)
                scored_mem.append((pid, sim))

            scored_mem.sort(key=lambda t: t[1], reverse=True)
            top = scored_mem[: max(1, int(top_k))]

            self._log(
                "query.done(in-memory) "
                + f"q={query_text!r} top_k={top_k} hits="
                + ", ".join([f"{pid}:sim={sim:.3f}" for pid, sim in top])
            )

            out: List[RetrievedProduct] = []
            for pid, sim in top:
                p = products.get(str(pid))
                if not p:
                    continue
                out.append(RetrievedProduct(product=p, score=float(sim)))
            return out

        # Chroma query
        res = self._collection.query(
            query_embeddings=[q_vec],
            n_results=max(1, int(top_k)),
            include=["distances", "metadatas"],
        )

        ids: Sequence[str] = (res.get("ids") or [[]])[0]
        distances: Sequence[float] = (res.get("distances") or [[]])[0]

        # With cosine distance, smaller is more similar. Convert to similarity score.
        scored: List[Tuple[str, float, float]] = []
        for pid, dist in zip(ids, distances):
            sim = 1.0 - float(dist)
            scored.append((pid, float(dist), sim))

        self._log(
            "query.done "
            + f"q={query_text!r} top_k={top_k} hits="
            + ", ".join([f"{pid}:sim={sim:.3f}" for pid, _d, sim in scored])
        )

        out: List[RetrievedProduct] = []
        for pid, _dist, sim in scored:
            p = products.get(str(pid))
            if not p:
                continue
            out.append(RetrievedProduct(product=p, score=sim))

        return out
