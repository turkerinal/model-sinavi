#!/usr/bin/env python3
"""Sınavın canlı panosu: yerel web sayfası, yalnız 127.0.0.1. Kullanım: pano.py [--port 8787] → http://127.0.0.1:8787
Yalnız okur (sonuclar.jsonl, sonuclar/ham/kos-*.log ve ham koşu dosyaları, ps, Go /usage, agy günlük sayacı, kayıtlardaki agy /usage okumaları); koşulara
ve kilitlere dokunmaz. Puanlar rapor.py kurallarıyla (en son koşu, rapor.oran), ilerleme kos.kosu_tamam ile sayılır.
Kapsam ve plan: pano_plan.json. Go payı en çok dakikada bir okunur. Sayfa 15 saniyede bir yenilenir."""
import argparse, datetime, json, os, re, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KOK = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KOK)
import kos, rapor  # noqa: E402

PLAN = os.path.join(KOK, "pano_plan.json")
NEON_SH = os.path.join(KOK, "zincirler", "neon.sh")
DILLER = ("en", "tr")
GO_ARA = 60  # sn: Go payı en çok bu sıklıkla okunur

IZOLE = re.compile(r"^\s*(\d+)\s+(?:\S*/)?bash\s+(\S*/izole)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\d+)\s")
SERIT_GO = re.compile(r"^\s*\d+\s+(?:\S*/)?bash\s+\S*zincirler/go\.sh\s+(\S+)(.*)$")
SERIT_NEON = re.compile(r"^\s*\d+\s+(?:\S*/)?bash\s+\S*zincirler/neon\.sh\s*$")


def plan_oku(yol=PLAN, hepsi=None):
    """pano_plan.json → {"modeller": [(spec, [modül...])], "kritik": [...], "cikarilan": [...]} (doğal modül sırası).
    plan "tam" = çıkarılanlar dışında bütün modüller; "kritik" = kritik çekirdek, varsa "ek" modüllerle (çıkarılan hariç)."""
    hepsi = hepsi if hepsi is not None else kos.moduller("hepsi")
    with open(yol, encoding="utf-8") as f:
        p = json.load(f)
    cik = set(p.get("cikarilan") or [])
    kritik = [m for m in hepsi if m in set(p.get("kritik") or [])]

    def secim(x):
        if x["plan"] == "tam":
            return [m for m in hepsi if m not in cik]
        ek = set(x.get("ek") or [])
        return [m for m in hepsi if (m in kritik or m in ek) and m not in cik]
    modeller = [(x["spec"], secim(x)) for x in p["modeller"]]
    return {"modeller": modeller, "kritik": kritik, "cikarilan": [m for m in hepsi if m in cik]}


def adim_say(yol):
    """Sürmekte olan oc koşusunun biten adım sayısı (ham akıştaki step_finish olayları)."""
    try:
        with open(yol, "rb") as f:
            return f.read().count(b'"step_finish"')
    except OSError:
        return None


def kosanlar(ps_metni, hepsi=None, ham=None):
    """ps -eo etimes=,args= çıktısından sürmekte olan koşular (izole süreçleri; systemd-run sarmalayıcısı sayılmaz)."""
    hepsi = hepsi or kos.moduller("hepsi")
    on = {m.split("-")[0]: m for m in hepsi}
    ham = ham or kos.HAM
    sonuc, gorulen = [], set()
    for ln in ps_metni.splitlines():
        m = IZOLE.match(ln)
        if not m or m.group(3) in gorulen:
            continue
        gorulen.add(m.group(3))
        kid = os.path.basename(m.group(3).rstrip("/"))
        parca = kid.rsplit("-", 2)
        if len(parca) != 3:
            continue
        spec = f"{m.group(4)}:{m.group(5)}"
        sonuc.append({"kos": kid, "spec": spec, "modul": on.get(parca[1], parca[1]), "dil": parca[2],
                      "gecen": int(m.group(1)), "sinir": int(m.group(6)),
                      "adim": adim_say(os.path.join(ham, kid + ".jsonl")) if spec.startswith("oc:") else None})
    return sonuc


def kuyruk(yol, n=3):
    """Günlüğün son n dolu satırı (boşluklar kırpılmış)."""
    try:
        with open(yol, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 8192))
            satirlar = f.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return []
    return [s.strip()[:220] for s in satirlar if s.strip()][-n:]


def neon_oku(yol=NEON_SH):
    try:
        with open(yol, encoding="utf-8") as f:
            m = re.search(r"^M=\(([^)]*)\)", f.read(), re.M)
        return m.group(1).split() if m else []
    except OSError:
        return []


def seritler(ps_metni, ham=None, neon_modelleri=None):
    """Çalışan şeritler: doğrudan bash ile çalışan zincirler/go.sh AD ... ve zincirler/neon.sh."""
    ham = ham or kos.HAM
    sonuc = []
    for ln in ps_metni.splitlines():
        m = SERIT_GO.match(ln)
        if m:
            sonuc.append({"ad": m.group(1), "modeller": [a for a in m.group(2).split() if ":" in a],
                          "son": kuyruk(os.path.join(ham, f"kos-go-{m.group(1)}.log"))})
        elif SERIT_NEON.match(ln):
            sonuc.append({"ad": "neon", "modeller": neon_modelleri if neon_modelleri is not None else neon_oku(),
                          "son": kuyruk(os.path.join(ham, "kos-agy-neon.log"))})
    return sonuc


def modeller(kayitlar, plan, kosan, seritler, hepsi=None):
    """Model satırları: her (modül, dil) hücresi, ilerleme, kritik ortalama, durum."""
    hepsi = hepsi or kos.moduller("hepsi")
    son = rapor.son_kosular(kayitlar, yarim=True)  # yarım kalan (pay) kayıt da 'eksik' görünsün
    elen = rapor.elenenler(kayitlar)
    tamam = {(x["spec"], x["modul"], x["dil"]) for x in kayitlar if kos.kosu_tamam(x)}
    kosuyor = {(x["spec"], x["modul"], x["dil"]) for x in kosan}
    seritte = {s for x in seritler for s in x["modeller"]}
    kritik = set(plan["kritik"])
    satirlar = []
    for spec, mods in plan["modeller"]:
        hucre, kritik_oran = {}, []
        for m in hepsi:
            for d in DILLER:
                key, k = (spec, m, d), son.get((spec, m, d))
                c = {"planli": m in mods}
                if k is not None:
                    o, i = (0.0, "E") if spec in elen else rapor.oran(k)
                    n = k.get("not") or {}
                    c.update(oran=round(o, 4), isaret=i, puan=n.get("puan"), en_cok=n.get("en_cok"),
                             sure=k.get("sure_sn"), token=((k.get("olcum") or {}).get("tokens") or {}).get("toplam"),
                             zaman=str(k.get("zaman") or "")[:16].replace("T", " "),
                             neden=str(k.get("atlandi") or k.get("hata") or "")[:200] or None)
                if key in kosuyor:
                    c["durum"] = "kosuyor"
                elif key in tamam:
                    c["durum"] = "tamam"
                    if m in kritik:
                        kritik_oran.append(c["oran"])
                elif k is not None:
                    c["durum"] = "eksik"
                else:
                    c["durum"] = "bekliyor" if m in mods else "yok"
                hucre[f"{m}|{d}"] = c
        n_tamam = sum(1 for m in mods for d in DILLER if (spec, m, d) in tamam)
        n_plan = len(mods) * len(DILLER)
        if spec in elen:
            durum = "elendi"
        elif any(x["spec"] == spec for x in kosan):
            durum = "kosuyor"
        elif n_tamam >= n_plan:
            durum = "bitti"
        elif spec in seritte:
            durum = "seritte"
        else:
            durum = "sirada"
        satirlar.append({"spec": spec, "hucreler": hucre, "tamam": n_tamam, "plan": n_plan, "durum": durum,
                         "elendi": elen.get(spec),
                         "kritik_ort": (sum(kritik_oran) / len(kritik_oran)) if kritik_oran else None,
                         "kritik_n": len(kritik_oran), "kritik_plan": len(kritik) * len(DILLER)})
    return satirlar


def zaman_coz(s):
    """Kayıt zamanı ("2026-12-01T10:59:00+0300") → epoch sn; çözülemezse None."""
    try:
        return datetime.datetime.strptime(str(s)[:24], "%Y-%m-%dT%H:%M:%S%z").timestamp()
    except ValueError:
        return None


def uc_adi(spec):
    return "agy" if spec.startswith("agy:") else "Go" if spec.startswith("oc:go/") else spec.split(":")[0]


def toplam(satirlar, kayitlar, simdi=None):
    """Toplam ilerleme: plandaki koşular (tamam, koşuyor, eksik, kalan = plan − tamam), uç başına ilerleme ve son bir
    saatte biten (tamamlanmış, plandaki) koşu sayısı."""
    simdi = time.time() if simdi is None else simdi
    t = {"plan": 0, "tamam": 0, "kosuyor": 0, "eksik": 0}
    uclar = {}
    for s in satirlar:
        t["plan"] += s["plan"]
        t["tamam"] += s["tamam"]
        for c in s["hucreler"].values():
            if c["planli"] and c["durum"] in ("kosuyor", "eksik"):
                t[c["durum"]] += 1
        u = uclar.setdefault(uc_adi(s["spec"]), {"ad": uc_adi(s["spec"]), "tamam": 0, "plan": 0})
        u["tamam"] += s["tamam"]
        u["plan"] += s["plan"]
    planli = {(s["spec"], h) for s in satirlar for h, c in s["hucreler"].items() if c["planli"]}
    son_saat = 0
    for k in kayitlar:
        z = zaman_coz(k.get("zaman"))
        if (z is not None and 0 <= simdi - z <= 3600 and kos.kosu_tamam(k)
                and (k.get("spec"), f'{k.get("modul")}|{k.get("dil")}') in planli):
            son_saat += 1
    t.update(kalan=t["plan"] - t["tamam"], model=len(satirlar),
             model_bitti=sum(1 for s in satirlar if s["durum"] == "bitti"), uclar=list(uclar.values()), son_saat=son_saat)
    return t


def son_biten(kayitlar, kapsam, n=14):
    ks = sorted((k for k in kayitlar if k.get("kos") and k.get("spec") in kapsam), key=lambda k: k.get("zaman") or "")
    sonuc = []
    for k in reversed(ks[-n:]):
        o, i = rapor.oran(k)
        nt = k.get("not") or {}
        z = str(k.get("zaman") or "")
        sonuc.append({"gun": z[:10], "saat": z[11:16], "spec": k["spec"], "modul": k["modul"], "dil": k["dil"],
                      "oran": round(o, 4), "isaret": i, "puan": nt.get("puan"), "en_cok": nt.get("en_cok"),
                      "sure": k.get("sure_sn"), "token": ((k.get("olcum") or {}).get("tokens") or {}).get("toplam"),
                      "tamam": kos.kosu_tamam(k)})
    return sonuc


_go = {"veri": None, "zaman": 0.0, "okunuyor": False}
_go_kilit = threading.Lock()


def _go_yenile():
    v = kos.go_kota()
    with _go_kilit:
        _go.update(veri=v, zaman=time.time(), okunuyor=False)


def go_oku():
    """Go payı (önbellekli): ilk okuma beklenir, sonrakiler arka planda tazelenir."""
    if _go["veri"] is None:
        _go_yenile()
    with _go_kilit:
        if time.time() - _go["zaman"] > GO_ARA and not _go["okunuyor"]:
            _go["okunuyor"] = True
            threading.Thread(target=_go_yenile, daemon=True).start()
        return {"pay": _go["veri"], "okundu": time.strftime("%H:%M:%S", time.localtime(_go["zaman"]))}


AGY_PENCERE = (("bes_saat", "Gemini Models|Five Hour Limit Remaining"), ("haftalik", "Gemini Models|Weekly Limit Remaining"))


def agy_pay(kayitlar):
    """agy Gemini payı (gerçek sınırlar 5 saatlik ve haftalık; kullanıcı 2026-12-01): en son agy kaydındaki /usage okuması
    (kos modelin başında ve sonunda okur; pano agy'yi çağırmaz, çağrı sayılır ve agy kilidi ister). agy kalan yüzdeyi
    verir; pano kullanılanı gösterir (%0 boş, %100 dolu). Okuma yoksa None."""
    for k in reversed(kayitlar):
        if not str(k.get("spec", "")).startswith("agy:"):
            continue
        q = k.get("kota") or {}
        for an in ("sonra", "once"):
            x = q.get(an)
            if not isinstance(x, dict):
                continue
            p = {ad: {"yuzde": 100 - v[0], "sifirlanma": v[1]} for ad, anahtar in AGY_PENCERE
                 for v in [x.get(anahtar)] if isinstance(v, list) and len(v) == 2 and isinstance(v[0], int)}
            if p:
                p["zaman"] = k.get("zaman")
                return p
    return None


def durum_topla():
    ps = subprocess.run(["ps", "-ww", "-eo", "etimes=,args="], capture_output=True, text=True, timeout=10).stdout
    hepsi = kos.moduller("hepsi")
    plan = plan_oku(hepsi=hepsi)
    ks = kos.sonuc_kayitlari()
    kosan = kosanlar(ps, hepsi)
    ser = seritler(ps)
    satir = modeller(ks, plan, kosan, ser, hepsi)
    kapsam = {s for s, _ in plan["modeller"]}
    return {"zaman": time.strftime("%H:%M:%S"),
            "moduller": [{"ad": m, "on": m.split("-")[0].upper().replace("A", "a").replace("B", "b"),
                          "kisa": rapor.KISA.get(m, m), "kritik": m in plan["kritik"],
                          "cikarilan": m in plan["cikarilan"]} for m in hepsi],
            "modeller": satir, "toplam": toplam(satir, ks), "kosan": kosan, "seritler": ser,
            "son": son_biten(ks, kapsam), "go": go_oku(),
            "agy": {"bugun": kos.agy_bugun_sayisi(), "bekleme": kos.agy_bekleme(), "pay": agy_pay(ks)}}


def sunucu(port, durum=durum_topla, adres="127.0.0.1"):
    """Yalnız GET / (sayfa) ve /api/durum (JSON). Host başlığı yerel değilse 403 (DNS yeniden bağlama koruması)."""
    class Isleyici(BaseHTTPRequestHandler):
        def do_GET(self):
            host = (self.headers.get("Host") or "").rsplit(":", 1)[0]
            if host not in ("127.0.0.1", "localhost"):
                self.send_error(403)
                return
            yol = self.path.split("?", 1)[0]
            if yol == "/":
                govde, tur = SAYFA.encode("utf-8"), "text/html; charset=utf-8"
            elif yol == "/api/durum":
                try:
                    govde = json.dumps(durum(), ensure_ascii=False).encode("utf-8")
                except Exception as e:  # pano çökmesin; hata sayfada görünür
                    govde = json.dumps({"hata": f"{type(e).__name__}: {e}"[:300]}, ensure_ascii=False).encode("utf-8")
                tur = "application/json; charset=utf-8"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", tur)
            self.send_header("Content-Length", str(len(govde)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(govde)

        def log_message(self, *a):
            pass

    return ThreadingHTTPServer((adres, port), Isleyici)


SAYFA = r"""<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Model sınavı · canlı pano</title>
<style>
:root{--tq:#14b8a6;--tq2:#0d9488;--bg:#f4f8f8;--kart:#fff;--yazi:#0f1f22;--soluk:#5d7073;--cizgi:#dbe5e6;--bos:#eef3f3;
--uyari:#d97706;--hata:#dc2626;--mavi:#2563eb}
@media (prefers-color-scheme:dark){:root{--bg:#0c1416;--kart:#132024;--yazi:#e3eeee;--soluk:#8fa5a8;--cizgi:#23363a;--bos:#1a2a2e}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--yazi);font:14px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif}
header{display:flex;flex-wrap:wrap;align-items:baseline;gap:.5rem 1.2rem;padding:1rem 1.4rem;border-bottom:3px solid var(--tq)}
h1{margin:0;font-size:1.35rem}h1 b{color:var(--tq2)}h2{font-size:1.05rem;margin:1.4rem 0 .6rem}
#guncel{color:var(--soluk);font-size:.85rem}#hata{color:var(--hata);font-weight:600}
main{padding:0 1.4rem 2rem;max-width:1500px}
.kartlar{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:.7rem;margin-top:1rem}
.kart{background:var(--kart);border:1px solid var(--cizgi);border-radius:10px;padding:.7rem .85rem}
.kart .bas{color:var(--soluk);font-size:.8rem}.kart .deger{font-size:1.45rem;font-weight:650;font-variant-numeric:tabular-nums}
.kart .alt{color:var(--soluk);font-size:.78rem}
.cubuk{height:7px;border-radius:4px;background:var(--bos);overflow:hidden;margin:.35rem 0}
.cubuk>i{display:block;height:100%;background:var(--tq)}.cubuk.sicak>i{background:var(--uyari)}.cubuk.dolu>i{background:var(--hata)}
.kaydir{overflow-x:auto;background:var(--kart);border:1px solid var(--cizgi);border-radius:10px}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{padding:.38rem .5rem;text-align:left;border-bottom:1px solid var(--cizgi);white-space:nowrap}
th{font-size:.78rem;color:var(--soluk);font-weight:600}
#tablo th.mod{text-align:center;padding:.3rem .15rem}#tablo th.mod.kritik{color:var(--tq2);box-shadow:inset 0 -3px var(--tq)}
#tablo th.mod.cik{opacity:.45;text-decoration:line-through}
#tablo td.h{padding:2px 1px;text-align:center}
.c{display:inline-block;width:34px;height:24px;line-height:24px;border-radius:5px;font-size:.74rem;font-weight:600;color:#fff;position:relative}
.c.bekliyor{background:transparent;border:1.5px dashed var(--cizgi);color:var(--soluk);line-height:21px}
.c.yok{background:transparent}.c.soluk{opacity:.33}
.c.eksik{background:repeating-linear-gradient(45deg,var(--uyari),var(--uyari) 4px,#f59e0b 4px,#f59e0b 8px)}
.c.kosuyor{background:transparent;border:2px solid var(--tq);color:var(--tq2);line-height:20px;animation:nabiz 1.6s infinite}
.c sup{position:absolute;top:-5px;right:-3px;font-size:.6rem;background:var(--yazi);color:var(--kart);border-radius:3px;padding:0 2px;line-height:1.3}
@keyframes nabiz{50%{box-shadow:0 0 0 4px rgba(20,184,166,.25)}}
.rozet{display:inline-block;padding:.08rem .5rem;border-radius:999px;font-size:.75rem;font-weight:600;background:var(--bos);color:var(--soluk)}
.rozet.bitti{background:rgba(20,184,166,.16);color:var(--tq2)}.rozet.kosuyor{background:var(--tq);color:#fff}
.rozet.seritte{background:rgba(37,99,235,.13);color:var(--mavi)}.rozet.elendi{background:rgba(220,38,38,.14);color:var(--hata)}
.uc{font-size:.68rem;color:var(--soluk);margin-left:.3rem;border:1px solid var(--cizgi);border-radius:4px;padding:0 3px}
.ilerleme{min-width:110px}.ilerleme .cubuk{margin:.15rem 0 0}
.lejant{color:var(--soluk);font-size:.8rem;margin:.5rem 0 0;display:flex;flex-wrap:wrap;gap:.3rem 1rem;align-items:center}
.lejant .c{width:22px;height:16px;line-height:16px;font-size:.6rem;vertical-align:middle}
.seritler{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:.7rem}
.serit .son{font-family:ui-monospace,monospace;font-size:.75rem;color:var(--soluk);white-space:pre-wrap;word-break:break-word;margin-top:.35rem}
.bos{color:var(--soluk);padding:.6rem 0}
.toplam{background:var(--kart);border:1px solid var(--cizgi);border-left:5px solid var(--tq);border-radius:12px;padding:.9rem 1.1rem;margin-top:1rem}
.toplam .ust{display:flex;flex-wrap:wrap;align-items:baseline;gap:.3rem 1.1rem}
.toplam .bas{font-weight:650}.toplam .buyuk{font-size:2.3rem;font-weight:750;color:var(--tq2);font-variant-numeric:tabular-nums;line-height:1}
.yigin{display:flex;height:18px;border-radius:9px;overflow:hidden;background:var(--bos);margin:.7rem 0 .55rem}
.yigin i{display:block;height:100%}.yigin i.t,.nokta.t{background:var(--tq)}
.yigin i.k,.nokta.k{background:repeating-linear-gradient(45deg,var(--tq) 0 5px,#99f6e4 5px 10px)}
.yigin i.e,.nokta.e{background:var(--uyari)}.nokta.b{background:var(--bos);border:1px solid var(--cizgi)}
.nokta{display:inline-block;width:.7rem;height:.7rem;border-radius:3px;vertical-align:-1px;margin-right:.3rem}
.toplam .bilgi{display:flex;flex-wrap:wrap;gap:.3rem 1.3rem;color:var(--soluk);font-size:.85rem}
.toplam .bilgi b{color:var(--yazi);font-variant-numeric:tabular-nums}
.uclar{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:.3rem 1.4rem;margin-top:.6rem;font-size:.85rem}
.uclar .cubuk{margin:.2rem 0 0}
</style></head><body>
<header><h1>Model sınavı · <b>canlı pano</b></h1><span id="guncel">yükleniyor…</span><span id="hata"></span></header>
<main>
<section class="toplam" id="toplam"></section>
<div class="kartlar" id="ozet"></div>
<h2>Şu an koşanlar</h2><div id="kosan"></div>
<h2>Modeller</h2><div class="kaydir"><table id="tablo"></table></div>
<div class="lejant"><span><span class="c" style="background:hsl(174,62%,38%)">100</span> puan %</span>
<span><span class="c kosuyor">▶</span> koşuyor</span><span><span class="c bekliyor">·</span> sırada</span>
<span><span class="c eksik">!</span> eksik (yeniden koşulacak)</span><span><span class="c soluk" style="background:hsl(174,62%,38%)">90</span> plan dışı eski sonuç</span>
<span>Z zaman aşımı · K sığmadı (kesildiği yerden) · G geçersiz · H hata · A atlandı · E elendi</span>
<span>Kritik ortalama: M1, M4, M5a, M7, M8 (iki dil; altı çizili sütunlar)</span></div>
<h2>Şeritler</h2><div class="seritler" id="seritler"></div>
<h2>Son biten koşular</h2><div class="kaydir"><table id="son"></table></div>
</main>
<script>
const e = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const ad = s => e(String(s).replace(/^agy:gemini-4-/, "Neon ").replace(/^Neon neon-/, "Neon ").replace(/^oc:go\//, ""));
const uc = s => s.startsWith("agy:") ? "agy" : s.startsWith("oc:go/") ? "Go" : s.split(":")[0];
const renk = o => { const h = o < .5 ? o * 2 * 38 : 38 + (o - .5) * 2 * 136; return `hsl(${h.toFixed(0)},62%,${o < .5 ? 46 : 38}%)`; };
const yuzde = o => o == null ? "–" : Math.round(o * 100);
const virgul = x => String(x).replace(".", ",");
const dk = s => s == null ? "–" : s < 90 ? `${Math.round(s)} sn` : `${virgul((s / 60).toFixed(s < 600 ? 1 : 0))} dk`;
const tok = t => t == null ? "–" : t >= 1e6 ? virgul((t / 1e6).toFixed(1)) + " mn" : t >= 1e3 ? Math.round(t / 1e3) + " bin" : t;
const cubuk = (o, sinif = "") => `<div class="cubuk ${sinif}"><i style="width:${Math.min(100, Math.max(0, o * 100)).toFixed(1)}%"></i></div>`;
const saat = iso => { const d = new Date(String(iso).replace(/([+-]\d\d)(\d\d)$/, "$1:$2")); if (isNaN(d)) return "–";
  const bugun = new Date().toDateString() === d.toDateString();
  return d.toLocaleString("tr-TR", bugun ? {hour: "2-digit", minute: "2-digit"} : {day: "numeric", month: "short", hour: "2-digit", minute: "2-digit"}); };
const DURUM = {bitti: "bitti", kosuyor: "koşuyor", seritte: "şeritte, sırada", sirada: "sırada", elendi: "ELENDİ"};

function hucre(c, m, d) {
  const baslik = `${m.kisa} ${d.toUpperCase()}`;
  if (c.durum === "kosuyor") return `<span class="c kosuyor" title="${e(baslik)}: koşuyor">▶</span>`;
  if (c.durum === "bekliyor") return `<span class="c bekliyor" title="${e(baslik)}: sırada">·</span>`;
  if (c.durum === "yok") return `<span class="c yok"></span>`;
  const ayr = [`${baslik}: ${c.puan ?? "–"}/${c.en_cok ?? "–"} (%${yuzde(c.oran)})`, c.isaret ? `işaret ${c.isaret}` : "",
    `süre ${dk(c.sure)}`, `token ${tok(c.token)}`, c.zaman, c.neden ? `neden: ${c.neden}` : "", c.planli ? "" : "plan dışı"].filter(Boolean).join(" · ");
  if (c.durum === "eksik") return `<span class="c eksik" title="${e("eksik, yeniden koşulacak · " + ayr)}">!</span>`;
  return `<span class="c${c.planli ? "" : " soluk"}" style="background:${renk(c.oran)}" title="${e(ayr)}">${yuzde(c.oran)}${c.isaret ? `<sup>${e(c.isaret)}</sup>` : ""}</span>`;
}

function ciz(v) {
  document.getElementById("guncel").textContent = `son güncelleme ${v.zaman} · 15 saniyede bir yenilenir`;
  // toplam ilerleme (yüzde aşağı yuvarlanır: bitmeden %100 görünmez)
  const T = v.toplam, oran = x => T.plan ? 100 * x / T.plan : 0, yuz = Math.floor(oran(T.tamam));
  const bekleyen = Math.max(0, T.kalan - T.kosuyor - T.eksik);
  document.title = `%${yuz} · Model sınavı`;
  document.getElementById("toplam").innerHTML = `<div class="ust"><span class="bas">Toplam test ilerlemesi</span>
    <span class="buyuk">%${yuz}</span><span><b>${T.tamam}</b> / ${T.plan} koşu tamam · <b>${T.model_bitti}</b> / ${T.model} model bitti</span></div>
    <div class="yigin" title="tamam ${T.tamam} · koşuyor ${T.kosuyor} · eksik ${T.eksik} · bekleyen ${bekleyen}">
      <i class="t" style="width:${oran(T.tamam).toFixed(2)}%"></i><i class="k" style="width:${oran(T.kosuyor).toFixed(2)}%"></i><i class="e" style="width:${oran(T.eksik).toFixed(2)}%"></i></div>
    <div class="bilgi"><span><span class="nokta t"></span>tamam <b>${T.tamam}</b></span><span><span class="nokta k"></span>koşuyor <b>${T.kosuyor}</b></span>
      <span><span class="nokta e"></span>eksik, yeniden koşulacak <b>${T.eksik}</b></span><span><span class="nokta b"></span>bekleyen <b>${bekleyen}</b></span>
      <span>son 1 saatte biten <b>${T.son_saat}</b> koşu</span></div>
    <div class="uclar">${T.uclar.map(u => `<div><b>${e(u.ad)}</b> · ${u.tamam} / ${u.plan} koşu (%${u.plan ? Math.floor(100 * u.tamam / u.plan) : 0})${cubuk(u.plan ? u.tamam / u.plan : 0)}</div>`).join("")}</div>`;
  // özet kartları
  let k = `<div class="kart"><div class="bas">Aynı anda koşan</div><div class="deger">${v.kosan.length}</div><div class="alt">${v.seritler.length} şerit açık</div></div>`;
  const pay = (v.go && v.go.pay) || {};
  const PEN = [["rolling", "Go · 5 saatlik pencere"], ["weekly", "Go · haftalık"], ["monthly", "Go · aylık"]];
  if (pay.hata) k += `<div class="kart"><div class="bas">Go payı</div><div class="alt">okunamadı: ${e(pay.hata)}</div></div>`;
  else for (const [p, b] of PEN) { const x = pay[p]; if (!x) continue;
    const o = (x.yuzde ?? 0) / 100, sinif = o >= .95 ? "dolu" : o >= .75 ? "sicak" : "";
    k += `<div class="kart"><div class="bas">${b}</div><div class="deger">%${x.yuzde ?? "–"}</div>${cubuk(o, sinif)}<div class="alt">sıfırlanma ${saat(x.sifirlanma)} · okundu ${e(v.go.okundu)}</div></div>`; }
  // agy: gerçek sınırlar 5 saatlik ve haftalık Gemini payı (son /usage okuması; kullanılan yüzde)
  const a = v.agy || {}, ap = a.pay || {}, oku = ap.zaman ? saat(ap.zaman) : "–";
  const bek = a.bekleme ? ` · <b>kota bekleme: ${saat(new Date(a.bekleme * 1000).toISOString())}'e dek</b>` : "";
  for (const [p, b] of [["bes_saat", "agy · 5 saatlik"], ["haftalik", "agy · haftalık"]]) {
    const x = ap[p];
    if (!x) { k += `<div class="kart"><div class="bas">${b}</div><div class="deger">–</div><div class="alt">okuma yok · bugün ${a.bugun ?? "–"} çağrı${bek}</div></div>`; continue; }
    const gecti = new Date(x.sifirlanma).getTime() < Date.now(), o = gecti ? 0 : x.yuzde / 100;
    const sinif = o >= .95 ? "dolu" : o >= .75 ? "sicak" : "";
    k += `<div class="kart"><div class="bas">${b}</div><div class="deger">${gecti ? "sıfırlandı" : "%" + x.yuzde}</div>${cubuk(o, sinif)}<div class="alt">${gecti ? `son okuma ${oku}: %${x.yuzde}` : `sıfırlanma ${saat(x.sifirlanma)} · okundu ${oku}`} · bugün ${a.bugun ?? "–"} çağrı${bek}</div></div>`;
  }
  document.getElementById("ozet").innerHTML = k;
  // koşanlar
  const mk = Object.fromEntries(v.moduller.map(m => [m.ad, m]));
  document.getElementById("kosan").innerHTML = v.kosan.length ? `<div class="kaydir"><table><tr><th>Model</th><th>Modül</th><th>Dil</th><th>Geçen / sınır</th><th></th><th>Adım</th></tr>` +
    v.kosan.map(x => `<tr><td>${ad(x.spec)}<span class="uc">${uc(x.spec)}</span></td><td>${e((mk[x.modul] || {}).kisa || x.modul)}</td><td>${e(x.dil.toUpperCase())}</td>
      <td>${dk(x.gecen)} / ${dk(x.sinir)}</td><td style="min-width:140px">${cubuk(x.gecen / x.sinir, x.gecen / x.sinir > .85 ? "sicak" : "")}</td><td>${x.adim ?? "–"}</td></tr>`).join("") + `</table></div>`
    : `<div class="bos">Şu an koşu yok.</div>`;
  // model tablosu
  let t = `<tr><th rowspan="2">Model</th><th rowspan="2">Durum</th><th rowspan="2">İlerleme</th><th rowspan="2">Kritik ort.</th>` +
    v.moduller.map(m => `<th colspan="2" class="mod${m.kritik ? " kritik" : ""}${m.cikarilan ? " cik" : ""}" title="${e(m.kisa)}${m.cikarilan ? " (testten çıkarıldı)" : ""}">${e(m.on)}</th>`).join("") + `</tr><tr>` +
    v.moduller.map(() => `<th class="mod">EN</th><th class="mod">TR</th>`).join("") + `</tr>`;
  for (const s of v.modeller) {
    t += `<tr><td><b>${ad(s.spec)}</b><span class="uc">${uc(s.spec)}</span></td>
      <td><span class="rozet ${s.durum}" title="${e(s.elendi || "")}">${DURUM[s.durum] || s.durum}</span></td>
      <td class="ilerleme">${s.tamam}/${s.plan}${cubuk(s.tamam / s.plan)}</td>
      <td title="tamamlanmış kritik koşu: ${s.kritik_n}/${s.kritik_plan}"><b>${s.kritik_ort == null ? "–" : "%" + yuzde(s.kritik_ort)}</b> <span class="alt" style="color:var(--soluk);font-size:.75rem">${s.kritik_n}/${s.kritik_plan}</span></td>` +
      v.moduller.map(m => ["en", "tr"].map(d => `<td class="h">${hucre(s.hucreler[m.ad + "|" + d], m, d)}</td>`).join("")).join("") + `</tr>`;
  }
  document.getElementById("tablo").innerHTML = t;
  // şeritler
  document.getElementById("seritler").innerHTML = v.seritler.length ? v.seritler.map(x => `<div class="kart serit"><b>${e(x.ad)}</b>
    <span class="alt" style="color:var(--soluk)"> · ${x.modeller.map(ad).join(", ") || "–"}</span><div class="son">${x.son.map(e).join("\n") || "günlük yok"}</div></div>`).join("")
    : `<div class="bos">Çalışan şerit yok.</div>`;
  // son biten
  document.getElementById("son").innerHTML = `<tr><th>Saat</th><th>Model</th><th>Modül</th><th>Dil</th><th>Puan</th><th>%</th><th>Süre</th><th>Token</th></tr>` +
    v.son.map(x => `<tr${x.tamam ? "" : ' style="opacity:.6"'}><td>${e(x.saat)}</td><td>${ad(x.spec)}<span class="uc">${uc(x.spec)}</span></td><td>${e((mk[x.modul] || {}).kisa || x.modul)}</td><td>${e(x.dil.toUpperCase())}</td>
      <td>${x.puan ?? "–"}/${x.en_cok ?? "–"}</td><td><b style="color:${renk(x.oran)}">${yuzde(x.oran)}</b>${x.isaret ? " " + e(x.isaret) : ""}${x.tamam ? "" : " (eksik)"}</td><td>${dk(x.sure)}</td><td>${tok(x.token)}</td></tr>`).join("");
}

async function yenile() {
  try {
    const y = await fetch("/api/durum", {cache: "no-store"});
    const v = await y.json();
    if (v.hata) throw new Error(v.hata);
    ciz(v); document.getElementById("hata").textContent = "";
  } catch (err) { document.getElementById("hata").textContent = "veri alınamadı: " + err.message; }
}
yenile(); setInterval(yenile, 15000);
</script></body></html>
"""


def main():
    ap = argparse.ArgumentParser(description="Sınavın canlı panosu (yalnız 127.0.0.1)")
    ap.add_argument("--port", type=int, default=8787)
    a = ap.parse_args()
    s = sunucu(a.port)
    print(f"pano: http://127.0.0.1:{s.server_address[1]}", flush=True)
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        s.server_close()


if __name__ == "__main__":
    main()
