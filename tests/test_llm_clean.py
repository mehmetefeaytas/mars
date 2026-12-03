# SPDX-License-Identifier: AGPL-3.0-only
"""LLM cikti temizligi ve istem kurma testleri."""

from __future__ import annotations

from mars.news.llm import build_explanation_prompt, clean_completion


def test_strips_think_block():
    text = "<think>ic muhakeme</think>Sonuc: skor yüksek. Bu bir yatırım tavsiyesi değildir."
    out = clean_completion(text)
    assert "ic muhakeme" not in out
    assert "skor yüksek" in out


def test_strips_unclosed_think_block():
    text = "<think>uzun uzun dusunuyor ama kapanmadi"
    assert clean_completion(text) == ""


def test_removes_duplicate_sentences():
    text = "Hacim yüksek. Hacim yüksek. Fiyat arttı. Hacim yüksek."
    out = clean_completion(text)
    assert out.count("Hacim yüksek") == 1
    assert "Fiyat arttı" in out


def test_cuts_repetition_loop():
    # Kucuk modellerin tipik dongusu: ayni cumle onlarca kez
    text = " ".join(["Skor yüksek."] * 40)
    out = clean_completion(text)
    assert out.count("Skor yüksek") <= 3


def test_limits_sentence_count():
    text = " ".join(f"Cümle {i} burada." for i in range(50))
    out = clean_completion(text, max_sentences=5)
    assert len(out.split(".")) <= 7


def test_prompt_forbids_inventing_dates():
    payload = {
        "ticker": "KAREL.IS",
        "date": "2026-10-16",
        "suspicion": 66.0,
        "data_confidence": 85.0,
        "log_ret": "+9.5%",
        "abnormal_ret": "+9.2%",
        "liquidity_tier": "sığ",
        "reasons": [{"signal": "İşlem hacmi", "points": 18.0, "detail": "hacim 6 kat"}],
        "news": [],
    }
    prompt = build_explanation_prompt(payload)
    assert "KAREL.IS" in prompt
    assert "2026-10-16" in prompt
    assert "hacim 6 kat" in prompt
    assert "haber yok" in prompt.lower()


# --- Erisilebilirlik probe'u: onbellek ve timeout ---
def test_llm_probe_is_cached():
    """Ayni ayarlarla ikinci cagri aga CIKMAMALI.

    /api/meta her sayfa gecisinde cagriliyor; onbelleksiz probe hem yavas
    hem de rozeti sayfalar arasinda yanip sonduren bir davranisti.
    """
    from mars.news import llm as mod

    calls = {"n": 0}
    real_get = mod.requests.get

    class R:
        status_code = 200

    def fake_get(*a, **k):
        calls["n"] += 1
        return R()

    mod.requests.get = fake_get
    mod._LLM_PROBE.clear()
    try:
        settings = mod.load_settings()
        settings.llm_enabled = True
        settings.llm_base_url = "https://example.invalid/v1"
        settings.llm_api_key = "x"
        assert mod.llm_available(settings) is True
        assert mod.llm_available(settings) is True
        assert mod.llm_available(settings) is True
        assert calls["n"] == 1, f"ag cagrisi {calls['n']} kez yapildi, 1 olmaliydi"
    finally:
        mod.requests.get = real_get
        mod._LLM_PROBE.clear()


def test_llm_probe_timeout_is_longer_for_remote():
    """Uzak saglayici icin probe timeout'u 8 sn olmali (3 sn cok kisaydi).

    Video cekimi sirasinda gateway bir an yavasladi ve Ayarlar ekrani
    'LLM erisilemez' gosterdi; oysa /api/explain ayni anda calisiyordu.
    """
    from mars.news import llm as mod

    seen = {}

    class R:
        status_code = 200

    def fake_get(*a, **k):
        seen["timeout"] = k.get("timeout")
        return R()

    real_get = mod.requests.get
    mod.requests.get = fake_get
    mod._LLM_PROBE.clear()
    try:
        settings = mod.load_settings()
        settings.llm_enabled = True
        settings.llm_base_url = "https://example.invalid/v1"
        settings.llm_api_key = "x"
        mod.llm_available(settings)
        assert seen["timeout"] == 8.0
    finally:
        mod.requests.get = real_get
        mod._LLM_PROBE.clear()
