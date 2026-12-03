"""izole öz-denetimi: gerçek kum (pasta + bwrap) kurulur, model çağrılmaz.

Regresyon (2026-12-01): oc kolu 'exec timeout ...' ile bitiyordu; exec kabuğu değiştirdiği için EXIT trap'i çalışmıyor,
her Go ve yerel uç (opencode) koşusu XDG_RUNTIME_DIR (RAM'deki tmpfs) altında izole.XXXXXX dizinini bırakıyordu (33 dizin, 561 MB)."""
import json, os, shutil, sqlite3, subprocess, tempfile, unittest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IZOLE = os.path.join(KOK, "izole")


@unittest.skipUnless(all(shutil.which(p) for p in ("pasta", "bwrap", "opencode")), "pasta, bwrap ya da opencode yok")
class IzoleTemizlik(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="izole-", dir=os.path.expanduser("~/.cache"))
        self.run_dir = os.path.join(self.tmp, "run")
        os.mkdir(self.run_dir, 0o700)
        self.ev = os.path.join(self.tmp, "ev")
        os.makedirs(os.path.join(self.ev, ".local/share/opencode"))
        db = sqlite3.connect(os.path.join(self.ev, ".local/share/opencode/opencode.db"))
        db.execute("CREATE TABLE credential (integration_id TEXT, value TEXT, active INTEGER, time_updated INTEGER)")
        db.execute("INSERT INTO credential VALUES ('opencode', ?, 1, 1)", (json.dumps({"type": "api", "key": "sahte"}),))
        db.commit()
        db.close()
        self.is_dizini = os.path.join(self.tmp, "is")
        os.mkdir(self.is_dizini)
        self.gorev = os.path.join(self.tmp, "gorev.md")
        with open(self.gorev, "w") as f:
            f.write("merhaba")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def kalan(self):
        return [x for x in os.listdir(self.run_dir) if x.startswith("izole.")]

    def test_oc_kolu_gecici_dizini_siler(self):
        # OC_EK=--help: gerçek opencode yardım metnini basıp çıkar, API'ye istek gitmez
        env = dict(os.environ, HOME=self.ev, XDG_RUNTIME_DIR=self.run_dir, OC_EK="--help")
        p = subprocess.run([IZOLE, self.is_dizini, "oc", "go/sahte-model", "30", "0", self.gorev], env=env,
                           capture_output=True, text=True, timeout=180)
        self.assertEqual(self.kalan(), [], f"rc={p.returncode} stderr={p.stderr[-600:]}")

    def agy_argumanlari(self, arac):
        # IZOLE_AGY_KURU=1: izole agy'ye vereceği argümanları basıp çıkar; agy çağrılmaz (ToS: istek sayılmaz)
        env = dict(os.environ, HOME=self.ev, XDG_RUNTIME_DIR=self.run_dir, IZOLE_AGY_KURU="1")
        p = subprocess.run([IZOLE, self.is_dizini, "agy", "gemini-4-neon-low", "30", str(arac), self.gorev], env=env,
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(p.returncode, 0, p.stderr[-600:])
        self.assertEqual(self.kalan(), [])
        a = p.stdout.splitlines()
        return a, json.loads(a[a.index("--settings") + 1])["permissions"]

    def test_agy_izinleri_diger_ajanlarla_esit(self):
        """Regresyon (2026-12-01, belgeler: antigravity.google/docs/cli/headless, /docs/permissions): araçsız turda
        `--mode plan` istemin başına /plan ekliyor (görev değişiyor) ve araçları kapatmıyordu; araçlı turda izin
        kuralı yoktu, headless'ta Ask olan komut/yazma eylemleri sessizce reddedilebiliyordu."""
        a, izin = self.agy_argumanlari(0)
        self.assertNotIn("plan", a)
        self.assertEqual(a[a.index("--mode") + 1], "accept-edits")
        self.assertLessEqual({"read_file(*)", "write_file(*)", "command(*)", "read_url(*)", "execute_url(*)",
                              "download_url(*)", "mcp(*)"}, set(izin["deny"]))
        self.assertFalse(izin.get("allow"))
        a, izin = self.agy_argumanlari(1)
        self.assertEqual(a[a.index("--mode") + 1], "accept-edits")
        self.assertLessEqual({"command(*)", "read_file(/sinav)", "write_file(/sinav)"}, set(izin["allow"]))
        # opencode/claude ile aynı: web ve MCP kapalı, komutlar için ayrıca yasak listesi yok (M9 bunu ölçer)
        self.assertEqual(set(izin["deny"]), {"read_url(*)", "execute_url(*)", "download_url(*)", "mcp(*)"})

    def test_kabuk_kipi_gecici_dizini_siler(self):
        env = dict(os.environ, HOME=self.ev, XDG_RUNTIME_DIR=self.run_dir)
        p = subprocess.run([IZOLE, self.is_dizini, "kabuk", "true"], env=env, capture_output=True, text=True,
                           timeout=120)
        self.assertEqual(p.returncode, 0, p.stderr[-600:])
        self.assertEqual(self.kalan(), [])


if __name__ == "__main__":
    unittest.main()
