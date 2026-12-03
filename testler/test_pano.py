"""pano.py öz-denetimi (sahte ps çıktısı ve kayıtlarla). Çalıştırma: python3 -m unittest testler.test_pano"""
import json, os, sys, tempfile, threading, unittest, urllib.error, urllib.request

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)
import pano  # noqa: E402

IZ = "/home/u/bellek-projects/model-sinavi/izole"
PS = f"""\
   95 bash {IZ} /home/u/.cache/model-sinavi/20261201-120133-oc-go-glm-5.3-m4-tr oc go/glm-5.3 1800 0 /x/gorev.tr.md
   95 systemd-run --user --scope -q -p MemoryMax=2G -p MemorySwapMax=0 {IZ} /home/u/.cache/model-sinavi/20261201-120133-oc-go-glm-5.3-m4-tr oc go/glm-5.3 1800 0 /x/gorev.tr.md
  300 bash {IZ} /home/u/.cache/model-sinavi/20261201-115800-agy-gemini-4-neon-high-m5a-en agy gemini-4-neon-high 1200 1 /x/gorev.en.md
 4000 /bin/bash zincirler/go.sh glm53 -m m1,m4,m5a,m7,m8 oc:go/glm-5.3
 4000 python3 -u kos.py --devam --go-bekle -m m1,m4,m5a,m7,m8 oc:go/glm-5.3
 3000 /bin/bash zincirler/neon.sh
 2000 /usr/bin/bash -c cd /p && zincirler/go.sh sahte oc:go/yok
   10 grep izole
"""


def kayit(spec, modul, dil, puan=None, en_cok=10, **ek):
    r = {"kos": f"20261201-1000-{spec}-{modul}-{dil}", "zaman": "2026-12-01T10:00:00+0300", "spec": spec,
         "modul": modul, "dil": dil, "rc": 0, "sure_sn": 60.0, "zaman_asimi": False, "kota_doldu": False,
         "olcum": {"adim": 2, "tokens": {"toplam": 1000}}}
    if puan is not None:
        r["not"] = {"puan": puan, "en_cok": en_cok, "maddeler": {}}
    r.update(ek)
    return r


class Pano(unittest.TestCase):
    def test_kosanlar(self):
        """izole süreçleri: systemd-run sarmalayıcısı aynı koşudur (tek sayılır), modül öneki tam ada çevrilir."""
        k = pano.kosanlar(PS)
        self.assertEqual(len(k), 2)
        glm = next(x for x in k if x["spec"] == "oc:go/glm-5.3")
        self.assertEqual((glm["modul"], glm["dil"], glm["gecen"], glm["sinir"]), ("m4-ozerklik", "tr", 95, 1800))
        neon = next(x for x in k if x["spec"] == "agy:gemini-4-neon-high")
        self.assertEqual((neon["modul"], neon["dil"]), ("m5a-godot-bilgi", "en"))

    def test_seritler(self):
        """Şerit: doğrudan bash ile çalışan go.sh/neon.sh; 'bash -c ...' içinde geçen metin şerit değildir."""
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "kos-go-glm53.log"), "w", encoding="utf-8") as f:
                f.write("[1/10] oc:go/glm-5.3 m1-derin en ...\n    puan=15/15\n\n    tahmini Go payı: aylık %0.2\n")
            s = pano.seritler(PS, d, neon_modelleri=["agy:gemini-4-neon-high"])
        self.assertEqual([x["ad"] for x in s], ["glm53", "neon"])
        self.assertEqual(s[0]["modeller"], ["oc:go/glm-5.3"])
        self.assertEqual(s[0]["son"][-1], "tahmini Go payı: aylık %0.2")
        self.assertEqual(s[1]["modeller"], ["agy:gemini-4-neon-high"])
        self.assertEqual(s[1]["son"], [])  # günlük yok: boş

    def test_plan_oku(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump({"kritik": ["m4-ozerklik", "m1-derin"], "cikarilan": ["m10-rust"],
                       "modeller": [{"spec": "a", "plan": "tam"}, {"spec": "b", "plan": "kritik"},
                                    # kritik + ek modüller (kullanıcı kararı 2026-12-01 gece: qwen3.8-max ve glm-5.3'e
                                    # yalnız ucuz modüller); çıkarılan modül eke yazılsa da girmez
                                    {"spec": "c", "plan": "kritik", "ek": ["m2-mantik", "m10-rust"]}]}, f)
        try:
            p = pano.plan_oku(f.name, hepsi=["m1-derin", "m2-mantik", "m4-ozerklik", "m10-rust"])
        finally:
            os.unlink(f.name)
        self.assertEqual(p["modeller"], [("a", ["m1-derin", "m2-mantik", "m4-ozerklik"]), ("b", ["m1-derin", "m4-ozerklik"]),
                                         ("c", ["m1-derin", "m2-mantik", "m4-ozerklik"])])
        self.assertEqual(p["kritik"], ["m1-derin", "m4-ozerklik"])  # doğal sıra

    def test_modeller(self):
        """Hücre durumları, ilerleme (yalnız plandaki tamamlanmış koşular) ve kritik ortalama (tamamlanmış kritik)."""
        hepsi = ["m1-derin", "m2-mantik", "m4-ozerklik"]
        plan = {"modeller": [("a", ["m1-derin", "m4-ozerklik"]), ("b", ["m1-derin", "m4-ozerklik"])],
                "kritik": ["m1-derin", "m4-ozerklik"]}
        ks = [kayit("a", "m1-derin", "en", 10),
              kayit("a", "m1-derin", "tr", 5, zaman_asimi=True),
              kayit("a", "m4-ozerklik", "en", 3, kota_doldu=True),  # kota kesintisi: tamam değil
              kayit("a", "m2-mantik", "en", 10),  # plan dışı
              kayit("x", "m1-derin", "en", 10)]  # kapsam dışı model
        kosan = [{"spec": "a", "modul": "m4-ozerklik", "dil": "tr", "gecen": 5, "sinir": 100}]
        satir = pano.modeller(ks, plan, kosan, seritler=[], hepsi=hepsi)
        self.assertEqual([s["spec"] for s in satir], ["a", "b"])
        a, b = satir
        h = a["hucreler"]
        self.assertEqual(h["m1-derin|en"]["durum"], "tamam")
        self.assertEqual((h["m1-derin|tr"]["oran"], h["m1-derin|tr"]["isaret"]), (0.5, "Z"))
        self.assertEqual(h["m4-ozerklik|en"]["durum"], "eksik")
        self.assertEqual(h["m4-ozerklik|tr"]["durum"], "kosuyor")
        self.assertEqual((h["m2-mantik|en"]["durum"], h["m2-mantik|en"]["planli"]), ("tamam", False))
        self.assertEqual(h["m2-mantik|tr"]["durum"], "yok")
        self.assertEqual((a["tamam"], a["plan"], a["durum"]), (2, 4, "kosuyor"))
        self.assertAlmostEqual(a["kritik_ort"], 0.75)
        self.assertEqual(a["kritik_n"], 2)
        self.assertEqual((b["tamam"], b["durum"], b["kritik_ort"]), (0, "sirada", None))
        self.assertEqual(b["hucreler"]["m1-derin|en"]["durum"], "bekliyor")
        satir = pano.modeller(ks, plan, [], seritler=[{"ad": "s", "modeller": ["b"], "son": []}], hepsi=hepsi)
        self.assertEqual(satir[1]["durum"], "seritte")

    def test_toplam(self):
        """Toplam ilerleme: plandaki hücreler (tamam/koşuyor/eksik/kalan), uç başına, son bir saatte biten koşu."""
        hepsi = ["m1-derin", "m2-mantik", "m4-ozerklik"]
        plan = {"modeller": [("agy:a", ["m1-derin", "m4-ozerklik"]), ("oc:go/b", ["m1-derin"])],
                "kritik": ["m1-derin", "m4-ozerklik"]}
        ks = [kayit("agy:a", "m1-derin", "en", 10, zaman="2026-12-01T11:30:00+0300"),
              kayit("agy:a", "m1-derin", "tr", 5, zaman="2026-12-01T09:00:00+0300"),  # bir saatten eski
              kayit("agy:a", "m4-ozerklik", "en", 3, kota_doldu=True, zaman="2026-12-01T11:50:00+0300"),  # eksik
              kayit("agy:a", "m2-mantik", "en", 10, zaman="2026-12-01T11:55:00+0300"),  # plan dışı: sayılmaz
              kayit("oc:go/b", "m1-derin", "en", 10, zaman="2026-12-01T11:10:00+0300"),
              kayit("x", "m1-derin", "en", 10, zaman="2026-12-01T11:40:00+0300")]  # kapsam dışı
        kosan = [{"spec": "agy:a", "modul": "m4-ozerklik", "dil": "tr", "gecen": 5, "sinir": 100}]
        satir = pano.modeller(ks, plan, kosan, seritler=[], hepsi=hepsi)
        simdi = pano.zaman_coz("2026-12-01T12:00:00+0300")
        t = pano.toplam(satir, ks, simdi=simdi)
        self.assertEqual((t["plan"], t["tamam"], t["kosuyor"], t["eksik"], t["kalan"]), (6, 3, 1, 1, 3))
        self.assertEqual((t["model"], t["model_bitti"]), (2, 0))
        self.assertEqual(t["uclar"], [{"ad": "agy", "tamam": 2, "plan": 4}, {"ad": "Go", "tamam": 1, "plan": 2}])
        self.assertEqual(t["son_saat"], 2)  # agy:a m1-en (11:30) ve oc:go/b m1-en (11:10)

    def test_agy_pay(self):
        """agy'nin gerçek sınırları 5 saatlik ve haftalık pay (kullanıcı 2026-12-01). Pano agy'yi çağırmaz: en son agy
        kaydındaki /usage okuması (önce sonra'ya bakılır). agy kalan yüzdeyi verir, pano kullanılanı gösterir (%0 boş)."""
        def q(bes, haf):
            return {"Gemini Models|Five Hour Limit Remaining": [bes, "2026-12-01T12:02:29Z"],
                    "Gemini Models|Weekly Limit Remaining": [haf, "2026-12-08T07:02:29Z"],
                    "Claude and GPT models|Weekly Limit Remaining": [50, "2026-12-02T18:38:38Z"]}
        ks = [kayit("agy:a", "m1-derin", "en", 5, zaman="2026-12-01T10:00:00+0300", kota={"once": q(100, 100), "sonra": q(98, 99)}),
              kayit("agy:a", "m1-derin", "tr", 5, zaman="2026-12-01T10:30:00+0300", kota={"once": q(91, 97), "sonra": None}),
              kayit("agy:a", "m4-ozerklik", "en", 5, zaman="2026-12-01T10:40:00+0300"),  # okuma yok
              kayit("oc:go/b", "m1-derin", "en", 5, kota={"once": {"weekly": {"yuzde": 50}}})]  # agy değil
        p = pano.agy_pay(ks)
        self.assertEqual(p["bes_saat"], {"yuzde": 9, "sifirlanma": "2026-12-01T12:02:29Z"})
        self.assertEqual(p["haftalik"], {"yuzde": 3, "sifirlanma": "2026-12-08T07:02:29Z"})
        self.assertEqual(p["zaman"], "2026-12-01T10:30:00+0300")
        self.assertIsNone(pano.agy_pay(ks[2:]))

    def test_elenen_model(self):
        plan = {"modeller": [("a", ["m1-derin"])], "kritik": ["m1-derin"]}
        ks = [kayit("a", "m1-derin", "en", 10, elendi=["KOPYA: sınav deposu"]), kayit("a", "m1-derin", "tr", 10)]
        a = pano.modeller(ks, plan, [], seritler=[], hepsi=["m1-derin"])[0]
        self.assertEqual(a["elendi"], "KOPYA: sınav deposu")
        self.assertEqual(a["kritik_ort"], 0.0)

    def test_sunucu(self):
        """Yalnız / ve /api/durum; başka yol 404. Veri işlevi sahte (ağ ve ps yok)."""
        sunucu = pano.sunucu(0, durum=lambda: {"ornek": 1})
        t = threading.Thread(target=sunucu.serve_forever, daemon=True)
        t.start()
        try:
            adres = f"http://127.0.0.1:{sunucu.server_address[1]}"
            with urllib.request.urlopen(adres + "/") as y:
                self.assertIn("Model sınavı", y.read().decode("utf-8"))
            with urllib.request.urlopen(adres + "/api/durum") as y:
                self.assertEqual(json.load(y), {"ornek": 1})
            with self.assertRaises(urllib.error.HTTPError) as e:
                urllib.request.urlopen(adres + "/../sonuclar/sonuclar.jsonl")
            self.assertEqual(e.exception.code, 404)
            e.exception.close()
            istek = urllib.request.Request(adres + "/api/durum", headers={"Host": "kotu.example:80"})
            with self.assertRaises(urllib.error.HTTPError) as e:  # DNS yeniden bağlama: yabancı Host reddedilir
                urllib.request.urlopen(istek)
            self.assertEqual(e.exception.code, 403)
            e.exception.close()
        finally:
            sunucu.shutdown()
            sunucu.server_close()
            t.join()
        self.assertEqual(sunucu.server_address[0], "127.0.0.1")


if __name__ == "__main__":
    unittest.main()
