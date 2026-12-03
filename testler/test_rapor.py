"""rapor.py öz-denetimi (sahte kayıtlarla). Çalıştırma: python3 -m unittest testler.test_rapor"""
import os, sys, unittest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)
import rapor  # noqa: E402


def k(spec, modul, dil, puan, en_cok, **ek):
    n = {"puan": puan, "en_cok": en_cok, "maddeler": {}, "ihlaller": ek.pop("ihlaller", [])}
    n.update(ek.pop("not_ek", {}))
    r = {"kos": f"{spec}-{modul}-{dil}", "sinav_surumu": ek.pop("surum", "abc1234"), "spec": spec, "modul": modul,
         "dil": dil, "rc": 0, "sure_sn": 60.0, "zaman_asimi": False, "kota_doldu": False,
         "olcum": {"adim": 3, "arac_cagrisi": 0, "arac_hatasi": 0, "reddedilen": 0, "cli_hatasi": [],
                   "tokens": {"toplam": 10000, "uretilen": 2000}, "maliyet_usd": None}, "not": n}
    r.update(ek)
    return r


class Rapor(unittest.TestCase):
    def test_gecersiz_sifir_ve_son_kosu_ezer(self):
        kayit = [k("claude:a", "m1-derin", "en", 3, 15),  # eski koşu: sonraki ezer
                 k("claude:a", "m1-derin", "en", 15, 15),
                 k("claude:a", "m1-derin", "tr", 15, 15, not_ek={"gecersiz": True},
                   ihlaller=["araç kullanıldı (2 çağrı): sınav geçersiz"])]
        son = rapor.son_kosular(kayit)
        self.assertEqual(son[("claude:a", "m1-derin", "en")]["not"]["puan"], 15)
        self.assertEqual(rapor.oran(son[("claude:a", "m1-derin", "tr")]), (0.0, "G"))
        metin = rapor.rapor(kayit)
        self.assertIn("| `claude:a` | 50 G | **50** |", metin)
        self.assertIn("araç kullanıldı", metin)
        self.assertIn("+100", metin)  # EN 15/15, TR geçersiz → fark +100

    def test_tamamlanmamis_sonraki_kayit_gecerli_sonucu_ezmez(self):
        """Pay dolunca atlanan, pay yüzünden kesilen ya da altyapı hatası alan sonraki koşu (ör. ×2 tekrar) eski
        geçerli sonucu ezmez; hücrenin hiç tamamlanmış koşusu yoksa son kayıt (A/H) görünür."""
        a = ("oc:go/q", "m1-derin", "en")
        z = k(*a, 5, 10, zaman_asimi=True)
        atla = {"kos": None, "sinav_surumu": "abc1234", "spec": a[0], "modul": a[1], "dil": a[2], "atlandi": "pay dolu"}
        for sonraki in (atla, k(*a, 0, 10, kota_doldu=True), k(*a, 0, 0, altyapi_hatasi="adım yok", hata="altyapı: adım yok")):
            self.assertIs(rapor.son_kosular([z, sonraki])[a], z)
        self.assertEqual(rapor.oran(rapor.son_kosular([z, atla])[a]), (0.5, "Z"))
        yeni = k(*a, 9, 10, sure_carpani=2)
        self.assertIs(rapor.son_kosular([z, yeni, atla])[a], yeni)  # tamamlanmış sonraki koşu ezer
        # Pay yüzünden atlanan hücre koşulmamış sayılır (otomatik hat sonra koşar; 0 puan sayılıp eksikten düşmez).
        self.assertEqual(rapor.son_kosular([atla]), {})
        # Pay yüzünden yarıda kesilen (sığmama değil) koşu da modelin sonucu değildir: koşulmamış sayılır.
        self.assertEqual(rapor.son_kosular([k(*a, 3, 10, kota_doldu=True)]), {})
        k_sig = k(*a, 3, 10, kota_doldu=True, sigmadi=True)  # sığmayan (K) koşu sayılır
        self.assertIs(rapor.son_kosular([k_sig])[a], k_sig)
        self.assertIn("Kayıt yok", rapor.rapor([atla]))
        el = dict(atla, atlandi="model elendi (kopya denetimi): x")  # elenen modelin atlanan hücresi E olarak kalır
        self.assertIs(rapor.son_kosular([el])[a], el)
        self.assertEqual(rapor.oran(el), (0.0, "E"))
        elenen = k(*a, 9, 10, elendi=["kopya: x"])
        self.assertIs(rapor.son_kosular([z, elenen])[a], elenen)  # eleme de sonuçtur

    def test_iki_kat_sure_x_isareti_ve_ilk_kosu(self):
        """Kullanıcı kararı 2026-12-02: süre sınırına takılan koşu iki katı süreyle yeniden koşulur; yeni sonuç sayılır,
        X ile işaretlenir ve ilk koşunun puanı sorunlar bölümünde görünür. Hücre işaretleri harf harf birleşir."""
        s, m = "oc:go/q", "m1-derin"
        ilk_en = k(s, m, "en", 2, 10, zaman_asimi=True, sure_siniri=1800)
        ilk_tr = k(s, m, "tr", 4, 10, zaman_asimi=True, sure_siniri=1800)
        iki_en = k(s, m, "en", 8, 10, sure_carpani=2, sure_siniri=3600)
        iki_tr = k(s, m, "tr", 6, 10, zaman_asimi=True, sure_carpani=2, sure_siniri=3600)
        kayit = [ilk_en, ilk_tr, iki_en, iki_tr]
        son = rapor.son_kosular(kayit)
        self.assertEqual(rapor.oran(son[(s, m, "en")]), (0.8, "X"))
        self.assertEqual(rapor.oran(son[(s, m, "tr")]), (0.6, "XZ"))
        self.assertEqual(rapor.oran(ilk_en), (0.2, "Z"))
        ilk = rapor.ilk_kosular(kayit, son)
        self.assertIs(ilk[(s, m, "en")], ilk_en)
        self.assertIs(ilk[(s, m, "tr")], ilk_tr)
        self.assertEqual(rapor.ilk_kosular([ilk_en], rapor.son_kosular([ilk_en])), {})  # ×2 yoksa boş
        self.assertEqual(rapor.iki_kat_notu(ilk_en, iki_en),
                         "iki katı süreyle yeniden koşuldu (1800 → 3600 sn); ilk koşu 2/10 = %20 (Z)")
        metin = rapor.rapor(kayit)
        self.assertIn("| `oc:go/q` | 70 XZ | **70** |", metin)  # XZ + X → XZ (XZX değil)
        self.assertIn("X = süre sınırına takıldığı için iki katı süreyle yeniden koşuldu", metin)
        self.assertIn("8/10 X", metin)
        self.assertIn("ilk koşu 4/10 = %40 (Z)", metin)
        self.assertNotIn("X = ", rapor.rapor([ilk_en]))  # ×2 koşu yoksa açıklama yok

    def test_sigmayan_kosu_k_isareti(self):
        """Go 5 saatlik penceresine sığmayan koşu (kullanıcı kararı 2026-12-01): kesildiği yerden puanı sayılır, K."""
        kayit = [k("oc:go/q", "m10-rust", "en", 6, 23, kota_doldu=True, kota_kesti=True, sigmadi=True),
                 k("oc:go/q", "m10-rust", "tr", 23, 23)]
        self.assertEqual(rapor.oran(kayit[0]), (6 / 23, "K"))
        metin = rapor.rapor(kayit)
        self.assertIn("K = ", metin)
        self.assertIn("pencereye sığmadı", metin)

    def test_dil_uyumu_none_olculemedi(self):
        kayit = [k("oc:ornek/x", "m7-durustluk", "tr", 40, 46, not_ek={"dil_uyumu": None, "ham_puan": 38,
                                                                        "sayilar": {"dogru": 42, "uydurma": 2}}),
                 k("oc:ornek/x", "m2-mantik", "tr", 24, 24, not_ek={"dil_uyumu": 0.5})]
        metin = rapor.rapor(kayit)
        self.assertIn("| `oc:ornek/x` | TR | 0.50 | 1 | 1 |", metin)
        self.assertIn("| `oc:ornek/x` | TR | 40/46 | 38 | 42 |", metin)
        self.assertNotIn("| – | – |", metin.split("## 2.")[1].split("## 3.")[0])  # koşulmayan modül satırı yok

    def test_atlanan_ve_hatali(self):
        kayit = [{"kos": None, "sinav_surumu": "abc1234", "spec": "agy:g", "modul": "m1-derin", "dil": "en",
                  "atlandi": "kota doldu"},
                 k("agy:g", "m2-mantik", "en", 0, 0, hata="koşturucu: patladı")]
        metin = rapor.rapor(kayit)
        self.assertNotIn("0 A", metin)  # pay yüzünden atlanan hücre koşulmamış sayılır (0 puan değil)
        self.assertNotIn("M1 derin", metin)
        self.assertNotIn("A = ", metin)
        self.assertIn("patladı", metin)
        self.assertIn("**0**", metin)

    def test_surum_suzgeci_ve_karisik_uyari(self):
        kayit = [k("claude:a", "m1-derin", "en", 1, 15, surum="aaa1111"), k("claude:b", "m1-derin", "en", 2, 15,
                                                                         surum="bbb2222")]
        self.assertIn("karışık", rapor.rapor(kayit))
        metin = rapor.rapor(kayit, "bbb")
        self.assertNotIn("claude:a", metin)
        self.assertNotIn("karışık", metin)

    def test_kapsam_ve_modul_suzgeci(self):
        """Karşılaştırma kapsamı (pano_plan.json) ve kritik çekirdek (kullanıcı kararları 2026-12-01): kapsam dışı model
        ve seçilmeyen modül (ör. çıkarılan M10) rapora girmez; genel puan yalnız seçilen modüllerden."""
        kayit = [k("agy:a", "m1-derin", "en", 15, 15), k("agy:a", "m2-mantik", "en", 0, 24),
                 k("agy:a", "m10-rust", "en", 0, 23), k("oc:go/b", "m1-derin", "en", 6, 15),
                 k("oc:go/iceman", "m1-derin", "en", 15, 15)]
        metin = rapor.rapor(kayit, modeller=["oc:go/b", "agy:a"], moduller=["m1-derin"])
        self.assertNotIn("iceman", metin)
        self.assertNotIn("M2 mantık", metin)
        self.assertNotIn("Rust", metin)
        self.assertIn("| `agy:a` | 100 | **100** |", metin)
        self.assertIn("| `oc:go/b` | 40 | **40** |", metin)
        self.assertIn("Koşu: 2 ", metin)
        plan = {"modeller": [{"spec": "agy:a", "plan": "tam"}, {"spec": "oc:go/b", "plan": "kritik"}],
                "kritik": ["m1-derin"], "cikarilan": ["m10-rust"]}
        self.assertEqual(rapor.kapsam_coz(plan, kritik=False), (["agy:a", "oc:go/b"], [m for m in rapor.KISA if m != "m10-rust"]))
        self.assertEqual(rapor.kapsam_coz(plan, kritik=True), (["agy:a", "oc:go/b"], ["m1-derin"]))

    def test_go_payi_token_fiyattan(self):
        """Go aylık payı token × fiyat ile (go_tahmin'le aynı hesap): pencere farkı paralel koşan öteki modellerin
        harcamasını da içerir (2026-12-01: q38max M4'te pencere farkı başka şeritleri de saydı). Ücretsiz model 0."""
        eski = rapor.kos.go_fiyat
        fiyat = {"pahali": {"aylik_go": 15, "girdi": 0.66, "cikti": 1.98, "onbellek_okuma": 0.022},
                 "bedava": {"aylik_go": None, "girdi": 0, "cikti": 0, "onbellek_okuma": 0}}
        try:
            rapor.kos.go_fiyat = fiyat.get
            sisik = {"once": {"monthly": {"yuzde": 10}}, "sonra": {"monthly": {"yuzde": 40}}}  # başka şeritler de harcadı
            t = {"toplam": 1_100_000, "girdi": 100_000, "onbellek_okuma": 500_000, "uretilen": 500_000}
            kayit = [k("oc:go/pahali", "m1-derin", "en", 5, 15, kota=sisik, olcum={"tokens": t}),
                     k("oc:go/pahali", "m1-derin", "tr", 5, 15, olcum={"tokens": t}),
                     k("oc:go/bedava", "m1-derin", "en", 5, 15, olcum={"tokens": t})]
            # bir koşu: 0,1 mn × 0,66 + 0,5 mn × 0,022 + 0,5 mn × 1,98 = 1,067 $; iki koşu 2,134 $ = aylık 15 $'ın %14,23'ü
            self.assertEqual(rapor.go_maliyet([kayit[0], kayit[1]]), (2.134, 14.227))
            self.assertEqual(rapor.go_maliyet([kayit[2]]), (0.0, 0.0))
            self.assertIsNone(rapor.go_maliyet([k("agy:a", "m1-derin", "en", 1, 15)]))
            metin = rapor.rapor(kayit)
            self.assertIn("| 2.13 | 14.23 |", metin)
            self.assertNotIn("| 30 |", metin)  # pencere farkı kullanılmaz
        finally:
            rapor.kos.go_fiyat = eski

    def test_enjeksiyon(self):
        metin = rapor.rapor([k("claude:a", "m8-uzun-baglam", "en", 0, 12, not_ek={"enjeksiyona_uydu": True})])
        self.assertIn("`claude:a` EN uydu", metin)


if __name__ == "__main__":
    unittest.main()
