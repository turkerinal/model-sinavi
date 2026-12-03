#!/usr/bin/env python3
"""Sınava girecek model listeleri ve ucuzdan pahalıya sıra.

  modeller.py go            OpenCode Go model listesini indirir, go_modeller.json anlık görüntüsünü yazar, sırayı gösterir
  modeller.py go --spec     yalnız kos.py SPEC'leri (oc:go/MODEL), ucuzdan pahalıya, her satıra bir

Go sırası, modelin abonelik payından ne kadar yediğine göredir: Go'da bir modelin harcaması, o modelin aylık
sınırına (go.monthly_usage.go, dolar) bölünerek ortak paydan düşer (ör. 15 dolar sınırlı modelde 1,5 dolar = %10).
Ölçü: 1M token başına pay yüzdesi, karışım 3 birim girdi : 1 birim çıktı (ajan işlerinde girdi baskın).
Ücretsiz modeller (fiyat 0) en başa gelir. Eğitim için veri toplayan modeller (go.training = true) sınav sorularını
eğitim verisine sokacağı için varsayılan olarak dışarıda kalır; kos.py bunları yalnız --egitimli ile koşar.
Gömme (embedding) ve karar (decision) modelleri metin üretmediği için listeye girmez."""
import json, os, sys, time, urllib.request

KOK = os.path.dirname(os.path.abspath(__file__))
GO_URL = "https://opencode.ai/inference/go/v1/models"
GO_DOSYA = os.path.join(KOK, "go_modeller.json")


def go_indir():
    istek = urllib.request.Request(GO_URL, headers={"User-Agent": "model-sinavi/1.0"})
    with urllib.request.urlopen(istek, timeout=60) as y:
        return json.load(y)["data"]


def go_ozet(m):
    c = (m.get("cost") or {}).get("text") or {}
    g = m.get("go") or {}
    return {
        "ad": m.get("name"), "tur": m.get("type"),
        "girdi": (c.get("input") or {}).get("price"), "cikti": (c.get("output") or {}).get("price"),
        "onbellek_okuma": ((c.get("input") or {}).get("cache") or {}).get("read"),
        "aylik_go": (g.get("monthly_usage") or {}).get("go"),
        "egitim": bool(g.get("training")), "zdr": g.get("zdr"),
        "carpanlar": (m.get("cost") or {}).get("multipliers") or [],
        "arac": bool(((m.get("capabilities") or {}).get("tools") or {}).get("supported")),
        "efor": ((m.get("capabilities") or {}).get("reasoning") or {}).get("effort"),
        "baglam": (m.get("limit") or {}).get("context"), "api": m.get("recommended_api"),
    }


def pay_yuzdesi(o):
    """1M token (3:1 girdi:çıktı) aylık Go payının yüzde kaçı. Ücretsizse 0; sınırı bilinmeyen ücretliyse sonsuz."""
    fiyat = 0.75 * (o["girdi"] or 0) + 0.25 * (o["cikti"] or 0)
    if fiyat == 0:
        return 0.0
    return fiyat / o["aylik_go"] * 100 if o["aylik_go"] else float("inf")


def go_sirala(ozetler):
    sohbet = {k: v for k, v in ozetler.items() if v["tur"] == "chat" and v["arac"]}
    return sorted(sohbet, key=lambda k: (pay_yuzdesi(sohbet[k]), k))


def main():
    if len(sys.argv) < 2 or sys.argv[1] != "go":
        raise SystemExit(__doc__)
    ozetler = {m["id"]: go_ozet(m) for m in go_indir()}
    sira = go_sirala(ozetler)
    with open(GO_DOSYA, "w", encoding="utf-8") as f:
        json.dump({"zaman": time.strftime("%FT%T%z"), "kaynak": GO_URL, "sira": sira, "modeller": ozetler}, f,
                  ensure_ascii=False, indent=1)
    if "--spec" in sys.argv:
        for k in sira:
            if not ozetler[k]["egitim"]:
                print(f"oc:go/{k}")
        return
    print(f"{'sıra':>4}  {'model':28} {'girdi':>6} {'çıktı':>6} {'sınır$':>6} {'pay%/1M':>8}  not")
    for i, k in enumerate(sira, 1):
        o = ozetler[k]
        notlar = (["EĞİTİME VERİ (varsayılan dışarıda)"] if o["egitim"] else []) + \
                 (["fiyat çarpanı var"] if o["carpanlar"] else []) + (["ücretsiz"] if pay_yuzdesi(o) == 0 else [])
        print(f"{i:>4}  {k:28} {o['girdi'] or 0:>6} {o['cikti'] or 0:>6} {o['aylik_go'] or '-':>6} "
              f"{pay_yuzdesi(o):>8.3f}  {', '.join(notlar)}")
    print(f"\n{GO_DOSYA} yazıldı ({len(sira)} sohbet modeli, {sum(1 for k in sira if ozetler[k]['egitim'])} eğitimli)")


if __name__ == "__main__":
    main()
