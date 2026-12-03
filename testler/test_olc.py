import os, sys, unittest
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, K)
from olc import olc


class OlcTest(unittest.TestCase):
    def oku(self, ad):
        with open(os.path.join(K, "testler", "ornek", ad), encoding="utf-8") as f:
            return f.read()

    def test_claude(self):
        o = olc("claude", self.oku("claude.jsonl"))
        self.assertEqual(o["son_yanit"], "OK")
        self.assertEqual((o["arac_cagrisi"], o["arac_hatasi"], o["duzenleme"]), (2, 1, 1))
        self.assertEqual(o["komutlar"], ["ls /nonexistent_dir"])
        self.assertGreater(o["tokens"]["cikti"], 0)
        self.assertIsNotNone(o["maliyet_usd"])

    def test_oc(self):
        o = olc("oc", self.oku("oc.jsonl"))
        self.assertEqual(o["son_yanit"], "OK")
        self.assertEqual((o["adim"], o["arac_cagrisi"], o["arac_hatasi"], o["duzenleme"]), (3, 2, 1, 1))

    def test_agy(self):
        """agy stream-json (antigravity.google/docs/cli/headless): event = init | step_update | result. Regresyon
        (2026-12-01): eski ayrıştırıcı 'type' arıyordu, token 0 ve yanıt boş çıkıyordu."""
        o = olc("agy", self.oku("agy.jsonl"))
        self.assertEqual(o["son_yanit"], "Merhaba dünya\n")
        self.assertEqual(o["metinler"], ["Merhaba dünya\n"])
        # aynı adımın ACTIVE ve DONE olayı bir kez sayılır
        self.assertEqual((o["adim"], o["arac_cagrisi"], o["arac_hatasi"], o["duzenleme"]), (4, 3, 1, 1))
        self.assertEqual(o["arac_turleri"], {"run_command": 2, "write_to_file": 1})
        self.assertEqual(o["komutlar"], ["echo hello_headless_demo", "ls /yok"])
        self.assertIn("/sinav/a.txt", o["arac_girdileri"])
        self.assertNotIn("gizli olmayan içerik", o["arac_girdileri"])
        # input_tokens önbellekten okunanı içermez (total = input + output), output_tokens düşünmeyi içerir
        t = o["tokens"]
        self.assertEqual((t["girdi"], t["onbellek_okuma"], t["cikti"], t["dusunme"]), (10418, 8113, 589, 551))
        self.assertEqual((t["toplam"], t["uretilen"]), (10418 + 8113 + 589, 589))
        self.assertEqual((o["bilinmeyen_olay"], o["cli_hatasi"]), ({}, []))
        # init olayının konuşma kimliği: kopya denetimi koşunun kendi brain/<kimlik> dizinini ayırt eder
        self.assertEqual(o["oturum"], "c3b66b04-872b-4fbe-a3a4-058a026ef20a")
        self.assertIsNone(olc("claude", self.oku("claude.jsonl"))["oturum"])

    def test_agy_kesik(self):
        """Gerçek akış (gemini-3.8-flash-medium, M1, 2026-12-01): yanıt gelmeden kesildi."""
        o = olc("agy", self.oku("agy-kesik.jsonl"))
        self.assertEqual(o["son_yanit"], "")
        t = o["tokens"]
        self.assertEqual((t["girdi"], t["cikti"], t["dusunme"], t["toplam"]), (11924, 3846, 3846, 15770))
        self.assertTrue(any("interrupted" in h for h in o["cli_hatasi"]), o["cli_hatasi"])
        self.assertEqual(o["bilinmeyen_olay"], {})

    def test_agy_onbellek_girdiye_dahil_degil(self):
        """Regresyon (gemini-3.8-flash-medium m3-en, 2026-12-01, gerçek akıştan kırpıldı): adım 3'te input 2495,
        cache_read 8688, total 2581 = input + output; önbellek input'a dahil değil. Eski ayrıştırıcı input'tan önbelleği
        çıkarıyor, koşunun önbelleksiz girdisi 56575 yerine 0 görünüyordu."""
        o = olc("agy", self.oku("agy-onbellek.jsonl"))
        t = o["tokens"]
        self.assertEqual((t["girdi"], t["onbellek_okuma"], t["cikti"], t["dusunme"]), (56575, 257798, 25272, 19819))
        self.assertEqual(t["toplam"], 56575 + 257798 + 25272)
        self.assertEqual((o["son_yanit"], o["cli_hatasi"]), ("DONE: 2 files", []))

    def test_agy_yalniz_active_arac_da_sayilir(self):
        """Koşu, araç adımı DONE olmadan kesilse de girdisi kopya denetimine girmeli."""
        satir = ('{"event":"step_update","step_update":{"step_index":7,"state":"ACTIVE","step_type":"tool",'
                 '"tool_name":"run_command","tool_info":{"name":"run_command","parameters":{"CommandLine":"cat ~/x"}}}}')
        o = olc("agy", satir)
        self.assertEqual((o["arac_cagrisi"], o["komutlar"]), (1, ["cat ~/x"]))


if __name__ == "__main__":
    unittest.main()
