from app.rag.retriever import reciprocal_rank_fusion


def test_reciprocal_rank_fusion_merges_scores():
    rows = reciprocal_rank_fusion([[{"chunk_id": "a"}], [{"chunk_id": "a"}, {"chunk_id": "b"}]])
    assert rows[0]["chunk_id"] == "a"
    assert len(rows) == 2

