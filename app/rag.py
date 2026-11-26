"""Runbook retrieval.

Two chunking strategies are supported so they can be compared fairly:
  baseline  fixed-size character chunks (500 characters, 50 overlap), as in the
            original version of this project
  improved  one chunk per runbook section, each prefixed with the runbook
            title and section name so a chunk is understandable on its own

Heavy imports (Chroma, OpenAI) are done inside functions so chunking and the
tests run offline without an API key.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import (
    CharacterTextSplitter,
    MarkdownHeaderTextSplitter,
)

RUNBOOK_DIR = Path("data/runbooks")
INDEX_ROOT = Path("chroma_db")
EMBEDDING_MODEL = "text-embedding-3-small"
VARIANTS = ("baseline", "improved")


def _baseline_chunks(path: Path) -> list[Document]:
    splitter = CharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    doc = Document(page_content=path.read_text(), metadata={"source": path.name})
    return splitter.split_documents([doc])


def _improved_chunks(path: Path) -> list[Document]:
    splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=[("#", "title"), ("##", "section")]
    )
    chunks = []
    for chunk in splitter.split_text(path.read_text()):
        title = chunk.metadata.get("title", path.stem)
        section = chunk.metadata.get("section")
        if not section:  # the title line alone carries no information
            continue
        header = f"Runbook: {title} / {section}"
        chunks.append(
            Document(
                page_content=f"{header}\n{chunk.page_content}",
                metadata={"source": path.name, "section": section},
            )
        )
    return chunks


def load_runbook_chunks(variant: str, runbook_dir: Path = RUNBOOK_DIR) -> list[Document]:
    """Split every runbook into chunks using the chosen strategy."""
    if variant not in VARIANTS:
        raise ValueError(f"variant must be one of {VARIANTS}")
    split = _baseline_chunks if variant == "baseline" else _improved_chunks
    chunks: list[Document] = []
    for path in sorted(Path(runbook_dir).glob("*.md")):
        chunks.extend(split(path))
    return chunks


def _embeddings():
    from langchain_openai import OpenAIEmbeddings

    return OpenAIEmbeddings(model=EMBEDDING_MODEL)


def build_index(variant: str, runbook_dir: Path = RUNBOOK_DIR) -> Path:
    """(Re)build the vector index for a variant and return its folder."""
    from langchain_chroma import Chroma

    persist = INDEX_ROOT / variant
    if persist.exists():
        shutil.rmtree(persist)
    Chroma.from_documents(
        documents=load_runbook_chunks(variant, runbook_dir),
        embedding=_embeddings(),
        persist_directory=str(persist),
    )
    return persist


def ensure_index(variant: str) -> Path:
    """Build the index only if it does not exist yet (e.g. on first deploy)."""
    persist = INDEX_ROOT / variant
    if not persist.exists() or not any(persist.iterdir()):
        build_index(variant)
    return persist


def get_retriever(variant: str = "improved", k: int = 4):
    from langchain_chroma import Chroma

    persist = ensure_index(variant)
    store = Chroma(persist_directory=str(persist), embedding_function=_embeddings())
    return store.as_retriever(search_kwargs={"k": k})