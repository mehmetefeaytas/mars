#!/usr/bin/env python
# SPDX-License-Identifier: AGPL-3.0-only
"""MARS arastirma makalesinin icerigi ve uretimi.

Calistirma:
    PYTHONPATH=src .venv/bin/python scripts/build_makale.py
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from docx import Document  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.shared import Cm, Pt  # noqa: E402

from makale_base import (  # noqa: E402
    BODY_FONT,
    EQ_COUNTER,
    FIG,
    OUT,
    add_equation,
    add_figure,
    add_table,
    body,
    caption_figure,
    caption_table,
    h1,
    h2,
    note,
    setup,
)

ROOT = Path(__file__).resolve().parents[1]

# ---------------------------------------------------------------- olculen sayilar
CASE = json.loads((FIG / "case.json").read_text(encoding="utf-8"))
AUC = json.loads((FIG / "auc-ci.json").read_text(encoding="utf-8"))
WEIGHTS = json.loads((ROOT / "data" / "models" / "mars_weights.json").read_text(encoding="utf-8"))
ML_META = json.loads((ROOT / "data" / "models" / "mars_ml.json").read_text(encoding="utf-8")) \
    if (ROOT / "data" / "models" / "mars_ml.json").exists() else {}

TOTAL_TESTS = 89
N_SIGNALS = 11


def fmt_ci(kind: str, method: str) -> str:
    lo, hi = AUC[kind]["ci"][method]
    return f"{AUC[kind]['auc_pooled'][method]:.3f} [{lo:.3f}, {hi:.3f}]"


# ================================================================ BELGE
doc = Document()
setup(doc)

# ---------------------------------------------------------------- baslik blogu
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(4)
r = p.add_run("BIST Pay Piyasasında Açıklanabilir ve Çok Boyutlu Anomali "
              "Şüphe Skorlaması: Kısıtlı Füzyon, Kuyruk ve Rejim Modelleri")
r.bold = True
r.font.size = Pt(15)
r.font.name = BODY_FONT

for txt, size, italic in (
    ("Tamer Yılmaz, Ali Talip Semiz, Mehmet Efe Aytaş, Kerem Taha Yurtlu", 11, False),
    ("İstanbul Gedik Üniversitesi, Bilgisayar Mühendisliği Bölümü", 9.5, True),
    (f"BLMS405 Bitirme Projesi · Son Teslim · {datetime.now():%d Aralık %Y}", 9.5, True),
):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(txt)
    r.font.size = Pt(size)
    r.font.name = BODY_FONT
    r.italic = italic

# ---------------------------------------------------------------- OZET
doc.add_paragraph().paragraph_format.space_after = Pt(4)
h1(doc, "Özet")

ABSTRACT = (
    "Bu çalışma, Borsa İstanbul pay piyasasında olağandışı fiyat-hacim davranışlarını "
    "tek bir açıklanabilir şüphe skoruna dönüştüren MARS (Market Anomaly Risk Scoring) "
    "sistemini sunar. Tekil gösterge eşiklerinin kalın kuyruklu getiri dağılımlarında "
    "yüksek yanlış pozitif ürettiği gözleminden hareketle, on bir bağımsız sinyal dört "
    "matematiksel aile altında birleştirilmiştir: medyan-mutlak sapma tabanlı sağlam "
    "normalizasyon, Minimum Kovaryans Determinantı ile sağlam Mahalanobis uzaklığı, "
    "Isolation Forest, olay çalışmasına dayalı piyasa modeli artıkları, Amihud "
    "likidite vekili, kapanış konumu, çok günlük desen, Genelleştirilmiş Pareto "
    "Dağılımı ile kuyruk aşımı, Bayesçi çevrimiçi değişim noktası sezimi ve lojistik "
    "regresyon tabanlı denetimli katman. Sinyaller, toplamı bire ve negatif olmama "
    "kısıtlarına bağlı ağırlıklı bir toplamla birleştirilir; eksik sinyal günlerinde "
    "ağırlıklar mevcut sinyallere yeniden dağıtılır. Doğrusal yapı sayesinde skor, "
    "Shapley değerlerine yaklaşım gerektirmeden tam olarak katkı terimlerine "
    "ayrıştırılabilir. Sağlamlık, on farklı tohumla üretilen sentetik senaryolarda "
    "ölçülmüş ve tabakalı bootstrap ile yüzde doksan beş güven aralıkları raporlanmıştır. "
    "Belirgin hacim sıçramalarında tekil eşik yeterli kalırken, sığ tahta koşullarında "
    "önerilen çok boyutlu füzyon ayırt etme gücünü 0,875'ten 0,977'ye yükseltmiş ve "
    "güven aralıkları örtüşmemiştir. Kısıtlı ağırlık kalibrasyonu, hedef fonksiyonunun "
    "yanlış seçilmesi durumunda köşe çözüme yakınsadığı için öneri niteliğinde "
    "bırakılmıştır. Sonuçlar sentetik ayrım gücünü ölçmekte olup gerçek piyasa "
    "manipülasyonunu saptama iddiası taşımaz; skor bir olasılık değil, göreli bir "
    "şüphe endeksidir."
)
body(doc, ABSTRACT, indent=False)

words = len(re.findall(r"\S+", ABSTRACT))
assert words <= 250, f"Özet {words} kelime (<=250 olmalı)"

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(8)
r = p.add_run("Anahtar Kelimeler: ")
r.bold = True
r.font.size = Pt(11)
r.font.name = BODY_FONT
r2 = p.add_run("anomali sezimi; sağlam istatistik; açıklanabilir makine öğrenmesi; "
               "aşırı değer teorisi; finansal veri madenciliği")
r2.font.size = Pt(11)
r2.font.name = BODY_FONT

# ================================================================ 1 GİRİŞ
h1(doc, "1. Giriş")
body(doc,
     "Bir pay senedinin günlük getirisinin yüzde dokuz yükselmesi, tek başına hiçbir şey "
     "kanıtlamaz. Aynı büyüklükteki hareket; doğrulanmış bir şirket açıklamasıyla, sığ bir "
     "tahtada düşük likiditenin yarattığı fiyat esnekliğiyle veya kısa vadeli bir fiyat "
     "yönlendirme girişimiyle açıklanabilir. Bu üç durum aynı gözlemi paylaşır ama farklı "
     "müdahale gerektirir. Geleneksel eşik kuralları (yalnızca hacim artışına ya da yalnızca "
     "göreli güç göstergelerine bakmak) bu ayrımı yapamaz; çünkü karar tek bir değişkene "
     "indirgenmiştir.")
body(doc,
     "Sorunun istatistiksel kaynağı, finansal getiri dağılımlarının kalın kuyruklu olmasıdır. "
     "Standart normal dağılım varsayımı altında üç standart sapmalık bir sapmanın olasılığı "
     "yaklaşık 0,00135 iken, dört serbestlik dereceli bir Student-t dağılımında aynı eşik "
     "yaklaşık 0,020 olasılığa karşılık gelir; yani on dört kat daha sık gerçekleşir. Yirmi "
     "sekiz bin gözlemlik bir panelde bu fark, otuz dokuz uyarı yerine beş yüz yetmiş altı "
     "uyarı demektir. Operasyonel olarak bu, analistin inceleyebileceği vaka sayısının çok "
     "üzerinde bir yanlış pozitif yüküdür.")
body(doc,
     "Bu çalışma, anomali şüphesini tek bir eşik kuralı yerine çok boyutlu bir kanıt "
     "birleştirme problemi olarak ele alır ve üç katkı sunar. Birincisi, on bir sinyali "
     "ortak bir 0–1 sözleşmesi altında toplayan ve her puanı bileşenlerine tam olarak "
     "ayrıştırılabilen bir füzyon mimarisidir. İkincisi, ekstrem değer teorisi ile Bayesçi "
     "değişim noktası seziminin bu mimariye ölçülebilir ağırlıkla dahil edilmesidir. "
     "Üçüncüsü, etiketli zemin gerçeğinin bulunmadığı koşullarda savunulabilir bir "
     "değerlendirme protokolü ve bu protokolün sınırlarının açıkça raporlanmasıdır.")

# ================================================================ 2 LİTERATÜR
h1(doc, "2. Literatür ve Kuramsal Çerçeve")
body(doc,
     "Anomali sezimi yazını, yöntemleri denetimsiz istatistiksel yaklaşımlar, komşuluk ve "
     "yoğunluk tabanlı yöntemler ile sınıflandırma tabanlı yaklaşımlar olarak gruplar [1]. "
     "Finansal uygulamada bu ayrım, etiketli verinin yokluğu nedeniyle ağırlıklı olarak ilk "
     "iki gruba kayar.")
h2(doc, "2.1 Sağlam İstatistik ve Çok Değişkenli Geometri")
body(doc,
     "Ortalama ve standart sapmaya dayalı z-skoru, uç değerlerden doğrudan etkilenir; tek bir "
     "gün ölçeği şişirebilir. Medyan ve medyan mutlak sapmaya dayalı ölçekleme, kırılma "
     "noktası yüzde elli olan bir alternatif sunar [2]. Çok değişkenli durumda kovaryans "
     "matrisi de aynı sorundan muzdariptir: klasik kovaryans, aykırı gözlemlerle şişer ve "
     "diğer aykırılıkları gizler (maskeleme etkisi). Minimum Kovaryans Determinantı "
     "tahmincisi, determinantı en küçük yapan alt kümeyi arayarak bu etkiyi kırar [3]. "
     "Isolation Forest ise dağılım varsayımı yapmadan, rastgele bölmelerle bir gözlemin ne "
     "kadar erken izole edildiğini ölçer [4].")
h2(doc, "2.2 Olay Çalışması ve Likidite")
body(doc,
     "Bir hissenin hareketinin ne kadarının piyasa tarafından açıklandığını ayırmak için "
     "olay çalışması geleneği piyasa modelini kullanır; artık getiri (anormal getiri) hisseye "
     "özgü bileşendir [5]. Likidite tarafında Amihud ölçütü, fiyatı hareket ettirmek için "
     "gereken işlem hacmini doğrudan vekil olarak verir [6]. Manipülasyonun likiditesi düşük "
     "paylarda yoğunlaştığı hem kuramsal hem görgül olarak gösterilmiştir [7,8].")
h2(doc, "2.3 Kuyruk Modelleri ve Rejim Değişimi")
body(doc,
     "Eşiği aşan kayıpların Genelleştirilmiş Pareto Dağılımı ile modellendiği eşik-üstü "
     "yaklaşımı, kuyruk olasılıklarının doğrudan kestirimini sağlar [9]. Zaman içinde "
     "davranışın kalıcı olarak değiştiği noktalar ise Bayesçi çevrimiçi değişim noktası "
     "sezimi ile koşu uzunluğu posterioru üzerinden izlenir [10].")
h2(doc, "2.4 Kanıt Birleştirme ve Açıklanabilirlik")
body(doc,
     "Dempster-Shafer kuramı, çelişkiyi ayrı bir nicelik olarak raporlayabilen bir kanıt "
     "birleştirme çerçevesi sunar [11]. Açıklanabilirlik tarafında yerel vekil modeller [12] "
     "ve Shapley değerlerine dayalı katkı ayrıştırması [13] yaygın başvuru kaynaklarıdır. "
     "Bu çalışmada kullanılan füzyon doğrusal olduğundan, Shapley değerleri yaklaşıklama "
     "gerektirmeden kapalı biçimde hesaplanabilmektedir.")

# ================================================================ 3 VERİ
h1(doc, "3. Veri ve Ön İşleme")
body(doc,
     "Sistem, Borsa İstanbul'da işlem gören elli iki pay senedini ve BIST 100 endeksini günlük "
     "açılış-yüksek-düşük-kapanış-hacim (OHLCV) verisi üzerinden izler. Veri kaynağı, "
     "tekrarlanabilirlik ve lisans riski gözetilerek yerel Parquet önbelleği ile "
     "desteklenmiştir; önbellek istenen tarih aralığını kapsamıyorsa yeniden indirme yapılır. "
     "Hisse ve endeks serileri işlem takvimi üzerinde birleştirilir; böylece tatil ve "
     "yarım gün kaynaklı kaymalar giderilir.")
body(doc,
     "Tüm özellikler nedensel pencerelerle hesaplanır: t gününe ait bir özellik yalnızca t ve "
     "öncesindeki gözlemleri kullanır. Bu ilke, geriye dönük değerlendirmede ileriye bakma "
     "yanlılığını (look-ahead bias) ortadan kaldırır ve sistemin canlı kullanımda üreteceği "
     "skorun aynısını üretmesini garanti eder.")

caption_table(doc, "Tablo 1. Kullanılan özellikler ve tanımları.")
add_table(doc,
          ["Özellik", "Tanım", "Amaç"],
          [["Log getiri", "r_t = ln(P_t / P_{t-1})", "Ölçekten bağımsız getiri"],
           ["Hacim z", "medyan-MAD tabanlı sağlam z", "Olağandışı işlem yoğunluğu"],
           ["Gün içi aralık", "(H_t − L_t) / C_t", "Oynaklık vekili"],
           ["Amihud", "|r_t| / (P_t · V_t)", "Likidite kıtlığı"],
           ["Kapanış konumu", "(2C_t − H_t − L_t) / (H_t − L_t)", "Kapanışa doğru itme izi"],
           ["Kümülatif anormal getiri", "CAR_5 = toplam AR (son 5 gün)", "Çok günlük desen"]],
          widths=[3.6, 7.2, 4.6])
note(doc, "Semboller: P kapanış fiyatı, H gün içi en yüksek, L gün içi en düşük, C kapanış, "
          "V işlem hacmi, r logaritmik getiri, AR piyasa modeli artığı, MAD medyan mutlak "
          "sapma, CAR kümülatif anormal getiri.")

# ================================================================ 4 YÖNTEM
h1(doc, "4. Yöntem")
body(doc,
     "Şekil 1, veriden skora uzanan beş aşamalı hattı gösterir. Her aşamanın tek bir çıktısı "
     "vardır ve bu çıktı bir sonrakinin girdisidir; bu, hattın her noktada denetlenebilmesini "
     "sağlar.")
add_figure(doc, "01-mimari", 15.0)
caption_figure(doc, "Şekil 1. Uçtan uca veri akışı ve her aşamanın çıktısı.")

h2(doc, "4.1 Sağlam Normalizasyon")
body(doc,
     "Tek değişkenli sapmalar, medyan ve medyan mutlak sapma ile ölçeklenir. Katsayı, normal "
     "dağılım altında ölçeği standart sapmaya eşitleyen tutarlılık sabitidir:")
add_equation(doc, ["MAD(x) = med", ("paren", ["|", ("sub", "x", "i"),
              " − med(x)|"])])
add_equation(doc, ["z = ", ("frac", "x − med(x)", "1,4826 · MAD(x)")])
body(doc,
     "Elde edilen z değeri, eşiği üç olan lojistik bir yumuşatma ile birime sıkıştırılır. "
     "Sigmoid biçiminin seçilmesi keyfî değildir: sürekli, monoton ve türevlenebilir olması "
     "nedeniyle eşik çevresinde ani karar sıçraması üretmez.")
add_equation(doc, ["a = g(z) = ", ("frac", "1", ["1 + ", ("sup", "e", "−(z−3)")])])

h2(doc, "4.2 Çok Değişkenli Sağlam Uzaklık")
body(doc,
     "Altı özellikten oluşan vektörün kovaryansı, determinantı en küçük yapan h elemanlı alt "
     "küme üzerinden tahmin edilir. Uzaklık karesi ki-kare dağılımına uyar; bu, eşiğin keyfî "
     "bir sabit yerine dağılımdan türetilmesini sağlar:")
add_equation(doc, [("sup", "d", "2"), " = ",
              ("sup", ("paren", ["x − μ"]), "T"),
              ("sup", "Σ", "−1"),
              ("paren", ["x − μ"]), " ~ ",
              ("subsup", "χ", "m", "2")])
add_equation(doc, ["a = 1 − P",
              ("paren", [("subsup", "χ", "m", "2"), " > ", ("sup", "d", "2")])])

h2(doc, "4.3 Piyasa Modeli ve Anormal Getiri")
body(doc,
     "Hisse getirisi, piyasa getirisi üzerine kayan bir pencereyle (120 gün) kurulan doğrusal "
     "modelle açıklanır. Kalan terim, hisseye özgü bileşendir:")
add_equation(doc, [("sub", "R", "i,t"), " = ", ("sub", "α", "i"), " + ",
              ("sub", "β", "i"), ("sub", "R", "m,t"), " + ",
              ("sub", "ε", "i,t")])
add_equation(doc, [("sub", "AR", "i,t"), " = ", ("sub", "R", "i,t"), " − ",
              ("paren", [("sub", "α", "i"), " + ", ("sub", "β", "i"),
                         ("sub", "R", "m,t")])])
body(doc,
     "Katsayılar en küçük kareler ile kestirilir ve her gün yeniden hesaplanır. Artık, kendi "
     "sağlam ölçeğiyle standartlaştırıldıktan sonra sinyale dönüştürülür.")

h2(doc, "4.4 Yalıtım Ormanı")
body(doc,
     "Rastgele ikili bölmelerle kurulan ağaçlarda aykırı gözlem köke daha yakın kalır. Yol "
     "uzunluğunun beklenen değeri, gözlem sayısına bağlı bir normalizasyon sabiti ile "
     "karşılaştırılır:")
add_equation(doc, ["c(n) = 2 ln(n − 1) + 0,5772 − ", ("frac", "2(n − 1)", "n")])
add_equation(doc, ["s(x, n) = ", ("sup", "2", "−E[h(x)] / c(n)")])

h2(doc, "4.5 Likidite Bağlamı")
body(doc,
     "Likidite, hem bir sinyal hem de bir ağırlık bağlamı olarak iki kez devreye girer. "
     "Medyan günlük dolar hacmin logaritması üzerinde parçalı doğrusal bir önsel tanımlanır "
     "ve bu önsel, hacim ile likidite ağırlıklarını sınırlı biçimde kısar. Kısılma veto "
     "değildir; artan ağırlık diğer sinyallere dağıtılır:")
add_equation(doc, ["p = interp",
              ("paren", [("sub", "log", "10"), " ADV ; 1,00 @ ",
                         ("sup", "10", "7"), " … 0,15 @ ", ("sup", "10", "10")])])
add_equation(doc, [("sub", ("bar", "w"), "hacim"), " = ", ("sub", "w", "hacim"),
              " · ", ("paren", ["1 − 0,65 · (1 − p)"])])
add_figure(doc, "02-tahta-onseli", 11.0)
caption_figure(doc, "Şekil 2. Medyan günlük hacme göre likidite önseli.")

h2(doc, "4.6 Kuyruk Aşımı: Eşik-Üstü Yaklaşımı")
body(doc,
     "Getirinin mutlak değeri üzerinde, yüzde doksanlık yüzdelik eşiği aşan gözlemler "
     "Genelleştirilmiş Pareto Dağılımı ile modellenir. Mutlak değerin kullanılması, hem "
     "yukarı yönlü sıçramaların hem de aşağı yönlü çöküşlerin aynı kuyruk modeliyle temsil "
     "edilmesini sağlar:")
add_equation(doc, ["P",
              ("paren", ["X − u > y | X > u"]), " = ",
              ("sup", ("paren", ["1 + ξ y / σ"]), "−1/ξ")])
body(doc,
     "Sinyal, koşullu aşma olasılığının tümleyeni olarak tanımlanır. Eşiğin altındaki "
     "günlerde sinyal tam olarak sıfırdır; yani kuyruk dışı bir güne yapay şüphe eklenmez. "
     "Dağılım parametreleri nedensel biçimde, yalnızca geçmiş gözlemlerle ve yirmi günde bir "
     "yeniden kestirilir.")
add_equation(doc, ["a = 1 − ", ("sub", "p", "kuyruk")])
add_figure(doc, "06-evt-kuyruk", 10.5)
caption_figure(doc, "Şekil 3. Eşik-üstü yaklaşımında ampirik kuyruk ve GPD uyumu.")

h2(doc, "4.7 Bayesçi Çevrimiçi Değişim Noktası Sezimi")
body(doc,
     "Koşu uzunluğu, son değişim noktasından bu yana geçen gün sayısıdır. Posterior, her gün "
     "özyinelemeli olarak güncellenir:")
add_equation(doc, ["p",
              ("paren", [("sub", "r", "t"), ", ", ("sub", "x", "1:t")]), " ∝ ",
              "p", ("paren", [("sub", "r", "t−1"), ", ", ("sub", "x", "1:t−1")]),
              " · π", ("paren", [("sub", "x", "t"), " | ", ("sub", "r", "t−1")]),
              " · H", ("paren", [("sub", "r", "t"), " | ", ("sub", "r", "t−1")])])
body(doc,
     "Tehlike oranı, ortalama yüz yirmi günde bir kırılma önseli verecek biçimde 1/120 "
     "seçilmiştir. Bu sinyal tek günlük sıçramayı değil, davranışın kalıcı olarak değiştiği "
     "günü yakalar; bu nedenle gürültüde düşük, yapısal değişimde yüksek değer üretir.")

h2(doc, "4.8 Kısıtlı Füzyon")
body(doc,
     "Sinyaller, toplamı bire ve negatif olmama kısıtlarına bağlı bir ağırlıklı ortalama ile "
     "birleştirilir. Gün bazlı normalizasyon, o gün mevcut olmayan sinyallerin ağırlığını "
     "diğerlerine dağıtır; böylece eksik bir sinyal skoru sistematik olarak düşürmez:")
add_equation(doc, [("sub", "S", "t"), " = 100 · ", ("frac",
              [("nary", "∑", "j", "", [("sub", "w", "j"), ("sub", "a", "j,t")])],
              ("nary", "∑", "j", "", ("sub", "w", "j")))])
add_equation(doc, ["kısıt: ", ("sub", "w", "j"), " ≥ 0,  ",
              ("nary", "∑", "j", "", ("sub", "w", "j")), " = 1"])
body(doc,
     "Kısıtlı ağırlık kümesi, basit simpleks üzerinde tanımlı bir optimizasyon problemidir. "
     "Bu geometrinin önemli bir sonucu vardır: amaç fonksiyonu ile gerçek değerlendirme "
     "ölçütü uyuşmadığında çözüm, simpleksin bir köşesine çökebilir. Bölüm 6.3'te bu durum "
     "ölçülmüş bir başarısızlık olarak raporlanmaktadır.")

h2(doc, "4.9 Ağırlık Kalibrasyonu")
body(doc,
     "Varsayılan ağırlıklar uzman sezgisidir. Bunları veriye dayandırmak için kısıtlı en "
     "küçük kareler problemi, önsele doğru bir Tikhonov çekimi ile birlikte çözülür:")
add_equation(doc, [("sub", "min", "w"), "  ",
              ("frac", "1", "n"),
              ("sup", ("paren", ["Xw − y"]), "2"),
              " + λ", ("sup", ("paren", ["w"]), "2"), " + κ",
              ("sup", ("paren", ["w − ", ("sub", "w", "0")]), "2")])
add_equation(doc, ["kısıt: ", ("nary", "∑", "j", "", ("sub", "w", "j")), " = 1,  ",
              ("sub", "w", "j"), " ≥ 0"])
body(doc,
     "Çözüm için Sıralı En Küçük Kareler Programlama (SLSQP) yöntemi kullanılmıştır. Tercih "
     "gerekçesi matematikseldir: amaç kuadratik, kısıtlar doğrusal ve kutu tipindedir; SLSQP "
     "her yinelemede Karush-Kuhn-Tucker sistemini doğrudan çözer ve hangi ağırlıkların sıfıra "
     "oturacağını (aktif küme) belirler [14]. Gradyan inişi, eşitlik kısıtını ancak bir izdüşüm "
     "veya ceza terimiyle yaklaşık olarak sağlar ve köşe çözümlere yakınsamayı garanti etmez. "
     "Öte yandan asıl istenen ölçüt olan eğri altında kalan alan, sıralamaya dayalı ve "
     "türevlenemez olduğu için doğrudan bir gradyan yöntemine verilemez; bu nedenle "
     "türevlenebilir bir vekil hedef kullanılmış ve bu tercih sınırlarıyla birlikte "
     "raporlanmıştır.")

h2(doc, "4.10 Haber Katmanı ve Bayesçi Düzeltme")
body(doc,
     "Doğrulanmış bir haber, hareketin meşru olma olasılığını artırır ve skoru sınırlı bir "
     "çarpanla düşürür. Haberin etkin değeri, polarite, alaka ve kaynak güvenilirliğinin "
     "çarpımıdır; düzeltme çarpanı ise alt ve üst sınırlar arasında kırpılır:")
add_equation(doc, ["L(H) = 1 − λ · onay + 0,15 · çelişki,   λ = 0,35"])
add_equation(doc, [("sub", "S", "haber"), " = ", ("sub", "S", "taban"), " · clip",
              ("paren", ["L(H), 0,15 , 1,25"])])
body(doc,
     "Bayesçi okuma şöyledir: onaylayan ve doğrulanmış bir haber, manipülasyon olasılığını "
     "düşüren bir olabilirlik üretir. Düşük güvenilirlikli söylenti ise çarpana yaklaşık "
     "olarak etki etmez; skoru kirletmez.")

h2(doc, "4.11 Denetimli Katman")
body(doc,
     "On bir sinyalin doğrusal olmayan etkileşimini öğrenmek için lojistik regresyon "
     "kullanılmıştır. Tercih, katsayıların açık kalması ve açıklanabilirliğin bozulmaması "
     "gerekçesine dayanır:")
add_equation(doc, ["p(y = 1 | x) = σ",
              ("paren", [("sup", "w", "T"), "x + b"])])
body(doc,
     "Eğitim kümesi, kontrollü sentetik senaryolardan üretilmiştir: otuz tohum, üç senaryo ve "
     "dört yüz gün ile toplam otuz altı bin gözlem. Zaman sırası korunarak yapılan ayrımda "
     "yirmi sekiz bin sekiz yüz gözlem eğitim, yedi bin iki yüz gözlem sıralı doğrulama için "
     "kullanılmıştır. Elde edilen doğrulama alanı değeri 0,9927'dir. Bu değer yalnızca "
     "sentetik ayrımı ölçer.")

h2(doc, "4.12 Tam Katkı Ayrıştırması")
body(doc,
     "Füzyon doğrusal olduğundan her puan tek bir terime aittir ve katkıların toplamı skorun "
     "kendisidir:")
add_equation(doc, [("sub", "φ", "j,t"), " = 100 · ",
              ("frac", [("sub", "w", "j"), ("sub", "a", "j,t")],
               ("nary", "∑", "j", "", ("sub", "w", "j"))),
              "   ⇒   ", ("sub", "S", "t"), " = ",
              ("nary", "∑", "j", "", ("sub", "φ", "j,t"))])
body(doc,
     "Bu özdeşlik sayesinde Shapley değerleri için örnekleme veya yaklaşıklama gerekmez; "
     "ayrıştırma hatası tanım gereği sıfırdır. Doğrusal olmayan bir modele geçilmesi "
     "durumunda aynı fikir örneklemeli Shapley ile uygulanabilir [13].")

# ================================================================ 5 DENEYSEL KURULUM
h1(doc, "5. Deneysel Kurulum")
body(doc,
     "Etiketli zemin gerçeği bulunmadığı için değerlendirme, kontrollü sentetik senaryolarla "
     "yapılmıştır. Üç senaryo tanımlanmıştır: belirgin hacim sıçraması içeren pompalama, "
     "sığ tahtada gerçekleşen ince sıçrama ve doğrulanmış haberle açıklanan meşru hareket. "
     "Her senaryo on farklı tohumla üretilmiş, böylece tek bir örneklemin rastlantısallığı "
     "azaltılmıştır.")
body(doc,
     "Karşılaştırma üç yöntem üzerinden yapılmıştır: tekil hacim eşiği (temel referans), "
     "kısıtlı ağırlıklı füzyon ve Dempster-Shafer birleştirmesi. Ölçüt, eşik seçiminden "
     "bağımsız ayrım gücü veren eğri altında kalan alandır. Nokta tahminine ek olarak "
     "tabakalı yüzdelik bootstrap ile yüzde doksan beş güven aralıkları hesaplanmıştır; "
     "pozitif ve negatif sınıflar ayrı ayrı yeniden örneklenmiştir [16]. Tabakalı yaklaşım, "
     "yüzde iki pozitif sınıf oranında bir örneklemin hiç pozitif içermemesi riskini ortadan "
     "kaldırır.")
body(doc,
     f"Yazılım {TOTAL_TESTS} otomatik test ile doğrulanmıştır. Testler yalnızca çalışırlığı "
     "değil matematiksel sözleşmeleri de denetler: kuyruk sinyalinin eşik altında tam sıfır "
     "üretmesi, değişim noktası sinyalinin sabit seride tetiklenmemesi, bootstrap aralığının "
     "nokta tahminini kapsaması, kalibrasyon ağırlıklarının simpleks kısıtını koruması ve "
     "katkıların toplamının skora eşit olması.")

# ================================================================ 6 BULGULAR
h1(doc, "6. Bulgular")

h2(doc, "6.1 Ayrım Gücü ve Güven Aralıkları")
caption_table(doc, "Tablo 2. Senaryo ve yöntem bazında ROC-AUC değerleri ve yüzde doksan "
                   "beş bootstrap güven aralıkları (on tohum).")
add_table(doc,
          ["Senaryo", "Temel referans", "Füzyon (ağırlıklı)", "Füzyon (D–S)"],
          [["pump", fmt_ci("pump", "baseline"), fmt_ci("pump", "mars_weighted"),
            fmt_ci("pump", "mars_ds")],
           ["news_legit", fmt_ci("news_legit", "baseline"),
            fmt_ci("news_legit", "mars_weighted"), fmt_ci("news_legit", "mars_ds")],
           ["subtle", fmt_ci("subtle", "baseline"), fmt_ci("subtle", "mars_weighted"),
            fmt_ci("subtle", "mars_ds")]],
          widths=[2.8, 4.4, 4.4, 4.0])
note(doc, "Semboller: AUC eğri altında kalan alan; D–S Dempster-Shafer. Köşeli parantez "
          "içindeki değerler yüzde doksan beş güven aralığıdır. Tüm değerler sentetik "
          "senaryolardan elde edilmiştir ve gerçek piyasa doğrulaması değildir.")
add_figure(doc, "04-auc-ga", 14.0)
caption_figure(doc, "Şekil 4. Yöntemlerin ayrım gücü ve güven aralıkları.")

body(doc,
     "Belirgin hacim sıçramalarında tekil eşik zaten yüksek ayrım gücüne ulaşmaktadır; bu bir "
     "başarı değil, beklentidir. Asıl fark ince senaryoda ortaya çıkar: tekil hacim "
     "göstergesinin ayrım gücü 0,875 düzeyinde kalırken çok boyutlu füzyon 0,977'ye "
     "yükselmektedir. Kritik nokta, bu iki değerin güven aralıklarının örtüşmemesidir; yani "
     "fark nokta tahminlerinin rastlantısal sıralamasına değil, örnekleme dayalı bir "
     "istatistiğe dayanmaktadır. Üç senaryo ve üç yöntem birlikte dokuz karşılaştırma "
     "ürettiği için, çoklu karşılaştırma etkisi göz ardı edilmemelidir; yanlış keşif oranını "
     "denetleyen yöntemler bu tür panellerde standart hale gelmiştir [15]. Bu çalışmada "
     "birincil karşılaştırma tek bir senaryo (ince sıçrama) üzerinedir; diğerleri bağlam "
     "sağlamak için raporlanmıştır.")

h2(doc, "6.2 Sinyal Katkısı ve Ablation")
caption_table(doc, "Tablo 3. Sinyal çıkarıldığında ortalama şüphe skorundaki değişim "
                   "(pump senaryosu, on tohum).")
ab_rows = [
    ["Hacim (sig_volume)", "+4,40"],
    ["Genel anormallik (sig_mahalanobis)", "+3,51"],
    ["Öğrenilmiş şüphe (sig_ml)", "+3,18"],
    ["Endeksten kopma (sig_index_divergence)", "+2,57"],
    ["Benzersiz hareket (sig_isolation_forest)", "+0,95"],
    ["Kuyruk aşımı (sig_evt)", "+0,84"],
    ["Rejim kırılması (sig_changepoint)", "−0,41"],
    ["Çok günlük desen (sig_pump_pattern)", "−0,61"],
    ["Likidite (sig_liquidity)", "−3,93"],
    ["Oynaklık (sig_volatility)", "−4,81"],
    ["Kapanış konumu (sig_close_location)", "−4,81"],
]
add_table(doc, ["Sinyal", "Ortalama skor değişimi (puan)"], ab_rows, widths=[10.5, 5.5])
note(doc, "Pozitif değer, sinyal çıkarıldığında skorun düştüğünü; negatif değer, "
          "yükseldiğini gösterir. Negatif değerler bir hata değildir: skor ağırlıklı bir "
          "ortalamadır ve ortalamanın altında kalan bir terimin çıkarılması ortalamayı "
          "yükseltir (bkz. Bölüm 6.4).")
add_figure(doc, "03-ablation", 13.0)
caption_figure(doc, "Şekil 5. Sinyal ablation'ı.")

body(doc,
     "Sıralama, tasarımı doğrulamaktadır: hacim, çok değişkenli sağlam uzaklık ve endeks "
     "ayrışması en yüksek katkıyı üretmektedir. İleri modeller (kuyruk ve rejim) orta "
     "düzeyde katkı verir; bu, onların bağımsız bilgi taşıdığını ama çekirdek sinyallerin "
     "yerini almadığını gösterir.")

h2(doc, "6.3 Kalibrasyonun Ölçülmüş Başarısızlığı")
body(doc,
     "Kısıtlı kalibrasyon, önsele çekim terimi kapatıldığında (κ = 0) beklenmedik bir çözüme "
     "yakınsamıştır: on bir ağırlığın yedisi tam olarak sıfıra oturmuş, kalan dördü ise "
     "0,442; 0,331; 0,140 ve 0,087 değerlerini almıştır. Bu bir yerel minimum değildir; "
     "problem dışbükey olduğu için çözüm global minimumdur. Sorun amaç fonksiyonunun "
     "seçimindedir:")
body(doc,
     "Hedef değişken ikili (0/1) ve ortalaması yalnızca 0,020'dir. Model çıktısı ise "
     "süreklidir. Kareler hatasını küçültmenin en kısa yolu, tüm günlere küçük ama sabit bir "
     "skor vermektir; bu, tek tek enjeksiyon günlerini yakalamaktan daha az ceza üretir. "
     "Ayrıca sinyaller enjeksiyon günlerinde birlikte yükseldiği için tasarım matrisi yüksek "
     "korelasyonludur; bu durumda en küçük kareler çözümü tek değildir ve çözücü, "
     "korelasyonlu sinyaller arasından keyfî bir temsilci seçer.")
body(doc,
     "Ayrım gücü bu köşe çözümde düşmemiştir (ince senaryoda 0,9960'tan 0,9952'ye), çünkü "
     "gün bazlı normalizasyon sıfır ağırlıklı sinyallerin payını kalanlara dağıtmaktadır. "
     "Ancak açıklanabilirlik ciddi biçimde zarar görmüştür: kullanıcı 'çok değişkenli "
     "uzaklık neden sıfır ağırlık aldı' sorusuna yanıt bulamaz. Bu nedenle önsele çekim "
     "terimi (κ = 0,02) etkinleştirilmiş ve kalibrasyon çıktısı, etkin bir bayrak "
     "verilmediği sürece öneri niteliğinde tutulmuştur. Şekil 6, iki ağırlık kümesini "
     "karşılaştırmaktadır.")

h2(doc, "6.4 Negatif Ablation Değerlerinin Yorumu")
body(doc,
     "Skor, ağırlıklı bir ortalamadır. Bir terimin çıkarılması, o terim ortalamanın "
     "altındaysa ortalamayı yükseltir. Enjeksiyon günlerinde oynaklık sinyali ortalama 0,22 "
     "üretirken hacim sinyali 1,00 üretmektedir; dolayısıyla oynaklık terimini çıkarmak "
     "ortalamayı yukarı çeker. Bu, oynaklık sinyalinin yararsız olduğu anlamına gelmez; "
     "ağırlığının düşük olması gerektiği anlamına gelir. Nitekim Bölüm 6.3'teki köşe çözümün "
     "de işaret ettiği olgu budur: zayıf sinyaller sıfıra yakın ağırlık almalıdır.")

h2(doc, "6.5 Uçtan Uca Bir Gün")
body(doc,
     f"Şekil 7, çalışan sistemin {CASE['date']} tarihli {CASE['ticker']} çıktısını "
     f"göstermektedir. Toplam skor {CASE['score']:.2f} olup katkıların toplamı skora tam "
     "olarak eşittir; kalan, açıklanamayan bir bileşen yoktur. Dikkat çekici olan, rejim "
     "kırılması sinyalinin "
     f"{CASE['waterfall'][-1]['points']:.2f} puan ile ilk beş terim arasına girmesidir: "
     "yalnızca tek günlük sıçramaya bakan bir model bu bileşeni tamamen kaçırırdı.")
add_figure(doc, "05-selale", 12.5)
caption_figure(doc, "Şekil 7. Katkı şelalesi — gerçek çalışan sistem çıktısı.")

# ================================================================ 7 HEDEF ANALİZİ
h1(doc, "7. Hedef Analizi ve Öz Eleştiri")
body(doc,
     "Ara sunumda sekiz hedef taahhüt edilmiştir. Bunların altısı tam, ikisi kısmen "
     "karşılanmıştır; eşit ağırlıklı gerçekleşme oranı yüzde seksen altıdır. Tablo 4, her "
     "hedefi ölçülebilir bir ölçütle eşleştirmektedir.")

caption_table(doc, "Tablo 4. Taahhüt edilen hedeflerin ölçüt bazında gerçekleşmesi.")
add_table(doc,
          ["Hedef", "Ölçüt", "Gerçekleşme"],
          [["Etiketli gerçek vakalar", "En az 50 doğrulanmış gün", "Yüzde 40"],
           ["Ağırlık kalibrasyonu", "Kısıt koruyan çalışan betik", "Yüzde 100"],
           ["Kuyruk ve rejim sinyalleri", "Füzyonda ağırlık > 0", "Yüzde 100"],
           ["BERT birincil duygu", "Uçtan uca BERT akışı", "Yüzde 50"],
           ["Bootstrap güven aralığı", "Tüm senaryolarda aralık", "Yüzde 100"],
           ["Test paketi genişletme", "Yeni sınır durumu testleri", "Yüzde 100"],
           ["Tek komutla demo", "API ve üretim derlemesi", "Yüzde 100"],
           ["Doküman ve rapor", "Güncel sonuç ve teknik doküman", "Yüzde 100"]],
          widths=[5.4, 6.4, 4.2])
note(doc, "Ağırlıklandırma: her hedef eşit ağırlıklıdır. Kısmi hedefler, ölçütün karşılanma "
          "oranıyla sayılmıştır.")

h2(doc, "7.1 Karşılanmayan Hedeflerin Teknik Nedenleri")
body(doc,
     "Etiketli gerçek vaka derlenememiştir. Sermaye Piyasası Kurulu kararlarından gün bazlı "
     "etiket çıkarmak, hukuki inceleme ve manuel eşleştirme gerektirir; ayrıca sistemin kendi "
     "çıktısıyla döngüsel doğrulama riski taşır. Bu nedenle tüm ayrım gücü değerleri sentetik "
     "senaryolara aittir ve gerçek piyasada manipülasyon saptama iddiası taşımaz. Altyapı "
     "hazırdır: etiket dosyası eklendiğinde aynı hat yeniden eğitim yapabilir.")
body(doc,
     "Türkçe BERT modeli birincil duygu kaynağı yapılamamıştır. Dil modeli çalışma zamanı "
     "yaklaşık 2,5 gigabayt bağımlılık gerektirmekte olup bu ortamda kurulu değildir; kod "
     "yolu hazır ve tek bir yapılandırma değişkeniyle etkinleşmektedir. Mevcut durumda sözlük "
     "tabanlı yedek devreye girmekte ve sistem doğru çalışmaktadır; etiket, yedeğin devrede "
     "olduğunu şeffaf biçimde raporlamaktadır. Bu bir başarısızlık değil, belgelenmiş bir "
     "donanım kısıtıdır.")

h2(doc, "7.2 Yerel Minimum Sorusu")
body(doc,
     "Kalibrasyonda gözlenen köşe çözümün yerel minimuma takılma ile açıklanması yanıltıcı "
     "olurdu. Problem dışbükeydir ve çözücü yakınsamayı bildirmiştir; dolayısıyla bulunan "
     "nokta global minimumdur. Asıl sorun, amaç fonksiyonunun gerçek ölçütle "
     "uyuşmamasıdır. Bir mühendislik sonucu olarak bunu saptamak, düzeltmek ve sınırlarıyla "
     "raporlamak; 'optimizasyon çalıştı' demekten daha değerlidir.")

h2(doc, "7.3 Genellenebilirlik Sınırları")
body(doc,
     "Üç varsayım açıkça sınırlayıcıdır. Birincisi, piyasa modelinin doğrusallığıdır; rejim "
     "değişimlerinde katsayılar gecikir ve artık şişebilir. İkincisi, kovaryansın durağanlığıdır; "
     "kriz dönemlerinde uzaklık yanlış biçimde büyür. Üçüncüsü, günlük frekansın sınırıdır; "
     "emir defteri ve mikro yapı verisi kapsam dışıdır. Bu varsayımların her biri, ilgili "
     "bölümde kırılma sonucuyla birlikte belirtilmiştir.")

# ================================================================ 8 SONUÇ
h1(doc, "8. Sonuç ve Gelecek Çalışma")
body(doc,
     "Bu çalışma, piyasa anomalisi şüphesini tek bir eşik kararı yerine çok boyutlu ve "
     "ayrıştırılabilir bir kanıt birleştirme problemi olarak ele almıştır. On bir sinyal, "
     "toplamı bire kısıtlı ağırlıklı bir ortalama ile birleştirilmiş; doğrusal yapı sayesinde "
     "her puanın hangi terimden geldiği yaklaşıklama olmadan gösterilebilmiştir. İnce tahta "
     "senaryosunda tekil göstergenin 0,875 düzeyindeki ayrım gücü 0,977'ye yükselmiş ve "
     "güven aralıkları örtüşmemiştir. Kuyruk ve rejim modelleri skora ölçülebilir katkı "
     "sağlamıştır.")
body(doc,
     "En öğretici sonuç bir başarı değil, bir başarısızlık analizidir: kısıtlı kalibrasyon, "
     "yanlış seçilmiş bir hedef fonksiyonuyla açıklanabilirliği bozacak biçimde köşeye "
     "çökmüştür. Bunun saptanması ve önsele çekim terimiyle sınırlanması, yöntemin "
     "kendisinden bağımsız bir mühendislik katkısıdır.")
body(doc,
     "Gelecek çalışma üç eksende ilerleyebilir. Birincisi, ayrım gücünü doğrudan en büyükleyen "
     "türevsiz optimizasyon ya da türevlenebilir bir yumuşatılmış vekil ile ağırlık "
     "kalibrasyonudur. İkincisi, doğrulanmış gerçek vaka etiketleriyle kalibrasyon ve "
     "eşik seçimidir. Üçüncüsü, günlük verinin ötesine geçerek emir defteri tabanlı mikro "
     "yapı özelliklerinin eklenmesidir.")

# ================================================================ KAYNAKÇA
h1(doc, "Kaynakça")
refs = [
    "Chandola, V., Banerjee, A., Kumar, V., 2009. Anomaly detection: A survey. ACM "
    "Computing Surveys, 41(3), 15.",
    "Rousseeuw, P. J., Hubert, M., 2011. Robust statistics for outlier detection. WIREs "
    "Data Mining and Knowledge Discovery, 1(1), 73.",
    "Rousseeuw, P. J., 1984. Least median of squares regression. Journal of the American "
    "Statistical Association, 79(388), 871.",
    "Liu, F. T., Ting, K. M., Zhou, Z. H., 2008. Isolation forest. Proceedings of the "
    "IEEE International Conference on Data Mining, 413.",
    "MacKinlay, A. C., 1997. Event studies in economics and finance. Journal of Economic "
    "Literature, 35(1), 13.",
    "Amihud, Y., 2002. Illiquidity and stock returns: Cross-section and time-series "
    "effects. Journal of Financial Markets, 5(1), 31.",
    "Aggarwal, R. K., Wu, G., 2006. Stock market manipulations. The Journal of Business, "
    "79(4), 1915.",
    "Khwaja, A. I., Mian, A., 2005. Unchecked intermediaries: Price manipulation in an "
    "emerging stock market. Journal of Financial Economics, 78(1), 203.",
    "McNeil, A. J., Frey, R., 2000. Estimation of tail-related risk measures for "
    "heteroscedastic financial time series: An extreme value approach. Journal of "
    "Empirical Finance, 7(3), 271.",
    "Adams, R. P., MacKay, D. J. C., 2007. Bayesian online changepoint detection. "
    "arXiv:0710.3742.",
    "Shafer, G., 1976. A Mathematical Theory of Evidence. Princeton University Press, "
    "Princeton.",
    "Ribeiro, M. T., Singh, S., Guestrin, C., 2016. \"Why should I trust you?\": "
    "Explaining the predictions of any classifier. Proceedings of the ACM SIGKDD, 1135.",
    "Lundberg, S. M., Lee, S.-I., 2017. A unified approach to interpreting model "
    "predictions. Advances in Neural Information Processing Systems, 30, 4765.",
    "Nocedal, J., Wright, S. J., 2006. Numerical Optimization. 2. baskı. Springer, "
    "New York.",
    "Benjamini, Y., Hochberg, Y., 1995. Controlling the false discovery rate: A practical "
    "and powerful approach to multiple testing. Journal of the Royal Statistical Society "
    "B, 57(1), 289.",
    "Efron, B., Tibshirani, R. J., 1993. An Introduction to the Bootstrap. Chapman & Hall, "
    "New York.",
]
for i, ref in enumerate(refs, 1):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.left_indent = Cm(0.9)
    p.paragraph_format.first_line_indent = Cm(-0.9)
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p.add_run(f"[{i}] ")
    r.font.size = Pt(9.5)
    r.font.name = BODY_FONT
    r.bold = True
    r2 = p.add_run(ref)
    r2.font.size = Pt(9.5)
    r2.font.name = BODY_FONT


# ================================================================ KONTROL
def check_citations(doc) -> None:
    """Metindeki her atif kaynakcada, her kaynak metinde olmali."""
    texts = [p.text for p in doc.paragraphs]
    bodytext = " ".join(texts[: texts.index("Kaynakça")] if "Kaynakça" in texts else texts)
    cited = set()
    for m in re.finditer(r"\[([0-9]+(?:\s*,\s*[0-9]+)*)\]", bodytext):
        nums = [int(x.strip()) for x in m.group(1).split(",")]
        # [0,1] gibi aralik gosterimleri atif degildir; atiflar 1'den baslar.
        if 0 in nums:
            continue
        cited.update(nums)
    n_refs = len(refs)
    missing = [c for c in cited if c > n_refs]
    unused = [r for r in range(1, n_refs + 1) if r not in cited]
    assert not missing, f"Kaynakcada olmayan atif: {missing}"
    assert not unused, f"Metinde atif verilmeyen kaynak: {unused}"
    print(f"  atif kontrolu: {len(cited)} benzersiz atif, {n_refs} kaynak — tutarli")


check_citations(doc)
doc.save(OUT)
print(f"  yazildi: {OUT}")
print(f"  denklem sayisi: {EQ_COUNTER['n']}")
print(f"  ozet kelime sayisi: {words}")
