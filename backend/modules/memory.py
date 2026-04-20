"""
Memory System Module
====================

Two-tier memory architecture:

1. SHORT-TERM MEMORY
   - Rolling window of recent messages per session
   - Stored in-memory as a list of message dicts
   - Provides immediate conversation context to the LLM

2. LONG-TERM MEMORY
   - FAISS vector index with sentence-transformer embeddings
   - Stores all user messages + emotions across sessions
   - Enables semantic retrieval of relevant past context
   - Persisted to disk (FAISS index + metadata JSON)

This enables the assistant to remember important details from
past conversations and reference them naturally.
"""

import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import numpy as np

from backend.config import Config

# Lazy-load heavy dependencies to speed up import
_faiss = None
_model = None


def _get_faiss():
    """Lazy import of faiss to avoid slow startup."""
    global _faiss
    if _faiss is None:
        import faiss
        _faiss = faiss
    return _faiss


def _get_embedding_model():
    """Lazy load sentence-transformer model."""
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        print("[INFO] Loading embedding model (first time may take a moment)...")
        _model = SentenceTransformer(Config.EMBEDDING_MODEL)
        print("[OK] Embedding model loaded.")
    return _model


@dataclass
class MemoryEntry:
    """A single entry in long-term memory."""
    text: str
    role: str  # "user" or "assistant"
    emotion: str
    intensity: int
    session_id: str
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> dict:
        return {
            "text": self.text,
            "role": self.role,
            "emotion": self.emotion,
            "intensity": self.intensity,
            "session_id": self.session_id,
            "timestamp": self.timestamp,
        }


class ShortTermMemory:
    """
    Rolling window of recent messages for immediate context.
    Each session has its own short-term memory buffer.
    """

    def __init__(self, max_size: int = Config.SHORT_TERM_MEMORY_SIZE):
        self.max_size = max_size
        # session_id -> list of {role, content, emotion, timestamp}
        self._buffers: dict[str, list[dict]] = {}

    def add(self, session_id: str, role: str, content: str,
            emotion: str = "neutral", intensity: int = 1):
        """Add a message to the session's short-term memory."""
        if session_id not in self._buffers:
            self._buffers[session_id] = []

        self._buffers[session_id].append({
            "role": role,
            "content": content,
            "emotion": emotion,
            "intensity": intensity,
            "timestamp": time.time(),
        })

        # Trim to max size (keep most recent)
        if len(self._buffers[session_id]) > self.max_size:
            self._buffers[session_id] = self._buffers[session_id][-self.max_size:]

    def get(self, session_id: str) -> list[dict]:
        """Get all messages in the session's short-term memory."""
        return self._buffers.get(session_id, [])

    def get_formatted(self, session_id: str) -> str:
        """Get short-term memory formatted as conversation context for the LLM."""
        messages = self.get(session_id)
        if not messages:
            return "No previous messages in this session."

        lines = []
        for msg in messages:
            role_label = "User" if msg["role"] == "user" else "Assistant"
            emotion_tag = f" [{msg['emotion']}]" if msg["emotion"] != "neutral" else ""
            lines.append(f"{role_label}{emotion_tag}: {msg['content']}")

        return "\n".join(lines)

    def clear(self, session_id: str):
        """Clear a session's short-term memory."""
        self._buffers.pop(session_id, None)


class LongTermMemory:
    """
    FAISS-backed vector store for semantic long-term memory.
    Embeds user messages with sentence-transformers and enables
    similarity search to retrieve relevant past interactions.
    """

    def __init__(self):
        self._index = None
        self._entries: list[dict] = []
        self._embedding_dim = 384  # all-MiniLM-L6-v2 dimension
        self._index_path = Config.MEMORY_DIR / "faiss_index.bin"
        self._meta_path = Config.MEMORY_DIR / "memory_meta.json"
        self._load()

    def _load(self):
        """Load existing index and metadata from disk."""
        faiss = _get_faiss()

        if self._index_path.exists() and self._meta_path.exists():
            try:
                self._index = faiss.read_index(str(self._index_path))
                with open(self._meta_path, "r", encoding="utf-8") as f:
                    self._entries = json.load(f)
                print(f"[INFO] Loaded {len(self._entries)} long-term memories.")
            except Exception as e:
                print(f"[WARNING] Failed to load memory index: {e}")
                self._init_fresh_index()
        else:
            self._init_fresh_index()

    def _init_fresh_index(self):
        """Initialize a new empty FAISS index."""
        faiss = _get_faiss()
        self._index = faiss.IndexFlatIP(self._embedding_dim)  # Inner product (cosine sim with normalized vecs)
        self._entries = []

    def add(self, text: str, role: str, emotion: str, intensity: int,
            session_id: str):
        """
        Add a message to long-term memory.

        Args:
            text: Message content.
            role: "user" or "assistant".
            emotion: Detected emotion label.
            intensity: Emotion intensity (1-10).
            session_id: Current session ID.
        """
        model = _get_embedding_model()

        # Generate embedding
        embedding = model.encode([text], normalize_embeddings=True)
        embedding = np.array(embedding, dtype=np.float32)

        # Add to FAISS index
        self._index.add(embedding)

        # Store metadata
        entry = MemoryEntry(
            text=text, role=role, emotion=emotion, intensity=intensity,
            session_id=session_id,
        )
        self._entries.append(entry.to_dict())

        # Persist to disk
        self._save()

    def search(self, query: str, top_k: int = Config.LONG_TERM_TOP_K,
               exclude_session: Optional[str] = None) -> list[dict]:
        """
        Search long-term memory for entries semantically similar to the query.

        Args:
            query: Search query text.
            top_k: Number of results to return.
            exclude_session: Optionally exclude entries from a specific session
                             (useful to avoid returning current session context).

        Returns:
            List of memory entry dicts with added 'score' field.
        """
        if self._index is None or self._index.ntotal == 0:
            return []

        model = _get_embedding_model()
        query_embedding = model.encode([query], normalize_embeddings=True)
        query_embedding = np.array(query_embedding, dtype=np.float32)

        # Search more than top_k in case we filter some out
        search_k = min(top_k * 3, self._index.ntotal)
        scores, indices = self._index.search(query_embedding, search_k)

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(self._entries):
                continue

            entry = self._entries[idx]

            # Optional: skip entries from the current session
            if exclude_session and entry.get("session_id") == exclude_session:
                continue

            result = {**entry, "relevance_score": float(score)}
            results.append(result)

            if len(results) >= top_k:
                break

        return results

    def get_formatted_context(self, query: str, top_k: int = 3,
                              exclude_session: Optional[str] = None) -> str:
        """Get search results formatted as context for the LLM."""
        results = self.search(query, top_k, exclude_session)
        if not results:
            return "No relevant past memories found."

        lines = ["Relevant past interactions:"]
        for i, entry in enumerate(results, 1):
            role_label = "User" if entry["role"] == "user" else "You (assistant)"
            emotion = entry.get("emotion", "unknown")
            lines.append(
                f"  {i}. [{emotion}] {role_label}: {entry['text'][:200]}"
            )

        return "\n".join(lines)

    def _save(self):
        """Persist index and metadata to disk."""
        try:
            faiss = _get_faiss()
            faiss.write_index(self._index, str(self._index_path))
            with open(self._meta_path, "w", encoding="utf-8") as f:
                json.dump(self._entries, f, indent=2)
        except Exception as e:
            print(f"[WARNING] Failed to save memory: {e}")

    @property
    def total_entries(self) -> int:
        return len(self._entries)


class MemoryManager:
    """
    Unified interface for both short-term and long-term memory.
    This is the main class used by the pipeline.
    """

    def __init__(self):
        self.short_term = ShortTermMemory()
        self.long_term = LongTermMemory()

    def add_user_message(self, session_id: str, text: str,
                         emotion: str = "neutral", intensity: int = 1):
        """Store a user message in both memory tiers."""
        self.short_term.add(session_id, "user", text, emotion, intensity)
        self.long_term.add(text, "user", emotion, intensity, session_id)

    def add_assistant_message(self, session_id: str, text: str,
                              emotion: str = "neutral", intensity: int = 1):
        """Store an assistant response in short-term memory."""
        # Only add to short-term — we don't typically search our own responses
        self.short_term.add(session_id, "assistant", text, emotion, intensity)

    def get_context(self, session_id: str, query: str) -> dict:
        """
        Get full memory context for a pipeline call.

        Returns dict with:
          - short_term: formatted recent conversation
          - long_term: formatted relevant past memories
          - short_term_raw: raw message list
          - long_term_raw: raw search results
        """
        return {
            "short_term": self.short_term.get_formatted(session_id),
            "long_term": self.long_term.get_formatted_context(
                query, exclude_session=session_id
            ),
            "short_term_raw": self.short_term.get(session_id),
            "long_term_raw": self.long_term.search(query, exclude_session=session_id),
        }

    def new_session(self, session_id: str):
        """Initialize a new session (clears short-term memory for that session)."""
        self.short_term.clear(session_id)


# ── Module-level singleton ──────────────────────────────────────────
memory_manager = MemoryManager()
