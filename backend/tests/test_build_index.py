"""Tests des fonctions du script d'import (sous-étape 3.6), sans Milvus ni modèle.

tmp_path (fourni par pytest) crée un petit JSONL temporaire, effacé après le test.
"""

import json

import pytest

from scripts.build_index import build_text, load_corpus

ITALIAN = {
    "name": "Partie italienne (Italian Game)",
    "opening": "King's pawn game",
    "eco": "C50",
    "moves": "1.e4 e5 2.Nf3 Nc6 3.Bc4",
    "source_url": "https://ficgs.com/wikichess_45.html",
}


def write_jsonl(path, entries) -> None:
    lines = [json.dumps(entry, ensure_ascii=False) for entry in entries]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_load_corpus_reads_valid_file(tmp_path) -> None:
    corpus = tmp_path / "corpus.jsonl"
    write_jsonl(corpus, [ITALIAN, {**ITALIAN, "eco": "C60"}])

    entries = load_corpus(corpus)

    assert [entry["eco"] for entry in entries] == ["C50", "C60"]


def test_load_corpus_rejects_missing_field(tmp_path) -> None:
    corpus = tmp_path / "corpus.jsonl"
    incomplete = {key: value for key, value in ITALIAN.items() if key != "eco"}
    write_jsonl(corpus, [ITALIAN, incomplete])

    with pytest.raises(ValueError, match="Ligne 2"):
        load_corpus(corpus)


def test_build_text_assembles_searchable_sentence() -> None:
    assert build_text(ITALIAN) == (
        "Partie italienne (Italian Game). King's pawn game. "
        "ECO C50. Coups : 1.e4 e5 2.Nf3 Nc6 3.Bc4"
    )
    