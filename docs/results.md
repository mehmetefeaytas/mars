# MARS Deneysel Sonuclar

_Uretim: 2026-11-30 22:42_

> Not: Metrikler SENTETIK senaryolardan turetilmistir; gercek dunya dogrulanmis tespit basarisi degildir.


## Senaryo: `pump`

| Yontem | AUC | %95 GA | Enjeksiyon ort. | Taban ort. |
|--------|-----|--------|-----------------|------------|
| baseline | 1.000 | [1.000, 1.000] | 1.0 | 0.07 |
| mars_weighted | 1.000 | [1.000, 1.000] | 75.2 | 13.66 |
| mars_ds | 0.990 | [0.987, 0.992] | 100.0 | 3.93 |

## Senaryo: `news_legit`

| Yontem | AUC | %95 GA | Enjeksiyon ort. | Taban ort. |
|--------|-----|--------|-----------------|------------|
| baseline | 0.993 | [0.986, 0.996] | 0.8 | 0.07 |
| mars_weighted | 1.000 | [1.000, 1.000] | 67.8 | 13.40 |
| mars_ds | 0.980 | [0.962, 0.991] | 98.7 | 3.53 |

## Senaryo: `subtle`

| Yontem | AUC | %95 GA | Enjeksiyon ort. | Taban ort. |
|--------|-----|--------|-----------------|------------|
| baseline | 0.875 | [0.829, 0.914] | 0.4 | 0.07 |
| mars_weighted | 0.977 | [0.955, 0.994] | 50.3 | 13.50 |
| mars_ds | 0.857 | [0.798, 0.910] | 77.7 | 4.77 |

## Ablation (pump) — sinyal onem sirasi

| signal               |   full_mean |   ablated_mean |   importance |
|:---------------------|------------:|---------------:|-------------:|
| sig_volume           |       75.16 |          70.76 |         4.4  |
| sig_mahalanobis      |       75.16 |          71.65 |         3.51 |
| sig_ml               |       75.16 |          71.99 |         3.17 |
| sig_index_divergence |       75.16 |          72.58 |         2.57 |
| sig_isolation_forest |       75.16 |          74.21 |         0.95 |
| sig_evt              |       75.16 |          74.32 |         0.84 |
| sig_changepoint      |       75.16 |          75.57 |        -0.41 |
| sig_pump_pattern     |       75.16 |          75.77 |        -0.61 |
| sig_liquidity        |       75.16 |          79.09 |        -3.93 |
| sig_volatility       |       75.16 |          79.97 |        -4.81 |
| sig_close_location   |       75.16 |          79.97 |        -4.81 |

## Stres testi (tum senaryolar)

| kind       | method        |   auc |   injections_mean |   baseline_mean |
|:-----------|:--------------|------:|------------------:|----------------:|
| pump       | baseline      | 1     |               1   |             0.1 |
| pump       | mars_weighted | 1     |              74.9 |            13.4 |
| pump       | mars_ds       | 0.986 |             100   |             4.5 |
| news_legit | baseline      | 0.996 |               0.8 |             0.1 |
| news_legit | mars_weighted | 1     |              67.9 |            13.2 |
| news_legit | mars_ds       | 0.985 |             100   |             4.3 |
| subtle     | baseline      | 0.887 |               0.4 |             0.1 |
| subtle     | mars_weighted | 0.967 |              50.7 |            13.1 |
| subtle     | mars_ds       | 0.884 |              82.5 |             4   |
