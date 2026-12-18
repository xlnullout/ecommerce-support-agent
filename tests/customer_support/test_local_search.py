from customer_support.rag import PolicyKnowledgeBase, _lexical_index


def test_cache_follows_content_without_vector_index(tmp_path, monkeypatch):
    path = tmp_path / "policy.md"
    path.write_text("## 退款规则\n七天退货", encoding="utf-8")
    kb = PolicyKnowledgeBase(policy_path=path)

    def unexpected_index():
        raise AssertionError("Lexical queries should not build vectors")

    monkeypatch.setattr(kb, "ensure_index", unexpected_index)
    assert kb.search("退款", method="lexical")[0]["title"] == "退款规则"
    hits = _lexical_index.cache_info().hits
    assert kb.search("退货", method="lexical")
    assert _lexical_index.cache_info().hits == hits + 1
    path.write_text("## 发票规则\n电子开票", encoding="utf-8")
    assert not kb.search("退款", method="lexical")
    assert kb.search("发票", method="lexical")[0]["title"] == "发票规则"
