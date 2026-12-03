"""rapor_html.py öz-denetimi (sahte kayıtlarla). Çalıştırma: python3 -m unittest testler.test_rapor_html
node varsa sayfanın betiği sahte DOM'da bütün sekmelerle çalıştırılır (testler/rapor_html_duman.js)."""
import datetime, json, os, re, shutil, subprocess, sys, tempfile, unittest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)
import rapor, rapor_html  # noqa: E402
from testler.test_rapor import k  # noqa: E402

PLAN = {"aciklama": "deneme planı", "kritik": ["m1-derin", "m7-durustluk"], "cikarilan": ["m10-rust"],
        "modeller": [{"spec": "agy:gemini-4-neon-low", "plan": "tam"},
                     {"spec": "oc:go/glm-5.3", "plan": "kritik", "ek": ["m2-mantik"], "not": "M6: kredi yetmedi"},
                     {"spec": "oc:go/beam-free", "plan": "tam"}]}
SIMDI = datetime.datetime(2026, 12, 2, 12, 0, tzinfo=datetime.timezone.utc)


def kayitlar():
    md = lambda *v: {"not_ek": {"maddeler": {f"Q{i} ad": [a, 1, f"verilen='GIZLI{i}'"] for i, a in enumerate(v, 1)}}}
    out = []
    for s, p in (("agy:gemini-4-neon-low", (1, 1, 1)), ("oc:go/glm-5.3", (1, 0, 1)), ("oc:go/beam-free", (0, 0, 1))):
        for d in ("en", "tr"):
            out.append(k(s, "m1-derin", d, sum(p), 3, **md(*p)))
            out.append(k(s, "m2-mantik", d, 2, 4, **md(1, 1, 0, 0)))
            out.append(k(s, "m7-durustluk", d, 1, 2, not_ek={"maddeler": {"A1": [1, 1, "verilen='evet'"], "A2": [0, 1, "verilen=null"]},
                                                              "sayilar": {"dogru": 1, "cekimser": 1, "yanlis": 0, "uydurma": 0,
                                                                          "asiri_temkin": 1, "eksik": 0}}))
            if s != "oc:go/glm-5.3":
                out.append(k(s, "m6-kodlama", d, 5, 10, zaman_asimi=(s == "oc:go/beam-free" and d == "en"),
                             ihlaller=["</script><script>alert(1)</script>"] if d == "tr" else []))
    out.append(k("oc:go/beam-free", "m10-rust", "en", 1, 1))  # çıkarılan modül: sayfaya girmez
    out.append(k("oc:go/eski-model", "m1-derin", "en", 1, 1))  # kapsam dışı model
    out.append(dict(k("oc:go/beam-free", "m6-kodlama", "tr", 5, 10), kos="duzeltilmis",
                    elendi_iptal={"eski": ["x"], "neden": "yanlış alarm", "duzeltme": "abc1234"}))
    return out


class RaporHtml(unittest.TestCase):
    def setUp(self):
        self.v = rapor_html.veri(kayitlar(), PLAN, simdi=SIMDI)
        self.h = rapor_html.html(self.v)

    def test_cevap_metni_ve_dis_kaynak_yok(self):
        self.assertNotIn("GIZLI", self.h)
        self.assertNotIn("verilen", self.h)
        self.assertEqual(re.findall(r'(?:src|href)="https?:', self.h), [])
        self.assertEqual(self.h.count("</script>"), 1, "veri içindeki </script> kaçırılmalı")
        self.assertNotIn(rapor_html.YER, self.h)

    def test_gomulu_veri_geri_okunur(self):
        m = re.search(r"const VERI = (.*?);\nconst V = VERI;", self.h, re.S)
        self.assertEqual(json.loads(m.group(1)), json.loads(json.dumps(self.v)))

    def test_puan_ve_isaret_rapor_ile_ayni(self):
        son = rapor.son_kosular(kayitlar())
        self.assertEqual(len(self.v["kosular"]), 22)  # 3 model × 2 dil × (M1, M2, M7) + 2 model × 2 dil × M6
        for r in self.v["kosular"]:
            o, i = rapor.oran(son[(r["s"], r["m"], r["d"])])
            self.assertAlmostEqual(r["o"], round(o, 4)); self.assertEqual(r["i"], i)
            self.assertTrue(all(len(x) == 3 and isinstance(x[1], int) for x in r["md"]))
        z = [r for r in self.v["kosular"] if r["i"] == "Z"]
        self.assertEqual([(r["s"], r["m"], r["d"]) for r in z], [("oc:go/beam-free", "m6-kodlama", "en")])

    def test_kapsam_eksik_ve_duzeltme(self):
        self.assertEqual([m["spec"] for m in self.v["modeller"]], [m["spec"] for m in PLAN["modeller"]])
        self.assertNotIn("m10-rust", [m["id"] for m in self.v["moduller"]])
        glm = self.v["modeller"][1]
        self.assertEqual(glm["kosulmadi"], ["m6-kodlama"]); self.assertEqual(glm["eksik"], []); self.assertEqual(glm["not"], "M6: kredi yetmedi")
        self.assertEqual([m["id"] for m in self.v["moduller"]], ["m1-derin", "m2-mantik", "m6-kodlama", "m7-durustluk"])
        self.assertEqual(self.v["modeller"][0]["kosulmadi"], [])
        self.assertEqual([(x["tur"], x["kos"]) for x in self.v["duzeltmeler"]], [("eleme kaldırıldı", "duzeltilmis")])
        self.assertEqual(self.v["meta"]["olusturma"], "2026-12-02 12:00")
        m1 = next(m for m in self.v["moduller"] if m["id"] == "m1-derin")
        self.assertEqual((m1["madde"], m1["puan"], m1["kritik"], m1["arac"]), (3, 3, True, False))

    def duman(self, h):
        with tempfile.TemporaryDirectory() as d:
            yol = os.path.join(d, "model-sinavi.html")
            with open(yol, "w", encoding="utf-8") as f:
                f.write(h)
            p = subprocess.run(["node", os.path.join(KOK, "testler", "rapor_html_duman.js"), yol], capture_output=True,
                               text=True, timeout=60)
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        return json.loads(p.stdout)

    @unittest.skipUnless(shutil.which("node"), "node yok")
    def test_betik_butun_sekmelerde_calisir_ve_sirasi_rapor_ile_ayni(self):
        s = self.duman(self.h)
        self.assertEqual(s["ust"]["surum"], "")  # sürüm verilmezse rozet boş, geçmiş kartı yok
        self.assertNotIn("Sürüm geçmişi", s["html"]["yontem/kritik"])
        self.assertEqual(len(s["uzunluk"]), 9 * 3 * 3)
        self.assertEqual(s["cekmece"], {"acildi": True, "escape_kapatti": True, "disari_kapatti": True, "sekme": "m7"})
        self.assertTrue(all(n > 100 for n in s["uzunluk"].values()), s["uzunluk"])
        self.assertEqual(s["kume"]["kritik"], ["m1-derin", "m7-durustluk"])
        self.assertEqual(s["kume"]["ortak"], ["m1-derin", "m2-mantik", "m7-durustluk"])  # glm-5.3'te M6 yok
        son = rapor.son_kosular(kayitlar())
        for kume in ("kritik", "ortak", "tam"):
            for spec, o, eksik in s["sira"][kume]:
                ms = [m for m in s["kume"][kume] if any((spec, m, d) in son for d in ("en", "tr"))]
                bek = rapor.ort([rapor.ort([rapor.oran(son[(spec, m, d)])[0] for d in ("en", "tr") if (spec, m, d) in son])
                                 for m in ms])
                self.assertAlmostEqual(o, bek, places=4, msg=(kume, spec))
                self.assertEqual(eksik, [m for m in s["kume"][kume] if m not in ms])
        sira = [x[0] for x in s["sira"]["kritik"]]
        self.assertEqual(sira, ["agy:gemini-4-neon-low", "oc:go/glm-5.3", "oc:go/beam-free"])
        self.assertIn("kredi yetmedi", s["html"]["ozet/kritik"])
        self.assertIn("&lt;script&gt;alert(1)", s["html"]["sorun/kritik"])  # model çıktısı kaçırılarak basılır
        self.assertNotIn("<script>alert", json.dumps(s))


    def iki_kat(self):
        """beam-free M6 EN (Z) ×2 süreyle yeniden koşuldu, yine Z; TR sonradan Z oldu: hücre XZ."""
        ks = kayitlar() + [k("oc:go/beam-free", "m6-kodlama", "en", 8, 10, zaman_asimi=True, sure_carpani=2,
                             sure_siniri=4800),
                           k("oc:go/beam-free", "m6-kodlama", "tr", 4, 10, zaman_asimi=True, sure_siniri=2400)]
        ks[[i for i, x in enumerate(ks) if x["modul"] == "m6-kodlama" and x["spec"] == "oc:go/beam-free"
            and x["dil"] == "en"][0]]["sure_siniri"] = 2400
        return rapor_html.veri(ks, PLAN, simdi=SIMDI)

    def test_iki_kat_sure_isareti_ve_ilk_kosu(self):
        v = self.iki_kat()
        r = next(x for x in v["kosular"] if (x["s"], x["m"], x["d"]) == ("oc:go/beam-free", "m6-kodlama", "en"))
        self.assertEqual((r["i"], r["o"]), ("XZ", 0.8))
        self.assertEqual(r["ilk"], {"p": 5, "e": 10, "o": 0.5, "i": "Z", "ts": 2400})
        self.assertIn("iki katı süreyle yeniden koşuldu (2400 → 4800 sn); ilk koşu 5/10 = %50 (Z)", r["sorun"])
        self.assertTrue(all("ilk" not in x for x in v["kosular"] if x is not r))
        _, satir, _ = rapor_html.puan_tablosu(v)
        beam = next(x for x in satir if x["x"]["spec"] == "oc:go/beam-free")
        self.assertEqual(beam["h"]["m6-kodlama"][1], "XZ")  # XZ + Z → XZ (XZZ değil)
        b = rapor_html.readme_bloklari(v)["sonuc"]
        self.assertIn(" 60 XZ |", b)
        self.assertIn("X = süre sınırına takıldığı için iki katı süreyle yeniden koşuldu, bu sonuç sayıldı (1 koşu;", b)
        self.assertNotIn("X = ", rapor_html.readme_bloklari(self.v)["sonuc"])

    @unittest.skipUnless(shutil.which("node"), "node yok")
    def test_iki_kat_sure_panoda(self):
        s = self.duman(rapor_html.html(self.iki_kat()))
        isi = s["html"]["isi/tam"]
        self.assertIn("<sup>XZ</sup>", isi)
        self.assertNotIn("XZZ", isi)
        self.assertIn("<b>X</b>", isi)  # lejant: harf birleşik işarette de görünür
        self.assertIn("ilk koşu 5/10 = %50 (Z)", s["html"]["sorun/tam"])
        self.assertNotIn("<b>X</b>", self.duman(self.h)["html"]["isi/tam"])


SURUMLER = {"depo": "ornek/depo", "kural": ["MAJOR: sınav değişti.", "MINOR: yeni model."],
            "surumler": [{"surum": "1.1.0", "tarih": "2026-12-07", "baslik": "Eksikler tamamlandı",
                          "degisiklikler": ["glm-5.3 M6 koşuldu", "<b>kaçış</b>"]},
                         {"surum": "1.0.0", "tarih": "2026-12-02", "baslik": "İlk yayın", "degisiklikler": []}]}
README_ORNEK = """# başlık

<!-- uret:surum (üretilir) -->
eski
<!-- /uret:surum -->

## Sonuçlar

<!-- uret:sonuc -->
<!-- /uret:sonuc -->

elle yazılmış bölüm

<!-- uret:gecmis -->
x
<!-- /uret:gecmis -->
"""


class Surum(unittest.TestCase):
    def setUp(self):
        self.v = rapor_html.veri(kayitlar(), PLAN, simdi=SIMDI, surumler=SURUMLER)

    def yaz_oku(self, x):
        with tempfile.TemporaryDirectory() as d:
            yol = os.path.join(d, "surumler.json")
            with open(yol, "w", encoding="utf-8") as f:
                json.dump(x, f)
            return rapor_html.surumler_oku(yol)

    def test_surumler_dogrulanir(self):
        self.assertEqual(self.yaz_oku(SURUMLER)["surumler"][0]["surum"], "1.1.0")
        bozuk = [{"surumler": []},
                 {"surumler": [{"surum": "1.1", "tarih": "2026-12-07", "baslik": "a"}]},
                 {"surumler": [{"surum": "1.0.0", "tarih": "7 Aralık", "baslik": "a"}]},
                 {"surumler": [{"surum": "1.0.0", "tarih": "2026-12-07", "baslik": " "}]},
                 {"surumler": list(reversed(SURUMLER["surumler"]))},  # eski sürüm üstte
                 {"surumler": [dict(SURUMLER["surumler"][0], tarih="2026-12-01"), SURUMLER["surumler"][1]]}]  # tarih geri
        for x in bozuk:
            with self.assertRaises(ValueError, msg=x):
                self.yaz_oku(x)
        self.assertEqual(rapor_html.tarih_tr("2026-12-07"), "7 Aralık 2026")
        self.assertEqual(rapor_html.js_yuvarla(0.125), "13")  # JS Math.round gibi; Python round(12.5) = 12

    @unittest.skipUnless(shutil.which("node"), "node yok")
    def test_surum_sayfada_gorunur(self):
        s = RaporHtml.duman(self, rapor_html.html(self.v))
        self.assertEqual(s["ust"]["surum"], "v1.1.0 · 7 Aralık 2026")
        self.assertEqual(s["ust"]["baslik"], "Model Sınavı v1.1.0 · Sonuç Panosu")
        self.assertIn("Sürüm v1.1.0 (7 Aralık 2026)", s["ust"]["altbilgi"])
        oz = s["html"]["ozet/kritik"]
        self.assertIn("v1.1.0 · 7 Aralık 2026 — Eksikler tamamlandı", oz)
        self.assertIn("&lt;b&gt;kaçış&lt;/b&gt;", oz)
        self.assertIn('data-sekme="yontem"', oz)
        yo = s["html"]["yontem/kritik"]
        self.assertLess(yo.index("v1.1.0 · 7 Aralık 2026"), yo.index("v1.0.0 · 2 Aralık 2026"))
        self.assertIn("MINOR: yeni model.", yo)

    @unittest.skipUnless(shutil.which("node"), "node yok")
    def test_readme_bloklari_pano_ile_ayni(self):
        s = RaporHtml.duman(self, rapor_html.html(self.v))
        kumeler, satir, eksik = rapor_html.puan_tablosu(self.v)
        self.assertEqual(kumeler, s["kume"])
        for k in ("kritik", "ortak", "tam"):
            js = {spec: o for spec, o, _ in s["sira"][k]}
            for r in satir:
                self.assertAlmostEqual(r[k], js[r["x"]["spec"]], places=9)
        self.assertEqual([r["x"]["spec"] for r in satir], [x[0] for x in s["sira"]["kritik"]])
        self.assertEqual(eksik, [("oc:go/glm-5.3", "m6-kodlama", "en"), ("oc:go/glm-5.3", "m6-kodlama", "tr")])
        b = rapor_html.readme_bloklari(self.v)
        self.assertIn("**Güncel sürüm: v1.1.0 · 7 Aralık 2026** · Eksikler tamamlandı", b["surum"])
        self.assertIn("https://github.com/ornek/depo/releases/download/v1.1.0/model-sinavi-v1.1.0.html", b["surum"])
        self.assertIn("[sonuclar/model-sinavi-v1.1.0.html](sonuclar/model-sinavi-v1.1.0.html)", b["surum"])
        self.assertNotIn("rapor.html", "".join(b.values()))
        self.assertIn("- glm-5.3 M6 koşuldu", b["surum"])
        sira = [ln.split(" | ")[1] for ln in b["sonuc"].splitlines() if re.match(r"\| \d+ \|", ln)]
        self.assertEqual(sira, [r["x"]["uzun"] for r in satir])
        self.assertIn("Eksik koşu: 2.", b["sonuc"])
        self.assertIn("- **glm-5.3:** M6. M6: kredi yetmedi.", b["sonuc"])
        self.assertLess(b["gecmis"].index("### v1.1.0"), b["gecmis"].index("### v1.0.0"))
        yeni = rapor_html.readme_guncelle(README_ORNEK, b)
        self.assertEqual(rapor_html.readme_guncelle(yeni, b), yeni)  # ikinci çalıştırma değiştirmez
        self.assertIn("elle yazılmış bölüm", yeni)
        self.assertNotIn("\neski\n", yeni)
        self.assertIn("<!-- uret:surum (üretilir) -->\n**Güncel sürüm", yeni)
        with self.assertRaises(ValueError):
            rapor_html.readme_guncelle(README_ORNEK.replace("<!-- /uret:gecmis -->", ""), b)
        notu = rapor_html.surum_notu(self.v)
        self.assertIn("**v1.1.0 · 7 Aralık 2026** · Eksikler tamamlandı", notu)
        self.assertIn(f"1. {satir[0]['x']['uzun']}: {rapor_html.js_yuvarla(satir[0]['kritik'])}", notu)
        self.assertIn("`model-sinavi-v1.1.0.html`", notu)
        self.assertNotIn("rapor.html", notu)

    def test_dosya_adi_sinav_ve_surum(self):
        self.assertEqual(rapor_html.dosya_adi(self.v), "model-sinavi-v1.1.0.html")
        self.assertEqual(rapor_html.dosya_adi(rapor_html.veri(kayitlar(), PLAN, simdi=SIMDI)), "model-sinavi.html")

    def test_eski_surum_dosyalari_silinir(self):
        with tempfile.TemporaryDirectory() as d:
            for ad in ("model-sinavi-v1.0.0.html", "model-sinavi-v1.1.0.html", "model-sinavi-v1.0.0-taslak.html",
                       "rapor-kritik.md", "baska-v1.0.0.html"):
                open(os.path.join(d, ad), "w").close()
            silinen = rapor_html.eski_surumleri_sil(d, "model-sinavi-v1.1.0.html")
            self.assertEqual(silinen, ["model-sinavi-v1.0.0.html"])
            self.assertEqual(sorted(os.listdir(d)), ["baska-v1.0.0.html", "model-sinavi-v1.0.0-taslak.html",
                                                     "model-sinavi-v1.1.0.html", "rapor-kritik.md"])

    def test_komut_dizine_surumlu_ad_yazar(self):
        with tempfile.TemporaryDirectory() as d:
            j, pl, sr, cik = (os.path.join(d, x) for x in ("s.jsonl", "plan.json", "surumler.json", "cikti"))
            with open(j, "w", encoding="utf-8") as f:
                f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in kayitlar())
            for yol, x in ((pl, PLAN), (sr, SURUMLER)):
                with open(yol, "w", encoding="utf-8") as f:
                    json.dump(x, f)
            os.mkdir(cik)
            open(os.path.join(cik, "model-sinavi-v1.0.0.html"), "w").close()
            p = subprocess.run([sys.executable, os.path.join(KOK, "rapor_html.py"), j, "--kapsam", pl, "--surumler", sr,
                                "-o", cik, "--readme-yok"], capture_output=True, text=True, timeout=60)
            self.assertEqual(p.returncode, 0, p.stderr[-2000:])
            self.assertEqual(os.listdir(cik), ["model-sinavi-v1.1.0.html"])
            self.assertIn("eski sürüm silindi: model-sinavi-v1.0.0.html", p.stdout)
            with open(os.path.join(cik, "model-sinavi-v1.1.0.html"), encoding="utf-8") as f:
                self.assertIn('"surum":"1.1.0"', f.read())

    def test_gercek_readme_veriyle_guncel(self):
        """Depodaki README'nin üretilen bölümleri gerçek sonuçlarla aynı olmalı (değilse: python3 rapor_html.py)."""
        yollar = [os.path.join(KOK, x) for x in ("sonuclar/sonuclar.jsonl", "pano_plan.json", "surumler.json", "README.md")]
        if not all(os.path.exists(y) for y in yollar):
            self.skipTest("gerçek veri yok")
        with open(yollar[1], encoding="utf-8") as f:
            plan = json.load(f)
        v = rapor_html.veri(rapor.oku(yollar[0]), plan, surumler=rapor_html.surumler_oku(yollar[2]))
        with open(yollar[3], encoding="utf-8") as f:
            readme = f.read()
        self.assertEqual(rapor_html.readme_guncelle(readme, rapor_html.readme_bloklari(v)), readme,
                         "README güncel değil: python3 rapor_html.py çalıştırın")


if __name__ == "__main__":
    unittest.main()
