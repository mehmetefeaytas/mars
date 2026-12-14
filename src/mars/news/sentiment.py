# SPDX-License-Identifier: AGPL-3.0-only
"""Turkce haber/duygu polaritesi.

Hibrit tasarim:
  1. BERT: BERTurk tabanli duygu modeli (varsa `transformers`+`torch`).
     Varsayilan: ff112/FinTurkBERT (Turkce finans metniyle ek egitim + Turkce
     Financial PhraseBank; 3 sinif: olumsuz/notr/olumlu).
     Onceki varsayilan savasy/bert-base-turkish-sentiment-cased ikiliydi (notr yok)
     ve film/urun yorumu + tweet ile egitilmisti; finans basliklarinda belirgin
     hatalar yaptigi icin 2026-12-14'te degistirildi. Geri donmek icin
     MARS_SENTIMENT_MODEL ayari yeterli.
  2. Lexicon: Turkce finansal sozluk + olumsuzlama/bogus kurallari.
  3. Hibrit karar (BERT kuruluysa varsayilan): BERT ve lexicon birlikte calisir,
     kurallarla birlestirilir (bkz. `hybrid_sentiment`). Amac: BERT'in "her seyi
     olumlu/olumsuz sanma" sorununu lexicon'un "kelime yok" sinyaliyle, lexicon'un
     baglam korlugunu da BERT'in yuksek guvenli kararlariyla dengelemek.
  4. LLM (opsiyonel): dusuk guvende yerel LLM'e dusme (bkz. llm.py).

backend secenekleri:
  auto    -> BERT yuklenebiliyorsa hibrit, yoksa lexicon (bugunku davranis).
  hybrid  -> hibrit; BERT yoksa lexicon(bert-unavailable).
  bert    -> sadece BERT; yoksa lexicon(bert-unavailable).
  lexicon -> sadece lexicon.

Not: BERT cikisi modele gore etiket sirasi degisebilir; etiket->polarite eslemesi
esnek yapilir. Backend bulunamazsa sistem calismaya devam eder (lexicon).
"""

from __future__ import annotations

import re
from functools import lru_cache

from .sources import SentimentResult

_TURKISH_LOWER = str.maketrans(
    {
        "İ": "i", "I": "ı", "Ş": "ş", "Ğ": "ğ", "Ü": "ü", "Ö": "ö", "Ç": "ç",
        "Â": "a", "â": "a", "Î": "i", "î": "i", "Û": "u", "û": "u",
    }
)

POSITIVE_WORDS = {
    "artış", "artti", "arttı", "artis", "yükseliş", "yükseldi", "yükselişe", "kar",
    "kâr", "karlilik", "kârlılık", "rekor", "guclu", "güçlü", "büyüme", "büyüdü",
    "kazanç", "olumlu", "pozitif", "iyilesme", "iyileşme", "beklenti üstü", "sozlesme",
    "sözleşme", "ihale", "yatirim", "yatırım", "temettu", "temettü", "geri alim",
    "geri alım", "kapasite", "hedef yükseltti", "beğen", "tavsiye", "al", "prim",
    "toparlanma", "toparladı", "iyimser", "rally", "ralli", "kazandı", "güçlendi",
    "olumlu", "teşvik", "destek", "onay", "onaylandı", "anlaşma", "anlaştı",
}

NEGATIVE_WORDS = {
    "düşüş", "dusus", "düştü", "dustu", "zarar", "kayip", "kayıp", "gerileme",
    "geriledi", "zayif", "zayıf", "kuculme", "küçülme", "olumsuz", "negatif",
    "kotulesme", "kötüleşme", "beklenti alti", "beklenti altı", "iflas", "konkordato",
    "dava", "ceza", "soruşturma", "soruşturma", "manipulasyon", "manipülasyon",
    "borc", "borç", "temerrut", "temerrüt", "satis", "satış", "sat", "uyari", "uyarı",
    "risk", "düşürdü", "dusurdu", "indirim", "iptal", "durdurma", "durduruldu",
    "kotu", "kötü", "kriz", "endişe", "endişe", "panik", "çöküş", "cokus", "eridi",
    "daralma", "işten çıkarma", "üretim durdu",
}

NEGATIONS = {"degil", "değil", "yok", "yoktu", "olmadı", "olmadi", "hayir", "hayır", "yoktur"}
INTENSIFIERS = {"rekor", "sert", "buyuk", "büyük", "ciddi", "asiri", "aşırı", "çok", "cok"}

_TOKEN_RE = re.compile(r"[a-zçğıöşü]+")


def _normalize(text: str) -> str:
    return text.translate(_TURKISH_LOWER).lower()


def _tokens(text: str) -> list[str]:
    return _TOKEN_RE.findall(_normalize(text))


@lru_cache(maxsize=1)
def _try_load_bert(model_name: str):
    """BERT duygu boru hattini yuklemeye calisir; yoksa None."""
    try:
        from transformers import pipeline  # lokal import

        return pipeline("sentiment-analysis", model=model_name)
    except Exception:  # noqa: BLE001
        return None


def _bert_sentiment(text: str, model_name: str) -> SentimentResult | None:
    pipe = _try_load_bert(model_name)
    if pipe is None:
        return None
    try:
        out = pipe(text[:512], truncation=True)[0]
    except Exception:  # noqa: BLE001
        return None
    direction = _bert_label_direction(
        str(out.get("label", "")), getattr(getattr(pipe, "model", None), "config", None)
    )
    score = float(out.get("score", 0.5))
    return SentimentResult(
        polarity=round(direction * score, 4),
        label={1: "pozitif", -1: "negatif", 0: "notr"}[direction],
        confidence=round(abs(score), 4),
        backend="bert",
    )


def _bert_label_direction(label: str, config=None) -> int:
    """Model etiketini yone cevirir: +1 olumlu, -1 olumsuz, 0 notr.

    Hem ikili (savasy: negative/positive) hem 3 sinifli modelleri
    (or. FinTurkBERT: negative/neutral/positive) destekler. Etiket adi yoksa
    (LABEL_n), sinif sayisina gore: 2 sinif -> 0 neg, 1 poz; 3 sinif -> 0 neg, 1 notr, 2 poz.
    """
    lab = label.strip().upper()
    if lab.startswith("LABEL_"):
        try:
            idx = int(lab.split("_", 1)[1])
        except ValueError:
            idx = -1
        n = int(getattr(config, "num_labels", 2) or 2)
        if n == 3:
            return {0: -1, 1: 0, 2: 1}.get(idx, 0)
        return 1 if idx == 1 else -1
    if "NEU" in lab or "NOTR" in lab or "NÖTR" in lab:
        return 0
    if "NEG" in lab or "OLUMSUZ" in lab:
        return -1
    if "POS" in lab or "OLUMLU" in lab:
        return 1
    return 0


def lexicon_sentiment(text: str) -> SentimentResult:
    """Turkce finansal sozluk tabanli polarite (bkz. `_lexicon_core`)."""
    return _lexicon_core(text)[0]


def _lexicon_core(text: str) -> tuple[SentimentResult, int]:
    """Sozluk tabanli polarite + bulunan duygu kelimesi sayisi.

    Olumsuzlama Turkce'de cogunlukla son ektir ("kâr yok", "artmadı"); bu yuzden
    bir olumsuzlama kelimesi geldiginde EN SON duygu vurusunun isareti cevrilir.
    Ayrica "değil ... " gibi onek kullanim icin kisa bir ileri-bakis tutulur.
    """
    toks = _tokens(text)
    hits: list[int] = []  # her vuru icin isaret (+1 / -1)
    intens = 0
    pending_negate = False
    negated_hits = 0

    for tok in toks:
        if tok in NEGATIONS:
            if hits:
                hits[-1] = -hits[-1]  # son vuruyu cevir (son-ek olumsuzlama)
                negated_hits += 1
            else:
                pending_negate = True  # onek olumsuzlama (nadir)
            continue
        if tok in INTENSIFIERS:
            intens += 1
            continue
        if tok in POSITIVE_WORDS:
            sign = -1 if pending_negate else 1
            hits.append(sign)
            if pending_negate:
                negated_hits += 1
            pending_negate = False
        elif tok in NEGATIVE_WORDS:
            sign = -1 if pending_negate else 1
            hits.append(-sign)  # negatif kelime ters isaretli
            if pending_negate:
                negated_hits += 1
            pending_negate = False

    pos = sum(1 for h in hits if h > 0)
    neg = sum(1 for h in hits if h < 0)
    total = pos + neg
    if total == 0:
        return (
            SentimentResult(polarity=0.0, label="notr", confidence=0.2, backend="lexicon"),
            0,
        )

    polarity = (pos - neg) / total
    base_conf = min(1.0, total / 5.0)
    conf = min(1.0, base_conf + 0.1 * intens + 0.05 * negated_hits)
    label = "pozitif" if polarity > 0.05 else "negatif" if polarity < -0.05 else "notr"
    return (
        SentimentResult(
            polarity=round(polarity, 4), label=label, confidence=round(conf, 4), backend="lexicon"
        ),
        total,
    )


# --------------------------------------------------------------------------- #
# Hibrit karar
# --------------------------------------------------------------------------- #
# Esikler baslangic tahminidir; RSS basliklariyla kalibre edilmelidir
# (bkz. scripts/bert_kalibrasyon.py).
# 0.75 ikili model (savasy, sans seviyesi 0.50) icin secilmisti. FinTurkBERT 3 sinifli
# (sans seviyesi 0.33); 2026-12-14 RSS denemesinde 0.74 guvenli dogru bir olumsuz karar
# ("kârlılık uyarısı") esigin altinda kalip lexicon'un yanlis olumlu kararina dustu.
BERT_MIN_CONF = 0.60     # bunun altinda BERT "yazi-tura atiyor" sayilir
BERT_STRONG_CONF = 0.90  # lexicon yon bulamadiginda BERT'e tek basina guvenme esigi


def _sign(x: float, eps: float = 0.05) -> int:
    return 1 if x > eps else -1 if x < -eps else 0


def _label(polarity: float) -> str:
    return "pozitif" if polarity > 0.05 else "negatif" if polarity < -0.05 else "notr"


_QUESTION_RE = re.compile(r"\b(ne kadar|kaç tl|kac tl|son durum|ne zaman)\b")


def _is_question_headline(text: str) -> bool:
    """Baslik soru/bilgi kalibinda mi? ("Dolar ne kadar oldu?", "... zam var mi?")

    Bu tip basliklar fiyat/bilgi duyurusudur, yon tasimaz. Sadece basliga
    (ilk cumle) bakilir; NewsItem.text = "baslik. govde" seklindedir.
    """
    head = text.split(". ", 1)[0]
    return "?" in head or bool(_QUESTION_RE.search(_normalize(head)))


def hybrid_for_text(text: str, bert: SentimentResult) -> SentimentResult:
    """Metin uzerinden hibrit karar: once soru-basligi kurali, sonra kurallar."""
    if _is_question_headline(text):
        return SentimentResult(polarity=0.0, label="notr", confidence=0.5,
                               backend="hybrid:question")
    lex, hits = _lexicon_core(text)
    return hybrid_sentiment(lex, hits, bert)


def hybrid_sentiment(
    lex: SentimentResult,
    lex_hits: int,
    bert: SentimentResult,
    *,
    min_conf: float = BERT_MIN_CONF,
    strong_conf: float = BERT_STRONG_CONF,
) -> SentimentResult:
    """Lexicon + BERT sonuclarini kurallarla birlestirir.

    BERT guveni 0.5..1 araligindadir (ikili siniflandirici). Siddet olarak
    s = (guven - 0.5) / 0.5 kullanilir; boylece kararsiz BERT ~0 polarite verir.

    Kurallar (sirayla, ilk uyan kazanir; backend alaninda hangisi oldugu yazar):
      0. (hybrid_for_text) Soru/bilgi basligi -> notr (hybrid:question)
      0b. BERT "notr" dedi (3 sinifli model): lexicon >= 2 kelime -> lexicon,
          degilse notr                       (hybrid:bert-neutral)
      1. Lexicon yon bulamadi (kelime yok / dengeli):
           BERT >= strong -> BERT yonu        (hybrid:bert-only)
           degilse        -> notr             (hybrid:no-signal)
      2. BERT < min      -> lexicon yonu, dusuk guven (hybrid:lexicon)
      3. Ayni yon        -> o yon, yuksek guven       (hybrid:agree)
      4. Ters yon:
           lexicon >= 2 kelime -> lexicon yonu, dusuk guven (hybrid:lexicon-strong)
           degilse             -> notr                      (hybrid:conflict)

    Not (2026-12-14 kalibrasyonu): BERT'in lexicon'a ters dustugu durumda onu
    kazandirmak ("bert-override") kaldirildi. Model film/urun yorumlariyla
    egitildigi icin finans basliklarinda yuksek guvenle yanilabiliyor
    ("Sirket guclu kar acikladi" ve "rekor kar" basliklarini olumsuz buldu).
    """
    b_conf = float(bert.confidence)
    b_dir = _sign(bert.polarity)
    if bert.label == "notr":
        # 3 sinifli modeller (or. FinTurkBERT) notr diyebilir.
        if lex_hits >= 2 and b_conf < strong_conf:
            return SentimentResult(
                polarity=lex.polarity, label=lex.label,
                confidence=round(lex.confidence * 0.6, 4), backend="hybrid:lexicon-strong",
            )
        return SentimentResult(polarity=0.0, label="notr",
                               confidence=round(b_conf, 4), backend="hybrid:bert-neutral")
    b_strength = max(0.0, min(1.0, (b_conf - 0.5) / 0.5))
    l_dir = _sign(lex.polarity) if lex_hits > 0 else 0

    def out(pol: float, conf: float, rule: str) -> SentimentResult:
        pol = max(-1.0, min(1.0, pol))
        return SentimentResult(
            polarity=round(pol, 4),
            label=_label(pol),
            confidence=round(max(0.0, min(1.0, conf)), 4),
            backend=f"hybrid:{rule}",
        )

    if l_dir == 0:
        if b_conf >= strong_conf:
            return out(b_dir * b_strength, b_conf * 0.8, "bert-only")
        return out(0.0, 0.3, "no-signal")
    if b_conf < min_conf:
        return out(lex.polarity, lex.confidence * 0.7, "lexicon")
    if l_dir == b_dir:
        pol = l_dir * (b_strength + abs(lex.polarity)) / 2
        conf = (b_conf + lex.confidence) / 2 + 0.1
        return out(pol, conf, "agree")
    if lex_hits >= 2:
        return out(lex.polarity, lex.confidence * 0.6, "lexicon-strong")
    return out(0.0, 0.3, "conflict")


def analyze_sentiment(
    text: str,
    *,
    backend: str = "auto",
    model_name: str = "ff112/FinTurkBERT",
) -> SentimentResult:
    """Duygu analizi. backend: auto | hybrid | bert | lexicon (bkz. modul notu)."""
    if backend in {"auto", "hybrid", "bert"}:
        bert = _bert_sentiment(text, model_name)
        if bert is not None:
            if backend == "bert":
                return bert
            return hybrid_for_text(text, bert)
        if backend in {"hybrid", "bert"}:
            # BERT istendi ama yuklenemedi -> lexicon'a dus (uyari niteliginde backend)
            fallback = lexicon_sentiment(text)
            fallback.backend = "lexicon(bert-unavailable)"
            return fallback
    return lexicon_sentiment(text)
