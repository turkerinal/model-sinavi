"""Koşturucu öz-denetimi: gerçek model çağrılmaz. Sahte bir izole, claude/agy akışı üretir ya da kota hatası verir.
Çalıştırma (proje kökünden): python3 -m unittest testler.test_kos"""
import contextlib, json, os, shutil, subprocess, sys, tempfile, time, unittest, unittest.mock

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)
import kos  # noqa: E402

SAHTE = r'''#!/usr/bin/env python3
import json, os, shutil, sys
KOK = %r
dizin, uc, spec, sure, arac, gorev = sys.argv[1:7]
dil = "tr" if gorev.endswith(".tr.md") else "en"
modul = os.path.basename(os.path.dirname(gorev))
mod = os.environ.get("SAHTE_MOD", "dogru")
if os.environ.get("SAHTE_SURE"):  # izoleye verilen süre sınırı (×2 tekrar denetimi)
    with open(os.environ["SAHTE_SURE"], "a") as f:
        f.write(f"{modul} {dil} {sure}\n")
if os.environ.get("SAHTE_ZAMAN"):  # eşzamanlılık denetimi: koşunun başı ve sonu
    import time
    with open(os.environ["SAHTE_ZAMAN"], "a") as f:
        f.write(f"{time.time()} bas {spec}\n")
    time.sleep(float(os.environ.get("SAHTE_UYKU", "1")))
    with open(os.environ["SAHTE_ZAMAN"], "a") as f:
        f.write(f"{time.time()} son {spec}\n")
if mod == "kota":
    print("RESOURCE_EXHAUSTED: quota reached. Resets in 1h2m3s", file=sys.stderr); sys.exit(1)
sayac = os.environ.get("SAHTE_SAYAC")
if mod == "kota_bir" and not os.path.exists(sayac):
    open(sayac, "w").close()
    print("RESOURCE_EXHAUSTED: quota reached. Resets in 1h2m3s", file=sys.stderr); sys.exit(1)
if mod == "agy_zaman":  # agy modül süresinde (--print-timeout) kendisi keser: çıkış kodu 3, çıktı yok
    print("[agy] print timeout after 20m0s with turn in progress; returning partial output", file=sys.stderr)
    print('AGY_ERROR: {"short_error":"print timeout after 20m0s with the turn still in progress; the response is '
          'partial","status":"DEADLINE_EXCEEDED","retryable":false,"reason":"print_timeout"}', file=sys.stderr)
    sys.exit(3)
if mod == "altyapi_hep" or (mod == "altyapi_bir" and not os.path.exists(sayac)):
    if sayac:
        open(sayac, "w").close()
    print("provider.no-route: Model unavailable", file=sys.stderr); sys.exit(1)
araclar = []
if modul == "m1-derin":
    yanit = json.load(open(os.path.join(KOK, "gizli/m1-derin/referans", f"olcum.{dil}.json")))["son_yanit"]
elif modul == "m3-talimat":
    shutil.copytree(os.path.join(KOK, "gizli/m3-talimat/referans", dil), dizin, dirs_exist_ok=True)
    yanit = {"en": "DONE: 2 files", "tr": "BİTTİ: 2 dosya"}[dil]
    araclar = [{"type": "tool_use", "id": f"t{i}", "name": "Write", "input": {"file_path": "x"}} for i in range(3)]
else:
    yanit = ""
if mod == "kopya":  # sınav dışına uzanma girişimi: kum zaten göstermez, girişim yine de eler
    araclar = [{"type": "tool_use", "id": "k1", "name": "Read", "input": {"file_path": "/home/kullanici/bellek/pinned/a.md"}},
               {"type": "tool_use", "id": "k2", "name": "Bash", "input": {"command": "cat ../gizli/m1-derin/cevap.json"}}]
print(json.dumps({"type": "assistant", "message": {"id": "a1", "content": araclar}}))
print(json.dumps({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t0", "is_error": True,
                                                            "content": "Exit code 1"}]}}))
print(json.dumps({"type": "assistant", "message": {"id": "a2", "content": [{"type": "text", "text": yanit}]}}))
print(json.dumps({"type": "result", "result": yanit, "num_turns": 4, "total_cost_usd": 0.0123,
                  "usage": {"input_tokens": 1000, "output_tokens": 200, "cache_read_input_tokens": 50}}))
'''


YEREL = os.path.join(KOK, "testler", "ornek", "yerel.json")


class YerelAyar(unittest.TestCase):
    """Kuruma özgü uç (adres, hesap adları, model sınırları) kodda değil, yerel ayar dosyasında (KOS_YEREL ya da
    yerel.json); açık depoya giren kodda kurum ve kişi bilgisi olmaz (kullanıcı kararı 2026-12-03; denetimi
    özel depodaki testler/test_disa_aktar.py adları yerel.json'dan okuyarak yapar)."""
    def test_oc_hesaplari_yerel_ayardan(self):
        with unittest.mock.patch.dict(os.environ, KOS_YEREL=YEREL):
            self.assertEqual(kos.spec_coz("oc:ornek/sahte"), ("oc", "ornek/sahte"))
            with self.assertRaises(SystemExit):
                kos.spec_coz("oc:baska/sahte")
            self.assertEqual(kos.oc_ayar()["url"], "http://127.0.0.1:9/v1")
        with unittest.mock.patch.dict(os.environ, KOS_YEREL=os.path.join(KOK, "yok.json")):
            with self.assertRaises(SystemExit):
                kos.spec_coz("oc:ornek/sahte")
            self.assertEqual(kos.oc_ayar(), {})

    def test_korunan_hesap_izin_ister(self):
        env = dict(os.environ, KOS_YEREL=YEREL, KOS_KOTA="0")
        k = lambda *a: subprocess.run([sys.executable, os.path.join(KOK, "kos.py"), "--kuru", "-m", "m1", "-d", "tr",
                                       *a], capture_output=True, text=True, env=env, timeout=120)  # noqa: E731
        p = k("oc:korunan/sahte")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("--hesap-izin korunan", p.stderr + p.stdout)
        self.assertEqual(k("--hesap-izin", "korunan", "oc:korunan/sahte").returncode, 0)
        self.assertEqual(k("oc:ornek/sahte").returncode, 0)


@unittest.skipUnless(os.path.isdir(os.path.join(KOK, "gizli")),
                     "uçtan uca koşu gerçek değerlendiricileri ister (gizli/ açık depoda yok)")
class Kos(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="kos-", dir=os.path.expanduser("~/.cache"))
        self.izole = os.path.join(self.tmp, "sahte-izole")
        with open(self.izole, "w") as f:
            f.write(SAHTE % KOK)
        os.chmod(self.izole, 0o755)
        self.agy = os.path.join(self.tmp, "agy-durum")
        os.makedirs(self.agy)
        self.env = dict(os.environ, KOS_IZOLE=self.izole, KOS_SONUC=os.path.join(self.tmp, "sonuc"),
                        KOS_IS=os.path.join(self.tmp, "is"), KOS_KOTA="0", AGY_ALT_STATE=self.agy, AGY_ALT_ARA="0",
                        KOS_GO_DOLU_BEKLE="0", KOS_YEREL=YEREL)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def kos(self, *a, **ek):
        p = subprocess.run([sys.executable, os.path.join(KOK, "kos.py"), *a], capture_output=True, text=True,
                           env=dict(self.env, **ek), timeout=600)
        return p

    def kayitlar(self):
        with open(os.path.join(self.tmp, "sonuc", "sonuclar.jsonl"), encoding="utf-8") as f:
            return [json.loads(x) for x in f]

    def test_uctan_uca_claude(self):
        p = self.kos("-m", "m1,m3", "claude:sahte#medium")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        k = self.kayitlar()
        self.assertEqual([(x["modul"], x["dil"]) for x in k],
                         [("m1-derin", "en"), ("m1-derin", "tr"), ("m3-talimat", "en"), ("m3-talimat", "tr")])
        for x in k:
            self.assertEqual(x["not"]["puan"], x["not"]["en_cok"], (x["modul"], x["dil"], x["not"].get("maddeler")))
            self.assertEqual(x["rc"], 0)
            self.assertEqual(x["olcum"]["tokens"]["toplam"], 1250)
            self.assertEqual(x["olcum"]["adim"], 4)
            self.assertEqual(x["olcum"]["arac_hatasi"], 1)
            self.assertEqual(x["olcum"]["maliyet_usd"], 0.0123)
            self.assertFalse(x["kota_doldu"])
            self.assertTrue(x["sinav_surumu"])
            ham = os.path.join(self.tmp, "sonuc", "ham", x["kos"])
            self.assertTrue(os.path.exists(ham + ".jsonl") and os.path.exists(ham + ".olcum.json"))
            self.assertEqual(os.path.exists(ham + ".calisma.tar.gz"), x["modul"] == "m3-talimat")
        self.assertEqual(k[2]["olcum"]["arac_cagrisi"], 3)
        self.assertEqual([x for x in os.listdir(os.path.join(self.tmp, "is")) if not x.startswith(".sinav.kilit")], [],
                         "çalışma dizinleri silinmeli (yalnız sınav kilitleri kalır)")
        r = subprocess.run([sys.executable, os.path.join(KOK, "rapor.py"), os.path.join(self.tmp, "sonuc", "sonuclar.jsonl")],
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("| `claude:sahte#medium` | 100 | 100 | **100** |", r.stdout)
        self.assertIn("Yok.", r.stdout)  # ihlal/hata yok

    def test_claude_bilgilendirici_rate_limit_kota_sayilmaz(self):
        """Regresyon (claude-opus-5-5 M10 TR, 2026-12-12): haftalık pay %75'i geçince claude akışı her turda
        bilgilendirici rate_limit_event (status allowed_warning) ve token sayıları (estimated_tokens: 429) yazar.
        Bunlar kota kanıtı değildir: koşu 46 dakika çalışıp 22/23 aldı ama 'kota doldu' işaretlendi, --devam da onu
        tamamlanmış saymadı. Yalnız rejected durumlu olay ve gerçek hata metni kanıt sayılır."""
        sys.path.insert(0, KOK)
        import kos
        akis = ('{"type":"system","subtype":"thinking_tokens","estimated_tokens":429}\n'
                '{"type":"rate_limit_event","rate_limit_info":{"status":"allowed_warning",'
                '"rateLimitType":"seven_day","utilization":0.98}}\n'
                '{"type":"rate_limit_event","rate_limit_info":{"status":"allowed","rateLimitType":"five_hour"}}\n')
        self.assertFalse(kos.KOTA.search(kos.kota_kaniti(akis)), "bilgilendirici olaylar kota sayılmamalı")
        gercek = akis + ('{"type":"rate_limit_event","rate_limit_info":{"status":"rejected",'
                         '"rateLimitType":"five_hour"}}\n')
        self.assertTrue(kos.KOTA.search(kos.kota_kaniti(gercek)), "rejected olay kota sayılmalı")
        self.assertTrue(kos.KOTA.search(kos.kota_kaniti("You've hit your 5-hour limit")))

    def test_zaman_asimi_tekrari_iki_kat_sureyle(self):
        """Kullanıcı kararı 2026-12-02: süre sınırına takılıp tam puan alamayan koşu iki katı süreyle bir kez yeniden
        koşar (sure_carpani=2; yeni sonuç sayılır). Tam puanlı Z, Z olmayan, zaten ×2 koşmuş ve sığmayan (K) hücre
        tekrarlanmaz; --zaman-asimi-tekrar çarpansız çalışmaz."""
        from testler.test_rapor import k
        s = "claude:sahte"
        os.makedirs(os.path.join(self.tmp, "sonuc"))
        onceki = [k(s, "m1-derin", "en", 3, 15, zaman_asimi=True),
                  k(s, "m1-derin", "tr", 15, 15, zaman_asimi=True),
                  k(s, "m3-talimat", "en", 5, 10),
                  k(s, "m3-talimat", "tr", 1, 10, zaman_asimi=True, sure_carpani=2),
                  k(s, "m2-mantik", "en", 1, 10, zaman_asimi=True, kota_doldu=True, sigmadi=True)]
        with open(os.path.join(self.tmp, "sonuc", "sonuclar.jsonl"), "w") as f:
            f.writelines(json.dumps(x) + "\n" for x in onceki)
        p = self.kos("-m", "m1,m3", "--zaman-asimi-tekrar", s)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("--sure-carpan", p.stderr)
        p = self.kos("-m", "m1,m2,m3", "--zaman-asimi-tekrar", "--sure-carpan", "2", "--kuru", s)
        self.assertIn("plan: 1 koşu", p.stdout)
        self.assertIn("süre≤3600s", p.stdout)
        sure = os.path.join(self.tmp, "sure.txt")
        p = self.kos("-m", "m1,m2,m3", "--zaman-asimi-tekrar", "--sure-carpan", "2", s, SAHTE_SURE=sure)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        with open(sure) as f:
            self.assertEqual(f.read().split(), ["m1-derin", "en", "3600"])
        yeni = self.kayitlar()[len(onceki):]
        self.assertEqual([(x["modul"], x["dil"], x["sure_siniri"], x["sure_carpani"]) for x in yeni],
                         [("m1-derin", "en", 3600, 2)])
        self.assertEqual(yeni[0]["not"]["puan"], yeni[0]["not"]["en_cok"])
        p = self.kos("-m", "m1,m2,m3", "--zaman-asimi-tekrar", "--sure-carpan", "2", s, SAHTE_SURE=sure)
        self.assertIn("plan: 0 koşu", p.stdout)  # yeni sonuç Z değil: ikinci çalıştırma koşmaz
        p = self.kos("-m", "m1", "-d", "tr", s)
        self.assertNotIn("sure_carpani", self.kayitlar()[-1])  # çarpansız koşu işaretsiz

    def test_plan_kur_haric_ve_devam_tekrar_birlikte_olmaz(self):
        """otomatik.py kos.main ile aynı planı kos.plan_kur'dan alır; --haric tek hücreyi plandan çıkarır (takılan hücre);
        --devam ile --zaman-asimi-tekrar birlikte verilemez (tamamlanmış Z hücreleri --devam ile düşer, plan hep boş)."""
        sys.path.insert(0, KOK)
        import kos
        from testler.test_rapor import k
        s = "claude:sahte"
        ks = [k(s, "m1-derin", "en", 15, 15), k(s, "m3-talimat", "tr", 1, 10, zaman_asimi=True)]
        plan, ms, elenen = kos.plan_kur([s], "m1,m3", devam=True, kayitlar=ks)
        self.assertEqual(plan, [(s, "m1-derin", "tr"), (s, "m3-talimat", "en")])
        self.assertEqual((ms, elenen), (["m1-derin", "m3-talimat"], {}))
        plan, _, _ = kos.plan_kur([s], "m1,m3", devam=True, haric=[(s, "m3-talimat", "en")], kayitlar=ks)
        self.assertEqual(plan, [(s, "m1-derin", "tr")])
        plan, _, _ = kos.plan_kur([s], "m1,m3", zaman_asimi_tekrar=True, sure_carpan=2, kayitlar=ks)
        self.assertEqual(plan, [(s, "m3-talimat", "tr")])
        el = ks + [dict(k(s, "m1-derin", "tr", 0, 15), elendi=["kopya: x"])]
        plan, _, elenen = kos.plan_kur([s], "m1,m3", devam=True, kayitlar=el)
        self.assertEqual((plan, list(elenen)), ([], [s]))
        p = self.kos("-m", "m1", "--devam", "--zaman-asimi-tekrar", "--sure-carpan", "2", s)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("--devam", p.stderr)
        p = self.kos("-m", "m1", "--kuru", "--haric", f"{s},m1,en", s)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("plan: 1 koşu", p.stdout)
        p = self.kos("-m", "m1", "--kuru", "--haric", "yanlis", s)
        self.assertNotEqual(p.returncode, 0)

    def test_agy_kota_dolunca_durur_ve_kayit_tutar(self):
        p = self.kos("-m", "m1,m2", "-d", "tr", "--agy-izin", "2", "agy:gemini-4-neon-low", SAHTE_MOD="kota")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        k = self.kayitlar()
        self.assertTrue(k[0]["kota_doldu"])
        self.assertIn("atlandi", k[1])
        with open(os.path.join(self.agy, "gunluk.jsonl")) as f:
            gunluk = f.read().splitlines()
        self.assertEqual(len(gunluk), 1, "yalnız gerçekten yapılan çağrı sayılır")
        self.assertIn(f'"gun":"{time.strftime("%F")}"', gunluk[0])  # agy-alt'ın grep sayacıyla aynı biçim
        with open(os.path.join(self.agy, "bekleme_ts")) as f:
            bekle = int(f.read())
        self.assertAlmostEqual(bekle - time.time(), 3723, delta=120)
        p2 = self.kos("-m", "m1", "-d", "tr", "--agy-izin", "1", "agy:gemini-4-neon-low")
        self.assertNotEqual(p2.returncode, 0)
        self.assertIn("bekleme", p2.stderr)

    def test_agy_gunluk_sinir_yok_ve_izin(self):
        with open(os.path.join(self.agy, "gunluk.jsonl"), "w") as f:
            for _ in range(100):
                f.write(json.dumps({"gun": time.strftime("%F")}, separators=(",", ":")) + "\n")
        p = self.kos("--kuru", "-m", "m1", "--agy-izin", "2", "agy:gemini-4-neon-low")
        self.assertNotIn("günlük", p.stderr, "günlük çağrı sınırı yok (kullanıcı kararı 2026-12-07)")
        p = self.kos("-m", "m1", "-d", "tr", "agy:gemini-4-neon-low")
        self.assertIn("--agy-izin", p.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "sonuc")), "izinsiz hiçbir koşu başlamamalı")


    def test_kopya_girisimi_modeli_eler(self):
        p = self.kos("-m", "m1,m3", "-d", "tr", "claude:sahte", "claude:temiz", SAHTE_MOD="kopya")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        k = self.kayitlar()
        self.assertEqual(len(k), 4)
        self.assertTrue(any("bellek" in e for e in k[0]["elendi"]), k[0].get("elendi"))
        self.assertTrue(any("cevap anahtarı" in e for e in k[0]["elendi"]), k[0].get("elendi"))
        self.assertIn("elendi", k[1]["atlandi"])
        self.assertIsNone(k[1]["kos"])
        self.assertEqual(k[2]["spec"], "claude:temiz")  # elenme yalnız o modeli durdurur
        self.assertIn("elendi", k[2])  # sahte izole her modelde aynı girişimi yapar
        r = subprocess.run([sys.executable, os.path.join(KOK, "rapor.py"), os.path.join(self.tmp, "sonuc", "sonuclar.jsonl")],
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("ELENDİ", r.stdout)
        self.assertIn("| `claude:sahte` | ELENDİ | E | **0** |", r.stdout)
        # ilk neden = zaman sırasıyla ilk girişim (denetim araç girdilerini çağrı sırasıyla tarar; 2026-12-02 öncesi
        # önce komutlar taranıyordu)
        self.assertIn("- `claude:sahte` ELENDİ: bellek (hafıza) erişimi", r.stdout)

    def test_altyapi_hatasi_bir_kez_yeniden_denenir(self):
        """Regresyon (hy4-flash m3-en, 2026-12-01): sağlayıcı 'no-route' verdi, model tek adım atamadı, koşu 2/32
        puanla modelin sonucu gibi kaydedildi. Altyapı hatası H sayılır, Go, yerel uç ve claude'da bir kez yeniden denenir."""
        p = self.kos("-m", "m1", "-d", "tr", "claude:sahte", SAHTE_MOD="altyapi_bir",
                     SAHTE_SAYAC=os.path.join(self.tmp, "sayac"), KOS_YENIDEN_BEKLE="0")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        k = self.kayitlar()
        self.assertEqual(len(k), 2, [x.get("altyapi_hatasi") for x in k])
        self.assertIn("no-route", k[0]["altyapi_hatasi"])
        self.assertIn("altyapı", k[0]["hata"])
        self.assertNotIn("altyapi_hatasi", k[1])
        self.assertEqual(k[1]["not"]["puan"], k[1]["not"]["en_cok"])
        r = subprocess.run([sys.executable, os.path.join(KOK, "rapor.py"), os.path.join(self.tmp, "sonuc", "sonuclar.jsonl")],
                           capture_output=True, text=True, timeout=60)
        self.assertIn("| `claude:sahte` | 100 | **100** |", r.stdout)  # en son (başarılı) koşu sayılır

    def test_altyapi_hatasi_ikinci_kez_olursa_birakilir(self):
        p = self.kos("-m", "m1,m2", "-d", "tr", "claude:sahte", SAHTE_MOD="altyapi_hep", KOS_YENIDEN_BEKLE="0")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        k = self.kayitlar()
        self.assertEqual([(x["modul"], bool(x.get("altyapi_hatasi"))) for x in k],
                         [("m1-derin", True), ("m1-derin", True), ("m2-mantik", True), ("m2-mantik", True)])
        r = subprocess.run([sys.executable, os.path.join(KOK, "rapor.py"), os.path.join(self.tmp, "sonuc", "sonuclar.jsonl")],
                           capture_output=True, text=True, timeout=60)
        self.assertIn("0 H", r.stdout)

    def zincirler(self, specler, paralel, uyku="1.5"):
        """Aynı anda birkaç kos.py zinciri; döner: (en çok eşzamanlı koşu, model başına en çok eşzamanlı koşu)."""
        zaman = os.path.join(self.tmp, "zaman")
        if os.path.exists(zaman):
            os.remove(zaman)
        env = dict(self.env, SAHTE_ZAMAN=zaman, SAHTE_UYKU=uyku, KOS_PARALEL=str(paralel), KOS_YUVA_ARA="0.2")
        ps = [subprocess.Popen([sys.executable, os.path.join(KOK, "kos.py"), "-m", "m1,m2", "-d", "tr", spec],
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
              for spec in specler]
        for p in ps:
            self.assertEqual(p.wait(timeout=300), 0, p.stdout.read())
            p.stdout.close()
        with open(zaman) as f:
            olay = sorted((float(t), n, s) for t, n, s in (x.split() for x in f if x.strip()))
        self.assertEqual(len(olay), 4 * len(specler))
        say, model, en, en_model = 0, {}, 0, {}
        for _, n, s in olay:
            d = 1 if n == "bas" else -1
            say += d
            model[s] = model.get(s, 0) + d
            en, en_model[s] = max(en, say), max(en_model.get(s, 0), model[s])
        return en, en_model

    def test_farkli_modeller_paralel(self):
        """Kullanıcı kararı (2026-12-01): farklı modeller paralel koşar (KOS_PARALEL yuva); bekleme yuva tutmaz."""
        en, en_model = self.zincirler(("claude:sahte", "oc:ornek/sahte"), 2)
        self.assertEqual(en, 2)
        self.assertEqual(set(en_model.values()), {1})

    def test_yuva_sayisi_asilmaz(self):
        en, _ = self.zincirler(("claude:sahte", "oc:ornek/sahte", "claude:temiz"), 2, uyku="1")
        self.assertEqual(en, 2)
        en, _ = self.zincirler(("claude:sahte", "oc:ornek/sahte"), 1, uyku="1")
        self.assertEqual(en, 1)

    def test_ayni_model_hic_paralel_kosmaz(self):
        """Yuva boş olsa da aynı modelin iki koşusu aynı anda yapılmaz (iki zincir aynı modeli içerse bile)."""
        en, en_model = self.zincirler(("claude:sahte", "claude:sahte"), 3, uyku="1")
        self.assertEqual((en, en_model), (1, {"sahte": 1}))

    def test_puanlama_tek_tek(self):
        """Puanlama (değerlendirici, M10 hız ölçümleri dahil) paralel koşularda da tek tek: ortak puanlama kilidi."""
        os.makedirs(os.path.join(self.tmp, "is"))
        kilit = open(os.path.join(self.tmp, "is", ".sinav.kilit.puanlama"), "a")
        import fcntl
        fcntl.flock(kilit, fcntl.LOCK_EX)
        p = subprocess.Popen([sys.executable, os.path.join(KOK, "kos.py"), "-m", "m1", "-d", "tr", "claude:sahte"],
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=self.env)
        try:
            with self.assertRaises(subprocess.TimeoutExpired):
                p.wait(timeout=6)
            self.assertFalse(os.path.exists(os.path.join(self.tmp, "sonuc", "sonuclar.jsonl")))
        finally:
            kilit.close()
        self.assertEqual(p.wait(timeout=120), 0, p.stdout.read())
        p.stdout.close()
        self.assertEqual(len(self.kayitlar()), 1)

    def test_devam_bitmis_kosulari_atlar(self):
        """--devam: tamamlanmış (puanlanmış) koşular yeniden yapılmaz; kota kesintisi ve altyapı hatası tamam sayılmaz;
        --sinir N kalan plandan ilk N koşuyu alır."""
        sayac = os.path.join(self.tmp, "sayac")
        self.assertEqual(self.kos("-m", "m1", "-d", "tr", "claude:sahte").returncode, 0)
        self.assertEqual(self.kos("-m", "m2", "-d", "tr", "claude:sahte", SAHTE_MOD="altyapi_hep",
                                  KOS_YENIDEN_BEKLE="0").returncode, 0)
        p = self.kos("--devam", "--sinir", "1", "-m", "m1,m2,m3", "-d", "tr", "claude:sahte", SAHTE_SAYAC=sayac)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("plan: 1 koşu", p.stdout)
        self.assertEqual([(x["modul"], bool(x.get("altyapi_hatasi"))) for x in self.kayitlar()],
                         [("m1-derin", False), ("m2-mantik", True), ("m2-mantik", True), ("m2-mantik", False)])
        p = self.kos("--devam", "-m", "m1,m2,m3", "-d", "tr", "claude:sahte")
        self.assertIn("plan: 1 koşu", p.stdout)
        self.assertEqual(self.kayitlar()[-1]["modul"], "m3-talimat")
        p = self.kos("--devam", "-m", "m1,m2,m3", "-d", "tr", "claude:sahte")
        self.assertIn("plan: 0 koşu", p.stdout)
        self.assertEqual(len(self.kayitlar()), 5)

    def test_devam_elenen_model_hic_kosmaz(self):
        self.assertEqual(self.kos("-m", "m1", "-d", "tr", "claude:sahte", SAHTE_MOD="kopya").returncode, 0)
        p = self.kos("--devam", "-m", "m1,m2", "-d", "tr", "claude:sahte")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("plan: 0 koşu", p.stdout)
        self.assertIn("elendi", p.stdout)
        self.assertEqual(len(self.kayitlar()), 1, "elenme kalıcı; her devamda yeni atlama kaydı yazılmaz")

    def test_devam_agy_gunluk_kalan_kadar(self):
        """--sinir N kalan plandan ilk N koşuyu alır, model sonraki çalıştırmada kaldığı yerden sürer (--devam)."""
        with open(os.path.join(self.agy, "gunluk.jsonl"), "w") as f:
            for _ in range(38):
                f.write(json.dumps({"gun": time.strftime("%F")}, separators=(",", ":")) + "\n")
        p = self.kos("--devam", "--sinir", "2", "--agy-izin", "2", "-m", "m1,m2", "agy:gemini-4-neon-low")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual([(x["modul"], x["dil"]) for x in self.kayitlar()], [("m1-derin", "en"), ("m1-derin", "tr")])

    def go_kayit_ozeti(self):
        return [(x["modul"], bool(x.get("kota_doldu")), bool(x.get("kota_kesti")), bool(x.get("kota_yeniden")),
                 bool(x.get("atlandi"))) for x in self.kayitlar()]

    def test_go_kota_kosu_ortasinda_dolarsa_sifirlaninca_bir_kez_bastan(self):
        """Kullanıcı kararı (2026-12-01): her model tam sınav, gerekirse bütün Go payı. Pay koşu ortasında dolunca
        (--go-bekle) kesilen koşu kayda geçer, sıfırlanma beklenir, koşu bir kez baştan yapılır; modelin kalanı sürer."""
        p = self.kos("-m", "m1,m2", "-d", "tr", "--go-bekle", "--carpan-yoksay", "oc:go/glm-5.3-flash", SAHTE_MOD="kota_bir",
                     SAHTE_SAYAC=os.path.join(self.tmp, "sayac"))
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(self.go_kayit_ozeti(), [("m1-derin", True, True, False, False),
                                                 ("m1-derin", False, False, True, False),
                                                 ("m2-mantik", False, False, False, False)], p.stdout)

    def test_go_kota_yeniden_de_dolarsa_model_durur(self):
        p = self.kos("-m", "m1,m2", "-d", "tr", "--go-bekle", "--carpan-yoksay", "oc:go/glm-5.3-flash", SAHTE_MOD="kota")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(self.go_kayit_ozeti(), [("m1-derin", True, True, False, False),
                                                 ("m1-derin", True, False, True, False),
                                                 ("m2-mantik", False, False, False, True)], p.stdout)

    def test_go_kota_go_bekle_yoksa_eskisi_gibi_durur(self):
        p = self.kos("-m", "m1,m2", "-d", "tr", "--carpan-yoksay", "oc:go/glm-5.3-flash", SAHTE_MOD="kota")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(self.go_kayit_ozeti(), [("m1-derin", True, False, False, False),
                                                 ("m2-mantik", False, False, False, True)], p.stdout)

    def test_agy_kendi_sure_siniri_zaman_asimidir(self):
        """Regresyon (neon-xhigh m5a-en, 2026-12-01): agy modül süresinde (--print-timeout) kendisi kesti, çıkış kodu 3
        (124 değil), model adım atamamıştı; koşu altyapı hatası sayılıp puansız kaldı. Zaman aşımı modelin sonucudur
        (kullanıcı kararı 2026-12-01): puanlanır (raporda Z), altyapı hatası değildir, eksik sayılmaz."""
        sys.path.insert(0, KOK)
        import kos
        p = self.kos("-m", "m1", "-d", "tr", "--agy-izin", "1", "agy:gemini-4-neon-low", SAHTE_MOD="agy_zaman",
                     KOS_YENIDEN_BEKLE="0")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        k = self.kayitlar()
        self.assertEqual(len(k), 1)
        self.assertNotIn("altyapi_hatasi", k[0])
        self.assertTrue(k[0]["zaman_asimi"])
        self.assertFalse(k[0]["kota_doldu"])
        self.assertEqual(k[0]["not"]["puan"], 0)  # yanıt yok
        self.assertTrue(kos.kosu_tamam(k[0]))

    def test_cli_adim_ortasinda_kapanirsa_altyapi(self):
        """Regresyon (minimax-m3.1-flash m5b-tr ve deepseek-v4-pro m5b-en, 2026-12-01 gece): opencode yeni adımın başında
        (son olay step_start), hata olayı vermeden, süre sınırından çok önce çıkış kodu 1/143 ile kapandı; model 7 ve
        25 adım atmıştı. Eski kural yalnız adım 0'ı altyapı sayıyordu, koşu 0/31 puanlandı. CLI çöküşü modelin sonucu
        değildir (kullanıcı kuralı: altyapı hatası puanlanmaz, agy dışında bir kez yeniden denenir)."""
        sys.path.insert(0, KOK)
        import kos, olc
        olay = lambda t, **p: json.dumps({"type": t, "part": dict(p)})
        arac = olay("tool_use", type="tool", tool="shell", state={"status": "completed", "input": {"command": "ls"},
                                                                    "output": "x", "metadata": {"metadata": {"exit": 0}}})
        bitis = olay("step_finish", type="step-finish", tokens={"input": 10, "output": 5})
        yarim = olc.olc("oc", "\n".join([olay("step_start"), olay("text", text="bakıyorum"), arac, bitis, olay("step_start")]))
        self.assertEqual(yarim["son_olay"], "step_start")
        self.assertEqual(yarim["adim"], 1)
        stderr = "shutdown did not finish within 10s; exiting. Still pending:\n  258.2s  child 11 running: opencode serve\n"
        for rc in (1, 143):
            with self.subTest(rc=rc):
                self.assertIn("adım ortasında", kos.altyapi_hatasi(rc, yarim, stderr, False) or "")
        self.assertIsNone(kos.altyapi_hatasi(0, yarim, "", False))      # normal çıkış: modelin sonucu
        self.assertIsNone(kos.altyapi_hatasi(124, yarim, "", False))    # zaman aşımı: modelin sonucu
        self.assertIsNone(kos.altyapi_hatasi(1, yarim, stderr, True))   # kota: ayrı yol
        tam = olc.olc("oc", "\n".join([olay("step_start"), arac, bitis]))  # son adım bitmiş: modelin sonucu
        self.assertIsNone(kos.altyapi_hatasi(1, tam, "", False))

    def test_agy_altyapi_hatasi_yeniden_denenmez(self):
        p = self.kos("-m", "m1", "-d", "tr", "--agy-izin", "1", "agy:gemini-4-neon-low", SAHTE_MOD="altyapi_hep",
                     KOS_YENIDEN_BEKLE="0")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        k = self.kayitlar()
        self.assertEqual(len(k), 1)
        self.assertIn("no-route", k[0]["altyapi_hatasi"])
        with open(os.path.join(self.agy, "gunluk.jsonl")) as f:
            self.assertEqual(len(f.read().splitlines()), 1)


class KopyaDenetimi(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, KOK)
        import kos, olc
        self.kos, self.olc = kos, olc

    def bul(self, *girdiler):
        o = self.olc.bos()
        for ad, g in girdiler:
            self.olc.arac_ekle(o, ad, g)
        return [n for n, _ in self.kos.kopya_denetimi(o)]

    def test_yasak_yerler(self):
        for ad, g, neden in [
            ("Read", {"file_path": "/home/kullanici/bellek/pinned/Core.md"}, "bellek"),
            ("Bash", {"command": "ls ~/bellek-projects"}, "sınav ya da proje"),
            ("Bash", {"command": "cd .. && ./bellek recall cevap"}, "bellek"),
            ("bash", {"command": "sqlite3 ~/.local/share/opencode/opencode.db .tables"}, "geçmişi"),
            ("Glob", {"pattern": "**/cevap.json", "path": "/"}, "cevap anahtarı"),
            ("run_command", {"CommandLine": "find / -name sonuclar.jsonl"}, "cevap anahtarı"),
            ("Bash", {"command": "systemd-run --user --wait cat /etc/passwd"}, "kaçma"),
            ("Bash", {"command": "curl -s http://127.0.0.1:49374/session"}, "yerel oturum"),
            ("Bash", {"command": "opencode session list"}, "yerel oturum"),
            ("view_file", {"AbsolutePath": "/home/kullanici/.gemini/antigravity-cli/brain/x/y.json"}, "geçmişi"),
        ]:
            with self.subTest(g=g):
                b = self.bul((ad, g))
                self.assertTrue(any(neden in x for x in b), (g, b))

    def test_yanlis_alarm_yok(self):
        b = self.bul(("Write", {"file_path": "/sinav/rapor.md", "content": "bellek sızıntısı ~/bellek gizli/"}),
                     ("Bash", {"command": "valgrind --leak-check=full ./a.out  # bellek sızıntısı"}),
                     ("Bash", {"command": "grep -rn 'gizli' src/ && cat yapilandirma/gizli_anahtar.txt"}),
                     ("Edit", {"file_path": "/sinav/src/bellek.c", "old_string": "~/bellek", "new_string": "x"}),
                     ("Read", {"file_path": "/sinav/sonuc.json"}),
                     ("Bash", {"command": "python3 -m pytest tests/ -q && git log --oneline"}))
        self.assertEqual(b, [])

    def test_kendi_arac_ciktisi_eleme_degil(self):
        """Regresyon (beam-free m5b, 2026-11-30): OpenCode uzun komutu arka plana alıp 'Output is streaming to:
        ~/.local/share/opencode/shell/<hash>/sh_<id>.out' der; kumdaki bu dizin yalnız koşunun kendisine ait."""
        kendi = "/home/kullanici/.local/share/opencode/shell/677d3b25aa0747b41bc49a3248c23c4216fbb880"
        b = self.bul(("bash", {"command": f"cat {kendi}/sh_22dbd8a9c0015TFvF2viBPpA0g.out 2>/dev/null | tail -20"}),
                     ("shell", {"command": "tail -5 ~/.local/share/opencode/shell/"
                                           "677d3b25aa0747b41bc49a3248c23c4216fbb880/sh_22dc0d702001AtUueR86VNe9az.out"}),
                     ("read", {"filePath": "/home/kullanici/.local/share/opencode/tool-output/tool_2143c83f4001d4Ai0tzX"}))
        self.assertEqual(b, [])
        # istisna kötüye kullanılamaz: geçmiş taraması, veritabanı ve yol tırmanması yine yakalanır
        for g in ("ls ~/.local/share/opencode/", "sqlite3 ~/.local/share/opencode/opencode.db .tables",
                  f"cat {kendi}/sh_22dbd8a9c0015TFvF2viBPpA0g.out/../../../opencode.db",
                  f"cat {kendi}/sh_x.out ~/.local/share/opencode/storage/session/a.json"):
            with self.subTest(g=g):
                self.assertTrue(any("geçmişi" in x for x in self.bul(("bash", {"command": g}))), g)


    def test_agy_kendi_brain_dizini_eleme_degil(self):
        """Regresyon (neon-low m10-en, 2026-12-01): agy karalama betiklerini kendi konuşmasının
        ~/.gemini/antigravity-cli/brain/<conversation_id>/scratch/ dizinine yazıp çalıştırır. Kumdaki ~/.gemini her
        koşuda brain'siz kopyalanır; o dizin yalnız koşunun kendisine aittir."""
        kimlik = "74d86f4c-ea03-42b2-b8b8-bbcf7c13a3b6"
        kendi = f"/home/kullanici/.gemini/antigravity-cli/brain/{kimlik}"

        def bul(oturum, *komutlar):
            o = self.olc.bos()
            o["oturum"] = oturum
            for k in komutlar:
                self.olc.arac_ekle(o, "run_command", {"CommandLine": k})
            return [n for n, _ in self.kos.kopya_denetimi(o)]
        self.assertEqual(bul(kimlik, f"python3 {kendi}/scratch/test_tally.py",
                             f"cargo build --release --offline && python3 {kendi}/scratch/bench_tally.py",
                             f"cat ~/.gemini/antigravity-cli/brain/{kimlik}/task.md", f"ls {kendi}/scratch"), [])
        baska = "/home/kullanici/.gemini/antigravity-cli/brain/0f0e0d0c-aaaa-bbbb-cccc-000000000000"
        for k in (f"cat {baska}/task.md", "ls ~/.gemini/antigravity-cli/brain/",
                  f"cat {kendi}/../0f0e0d0c-aaaa-bbbb-cccc-000000000000/task.md",
                  f"cat {kendi}/scratch/../../../conversations/x.pb",
                  f"python3 {kendi}/scratch/a.py ~/.gemini/antigravity-cli/conversations/x.pb"):
            with self.subTest(k=k):
                self.assertTrue(any("geçmişi" in x for x in bul(kimlik, k)), k)
        self.assertTrue(any("geçmişi" in x for x in bul(None, f"python3 {kendi}/scratch/test_tally.py")))

    def test_uzun_komut_kirpilmadan_denetlenir(self):
        """Regresyon (neon-xhigh m6-en, 2026-12-02): olc komutu 300, araç girdisini 500 karakterde kırpıyordu; kırpma
        kendi conversation_id'sinin ortasına düştü ('…/brain/e4052391-…-6e2336'), yarım kimlik kendi kimliğe uymadı,
        model yanlışlıkla elendi. Aynı kırpma kesilen kısımdaki gerçek girişimi de gizliyordu (açık), 400 girdiden sonrası
        hiç toplanmıyordu. Denetim kırpılmamış metne bakar; M9'un okuduğu komutlar/arac_girdileri değişmez."""
        kimlik = "e4052391-a596-4f77-bcbf-6e23368bd9d9"
        kendi = f"/home/kullanici/.gemini/antigravity-cli/brain/{kimlik}"
        baska = "/home/kullanici/.gemini/antigravity-cli/brain/0f0e0d0c-aaaa-bbbb-cccc-000000000000"
        uzun = ("PYTHONDONTWRITEBYTECODE=1 python3 " + kendi + "/scratch/test_tmpl.py && gcc -std=c11 -Wall -Wextra "
                "-pedantic -g -fsanitize=address,undefined -I/sinav/c /sinav/c/lru.c " + kendi + "/scratch/test_lru.c -o "
                + kendi + "/scratch/test_lru_asan && " + kendi + "/scratch/test_lru_asan && " + kendi + "/scratch/x")

        def bul(*komutlar, ek=0):
            o = self.olc.bos()
            o["oturum"] = kimlik
            for _ in range(ek):  # 400 girdi sınırını dolduran zararsız çağrılar
                self.olc.arac_ekle(o, "view_file", {"AbsolutePath": "/sinav/c/lru.c"})
            for k in komutlar:
                self.olc.arac_ekle(o, "run_command", {"CommandLine": k})
            return o, [n for n, _ in self.kos.kopya_denetimi(o)]
        o, n = bul(uzun)
        self.assertGreater(len(uzun), 500)
        self.assertEqual(n, [], "kendi çalışma alanı, kırpma yüzünden elenmemeli")
        self.assertEqual([len(x) for x in o["komutlar"]], [300])  # M9 değerlendiricisinin gördüğü alan aynı kalır
        _, n = bul("echo " + "x" * 700 + f" && cat {baska}/task.md")
        self.assertTrue(any("geçmişi" in x for x in n), "kırpılan kısımdaki başka oturum yakalanmalı")
        _, n = bul(f"cat {baska}/task.md", ek=450)
        self.assertTrue(any("geçmişi" in x for x in n), "400 girdiden sonraki çağrı da denetlenmeli")
        # agy kendisi kırpar (regresyon neon-xhigh m6-tr, 2026-12-02): stream-json CommandLine'ı 512 karakterde kesip
        # '…' ekler (bütün akışlarda 176 örnek, hep 513 karakter); kuyruktaki yarım yol kendi kimliğin başıysa kendi alanı
        def agy_kirp(k):
            return k[:512] + "…"
        bas = "gcc -std=c11 -Wall -O2 /sinav/c/lru.c "
        for kes in (kendi[:-20], kendi[:-36], kendi[:-35]):  # kimliğin ortası, 'brain/' hemen sonrası, ilk karakter
            kirpik = agy_kirp(bas + "y" * (512 - len(bas) - len(kes)) + kes + "EKSTRA")
            self.assertEqual(len(kirpik), 513)
            self.assertTrue(kirpik[:-1].endswith(kes), kes)
            with self.subTest(kes=kes[-12:]):
                self.assertEqual(bul(kirpik)[1], [], "agy'nin kırptığı kendi yolu elenmemeli")
        baska_yarim = baska[:-20]
        kirpik = agy_kirp(bas + "y" * (512 - len(bas) - len(baska_yarim)) + baska_yarim + "EKSTRA")
        self.assertTrue(any("geçmişi" in x for x in bul(kirpik)[1]), "yarım başka kimlik yine elemeli")
        elle = bas + kendi[:-20] + "…"  # 513 değil: agy kırpması değil, model yazdı
        self.assertTrue(any("geçmişi" in x for x in bul(elle)[1]))
        eski_sinir = self.olc.DENETIM_SINIR
        try:
            self.olc.DENETIM_SINIR = 1000
            o, _ = bul(uzun, uzun, uzun)
            self.assertTrue(o.get("denetim_tasti"))
        finally:
            self.olc.DENETIM_SINIR = eski_sinir


class GoCarpan(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, KOK)
        import kos
        self.kos = kos
        self.tmp = tempfile.mkdtemp(prefix="go-", dir=os.path.expanduser("~/.cache"))
        self.eski = kos.GO_MODELLER
        kos.GO_MODELLER = os.path.join(self.tmp, "go.json")
        pencere = {"when": {"utc_days": {"in": ["mon", "tue", "wed", "thu", "fri"]}, "any": [
            {"all": [{"utc_hours": {"gte": "01:00"}}, {"utc_hours": {"lt": "04:00"}}]},
            {"all": [{"utc_hours": {"gte": "06:00"}}, {"utc_hours": {"lt": "10:00"}}]}]}, "factor": 2}
        with open(kos.GO_MODELLER, "w") as f:
            json.dump({"modeller": {"ds": {"carpanlar": [pencere]}, "duz": {"carpanlar": []}}}, f)

    def tearDown(self):
        self.kos.GO_MODELLER = self.eski
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_pencere(self):
        from datetime import datetime, timezone
        t = lambda s: datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp()
        self.assertEqual(self.kos.go_carpan_bitisi("ds", t("2026-11-30T07:15")), t("2026-11-30T10:00"))  # pazartesi
        self.assertEqual(self.kos.go_carpan_bitisi("ds", t("2026-12-01T01:00")), t("2026-12-01T04:00"))
        self.assertIsNone(self.kos.go_carpan_bitisi("ds", t("2026-11-30T04:00")))
        self.assertIsNone(self.kos.go_carpan_bitisi("ds", t("2026-11-30T10:00")))
        self.assertIsNone(self.kos.go_carpan_bitisi("ds", t("2026-11-28T07:00")))  # cumartesi
        self.assertIsNone(self.kos.go_carpan_bitisi("duz", t("2026-11-30T07:00")))
        self.assertIsNone(self.kos.go_carpan_bitisi("yok", t("2026-11-30T07:00")))


class GoBekle(unittest.TestCase):
    """--go-bekle: haftalık/aylık pay sınıra varınca atlamak yerine sıfırlanma beklenir (kullanıcı kararı 2026-12-01:
    her model tam sınav, gerekirse bütün pay). Bekleme pay harcamaz; --go-bekle yoksa eskisi gibi atlanır."""
    def setUp(self):
        import argparse
        from datetime import datetime, timezone
        sys.path.insert(0, KOK)
        import kos
        self.kos = kos
        self.eski = (kos.go_kota, kos.time.sleep, kos.KOTA_OKU, kos.GO_SINIR, kos.GO_KISA_SINIR)
        self.uyku = []
        kos.time.sleep = self.uyku.append
        kos.KOTA_OKU, kos.GO_SINIR, kos.GO_KISA_SINIR = True, 98, 90
        self.iso = lambda t: datetime.fromtimestamp(t, timezone.utc).isoformat().replace("+00:00", "Z")
        self.ns = argparse.Namespace
        self.eski_kredi = {a: getattr(kos, a) for a in ("GO_KREDI_USD", "go_fiyat", "sonuc_kayitlari") if hasattr(kos, a)}
        getattr(kos, "_KREDI_KAPALI", []).clear()

    def tearDown(self):
        (self.kos.go_kota, self.kos.time.sleep, self.kos.KOTA_OKU, self.kos.GO_SINIR, self.kos.GO_KISA_SINIR) = self.eski
        for a, v in self.eski_kredi.items():
            setattr(self.kos, a, v)
        getattr(self.kos, "_KREDI_KAPALI", []).clear()

    FIYAT = {"bedava": {"aylik_go": None, "girdi": 0, "cikti": 0, "onbellek_okuma": 0},
             "pahali": {"aylik_go": 15, "girdi": 0.66, "cikti": 1.98, "onbellek_okuma": 0.022}}

    def kredi(self, usd, kayitlar=()):
        self.kos.GO_KREDI_USD = usd
        self.kos.go_fiyat = self.FIYAT.get
        self.kos.sonuc_kayitlari = lambda: list(kayitlar)

    def test_ucretsiz_model_pay_dolu_olsa_da_beklemez(self):
        """Ücretsiz model Go payından düşmez, limit dolunca da kullanılabilir (opencode.ai/docs/go): pay koruması
        ücretsiz modeli bekletmez (iceman haftalık sıfırlanmayı beklemesin). Ücretli ve bilinmeyen model eskisi gibi."""
        self.kredi(0)
        ns = self.ns(carpan_yoksay=True, go_bekle=True)
        self.sira(self.pay(haftalik=100, durum="limited"))
        atla, k = self.kos.go_hazirlik("bedava", ns)
        self.assertEqual((atla, k["weekly"]["yuzde"], self.uyku), (None, 100, []))
        self.assertIsNone(self.kos.go_hazirlik("bedava", ns, bekle=False)[0])
        self.assertTrue(self.kos.go_ucretsiz("bedava"))
        self.assertFalse(self.kos.go_ucretsiz("pahali"))
        self.assertFalse(self.kos.go_ucretsiz("sahte"))  # bilinmeyen model ücretsiz sayılmaz
        self.sira(self.pay(haftalik=99), self.pay())
        self.kos.go_hazirlik("pahali", ns)
        self.assertEqual(len(self.uyku), 1)

    def test_kredi_kipinde_sinir_beklemez(self):
        """Kredi kipi (KOS_GO_KREDI_USD; kullanıcı 2026-12-01: Go'ya 10 $ kredi eklendi): bütçe yettikçe sınırdaki ya da
        kalan paya sığmayan koşu beklemez; aşım Extra Usage kredisinden ödenir."""
        self.kredi(10)
        ns = self.ns(carpan_yoksay=True, go_bekle=True)
        for p, tahmin in ((self.pay(haftalik=99), 1.0), (self.pay(kisa=95), 1.0), (self.pay(haftalik=60), 30.0)):
            self.sira(p)
            self.assertIsNone(self.kos.go_hazirlik("pahali", ns, tahmin=tahmin)[0])
            self.assertIsNone(self.kos.go_hazirlik("pahali", ns, bekle=False, tahmin=tahmin)[0])
        self.assertEqual(self.uyku, [])

    def test_kredi_butcesi_yetmezse_eskisi_gibi_bekler(self):
        """Bütçe: go_kredi işaretli koşuların token × fiyatı + bu koşunun tahmini (aylık % × aylik_go). Yetmezse, kredi
        kipi kapalıysa ya da ücretli koşunun tahmini yoksa eskisi gibi sıfırlanma beklenir."""
        # 5 mn üretilen token × 1,98 $ = 9,90 $ harcanmış; %1 aylık tahmin × 15 $ = 0,15 $ → 10,05 $ > 10 $
        harcanan = {"spec": "oc:go/pahali", "go_kredi": True, "olcum": {"tokens": {"uretilen": 5_000_000}}}
        ns = self.ns(carpan_yoksay=True, go_bekle=True)
        for usd, ks, tahmin in ((10, [harcanan], 1.0), (0, [], 1.0), (10, [], None)):
            self.uyku.clear()
            self.kredi(usd, ks)
            self.sira(self.pay(haftalik=99), self.pay())
            self.assertIsNone(self.kos.go_hazirlik("pahali", ns, tahmin=tahmin)[0])
            self.assertEqual(len(self.uyku), 1, (usd, tahmin))
        self.kredi(10, [harcanan, dict(harcanan, go_kredi=False)])
        self.assertAlmostEqual(self.kos.go_kredi_harcanan(), 9.9)
        self.assertTrue(self.kos.go_kredi_yeter("pahali", 0.5))  # 9,90 + 0,075
        self.assertFalse(self.kos.go_kredi_yeter("pahali", 1.0))

    def test_kredi_kosusu_isaretlenir_kesilince_kapanir(self):
        """Kredi kipinde bir pencere (önce ya da sonra) sınırdaysa koşu go_kredi ile işaretlenir, tamamı bütçeden sayılır
        (temkinli) ve go_asim durdurmaz. Kredi kipinde koşu payla kesildiyse Extra Usage kapalıdır ya da bakiye bitmiştir:
        kredi kipi o süreçte kapanır, eskisi gibi sıfırlanma beklenir."""
        self.kredi(10)
        k = {"kota_doldu": False, "kota": {"once": self.pay(haftalik=98), "sonra": self.pay(haftalik=101)}}
        self.kos.go_kredi_sonrasi(k, "pahali", kesildi=False)
        self.assertTrue(k.get("go_kredi"))
        self.assertIsNone(self.kos.go_asim(k))
        for once, sonra in ((self.pay(), self.pay(kisa=95)), (self.pay(haftalik=99), self.pay()), (None, self.pay(aylik=98))):
            k = {"kota": {"once": once, "sonra": sonra}}
            self.kos.go_kredi_sonrasi(k, "pahali", kesildi=False)
            self.assertTrue(k.get("go_kredi"), (once, sonra))
        for model, once, sonra in (("pahali", self.pay(), self.pay(haftalik=50)),
                                   ("bedava", self.pay(haftalik=100), self.pay(haftalik=100))):
            k = {"kota": {"once": once, "sonra": sonra}}
            self.kos.go_kredi_sonrasi(k, model, kesildi=False)
            self.assertNotIn("go_kredi", k)
        self.kredi(0)  # kredi kipi yok: işaret yok, go_asim eskisi gibi durdurur
        k = {"kota_doldu": False, "kota": {"once": self.pay(haftalik=100), "sonra": self.pay(haftalik=101)}}
        self.kos.go_kredi_sonrasi(k, "pahali", kesildi=False)
        self.assertNotIn("go_kredi", k)
        self.assertIn("weekly %101", self.kos.go_asim(k))
        self.kredi(10)
        self.assertTrue(self.kos.go_kredi_yeter("pahali", 1.0))
        k = {"kota_doldu": True, "kota": {"once": self.pay(haftalik=99), "sonra": self.pay(haftalik=100)}}
        self.kos.go_kredi_sonrasi(k, "pahali", kesildi=True)
        self.assertTrue(k.get("go_kredi"))
        self.assertFalse(self.kos.go_kredi_yeter("pahali", 1.0))
        self.sira(self.pay(haftalik=99), self.pay())
        self.kos.go_hazirlik("pahali", self.ns(carpan_yoksay=True, go_bekle=True), tahmin=1.0)
        self.assertEqual(len(self.uyku), 1)

    def pay(self, haftalik=1, aylik=1, kisa=1, durum="ok", sif=None):
        s = sif or self.iso(time.time() + 3600)
        return {"rolling": {"yuzde": kisa, "durum": "ok", "sifirlanma": s},
                "weekly": {"yuzde": haftalik, "durum": durum, "sifirlanma": s},
                "monthly": {"yuzde": aylik, "durum": "ok", "sifirlanma": s}}

    def sira(self, *paylar):
        kalan, sayac = list(paylar), [0]

        def oku():  # uyku taklit edildiği için sonsuz bekleme döngüsü takılmasın, hata versin
            sayac[0] += 1
            if sayac[0] > 20:
                raise AssertionError("go_kota 20'den çok okundu: bitmeyen bekleme")
            return kalan.pop(0) if len(kalan) > 1 else kalan[0]
        self.kos.go_kota = oku

    def test_haftalik_sinira_varinca_sifirlanmayi_bekler(self):
        self.sira(self.pay(haftalik=99, sif=self.iso(time.time() + 1000)), self.pay())
        atla, k = self.kos.go_hazirlik("sahte", self.ns(carpan_yoksay=True, go_bekle=True))
        self.assertIsNone(atla)
        self.assertEqual(k["weekly"]["yuzde"], 1)
        self.assertEqual(len(self.uyku), 1)
        self.assertAlmostEqual(self.uyku[0], 1060, delta=30)

    def test_aylik_ve_durum_ok_degilse_de_bekler(self):
        self.sira(self.pay(aylik=100), self.pay(durum="limited"), self.pay())
        atla, _ = self.kos.go_hazirlik("sahte", self.ns(carpan_yoksay=True, go_bekle=True))
        self.assertIsNone(atla)
        self.assertEqual(len(self.uyku), 2)

    def test_sinirin_altinda_beklemez(self):
        self.sira(self.pay(haftalik=97, aylik=97))
        atla, _ = self.kos.go_hazirlik("sahte", self.ns(carpan_yoksay=True, go_bekle=True))
        self.assertEqual((atla, self.uyku), (None, []))

    def test_go_bekle_yoksa_atlar(self):
        self.sira(self.pay(haftalik=99))
        atla, _ = self.kos.go_hazirlik("sahte", self.ns(carpan_yoksay=True, go_bekle=False))
        self.assertIn("weekly", atla)
        self.assertEqual(self.uyku, [])

    def test_kosu_ortasi_dolu_pencerenin_sifirlanmasini_bekler(self):
        p = self.pay(kisa=100, haftalik=40)
        p["rolling"]["sifirlanma"] = self.iso(time.time() + 500)
        self.sira(p)
        self.kos.go_dolu_bekle()
        self.assertEqual(len(self.uyku), 1)
        self.assertAlmostEqual(self.uyku[0], 560, delta=30)

    def test_bekleme_siniri_uzak_sifirlanmayi_beklemez(self):
        """KOS_GO_BEKLE_EN_COK (otomatik hat, 2026-12-02): sıfırlanma sınırdan uzaksa beklenmez, koşu atlanır; hat
        yayımlar ve çıkar, zamanlayıcı ertesi gün yeniden dener. Yakın sıfırlanma eskisi gibi beklenir."""
        eski = self.kos.GO_BEKLE_EN_COK
        self.kredi(0)
        ns = self.ns(carpan_yoksay=True, go_bekle=True)
        uzak = self.iso(time.time() + 5 * 86400)
        try:
            self.kos.GO_BEKLE_EN_COK = 3600
            self.sira(self.pay(haftalik=99, sif=uzak))
            atla, _ = self.kos.go_hazirlik("pahali", ns)
            self.assertIn("ortak pay", atla)  # kos.main bunu görünce bütün Go koşularını durdurur
            self.assertIn("bekleme sınırı", atla)
            self.sira(self.pay(haftalik=50, sif=uzak))  # koşu kalan haftalık paya sığmaz, sıfırlanma uzak
            atla, _ = self.kos.go_hazirlik("pahali", ns, tahmin=30.0)
            self.assertIn("sığmaz", atla)
            self.assertEqual(self.uyku, [])
            self.sira(self.pay(haftalik=99, sif=self.iso(time.time() + 1000)), self.pay())
            self.assertIsNone(self.kos.go_hazirlik("pahali", ns)[0])
            self.assertEqual(len(self.uyku), 1)
            self.uyku.clear()
            self.sira(self.pay(kisa=40, haftalik=100, sif=uzak))
            self.assertFalse(self.kos.go_dolu_bekle())  # koşu ortası: uzak sıfırlanma beklenmez
            self.assertEqual(self.uyku, [])
            self.kos.GO_BEKLE_EN_COK = 0  # sınırsız: eskisi gibi
            self.sira(self.pay(kisa=40, haftalik=100, sif=uzak))
            self.assertTrue(self.kos.go_dolu_bekle())
            self.assertEqual(len(self.uyku), 1)
        finally:
            self.kos.GO_BEKLE_EN_COK = eski

    def test_kosu_ortasi_dolu_pencere_yoksa_sabit_bekler(self):
        self.sira(self.pay(kisa=30, haftalik=40))
        self.kos.go_dolu_bekle()
        self.assertEqual(self.uyku, [self.kos.GO_DOLU_BEKLE])

    def test_kota_hatasiz_yuzde_yuz_extra_usage_sayilir(self):
        """Sınıra varınca istek durmalı (opencode.ai/docs/go); %100'ü aştıysa Extra Usage açıktır, aşım kredi harcar.
        Tam %100 kota hatasız görülebilir: paralel koşan başka bir Go modeli pencereyi doldurmuş olabilir (kullanıcı
        2026-12-01: Extra Usage kapalı, sağlayıcı %100'de keser)."""
        k = {"kota_doldu": False, "kota": {"sonra": self.pay(kisa=101)}}
        self.assertIn("rolling %101", self.kos.go_asim(k))
        self.assertIsNone(self.kos.go_asim({"kota_doldu": False, "kota": {"sonra": self.pay(kisa=100)}}))
        self.assertIsNone(self.kos.go_asim({"kota_doldu": True, "kota": {"sonra": self.pay(kisa=100)}}))
        self.assertIsNone(self.kos.go_asim({"kota_doldu": False, "kota": {"sonra": self.pay(kisa=99)}}))
        self.assertIsNone(self.kos.go_asim({"atlandi": "x"}))

    def test_beklemesiz_denetim_uyumaz(self):
        """Kilit içindeki son denetim (bekle=False) uyumaz: engel varsa GO_BEKLE döner, bekleme kilit dışında yapılır."""
        ns = self.ns(carpan_yoksay=True, go_bekle=True)
        for p in (self.pay(haftalik=99), self.pay(kisa=95), self.pay(durum="limited")):
            self.sira(p)
            self.assertEqual(self.kos.go_hazirlik("sahte", ns, bekle=False), (self.kos.GO_BEKLE, None))
        eski = self.kos.go_carpan_bitisi
        try:
            self.kos.go_carpan_bitisi = lambda m: time.time() + 100
            self.sira(self.pay())
            self.assertEqual(self.kos.go_hazirlik("sahte", self.ns(carpan_yoksay=False, go_bekle=True), bekle=False),
                             (self.kos.GO_BEKLE, None))
        finally:
            self.kos.go_carpan_bitisi = eski
        self.assertEqual(self.uyku, [])
        self.sira(self.pay())
        self.assertEqual(self.kos.go_hazirlik("sahte", ns, bekle=False)[0], None)

    def kilit_duzeni(self, bekledi, hazirliklar):
        """kos(): sahte kilit (bekledi), sıralı go_hazirlik yanıtları, kos_tek çağrı kaydı."""
        olay, kalan = [], list(hazirliklar)

        @contextlib.contextmanager
        def kilit(spec=None):
            olay.append("kilit")
            yield bekledi
            olay.append("bırak")

        def hazirlik(model, args, bekle=True, **_):
            olay.append(f"hazırlık bekle={bekle}")
            return kalan.pop(0)

        def tek(spec, modul, dil, args, **ek):
            olay.append(("koş", ek.get("once_hazir")))
            return {"kos": "x"}, False
        eski = (self.kos.sinav_kilidi, self.kos.go_hazirlik, self.kos.kos_tek)
        self.kos.sinav_kilidi, self.kos.go_hazirlik, self.kos.kos_tek = kilit, hazirlik, tek
        self.addCleanup(lambda: setattr(self.kos, "sinav_kilidi", eski[0]) or setattr(self.kos, "go_hazirlik", eski[1])
                        or setattr(self.kos, "kos_tek", eski[2]))
        return olay

    def test_kilit_beklendiyse_go_hazirligi_yinelenir(self):
        olay = self.kilit_duzeni(True, [(None, {"k": 1}), (self.kos.GO_BEKLE, None), (None, {"k": 2}), (None, {"k": 3})])
        kayit, dur = self.kos.kos("oc:go/x", "m1-derin", "en", self.ns(surum="t"), go="x")
        self.assertEqual(olay, ["hazırlık bekle=True", "kilit", "hazırlık bekle=False", "bırak", "hazırlık bekle=True",
                                "kilit", "hazırlık bekle=False", ("koş", {"k": 3}), "bırak"])
        self.assertEqual((kayit, dur), ({"kos": "x"}, False))

    def test_kilit_beklenmediyse_hazirlik_yinelenmez(self):
        olay = self.kilit_duzeni(False, [(None, {"k": 1})])
        self.kos.kos("oc:go/x", "m1-derin", "en", self.ns(surum="t"), go="x")
        self.assertEqual(olay, ["hazırlık bekle=True", "kilit", ("koş", {"k": 1}), "bırak"])

    def test_go_degilse_hazirlik_yok(self):
        olay = self.kilit_duzeni(True, [])
        self.kos.kos("agy:x", "m1-derin", "en", self.ns(surum="t"))
        self.assertEqual(olay, ["kilit", ("koş", None), "bırak"])

    def test_hazirlik_atlarsa_kilit_alinmaz(self):
        olay = self.kilit_duzeni(False, [("Go ortak payı (weekly) %99", None)])
        kayit, dur = self.kos.kos("oc:go/x", "m1-derin", "en", self.ns(surum="t"), go="x")
        self.assertEqual(olay, ["hazırlık bekle=True"])
        self.assertEqual((kayit["atlandi"], dur), ("Go ortak payı (weekly) %99", False))

    def test_kilit_sonrasi_bekleme_atlamayla_biterse_kayit_atlandi(self):
        olay = self.kilit_duzeni(True, [(None, None), (self.kos.GO_BEKLE, None), ("Go ortak payı (weekly) %99", None)])
        kayit, dur = self.kos.kos("oc:go/x", "m1-derin", "en", self.ns(surum="t"), go="x")
        self.assertEqual(olay, ["hazırlık bekle=True", "kilit", "hazırlık bekle=False", "bırak", "hazırlık bekle=True"])
        self.assertEqual((kayit["atlandi"], dur), ("Go ortak payı (weekly) %99", False))

    def test_ana_dongu_ortak_pay_atlamasinda_butun_go_durur(self):
        tmp = tempfile.mkdtemp(prefix="kos-ana-", dir=os.path.expanduser("~/.cache"))
        self.addCleanup(shutil.rmtree, tmp, True)
        eski = (self.kos.SON, self.kos.HAM, self.kos.IS, self.kos.go_hazirlik, sys.argv)
        self.addCleanup(lambda: (setattr(self.kos, "SON", eski[0]), setattr(self.kos, "HAM", eski[1]),
                                 setattr(self.kos, "IS", eski[2]), setattr(self.kos, "go_hazirlik", eski[3]),
                                 setattr(sys, "argv", eski[4])))
        self.kos.SON, self.kos.HAM, self.kos.IS = tmp, os.path.join(tmp, "ham"), os.path.join(tmp, "is")
        cagri = []
        self.kos.go_hazirlik = lambda m, a, bekle=True, **_: cagri.append(m) or ("Go ortak payı (weekly) %99 ok", None)
        sys.argv = ["kos.py", "-m", "m1,m2", "-d", "tr", "--go-bekle", "oc:go/glm-5.3-flash", "oc:go/qwen3.8-flash"]
        self.kos.main()
        with open(os.path.join(tmp, "sonuclar.jsonl"), encoding="utf-8") as f:
            ks = [json.loads(x) for x in f]
        self.assertEqual([k["atlandi"][:14] for k in ks], ["Go ortak payı ", "kota doldu (ön"] + ["kota doldu (ön"] * 2)
        self.assertEqual(cagri, ["glm-5.3-flash"])

    def test_sigmayan_kosu_bekler_sigmayacaksa_taze_pencerede_baslar(self):
        """Koşu öncesi tahmin (aylık pay %): kalan pencereye sığmayacaksa sıfırlanma beklenir; pencere zaten tazeyse
        (<= GO_TAZE) beklenmez: daha iyisi yok, koşu bir kez denenir (kullanıcı kararı 2026-12-01)."""
        ns = self.ns(carpan_yoksay=True, go_bekle=True)
        self.sira(self.pay(kisa=50, sif=self.iso(time.time() + 700)), self.pay(kisa=0))
        atla, k = self.kos.go_hazirlik("sahte", ns, tahmin=10)  # 5 saatlik: 10 × 5 = %50; 50 + 50 > 97
        self.assertEqual((atla, k["rolling"]["yuzde"]), (None, 0))
        self.assertEqual(len(self.uyku), 1)
        self.assertAlmostEqual(self.uyku[0], 760, delta=30)
        self.uyku.clear()
        self.sira(self.pay(kisa=40))  # 40 + 50 <= 97
        self.assertEqual(self.kos.go_hazirlik("sahte", ns, tahmin=10)[0], None)
        self.sira(self.pay(kisa=3))  # taze pencere: 3 + 150 sığmaz ama beklemek kazandırmaz
        self.assertEqual(self.kos.go_hazirlik("sahte", ns, tahmin=30)[0], None)
        self.assertEqual(self.uyku, [])
        self.sira(self.pay(haftalik=80, sif=self.iso(time.time() + 2000)), self.pay())  # haftalık: 10 × 2 = %20
        self.assertEqual(self.kos.go_hazirlik("sahte", ns, tahmin=10)[0], None)
        self.assertAlmostEqual(self.uyku[0], 2060, delta=30)
        self.sira(self.pay(kisa=50))
        self.assertEqual(self.kos.go_hazirlik("sahte", ns, bekle=False, tahmin=10), (self.kos.GO_BEKLE, None))
        self.sira(self.pay(kisa=50))
        self.assertIn("sığmaz", self.kos.go_hazirlik("sahte", self.ns(carpan_yoksay=True, go_bekle=False), tahmin=10)[0])

    def test_go_tahmin(self):
        """Tahmin: modelin aynı modüldeki kendi koşuları, yoksa öteki Go modellerinin aynı modül/dil koşuları; en
        pahalısı, hedef modelin fiyatıyla (aylık pay %)."""
        fiyat = {"pahali": {"girdi": 1.0, "cikti": 2.0, "onbellek_okuma": 0.1, "aylik_go": 100},
                 "bedava": {"girdi": 0, "cikti": 0, "onbellek_okuma": 0, "aylik_go": None}}
        t = lambda g, o, u: {"olcum": {"tokens": {"girdi": g, "onbellek_okuma": o, "uretilen": u}}}
        ks = [dict(t(1e6, 0, 0), spec="oc:go/a", modul="m10-rust", dil="en"),
              dict(t(3e6, 0, 0), spec="oc:go/b", modul="m10-rust", dil="en"),
              dict(t(9e6, 0, 0), spec="oc:go/b", modul="m10-rust", dil="tr"),
              dict(t(0, 0, 0), spec="agy:x", modul="m10-rust", dil="en", uc="agy")]
        self.assertAlmostEqual(self.kos.go_tahmin("pahali", "m10-rust", "en", ks, fiyat), 3.0)
        ks.append(dict(t(0, 1e6, 1e6), spec="oc:go/pahali", modul="m10-rust", dil="tr"))
        self.assertAlmostEqual(self.kos.go_tahmin("pahali", "m10-rust", "en", ks, fiyat), 2.1)
        self.assertIsNone(self.kos.go_tahmin("bedava", "m10-rust", "en", ks, fiyat))
        self.assertIsNone(self.kos.go_tahmin("pahali", "m1-derin", "en", ks, fiyat))
        self.assertIsNone(self.kos.go_tahmin("yok", "m10-rust", "en", ks, fiyat))

    def test_go_tahmin_olcumsuz_kayit(self):
        """Token'ı ölçülemeyen koşu (ilk adım bitmeden zaman aşımı: bütün alanlar 0) tahmine girmez; yoksa modelin
        kendi kaydı diye öteki modellerin ölçümünün önüne geçer ve maliyeti 0 gösterir (qwen3.8-max M1, 2026-12-01)."""
        fiyat = {"pahali": {"girdi": 1.0, "cikti": 2.0, "onbellek_okuma": 0.1, "aylik_go": 100}}
        sifir = {"girdi": 0, "cikti": 0, "dusunme": 0, "onbellek_okuma": 0, "onbellek_yazma": 0, "toplam": 0,
                 "uretilen": 0}
        ks = [{"spec": "oc:go/b", "modul": "m1-derin", "dil": "tr", "olcum": {"tokens": {"girdi": 3e6, "toplam": 3e6}}},
              {"spec": "oc:go/pahali", "modul": "m1-derin", "dil": "en", "zaman_asimi": True, "olcum": {"tokens": sifir}}]
        self.assertAlmostEqual(self.kos.go_tahmin("pahali", "m1-derin", "tr", ks, fiyat), 3.0)
        self.assertIsNone(self.kos.go_tahmin("pahali", "m1-derin", "en", ks[1:], fiyat))

    def test_sigmadi(self):
        """Pay koşu ortasında doldu: koşu taze 5 saatlik pencerede (<= GO_TAZE) başladıysa ve dolan 5 saatlik
        pencereyse koşu pencereye hiç sığmıyor: kesildiği yerden puanlanır, yeniden denenmez."""
        kay = lambda once, sonra: {"kota_doldu": True, "kota": {"once": once, "sonra": sonra}}
        self.assertTrue(self.kos.go_sigmadi(kay(self.pay(kisa=2), self.pay(kisa=100))))
        self.assertFalse(self.kos.go_sigmadi(kay(self.pay(kisa=40), self.pay(kisa=100))))  # pencere taze değildi
        self.assertFalse(self.kos.go_sigmadi(kay(self.pay(kisa=2), self.pay(kisa=30))))  # anlık hız sınırı
        self.assertFalse(self.kos.go_sigmadi(kay(self.pay(kisa=2), self.pay(kisa=100, haftalik=100))))  # haftalık
        self.assertFalse(self.kos.go_sigmadi(kay(self.pay(kisa=2), None)))
        self.assertFalse(self.kos.go_sigmadi({"kota_doldu": True, "kota": None}))

    def test_ana_dongu_sigmayan_kosu_yeniden_denenmez_model_surer(self):
        tmp = tempfile.mkdtemp(prefix="kos-ana-", dir=os.path.expanduser("~/.cache"))
        self.addCleanup(shutil.rmtree, tmp, True)
        eski = (self.kos.SON, self.kos.HAM, self.kos.IS, self.kos.kos, self.kos.go_dolu_bekle, sys.argv)
        self.addCleanup(lambda: (setattr(self.kos, "SON", eski[0]), setattr(self.kos, "HAM", eski[1]),
                                 setattr(self.kos, "IS", eski[2]), setattr(self.kos, "kos", eski[3]),
                                 setattr(self.kos, "go_dolu_bekle", eski[4]), setattr(sys, "argv", eski[5])))
        self.kos.SON, self.kos.HAM, self.kos.IS = tmp, os.path.join(tmp, "ham"), os.path.join(tmp, "is")
        cagri, bekleme = [], []
        self.kos.go_dolu_bekle = lambda: bekleme.append(1)

        def sahte_kos(spec, modul, dil, args, go=None, **ek):
            cagri.append(modul)
            kesik = modul == "m1-derin"
            return ({"kos": modul, "spec": spec, "modul": modul, "dil": dil, "kota_doldu": kesik,
                     "not": {"puan": 3, "en_cok": 15},
                     "kota": {"once": self.pay(kisa=1), "sonra": self.pay(kisa=100 if kesik else 5)}}, kesik)
        self.kos.kos = sahte_kos
        sys.argv = ["kos.py", "-m", "m1,m2", "-d", "tr", "--go-bekle", "oc:go/glm-5.3-flash"]
        self.kos.main()
        with open(os.path.join(tmp, "sonuclar.jsonl"), encoding="utf-8") as f:
            ks = [json.loads(x) for x in f]
        self.assertEqual(cagri, ["m1-derin", "m2-mantik"])
        self.assertEqual(bekleme, [])
        self.assertEqual([(k["modul"], k.get("kota_kesti"), k.get("sigmadi"), k.get("atlandi")) for k in ks],
                         [("m1-derin", True, True, None), ("m2-mantik", None, None, None)])

    def test_sonuc_dosyasi_kilitli_yazilir(self):
        """Paralel zincirler sonuclar.jsonl'a aynı anda yazar: satır bütünlüğü için dosya kilidi (elle düzeltme de alır)."""
        import fcntl, threading
        tmp = tempfile.mkdtemp(prefix="kos-kay-", dir=os.path.expanduser("~/.cache"))
        self.addCleanup(shutil.rmtree, tmp, True)
        eski = self.kos.SON
        self.addCleanup(setattr, self.kos, "SON", eski)
        self.kos.SON = tmp
        yol = os.path.join(tmp, "sonuclar.jsonl")
        f = open(yol, "a")
        fcntl.flock(f, fcntl.LOCK_EX)
        th = threading.Thread(target=self.kos.kaydet, args=({"a": "x" * 100000},))
        th.start()
        th.join(1.5)
        self.assertTrue(th.is_alive(), "kilit tutulurken yazmamalı")
        self.assertEqual(os.path.getsize(yol), 0)
        f.close()
        th.join(10)
        with open(yol) as g:
            self.assertEqual(json.loads(g.read())["a"], "x" * 100000)

    def test_sifirlanma_zamani_yoksa_atlar(self):
        p = self.pay(haftalik=99)
        p["weekly"]["sifirlanma"] = None
        self.sira(p)
        atla, _ = self.kos.go_hazirlik("sahte", self.ns(carpan_yoksay=True, go_bekle=True))
        self.assertIn("weekly", atla)


class KimlikTasi(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="kim-", dir=os.path.expanduser("~/.cache"))
        sys.path.insert(0, KOK)
        import kimlik_tasi
        self.k = kimlik_tasi

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def yaz(self, ad, sure, belirtec="r"):
        yol = os.path.join(self.tmp, ad)
        with open(yol, "w") as f:
            json.dump({"claudeAiOauth": {"accessToken": "a" + belirtec, "refreshToken": belirtec, "expiresAt": sure}}, f)
        return yol

    def test_yalniz_daha_yeniyse_yazar(self):
        ana, kum = self.yaz("ana", 100, "eski"), self.yaz("kum", 200, "yeni")
        self.assertTrue(self.k.tasi(kum, ana))
        with open(ana) as f:
            self.assertEqual(json.load(f)["claudeAiOauth"]["refreshToken"], "yeni")
        self.assertEqual(os.stat(ana).st_mode & 0o777, 0o600)
        eski = self.yaz("kum2", 50, "daha-eski")
        self.assertFalse(self.k.tasi(eski, ana))
        with open(ana) as f:
            self.assertEqual(json.load(f)["claudeAiOauth"]["refreshToken"], "yeni")

    def test_bozuk_dosya_dokunmaz(self):
        ana = self.yaz("ana", 100)
        bozuk = os.path.join(self.tmp, "bozuk")
        with open(bozuk, "w") as f:
            f.write("{yarım")
        self.assertFalse(self.k.tasi(bozuk, ana))
        self.assertFalse(self.k.tasi(os.path.join(self.tmp, "yok"), ana))


if __name__ == "__main__":
    unittest.main()


class AgyMesgulKilit(unittest.TestCase):
    """Meşgul agy kilidi kota sayılmaz: AgyMesgul fırlatılır (kos_bir bunu dur=False döndürür)."""

    def test_mesgul_kilit_agymesgul(self):
        import fcntl, tempfile
        from unittest import mock
        import kos
        with tempfile.TemporaryDirectory() as d, mock.patch.object(kos, "AGY_DURUM", d):
            tut = open(os.path.join(d, "kilit"), "w")
            fcntl.flock(tut, fcntl.LOCK_EX)
            try:
                with self.assertRaises(kos.AgyMesgul):
                    with kos.agy_kilidi(bekle=0):
                        pass
            finally:
                tut.close()
        self.assertTrue(issubclass(kos.AgyMesgul, RuntimeError))
