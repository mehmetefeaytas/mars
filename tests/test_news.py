# SPDX-License-Identifier: AGPL-3.0-only
"""Haber modulu testleri (lexicon duygu, guvenilirlik fallback, VeriShield)."""

from mars.news.sentiment import analyze_sentiment, lexicon_sentiment
from mars.news.verishield_adapter import heuristic_credibility, score_credibility
from mars.news.analyzer import analyze_news
from mars.news.sources import NewsItem


def test_lexicon_positive():
    s = lexicon_sentiment("Şirket rekor kâr açıkladı, hisse yükseldi.")
    assert s.polarity > 0
    assert s.label == "pozitif"


def test_lexicon_negative():
    s = lexicon_sentiment("Şirket hakkında soruşturma açıldı, hisse düştü ve zarar açıklandı.")
    assert s.polarity < 0
    assert s.label == "negatif"


def test_lexicon_neutral():
    s = lexicon_sentiment("Yönetim kurulu olağan toplantısını yaptı.")
    assert s.label == "notr"


def test_negation_flips_polarity():
    pos = lexicon_sentiment("kâr var")
    neg = lexicon_sentiment("kâr yok")
    assert pos.polarity > neg.polarity


def test_analyze_sentiment_auto_falls_back():
    # torch yoksa lexicon'a dusmeli; backend adi bilgilendirici.
    s = analyze_sentiment("Şirket güçlü büyüme açıkladı.")
    # BERT kuruluysa auto -> hibrit; degilse lexicon.
    assert s.backend == "lexicon" or s.backend.startswith("hybrid:")
    assert s.polarity > 0


def test_heuristic_credibility_source_and_sensational():
    trusted = heuristic_credibility("Net kâr arttı, temettü açıklandı.", source="kap")
    shady = heuristic_credibility("Flaş iddia: hisse uçacak, kaçırmayın!", source="twitter")
    assert trusted.score > shady.score
    assert "sansasyonel_dil" in shady.flags


def test_score_credibility_returns_valid_range():
    c = score_credibility("Şirket bilanço açıkladı.", source="bloomberght")
    assert 0.0 <= c.score <= 1.0


def test_news_value():
    sig = analyze_news(NewsItem(headline="Şirket rekor kâr açıkladı", source="kap", official=True))
    assert sig.news_value > 0


# --------------------------------------------------------------------------- #
# Hibrit (lexicon + BERT) kurallari — BERT sahte sonuclarla taklit edilir,
# boylece testler torch/transformers olmadan da calisir.
# --------------------------------------------------------------------------- #
import mars.news.sentiment as sent_mod
from mars.news.sentiment import hybrid_sentiment
from mars.news.sources import SentimentResult


def _bert(polarity_sign: int, conf: float) -> SentimentResult:
    return SentimentResult(
        polarity=polarity_sign * conf,
        label="pozitif" if polarity_sign > 0 else "negatif",
        confidence=conf,
        backend="bert",
    )


def _lex(text: str):
    return sent_mod._lexicon_core(text)


def test_hybrid_no_lexicon_signal_weak_bert_is_neutral():
    lex, hits = _lex("Yönetim kurulu olağan toplantısını yaptı.")
    assert hits == 0
    r = hybrid_sentiment(lex, hits, _bert(+1, 0.82))
    assert r.label == "notr" and r.backend == "hybrid:no-signal"


def test_hybrid_no_lexicon_signal_strong_bert_wins():
    lex, hits = _lex("Hisse tavan oldu.")
    r = hybrid_sentiment(lex, hits, _bert(+1, 0.97))
    assert r.label == "pozitif" and r.backend == "hybrid:bert-only"


def test_hybrid_agree_raises_confidence():
    lex, hits = _lex("Şirket rekor kâr açıkladı.")
    r = hybrid_sentiment(lex, hits, _bert(+1, 0.95))
    assert r.label == "pozitif" and r.backend == "hybrid:agree"
    assert r.confidence >= lex.confidence


def test_hybrid_conflict_strong_bert_overrides():
    # lexicon sadece "kâr" gorur (olumlu); baglam olumsuz.
    lex, hits = _lex("Kâr beklentisi düşürüldü.")
    assert lex.label == "pozitif"
    r = hybrid_sentiment(lex, hits, _bert(-1, 0.93))
    assert r.label == "negatif" and r.backend == "hybrid:bert-override"


def test_hybrid_conflict_weak_bert_is_neutral():
    lex, hits = _lex("Kâr beklentisi düşürüldü.")
    r = hybrid_sentiment(lex, hits, _bert(-1, 0.80))
    assert r.label == "notr" and r.backend == "hybrid:conflict"


def test_hybrid_unsure_bert_defers_to_lexicon():
    lex, hits = _lex("Şirket hakkında soruşturma açıldı.")
    r = hybrid_sentiment(lex, hits, _bert(+1, 0.60))
    assert r.label == "negatif" and r.backend == "hybrid:lexicon"
    assert r.confidence < lex.confidence


def test_analyze_sentiment_routes_to_hybrid_when_bert_available(monkeypatch):
    monkeypatch.setattr(sent_mod, "_bert_sentiment", lambda t, m: _bert(+1, 0.82))
    r = sent_mod.analyze_sentiment("Yönetim kurulu olağan toplantısını yaptı.")
    assert r.backend == "hybrid:no-signal"
    pure = sent_mod.analyze_sentiment("Yönetim kurulu olağan toplantısını yaptı.", backend="bert")
    assert pure.backend == "bert"


def test_analyze_sentiment_without_bert_is_unchanged(monkeypatch):
    monkeypatch.setattr(sent_mod, "_bert_sentiment", lambda t, m: None)
    text = "Şirket rekor kâr açıkladı."
    assert sent_mod.analyze_sentiment(text) == sent_mod.lexicon_sentiment(text)
    assert sent_mod.analyze_sentiment(text, backend="hybrid").backend == "lexicon(bert-unavailable)"
