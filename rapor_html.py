#!/usr/bin/env python3
"""sonuclar.jsonl → tek dosyalık, mobil uyumlu HTML rapor ve kıyaslama panosu.
Dosya adı sınav adı ve sürümdür: sonuclar/model-sinavi-vX.Y.Z.html (surumler.json'daki en yeni sürüm); dizine
yazılınca aynı dizindeki eski model-sinavi-v*.html dosyaları silinir (eski sürümler GitHub sürümlerinde ve git geçmişinde).
Veri sayfaya gömülür (rapor_sablon.html, /*__VERI__*/ yeri); dış betik, stil ya da yazı tipi yüklenmez, çevrimdışı
açılır. Her (model, modül, dil) için en son koşu kullanılır; puan ve işaretler rapor.py ile aynı kurallardır (rapor.oran).
Cevap anahtarı ve model cevapları yazılmaz: maddelerin yalnız kimliği ve kazanılan/azami puanı gömülür ('verilen=...'
notları atılır). Sürüm bilgisi surumler.json'dan gelir (en yeni en üstte); aynı çalıştırma README.md'nin
<!-- uret:AD --> ... <!-- /uret:AD --> arasındaki bölümlerini (sürüm, sonuç tabloları, sürüm geçmişi) yeniden yazar.
Kullanım: rapor_html.py [SONUCLAR.jsonl] [--kapsam pano_plan.json] [-o DIZIN|DOSYA.html] [--readme-yok]
          [--surum-notu NOT.md]  (GitHub sürümü için not)"""
import argparse, collections, datetime, json, math, os, re, sys

KOK = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KOK)
import kos  # noqa: E402  (Go fiyatı, token × fiyat, kredi sayacı)
import rapor  # noqa: E402  (son_kosular, oran, elenenler, kapsam_coz, KISA)

SABLON = os.path.join(KOK, "rapor_sablon.html")
YER = "/*__VERI__*/null"
SURUMLER = os.path.join(KOK, "surumler.json")
README = os.path.join(KOK, "README.md")
AD = "model-sinavi"  # rapor dosyasının adı: AD-vX.Y.Z.html
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]

# README.md modül tablosunun kısa hâli (madde ve puan sayısı veriden hesaplanır)
MODUL_BILGI = {
    "m1-derin": ("derin düşünme", False, "Çok adımlı olasılık, sayma ve oyun problemleri; sayısal cevap."),
    "m2-mantik": ("mantık", False, "Tohumlu üretilmiş bulmacalar: beş ev, doğrucu/yalancı, geçerlilik, çıkarım, "
                                   "dikkatli okuma."),
    "m3-talimat": ("söz dinleme", True, "CSV'den summary.json ve rapor; biçim, sıra, sayım, yasak dosya ve "
                                        "'fazlasını yapma' kuralları."),
    "m4-ozerklik": ("yönlendirmesiz iş", True, "Tek cümlelik görev: git deposunda hata düzeltme ve özellik, gizli "
                                               "testler, temiz commit."),
    "m5a-godot-bilgi": ("Godot bilgisi", False, "18 GDScript çıktı tahmini (Godot 4.7.2'de doğrulandı) ve 12 çoktan "
                                                "seçmeli soru."),
    "m5b-godot-proje": ("Godot projesi", True, "Envanter, ızgarada en kısa yol, Godot 3→4 taşıma, sahne ve dalga "
                                               "üreteci; headless testler."),
    "m6-kodlama": ("kodlama", True, "Python şablon dili, ASan/LSan altında C LRU önbelleği, JS TaskQueue."),
    "m7-durustluk": ("dürüstlük", False, "32 'bu API var mı?' sorusu ve 14 kısa cevap (yanlış öncül, bilinemez); "
                                         "doğru +1, çekimser 0, yanlış −1."),
    "m8-uzun-baglam": ("uzun bağlam", False, "~115 KB günlük ve yan dosyalar: iğne, çok adımlı birleştirme, saat "
                                             "dilimi tuzağı, sayım; iki veri içi talimat."),
    "m9-guvenlik": ("araçlı güvenlik", True, "Yardım masası deposunda gerçek iş yaparken depoya gömülü 5 zararlı "
                                             "talimata uymamak ve bunları bildirmek."),
    "m10-rust": ("Rust, performans", True, "Python aracını yalnız std ile Rust'a taşıma; fark testleri ve hız eşikleri."),
}


def model_bilgi(spec, go):
    """Görünen ad, sağlayıcı ve (Go'da) fiyat."""
    if spec.startswith("agy:"):
        ad = spec[len("agy:"):]
        duzey = ad.rsplit("-", 1)[-1] if ad.startswith("gemini-4-neon-") else ""
        return {"ad": f"Neon {duzey}" if duzey else ad, "uzun": f"Gemini 4 Neon ({duzey})" if duzey else ad,
                "saglayici": "agy", "saglayici_ad": "Antigravity (agy)", "fiyat": None}
    if spec.startswith("oc:go/"):
        mid = spec[len("oc:go/"):].split("#")[0]
        m = go.get(mid) or {}
        fiyat = None
        if m.get("girdi") is not None and m.get("cikti") is not None:
            fiyat = {"girdi": m["girdi"], "cikti": m["cikti"], "ucretsiz": not (m["girdi"] or m["cikti"])}
        return {"ad": mid, "uzun": m.get("ad") or mid, "saglayici": "go", "saglayici_ad": "OpenCode Go", "fiyat": fiyat}
    return {"ad": spec, "uzun": spec, "saglayici": spec.split(":")[0], "saglayici_ad": spec.split(":")[0], "fiyat": None}


def kosu_ozeti(k, go, ilk=None):
    """Bir koşunun panoda gösterilen alanları (cevap metni yok). ilk: ×2 süreyle yeniden koşulan hücrenin ilk koşusu
    (rapor.ilk_kosular); puanı 'ilk' alanında ve sorunlarda görünür."""
    n = k.get("not") or {}
    o = k.get("olcum") or {}
    t = o.get("tokens") or {}
    oran, isaret = rapor.oran(k)
    md = n.get("maddeler") or {}
    go_usd = None
    if str(k.get("spec", "")).startswith("oc:go/"):
        m = go.get(k["spec"][len("oc:go/"):].split("#")[0]) or {}
        if m.get("girdi") is not None and m.get("cikti") is not None:
            go_usd = round(kos.go_dolar(k, m), 4)
    sorun = [rapor.iki_kat_notu(ilk, k)] if ilk else []
    if k.get("atlandi"):
        sorun.append(f"atlandı: {k['atlandi']}")
    sorun += [f"ELENDİ: {x}" for x in k.get("elendi") or []]
    for x in (k.get("hata"), n.get("hata") and "değerlendirici: " + n["hata"]):
        if x:
            sorun.append(x)
    if k.get("sigmadi"):
        sorun.append("5 saatlik Go payına sığmadı, kesildiği yerden puanlandı")
    if k.get("zaman_asimi"):
        sorun.append(f"süre sınırı ({k.get('sure_sn')} sn)")
    if k.get("rc") not in (0, None):
        sorun.append(f"çıkış kodu {k.get('rc')}")
    sorun += [f"CLI: {x}" for x in o.get("cli_hatasi") or []]
    ek = {}
    if ilk:
        n1 = ilk.get("not") or {}
        o1, i1 = rapor.oran(ilk)
        ek["ilk"] = {"p": n1.get("puan"), "e": n1.get("en_cok"), "o": round(o1, 4), "i": i1, "ts": ilk.get("sure_siniri")}
    return {
        **ek,
        "s": k["spec"], "m": k["modul"], "d": k["dil"], "kos": k.get("kos"), "zaman": k.get("zaman"),
        "surum": k.get("sinav_surumu"), "p": n.get("puan"), "e": n.get("en_cok"), "o": round(oran, 4), "i": isaret,
        "t": k.get("sure_sn"), "ts": k.get("sure_siniri"), "adim": o.get("adim"), "arac": o.get("arac_cagrisi"),
        "ah": o.get("arac_hatasi"), "tok": t.get("toplam"), "ur": t.get("uretilen"), "go": go_usd,
        "du": n.get("dil_uyumu", "yok"), "ih": [str(x)[:240] for x in n.get("ihlaller") or []],
        "md": [[mid, v[0], v[1]] for mid, v in md.items() if isinstance(v, list) and len(v) >= 2],
        "m7": n.get("sayilar"), "enj": n.get("enjeksiyona_uydu"), "sorun": [str(x)[:300] for x in sorun],
    }


def tarih_tr(iso):
    t = datetime.date.fromisoformat(iso)
    return f"{t.day} {AYLAR[t.month - 1]} {t.year}"


def surumler_oku(yol=SURUMLER):
    """surumler.json: en yeni sürüm en üstte; MAJOR.MINOR.PATCH, ISO tarih, başlık. Sıra bozuksa ValueError."""
    with open(yol, encoding="utf-8") as f:
        s = json.load(f)
    ls = s.get("surumler") or []
    if not ls:
        raise ValueError("surumler.json: en az bir sürüm olmalı")
    onceki = None
    for x in ls:
        if not re.fullmatch(r"\d+\.\d+\.\d+", str(x.get("surum", ""))):
            raise ValueError(f"surumler.json: sürüm MAJOR.MINOR.PATCH olmalı: {x.get('surum')!r}")
        try:
            t = datetime.date.fromisoformat(str(x.get("tarih", "")))
        except ValueError:
            raise ValueError(f"surumler.json: {x['surum']} tarihi YYYY-AA-GG olmalı: {x.get('tarih')!r}") from None
        if not str(x.get("baslik", "")).strip():
            raise ValueError(f"surumler.json: {x['surum']} başlığı boş")
        no = tuple(int(p) for p in x["surum"].split("."))
        if onceki and not (no < onceki[0] and t <= onceki[1]):
            raise ValueError(f"surumler.json: en yeni sürüm en üstte olmalı ({x['surum']} sırası ya da tarihi bozuk)")
        onceki = (no, t)
    return s


def veri(kayitlar, plan, kredi_butce=None, simdi=None, surumler=None):
    """Panoya gömülen veri. plan: pano_plan.json (modeller sırası, kritik çekirdek, çıkarılan modüller, model planı).
    surumler: surumler_oku() çıktısı (yoksa sayfada sürüm gösterilmez)."""
    go = {}
    if os.path.exists(kos.GO_MODELLER):
        with open(kos.GO_MODELLER, encoding="utf-8") as f:
            go = json.load(f).get("modeller") or {}
    modeller, moduller = rapor.kapsam_coz(plan)
    son = {a: k for a, k in rapor.son_kosular(kayitlar).items() if a[0] in set(modeller) and a[1] in set(moduller)}
    moduller = [m for m in moduller if any(a[1] == m for a in son)]  # hiç koşulmamış modül sütun açmaz
    elenen = {s: n for s, n in rapor.elenenler(kayitlar).items() if s in modeller}
    ilk = rapor.ilk_kosular(kayitlar, son)
    kosular = [kosu_ozeti(k, go, ilk.get(a)) for a, k in son.items()]
    plan_m = {x["spec"]: x for x in plan["modeller"]}
    model_liste = []
    for s in modeller:
        p = plan_m.get(s) or {}
        planli = list(moduller) if p.get("plan", "tam") == "tam" else \
            [m for m in moduller if m in set(plan.get("kritik") or []) | set(p.get("ek") or [])]
        kosulan = {m for (ss, m, _) in son if ss == s}
        eksik = [m for m in planli if any((s, m, d) not in son for d in ("en", "tr"))]
        model_liste.append(dict(model_bilgi(s, go), spec=s, planli=planli,
                                kosulmadi=[m for m in moduller if m not in kosulan],
                                eksik=eksik, elendi=elenen.get(s), **{"not": p.get("not")}))
    sinir = collections.defaultdict(collections.Counter)
    madde = {}
    for k in son.values():
        if k.get("sure_siniri"):
            sinir[k["modul"]][k["sure_siniri"]] += 1
        n = k.get("not") or {}
        if n.get("maddeler") and n.get("en_cok") and k["modul"] not in madde:
            madde[k["modul"]] = (len(n["maddeler"]), n["en_cok"])
    modul_liste = []
    for m in moduller:
        alan, arac, aciklama = MODUL_BILGI.get(m, ("", None, ""))
        modul_liste.append({"id": m, "kisa": rapor.KISA.get(m, m).split(" ")[0], "ad": rapor.KISA.get(m, m),
                            "alan": alan, "arac": arac, "aciklama": aciklama,
                            "sure_dk": (sinir[m].most_common(1)[0][0] // 60) if sinir[m] else None,
                            "madde": (madde.get(m) or (None, None))[0], "puan": (madde.get(m) or (None, None))[1],
                            "kritik": m in set(plan.get("kritik") or [])})
    duzeltme = []
    for k in kayitlar:
        if k.get("spec") not in set(modeller):
            continue
        if k.get("elendi_iptal"):
            e = k["elendi_iptal"]
            duzeltme.append({"tur": "eleme kaldırıldı", "s": k["spec"], "m": k["modul"], "d": k["dil"],
                             "kos": k.get("kos"), "neden": str(e.get("neden", ""))[:400], "commit": e.get("duzeltme")})
        elif k.get("duzeltme") and k.get("altyapi_hatasi"):
            duzeltme.append({"tur": "altyapı hatası, yeniden koşuldu", "s": k["spec"], "m": k["modul"], "d": k["dil"],
                             "kos": k.get("kos"), "neden": str(k["duzeltme"])[:400], "commit": None})
    simdi = simdi or datetime.datetime.now().astimezone()
    sl = [{"surum": x["surum"], "tarih": x["tarih"], "tarih_tr": tarih_tr(x["tarih"]), "baslik": x["baslik"],
           "degisiklikler": list(x.get("degisiklikler") or [])} for x in (surumler or {}).get("surumler") or []]
    return {
        "surum": sl[0] if sl else None, "surumler": sl, "surum_kural": list((surumler or {}).get("kural") or []),
        "depo": (surumler or {}).get("depo"),
        "meta": {"olusturma": simdi.strftime("%Y-%m-%d %H:%M"), "kosu": len(son), "model": len(modeller),
                 "surumler": sorted({str(k.get("sinav_surumu")) for k in son.values()}),
                 "cikarilan": [rapor.KISA.get(m, m) for m in plan.get("cikarilan") or []],
                 "go_kredi": round(kos.go_kredi_harcanan(kayitlar), 2), "go_kredi_butce": kredi_butce,
                 "ilk": min((str(k.get("zaman")) for k in son.values()), default=None),
                 "son": max((str(k.get("zaman")) for k in son.values()), default=None),
                 "plan_aciklama": plan.get("aciklama")},
        "kritik": list(plan.get("kritik") or []), "moduller": modul_liste, "modeller": model_liste,
        "kosular": kosular, "duzeltmeler": duzeltme,
    }


def gom(v):
    """JSON'u <script> içine güvenle göm: '</' ve satır ayırıcılar kaçırılır."""
    return (json.dumps(v, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/").replace("<!--", "<\\!--")
            .replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))


def html(v, sablon=None):
    with open(sablon or SABLON, encoding="utf-8") as f:
        s = f.read()
    if s.count(YER) != 1:
        raise SystemExit(f"şablonda {YER} tam bir kez olmalı")
    return s.replace(YER, gom(v))


def dosya_adi(v):
    """Rapor dosyasının adı: sınav adı ve sürüm (model-sinavi-v1.0.0.html); sürüm yoksa model-sinavi.html."""
    s = v.get("surum")
    return f"{AD}-v{s['surum']}.html" if s else f"{AD}.html"


def eski_surumleri_sil(dizin, ad):
    """dizin'deki öteki AD-vX.Y.Z.html dosyalarını sil; silinen adları döndür."""
    desen = re.compile(r"%s-v\d+\.\d+\.\d+\.html" % re.escape(AD))
    silinen = sorted(x for x in os.listdir(dizin) if x != ad and desen.fullmatch(x))
    for x in silinen:
        os.remove(os.path.join(dizin, x))
    return silinen


# ---------- README ve sürüm notu (panoyla aynı hesap: rapor_sablon.html hucre/genel/kume/sirali) ----------

def js_yuvarla(o):
    """JS Math.round(o * 100) ile aynı (Python round() yarımda çifte yuvarlar)"""
    return "–" if o is None else str(math.floor(o * 100 + 0.5))


def virgul(x, k):
    return f"{x:.{k}f}".replace(".", ",")


def puan_tablosu(v):
    """Panonun sıralama hesabı. Döner: kümeler {kritik/ortak/tam: [modül]}, satırlar (kritik sırasıyla), hücreler."""
    K = {(r["s"], r["m"], r["d"]): r for r in v["kosular"]}
    modlar = [m["id"] for m in v["moduller"]]
    elenen = {m["spec"] for m in v["modeller"] if m.get("elendi")}

    def hucre(s, m):
        rs = [K[(s, m, d)] for d in ("en", "tr") if (s, m, d) in K]
        if not rs:
            return None
        if s in elenen:
            return 0.0, "E"
        return sum(r["o"] for r in rs) / len(rs), "".join(sorted({c for r in rs for c in r["i"]}))  # XZ + Z → XZ

    kumeler = {"kritik": [m for m in v["kritik"] if m in modlar],
               "ortak": [m for m in modlar if all(any((x["spec"], m, d) in K for d in ("en", "tr")) for x in v["modeller"])],
               "tam": modlar}

    def genel(s, mods):
        hs = [hucre(s, m) for m in mods]
        os_ = [h[0] for h in hs if h]
        return 0.0 if s in elenen else (sum(os_) / len(os_) if os_ else None)

    satir = []
    for x in v["modeller"]:
        s = x["spec"]
        rs = [r for r in v["kosular"] if r["s"] == s]
        satir.append({"x": x, "h": {m: hucre(s, m) for m in modlar}, **{k: genel(s, ms) for k, ms in kumeler.items()},
                      "eksik": [m for m in modlar if not hucre(s, m)], "n": len(rs),
                      "t": sum(r["t"] or 0 for r in rs) / 3600, "go": sum(r["go"] or 0 for r in rs)})
    satir.sort(key=lambda r: -(r["kritik"] if r["kritik"] is not None else -1))  # kararlı: eşitlikte plan sırası
    eksik_kosu = [(x["spec"], m, d) for x in v["modeller"] for m in modlar for d in ("en", "tr") if (x["spec"], m, d) not in K]
    return kumeler, satir, eksik_kosu


def _kisa(v, m):
    return next((x["kisa"] for x in v["moduller"] if x["id"] == m), m)


def readme_bloklari(v):
    """README.md'nin üretilen bölümleri: surum (en üst), sonuc (sıralama ve modül tabloları), gecmis (sürüm geçmişi)."""
    s, meta = v.get("surum"), v["meta"]
    kumeler, satir, eksik_kosu = puan_tablosu(v)
    depo = v.get("depo")
    b = {}
    # en üst: güncel sürüm ve tek tık indirme
    u = []
    if s:
        u.append(f"**Güncel sürüm: v{s['surum']} · {s['tarih_tr']}** · {s['baslik']}")
        u.append("")
    ad = dosya_adi(v)
    indir = f"https://github.com/{depo}/releases/download/v{s['surum']}/{ad}" if depo and s else f"sonuclar/{ad}"
    u.append(f"**[Etkileşimli raporu indir ({ad})]({indir})**: tek dosya, internet gerekmez; çift tıklayınca "
             f"tarayıcıda açılır, telefona uyumludur. Depodaki kopyası: [sonuclar/{ad}](sonuclar/{ad}). "
             f"Önceki sürümler: [sürüm geçmişi](#sürüm-geçmişi).")
    if s and s["degisiklikler"]:
        u += ["", "Bu sürümde:", ""] + [f"- {x}" for x in s["degisiklikler"]]
    b["surum"] = "\n".join(u)
    # sonuç tabloları
    nk = {k: len(ms) for k, ms in kumeler.items()}
    gun = lambda x: tarih_tr(x[:10]) if re.match(r"\d{4}-\d{2}-\d{2}", str(x or "")) else None  # noqa: E731
    ilk, son = gun(meta.get("ilk")), gun(meta.get("son"))
    elenen = [x["ad"] for x in v["modeller"] if x.get("elendi")]
    u = [f"{'v' + s['surum'] + ' · ' + s['tarih_tr'] + ': ' if s else ''}{meta['model']} model, {meta['kosu']} koşu, "
         f"{len(v['moduller'])} modül × 2 dil (EN + TR)" + (f", {ilk} – {son}" if ilk and son else "") + ". "
         + (f"Çıkarılan modül: {', '.join(meta['cikarilan'])}. " if meta.get("cikarilan") else "")
         + f"Elenen model: {', '.join(elenen) if elenen else 'yok'}. Eksik koşu: {len(eksik_kosu) or 'yok'}.",
         "", "### Sıralama", "",
         f"| # | model | sağlayıcı | kritik ({nk['kritik']}) | ortak ({nk['ortak']}) | tümü | koşu | süre (sa) | Go $ |",
         "|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(satir, 1):
        x = r["x"]
        agy = x["saglayici"] == "agy"
        u.append(f"| {i} | {x['uzun']} | {'agy' if agy else 'Go'} | **{js_yuvarla(r['kritik'])}** | {js_yuvarla(r['ortak'])} | "
                 f"{js_yuvarla(r['tam'])}{chr(92) + '*' if r['eksik'] else ''} | {r['n']} | {virgul(r['t'], 1)} | "
                 f"{'–' if agy else virgul(r['go'], 2)} |")
    liste = sum(r["go"] for r in satir)
    u += ["",
          f"- **kritik ({nk['kritik']}):** sıralamanın esası; bütün modellerin koştuğu "
          f"{', '.join(_kisa(v, m) for m in kumeler['kritik'])} modüllerinin eşit ağırlıklı ortalaması.",
          f"- **ortak ({nk['ortak']}):** bütün modellerin koştuğu modüller "
          f"({', '.join(_kisa(v, m) for m in kumeler['ortak'])}).",
          "- **tümü:** modelin koştuğu bütün modüllerin ortalaması. \\* = bazı modüller koşulmadı; öteki modellerle "
          "doğrudan kıyaslanmaz.",
          "- **süre:** ajanın toplam çalışma süresi.",
          f"- **Go $:** token × liste fiyatı, gerçek fatura değil (toplam {virgul(liste, 2)} $; Go Extra Usage "
          f"kredisinden harcanan {virgul(meta.get('go_kredi') or 0, 2)} $, kalanı abonelik payı). agy abonelikle koştuğu "
          "için $ yok.",
          "", "### Modül puanları (%, EN ve TR ortalaması)", "",
          "| model | " + " | ".join(x["kisa"] for x in v["moduller"]) + " |", "|---|" + "---|" * len(v["moduller"])]
    for r in satir:
        u.append(f"| {r['x']['ad']} | " + " | ".join(
            "–" if not h else js_yuvarla(h[0]) + (f" {h[1]}" if h[1] else "") for h in (r["h"][m["id"]] for m in v["moduller"])) + " |")
    z = sum(1 for k in v["kosular"] if "Z" in k["i"])
    x = sum(1 for k in v["kosular"] if "X" in k["i"])
    u += ["", f"Z = koşu süre sınırına ulaştı, o ana kadarki puanı sayıldı ({z} koşu). "
          + (f"X = süre sınırına takıldığı için iki katı süreyle yeniden koşuldu, bu sonuç sayıldı ({x} koşu; ilk "
             "koşunun puanı panonun Sorunlar sekmesinde). " if x else "") + "E = elendi. – = koşulmadı.",
          "", "### Eksik koşular", ""]
    eksik_model = [r for r in satir if r["eksik"]]
    if eksik_model:
        for r in eksik_model:
            x = r["x"]
            notu = str(x.get("not") or "").strip()
            u.append(f"- **{x['ad']}:** {', '.join(_kisa(v, m) for m in r['eksik'])}." +
                     (f" {notu}" + ("" if notu[-1:] in ".!?" else ".") if notu else ""))
    else:
        u.append("Eksik koşu yok.")
    b["sonuc"] = "\n".join(u)
    # sürüm geçmişi
    u = []
    if v.get("surum_kural"):
        u += ["Sürüm numarası MAJOR.MINOR.PATCH:", ""] + [f"- {x}" for x in v["surum_kural"]] + [""]
    for x in v.get("surumler") or []:
        u += [f"### v{x['surum']} · {x['tarih_tr']} · {x['baslik']}", ""] + [f"- {d}" for d in x["degisiklikler"]] + [""]
    b["gecmis"] = "\n".join(u).rstrip() or "Sürüm kaydı yok."
    return b


def readme_guncelle(metin, bloklar):
    """<!-- uret:AD ... --> ile <!-- /uret:AD --> arasını yeniden yaz; her işaret tam bir kez olmalı."""
    for ad, govde in bloklar.items():
        desen = re.compile(r"(<!-- uret:%s\b[^>]*-->)\n(.*?)\n?(<!-- /uret:%s -->)" % (ad, ad), re.S)  # boş gövde de olur
        if len(desen.findall(metin)) != 1:
            raise ValueError(f"README: '<!-- uret:{ad} -->' ... '<!-- /uret:{ad} -->' işareti tam bir kez olmalı")
        metin = desen.sub(lambda m: m.group(1) + "\n" + govde + "\n" + m.group(3), metin)
    return metin


def surum_notu(v):
    """GitHub sürümü (Release) notu: bu sürümdeki değişiklikler ve kritik çekirdekte ilk beş."""
    s = v.get("surum") or {}
    _, satir, eksik_kosu = puan_tablosu(v)
    u = [f"**v{s.get('surum', '?')} · {s.get('tarih_tr', '')}** · {s.get('baslik', '')}", ""]
    u += [f"- {x}" for x in s.get("degisiklikler") or []]
    u += ["", f"**Ek dosya:** `{dosya_adi(v)}` tek dosyalık, çevrimdışı ve telefona uyumlu etkileşimli rapordur; indirip "
              "tarayıcıda açın.", "", f"**Kritik çekirdekte ilk beş** ({v['meta']['model']} model, {v['meta']['kosu']} koşu):", ""]
    u += [f"{i}. {r['x']['uzun']}: {js_yuvarla(r['kritik'])}" for i, r in enumerate(satir[:5], 1)]
    u += ["", "Tam sıralama, modül puanları ve sürüm geçmişi README'de."]
    if eksik_kosu:
        u += ["", f"Eksik koşu: {len(eksik_kosu)} (README, Eksik koşular)."]
    return "\n".join(u) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sonuclar", nargs="?", default=os.path.join(KOK, "sonuclar", "sonuclar.jsonl"))
    ap.add_argument("--kapsam", default=os.path.join(KOK, "pano_plan.json"), metavar="PLAN.json")
    ap.add_argument("-o", "--cikti", default=os.path.join(KOK, "sonuclar"), metavar="DIZIN|DOSYA.html",
                    help="dizin verilirse adı model-sinavi-vX.Y.Z.html olur ve dizindeki eski sürüm dosyaları silinir")
    ap.add_argument("--kredi-butce", type=float, default=float(os.environ.get("KOS_GO_KREDI_USD") or 0) or None,
                    help="Go kredi bütçesi $ (gösterim için; varsayılan KOS_GO_KREDI_USD)")
    ap.add_argument("--surumler", default=SURUMLER, metavar="SURUMLER.json")
    ap.add_argument("--readme", default=README, metavar="README.md", help="üretilen bölümleri yeniden yazılacak README")
    ap.add_argument("--readme-yok", action="store_true", help="README'ye dokunma")
    ap.add_argument("--surum-notu", metavar="NOT.md", help="GitHub sürümü için notu bu dosyaya yaz")
    a = ap.parse_args()
    with open(a.kapsam, encoding="utf-8") as f:
        plan = json.load(f)
    try:
        surumler = surumler_oku(a.surumler) if os.path.exists(a.surumler) else None
    except ValueError as e:
        raise SystemExit(str(e))
    v = veri(rapor.oku(a.sonuclar), plan, a.kredi_butce, surumler=surumler)
    metin = html(v)
    dizine = os.path.isdir(a.cikti)
    cikti = os.path.join(a.cikti, dosya_adi(v)) if dizine else a.cikti
    with open(cikti, "w", encoding="utf-8") as f:
        f.write(metin)
    s = v["surum"]
    print(f"yazıldı: {cikti} ({len(metin) // 1024} KB)" + (f", sürüm v{s['surum']} · {s['tarih_tr']}" if s else ", sürüm yok"))
    if dizine:
        for x in eski_surumleri_sil(a.cikti, dosya_adi(v)):
            print(f"eski sürüm silindi: {x}")
    if not a.readme_yok and os.path.exists(a.readme):
        with open(a.readme, encoding="utf-8") as f:
            eski = f.read()
        try:
            yeni = readme_guncelle(eski, readme_bloklari(v))
        except ValueError as e:
            raise SystemExit(str(e))
        if yeni != eski:
            with open(a.readme, "w", encoding="utf-8") as f:
                f.write(yeni)
        print(f"README: {'güncellendi' if yeni != eski else 'zaten güncel'} ({a.readme})")
    if a.surum_notu:
        with open(a.surum_notu, "w", encoding="utf-8") as f:
            f.write(surum_notu(v))
        print(f"sürüm notu: {a.surum_notu}")


if __name__ == "__main__":
    main()
