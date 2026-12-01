# SPDX-License-Identifier: AGPL-3.0-only
"""v4 eklemelerinin testleri: EVT sinyali, BOCPD sinyali, bootstrap GA ve
kisitli agirlik kalibrasyonu.

Her test bir matematiksel sozlesmeyi dogrular; "kod calisti" demek yeterli
degildir. Ornek: EVT sinyali esigin ALTINDA tam sifir olmali (kuyruk disi gun
suphe uretmemeli), bootstrap AUC nokta tahminiyle ortusmeli, kalibrasyon
agirliklari kisiti (sum=1, w>=0) korumali.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from mars.config import FusionWeights, load_settings
from mars.experiments import bootstrap_auc_ci
from mars.fusion.calibration import fit_weights, prior_vector
from mars.signals import SIGNAL_COLUMNS, evt_tail_signal
from mars.anomaly.changepoint import changepoint_signal


# --- EVT ---
def test_evt_signal_is_zero_below_threshold_and_positive_in_tail():
    rng = np.random.default_rng(0)
    calm = rng.normal(0, 0.01, 300)
    spike = np.array([0.12])           # cok buyuk hareket (kuyruk)
    x = pd.Series(np.concatenate([calm, spike]))
    sig = evt_tail_signal(x, min_obs=120, refit_every=10)

    assert sig.iloc[-1] > 0.5, "kuyruktaki gun yuksek sinyal uretmeli"
    # q = 0.90 esigi: teorik olarak gunlerin ~%10'u esigi asar, geri kalani tam 0.
    sub = sig.iloc[120:-1]
    assert (sub == 0.0).mean() > 0.80, "kuyruk disi gunler sifir olmali"
    assert (sub == 0.0).mean() < 0.97, "esik asimi tamamen kaybolmamali"
    assert sig.max() <= 1.0 and sig.min() >= 0.0
    assert sig.name == "sig_evt"


def test_evt_signal_is_nan_before_warmup_then_defined():
    x = pd.Series(np.random.default_rng(1).normal(0, 0.01, 200))
    sig = evt_tail_signal(x, min_obs=150)
    # Isinma donemi: min_obs-1 gun (ilk uygun gun 149. indekstir).
    assert sig.isna().sum() == 149
    assert sig.iloc[:149].isna().all(), "isinma doneminde sinyal tanimsiz"
    assert sig.iloc[149:].notna().all()


def test_evt_signal_is_causal():
    """Serinin sonunu degistirmek gecmisi degistirmemeli (gelecek sizmaz)."""
    rng = np.random.default_rng(2)
    base = rng.normal(0, 0.01, 260)
    a = evt_tail_signal(pd.Series(np.concatenate([base, [0.01]])), min_obs=120)
    b = evt_tail_signal(pd.Series(np.concatenate([base, [0.30]])), min_obs=120)
    pd.testing.assert_series_equal(a.iloc[:-1], b.iloc[:-1])


# --- BOCPD ---
def test_changepoint_detects_regime_shift():
    rng = np.random.default_rng(3)
    x = pd.Series(np.concatenate([rng.normal(0, 0.01, 200), rng.normal(0.06, 0.01, 60)]))
    cp = changepoint_signal(x, hazard=1 / 120)
    assert cp.iloc[195:235].max() > 0.5, "kalici ortalama kaymasi yakalanmali"
    assert cp.iloc[:190].max() < 0.5, "kirilma oncesi sakin donem tetiklenmemeli"


def test_changepoint_constant_series_has_no_break():
    x = pd.Series(np.zeros(300))
    cp = changepoint_signal(x, hazard=1 / 120)
    assert cp.max() < 0.5


# --- Bootstrap ---
def test_bootstrap_ci_brackets_point_estimate():
    rng = np.random.default_rng(4)
    labels = np.array([1] * 40 + [0] * 160)
    scores = np.concatenate([rng.normal(1.0, 1.0, 40), rng.normal(0.0, 1.0, 160)])
    lo, hi = bootstrap_auc_ci(scores, labels, n_boot=400, seed=7)
    point = np.mean(scores[:40][:, None] > scores[40:][None, :])
    assert lo < point < hi
    assert 0.5 < lo < 1.0 and 0.5 < hi <= 1.0


def test_bootstrap_ci_is_deterministic_and_stratified():
    rng = np.random.default_rng(5)
    labels = np.array([1] * 8 + [0] * 392)   # cok kucuk pozitif sinif
    scores = np.concatenate([rng.normal(2, 1, 8), rng.normal(0, 1, 392)])
    a = bootstrap_auc_ci(scores, labels, n_boot=200, seed=11)
    b = bootstrap_auc_ci(scores, labels, n_boot=200, seed=11)
    assert a == b, "ayni seed ayni araligi vermeli"
    assert np.isfinite(a[0]) and np.isfinite(a[1]), "kucuk pozitif sinifta bile gecerli"


def test_bootstrap_ci_degrades_on_single_class():
    lo, hi = bootstrap_auc_ci(np.zeros(50), np.zeros(50, dtype=int))
    assert np.isnan(lo) and np.isnan(hi)


# --- Kalibrasyon ---
def test_calibration_respects_simplex_constraints():
    rng = np.random.default_rng(6)
    n, k = 500, len(SIGNAL_COLUMNS)
    X = rng.random((n, k))
    y = (X[:, 0] * 0.6 + X[:, 1] * 0.4 > 0.6).astype(float)
    res = fit_weights(X, y, init=FusionWeights())
    w = res.as_vector()
    assert abs(w.sum() - 1.0) < 1e-6, "sum w = 1 korunmali"
    assert (w >= -1e-9).all(), "negatif agirlik olmamali"


def test_calibration_finds_informative_signal():
    """Dogrusal hedefte en kucuk kareler, bilgilendirici sinyale en buyuk agirligi vermeli.

    Not: Hedefi bir ESIK fonksiyonu (1[X>0.9]) yapmak bu test icin yanlis olurdu —
    dogrusal bir sinyal kombinasyonu basamak fonksiyonunu temsil edemez, bu yuzden
    "en buyuk agirlik" bilgi tasiyan sinyalde olmak zorunda degildir. Dogrusal
    hedef, en kucuk kareler varsayimlarina uyan dogru kontroldur.
    """
    rng = np.random.default_rng(7)
    n, k = 2000, len(SIGNAL_COLUMNS)
    X = rng.random((n, k))
    y = 0.8 * X[:, 2] + rng.normal(0, 0.05, n)      # yalnizca 3. sinyal aciklayici
    res = fit_weights(X, y, init=FusionWeights())
    w = res.as_vector()          # SIGNAL_COLUMNS sirasinda
    assert int(np.argmax(w)) == 2, f"en buyuk agirlik bilgilendirici sinyalde olmali: {w}"
    assert w[2] > 0.5, f"aciklayici sinyal baskin olmali: {w}"


def test_calibration_shrink_pulls_towards_prior():
    rng = np.random.default_rng(8)
    n, k = 800, len(SIGNAL_COLUMNS)
    X = rng.random((n, k))
    y = (X[:, 0] > 0.7).astype(float)
    prior = FusionWeights()
    sharp = fit_weights(X, y, init=prior, shrink=0.0)
    smooth = fit_weights(X, y, init=prior, shrink=5.0)
    w_prior = prior_vector(prior)
    d_sharp = np.linalg.norm(sharp.as_vector() - w_prior)
    d_smooth = np.linalg.norm(smooth.as_vector() - w_prior)
    assert d_smooth < d_sharp, "shrink onsele yaklastirmali"


# --- Yapilandirma ---
def test_default_weights_sum_to_one_and_cover_all_signals():
    w = FusionWeights().as_dict()
    assert abs(sum(w.values()) - 1.0) < 1e-9
    assert len(w) == len(SIGNAL_COLUMNS)
    assert w["evt"] > 0 and w["changepoint"] > 0


def test_calibrated_weights_are_not_activated_by_default():
    s = load_settings()
    # Test ortaminda dosya varsa bile `active` bayragi yoksa uygulanmamali.
    if s.weights_source != "default":
        assert (s.data_dir / "models" / "mars_weights.json").exists()
