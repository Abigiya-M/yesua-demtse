"""Retrieval tests — laws via vectors; services via structured filter."""

from __future__ import annotations

from app.data_loaders import load_laws
from app.embeddings import HashingEmbedder
from app.retrieval import (
    FaissMemoryIndex,
    LawRetriever,
    find_services,
    retrieve_laws,
)
from app.schemas import CaseType


def test_build_and_retrieve_laws_by_case_type(settings):
    retriever = LawRetriever(
        facts=load_laws(settings=settings),
        embedder=HashingEmbedder(),
        index=FaissMemoryIndex(),
        settings=settings,
    )
    retriever.build_index()
    results = retriever.retrieve_laws(
        "sexual violence rape crime Ethiopian law",
        [CaseType.SEXUAL_VIOLENCE],
        k=3,
        min_score=0.01,
    )
    assert results
    assert all(
        CaseType.SEXUAL_VIOLENCE in f.case_types or not f.case_types for f in results
    )
    assert any(f.id == "VERIFY_LAW_ID_1" for f in results)


def test_empty_retrieval_when_score_impossible(settings):
    retriever = LawRetriever(
        facts=load_laws(settings=settings),
        embedder=HashingEmbedder(),
        settings=settings,
    )
    retriever.build_index()
    results = retriever.retrieve_laws(
        "zzzz-nonmatching-token-qqqq",
        [CaseType.DOMESTIC_VIOLENCE],
        k=3,
        min_score=0.99,
    )
    assert results == []


def test_retrieve_laws_module_helper(settings):
    retriever = LawRetriever(
        facts=load_laws(settings=settings),
        embedder=HashingEmbedder(),
        settings=settings,
    )
    retriever.build_index()
    out = retrieve_laws(
        "domestic violence law",
        ["domestic_violence"],
        k=3,
        min_score=0.01,
        retriever=retriever,
        settings=settings,
    )
    assert isinstance(out, list)


def test_find_services_verified_only_no_address(settings):
    views = find_services(type="shelter", settings=settings)
    assert views
    assert all("address" not in v for v in views)
    assert all(v.get("verified_by") and v.get("last_verified") for v in views)
    # Unverified example excluded
    assert all(v["id"] != "service_unverified_example" for v in views)


def test_find_services_need_filter(settings):
    views = find_services(need="emergency", settings=settings)
    assert views
    ids = {v["id"] for v in views}
    assert "hotline_verify_1" in ids or "hotline_verify_2" in ids
    # Shelter-only need should not match emergency-only filter unless listed
    shelter_emergency = find_services(type="shelter", need="emergency", settings=settings)
    assert isinstance(shelter_emergency, list)


def test_index_save_and_load(tmp_path, settings):
    retriever = LawRetriever(
        facts=load_laws(settings=settings),
        embedder=HashingEmbedder(),
        settings=settings,
    )
    retriever.build_index()
    path = tmp_path / "laws_index.json"
    retriever.save(path)
    assert path.exists()
    assert path.with_suffix(".meta.json").exists()

    loaded = LawRetriever(
        facts=load_laws(settings=settings),
        embedder=HashingEmbedder(),
        settings=settings,
    )
    loaded.load(path)
    results = loaded.retrieve_laws(
        "child marriage illegal",
        ["child_marriage_or_abduction"],
        k=3,
        min_score=0.01,
    )
    assert any(f.id == "VERIFY_LAW_ID_3" for f in results)
