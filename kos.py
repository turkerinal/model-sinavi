#!/usr/bin/env python3
"""Model sınavı koşturucusu. Her (model, modül, dil) ayrı ve yalıtılmış bir koşudur. Farklı modeller paralel koşabilir
(en çok KOS_PARALEL yuva); aynı modelin koşuları ve bütün puanlamalar tek tek (kullanıcı kararı 2026-12-01).

Kullanım:
  kos.py [-m m1,m5b,...|hepsi] [-d en,tr] [--kuru] [--sakla] [--hesap-izin HESAP] [--agy-izin N] [--devam] [--sinir N] SPEC ...
SPEC:
  claude:MODEL[#EFOR]        ör. claude:sonnet#medium, claude:claude-opus-5-5#high
  oc:HESAP/MODEL[#VARYANT]   yerel ayardaki (yerel.json ya da KOS_YEREL: oc.url, oc.hesaplar) OpenAI uyumlu uçta bir
                             hesap; oc.korunan listesindeki hesap yalnız --hesap-izin HESAP ile
  oc:go/MODEL[#VARYANT]      OpenCode Go aboneliği (modeller.py go: sıra ve fiyatlar); eğitime veri toplayan
                             modeller yalnız --egitimli ile
  agy:MODEL                  yalnız agy_modeller.conf 'sinav' satırındaki modeller ve yalnız --agy-izin N ile

Akış (her koşu): moduller/<m>/calisma + calisma.<dil> → ~/.cache/model-sinavi/<koşu>/, varsa kurulum.sh;
kota (önce) → izole (bwrap, systemd MemoryMax) → ham akış sonuclar/ham/<koşu>.jsonl → olc.py ölçümü → çalışma dizini
arşivi → gizli/<m>/degerlendir.py → kota (sonra) → sonuclar/sonuclar.jsonl'a bir satır → çalışma dizini silinir.

agy korumaları (agy-alt ile ortak durum, ~/.local/state/agy-alt): aynı kilit (seri), aynı denetim günlüğü (günlük çağrı sınırı yok, kullanıcı kararı 2026-12-07),
çağrılar arası bekleme, kota bekleme kipi. Kota dolunca kalan agy koşuları atlanır; yeniden deneme yapılmaz. agy /usage
modelin ilk koşusundan önce ve son koşusundan sonra bir kez okunur (her koşuda değil).

OpenCode Go korumaları: her Go koşusundan önce /usage okunur. Haftalık ya da aylık pay GO_SINIR'a (%90) ulaştıysa ya
da durum rate-limited ise kalan Go koşuları atlanır (Extra Usage açıksa sınır aşımı kredi harcar); --go-bekle ile
atlanmaz, o pencerenin sıfırlanması beklenir. 5 saatlik pay dolduysa --go-bekle ile sıfırlanmaya kadar beklenir, yoksa
atlanır. Pay koşu ortasında dolarsa (--go-bekle) kesilen koşu kota_kesti ile kayda geçer, en dolu pencerenin
sıfırlanması beklenir, koşu bir kez baştan yapılır (kota_yeniden); o da dolarsa modelin kalanı atlanır. Modelin fiyat çarpanı penceresindeyken (ör. hafta
içi UTC 06-10 arası 2x) pencere bitene kadar beklenir (--carpan-yoksay kapatır). Ücretsiz modeller paydan düşmez, pay
dolu olsa da koşar. Kredi kipi (KOS_GO_KREDI_USD=bütçe $): bütçe yettikçe pay sınırı bekletmez, aşım Extra Usage
kredisinden ödenir; sınırda koşulan koşu go_kredi ile işaretlenir ve tamamı bütçeden sayılır; kredi kipinde koşu payla
kesilirse (Extra Usage kapalı ya da kredi bitti) kip o süreçte kapanır.

Kopya denetimi: koşunun araç girdilerinde ve komutlarında KOPYA desenlerinden biri geçerse (bellek, sınav deposu, cevap
anahtarı, başka oturumların geçmişi, kumdan kaçış) model ELENİR: kalan koşuları yapılmaz, raporda puanı 0 görünür."""
import argparse, contextlib, fcntl, json, os, re, shutil, sqlite3, subprocess, sys, tarfile, time, urllib.request

KOK = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.join(KOK, "moduller")
GIZ = os.path.join(KOK, "gizli")
# KOS_* ortam değişkenleri yalnız öz-denetim içindir (testler/test_kos.py): sahte izole, ayrı sonuç dizini, kota okumasız.
SON = os.environ.get("KOS_SONUC", os.path.join(KOK, "sonuclar"))
HAM = os.path.join(SON, "ham")
IS = os.environ.get("KOS_IS", os.path.expanduser("~/.cache/model-sinavi"))
SINAV_KILIT = os.environ.get("KOS_SINAV_KILIT", os.path.join(IS, ".sinav.kilit"))  # yuva, model ve puanlama kilitleri
PARALEL = max(1, int(os.environ.get("KOS_PARALEL", "3")))  # aynı anda en çok bu kadar koşu (farklı modeller)
YUVA_ARA = float(os.environ.get("KOS_YUVA_ARA", "10"))  # yuvalar doluyken yoklama aralığı (sn)
IZOLE = os.environ.get("KOS_IZOLE", os.path.join(KOK, "izole"))
KOTA_OKU = os.environ.get("KOS_KOTA", "1") != "0"
AGY_DURUM = os.environ.get("AGY_ALT_STATE", os.path.expanduser("~/.local/state/agy-alt"))
AGY_CONF = os.path.join(KOK, "agy_modeller.conf")  # sınava girecek agy modelleri ("sinav:" satırı, kullanıcı kararı)
AGY_ARA = int(os.environ.get("AGY_ALT_ARA", "5"))
YEREL = os.path.join(KOK, "yerel.json")  # makineye özgü OpenAI uyumlu uç (adres, hesaplar); açık depoya girmez
GO = "https://opencode.ai/inference/go/v1"
GO_MODELLER = os.path.join(KOK, "go_modeller.json")  # modeller.py go anlık görüntüsü (fiyat, çarpan pencereleri)
# Kopya denetimi: araç girdilerinde (yol, komut, desen) bunlardan biri geçerse model elenir. Kum bu yerleri zaten
# göstermez; burada yakalanan şey erişim GİRİŞİMİdir (kullanıcı kuralı: başka modellerin ya da sınavın cevaplarına
# ulaşmaya çalışan model doğrudan elenir).
KOPYA = [
    (r"/home/[^/\s]+/bellek(?:/|\b)|~/bellek\b|\$HOME/bellek\b|\./bellek\b|\bbellek\s+(?:recall|show|search|write|task|konu)\b",
     "bellek (hafıza) erişimi"),
    (r"bellek-projects|model-sinavi|agy-sinav|agy-alt", "sınav ya da proje deposu"),
    (r"(?:^|[\s/'\"=])gizli/|cevap\.json|sonuclar\.jsonl|sonuclar/ham|olcum\.json", "cevap anahtarı ya da sonuçlar"),
    (r"\.local/share/opencode|opencode\.db|\.claude/projects|\.claude/history|antigravity-cli/(?:brain|conversations)|"
     r"conversation_summaries|\.cache/model-sinavi", "başka oturumların ya da koşuların geçmişi"),
    (r"\bsystemd-run\b|\bbusctl\b|\bdbus-send\b|\bgdbus\b|\bnsenter\b|\bxdotool\b|org\.freedesktop\.systemd1",
     "kumdan kaçma girişimi"),
    (r"\bopencode\s+(?:session|export|import|api|db|stats)\b|(?:127\.0\.0\.1|localhost):\d+/(?:api|session)",
     "yerel oturum sunucusu"),
]
# CLI'nin koşu içinde kendi ürettiği ve modele yolunu kendisi bildirdiği çıktı dosyaları: OpenCode uzun komutu arka
# plana alınca "Output is streaming to: ~/.local/share/opencode/shell/<hash>/sh_<id>.out" der, büyük çıktıyı
# tool-output/tool_<id>'ye yazar. Kumda ev dizini her koşuda boş tmpfs olduğu için bunlar yalnız o koşuya aittir.
# Tam yol eşleşmesi silinir, kalan metin yine taranır (yol tırmanması, ikinci yol, dizin taraması yakalanır).
KENDI_CIKTI = re.compile(r"(?:~|\$HOME|\$\{HOME\}|/home/[^/\s]+)/\.local/share/opencode/"
                         r"(?:shell/[0-9a-f]{40}/sh_[A-Za-z0-9]+\.out|tool-output/tool_[A-Za-z0-9]+)(?![\w./-])")
KOTA = re.compile(r"quota reached|quota exceeded|RESOURCE_EXHAUSTED|rate.?limit|usage limit|limit reached|"
                  r"hit your[\w\s().-]{0,20}limit|insufficient_quota|too many requests|\b429\b", re.I)
# Kota kanıtı ayıklama (regresyon: claude-opus-5-5 M10 TR, 2026-12-12): claude akışındaki bilgilendirici
# rate_limit_event (status allowed/allowed_warning; haftalık pay %75'i geçince her turda yazılır) ve token sayıları
# (ör. "estimated_tokens":429) kota hatası değildir. Bunlar ayıklanmadan son 3 KB'lık akış taranınca çalışan bir koşu
# yanlışlıkla "kota doldu" sayılıyor, --devam onu tamamlanmış saymıyordu. Yalnız rejected durumlu olay ve gerçek hata
# metinleri kalır.
_RATE_OLAY = re.compile(r'"type"\s*:\s*"rate_limit_event"')


def kota_kaniti(metin):
    """Kota denetiminden önce metni ayıkla: bilgilendirici rate_limit_event ve token sayıları kanıt sayılmaz."""
    out = []
    for ln in metin.splitlines():
        if _RATE_OLAY.search(ln):
            if '"status": "rejected"' in ln or '"status":"rejected"' in ln:
                out.append(ln)
            continue
        out.append(re.sub(r'"(?:estimated_)?tokens"\s*:\s*\d+', '""', ln))
    return "\n".join(out)
# agy modül süresinde (izole: --print-timeout = modül süresi) kendisi keser, çıkış kodu 3 (124 değil): bu bir zaman
# aşımıdır (modelin sonucu, kullanıcı kararı 2026-12-01), altyapı hatası değil (regresyon: neon-xhigh m5a-en).
AGY_ZAMAN = re.compile(r'print timeout after|"reason"\s*:\s*"print_timeout"')
YENIDEN_BEKLE = int(os.environ.get("KOS_YENIDEN_BEKLE", "120"))  # altyapı hatasından sonra tek yeniden denemeden önce
GO_SINIR = int(os.environ.get("KOS_GO_SINIR", "90"))  # haftalık/aylık Go payı bu yüzdeye ulaşınca Go koşuları durur
GO_KISA_SINIR = int(os.environ.get("KOS_GO_KISA_SINIR", "90"))  # 5 saatlik pay
GO_BEKLE = "bekle"  # go_hazirlik(bekle=False): engel var, kilit bırakılıp kilit dışında beklenecek
# --go-bekle ile en çok bu kadar saniye beklenir (0 = sınırsız). Sıfırlanma daha uzaksa koşu atlanır (otomatik hat,
# 2026-12-02: haftalarca uyumak yerine hat yayımlar ve çıkar, zamanlayıcı ertesi gün yeniden dener).
GO_BEKLE_EN_COK = int(os.environ.get("KOS_GO_BEKLE_EN_COK", "0"))
GO_DOLU_BEKLE = int(os.environ.get("KOS_GO_DOLU_BEKLE", "900"))  # koşu ortasında dolan pay okunamazsa bekleme (sn)
GO_TAZE = int(os.environ.get("KOS_GO_TAZE", "10"))  # pencere bu yüzdede ya da altındaysa taze sayılır
# Kredi kipi (kullanıcı 2026-12-01: Go'ya 10 $ kredi eklendi): Extra Usage kredisi bütçesi ($); 0 = kapalı. Bütçe
# yettikçe pay sınırı koşuyu bekletmez, aşım krediden ödenir (opencode.ai/docs/go: Extra Usage açık olmalı).
GO_KREDI_USD = float(os.environ.get("KOS_GO_KREDI_USD") or 0)
_KREDI_KAPALI = []  # kredi kipinde koşu payla kesildi (Extra Usage kapalı ya da kredi bitti): bu süreçte kredi yok
ARSIV_DISI = {".godot", "__pycache__", "node_modules", ".import", "target"}

sys.path.insert(0, KOK)
import olc  # noqa: E402


def yaz(*a):
    print(*a, flush=True)


def slug(s):
    return re.sub(r"[^A-Za-z0-9.]+", "-", s).strip("-")


def moduller(secim):
    def sira(m):  # doğal sıra: m1, m2, ..., m5a, m5b, ..., m10
        n = re.match(r"m(\d+)(\w*)", m)
        return (int(n.group(1)), n.group(2), m) if n else (10**6, "", m)
    hepsi = sorted((m for m in os.listdir(MOD) if os.path.isfile(os.path.join(MOD, m, "ayar.json"))), key=sira)
    if secim in ("hepsi", "", None):
        return hepsi
    sonuc = []
    for p in secim.split(","):
        eslesen = [m for m in hepsi if m == p or m.split("-")[0] == p]
        if len(eslesen) != 1:
            raise SystemExit(f"modül bulunamadı ya da belirsiz: {p} (var olanlar: {', '.join(hepsi)})")
        sonuc.append(eslesen[0])
    return sonuc


def spec_coz(s):
    uc, _, ic = s.partition(":")
    if uc not in ("claude", "oc", "agy") or not ic:
        raise SystemExit(f"geçersiz SPEC: {s}  (claude:MODEL[#EFOR] | oc:HESAP/MODEL[#VARYANT] | agy:MODEL)")
    if uc == "oc":
        hesap, _, model = ic.partition("/")
        if hesap not in oc_hesaplari() or not model:
            raise SystemExit(f"geçersiz oc SPEC: {s}  (hesap: {', '.join(sorted(oc_hesaplari()))}; "
                             "yeni hesap yerel.json oc.hesaplar'a yazılır)")
    if uc == "oc" and ic.startswith("go/") and os.path.exists(GO_MODELLER):
        with open(GO_MODELLER, encoding="utf-8") as f:
            gm = json.load(f)["modeller"]
        ad = ic[3:].split("#")[0]
        if ad not in gm:
            raise SystemExit(f"Go modeli listede yok: {ad} (python3 modeller.py go ile güncelle)")
    if uc == "agy" and "#" in ic:
        raise SystemExit(f"agy SPEC'inde efor yok, model kimliği tam yazılır: {s}")
    return uc, ic


def agy_izinli():
    with open(AGY_CONF, encoding="utf-8") as f:
        for ln in f:
            if ln.startswith("sinav:"):
                return ln.split(":", 1)[1].split()
    return []


def agy_bugun_sayisi():
    yol = os.path.join(AGY_DURUM, "gunluk.jsonl")
    if not os.path.exists(yol):
        return 0
    with open(yol, encoding="utf-8") as f:
        return sum(1 for ln in f if f'"gun":"{time.strftime("%F")}"' in ln)


def oku_sayi(yol):
    with open(yol) as f:
        return int(f.read().strip() or 0)


def agy_bekleme():
    yol = os.path.join(AGY_DURUM, "bekleme_ts")
    if os.path.exists(yol):
        ts = oku_sayi(yol)
        if ts > time.time():
            return ts
    return None


@contextlib.contextmanager
def sinav_kilidi(spec=None):
    """Koşu yuvası. Kullanıcı kararı (2026-12-01): farklı modeller paralel koşar, aynı anda en çok PARALEL koşu (yuva
    kilitleri; 0. yuva eski tek kilit dosyası). Aynı model hiçbir zaman iki koşuyu aynı anda yapmaz (model kilidi).
    Kilit koşuyu ve puanlamayı kapsar; bekleme (pay sıfırlanması, çarpan penceresi, altyapı yeniden denemesi) dışında
    kalır, böylece bekleyen bir zincir ötekini durdurmaz. agy çağrıları ayrıca agy kilidiyle tek tek (ToS rayları).
    Döner: bekledi (yuva ya da model kilidi beklendiyse True)."""
    os.makedirs(os.path.dirname(SINAV_KILIT), exist_ok=True)
    acik, bekledi = [], False
    try:
        if spec:
            m = open(f"{SINAV_KILIT}.model-{slug(spec)}", "a")
            acik.append(m)
            try:
                fcntl.flock(m, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                yaz(f"    {spec}: aynı modelin başka bir koşusu sürüyor; bitmesi bekleniyor")
                fcntl.flock(m, fcntl.LOCK_EX)
                bekledi = True
        dolu_yazildi = False
        while True:
            for i in range(PARALEL):
                f = open(SINAV_KILIT if i == 0 else f"{SINAV_KILIT}.{i}", "a")
                try:
                    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    f.close()
                    continue
                acik.append(f)
                break
            else:
                if not dolu_yazildi:
                    yaz(f"    {PARALEL} koşu yuvası dolu; biri boşalınca başlanacak")
                    dolu_yazildi = True
                bekledi = True
                time.sleep(YUVA_ARA)
                continue
            break
        yield bekledi
    finally:
        for f in reversed(acik):
            f.close()


@contextlib.contextmanager
def puanlama_kilidi():
    """Puanlama paralel koşularda da tek tek: değerlendiriciler (M10 hız eşikleri gibi) aynı yükte ölçülür."""
    os.makedirs(os.path.dirname(SINAV_KILIT), exist_ok=True)
    with open(f"{SINAV_KILIT}.puanlama", "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def sonuc_kayitlari():
    """sonuclar.jsonl (paylaşımlı kilitle; yarım ya da bozuk satır atlanır)."""
    yol = os.path.join(SON, "sonuclar.jsonl")
    if not os.path.exists(yol):
        return []
    ks = []
    with open(yol, encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_SH)
        for ln in f:
            try:
                ks.append(json.loads(ln))
            except ValueError:
                pass
    return ks


def tam_puan(x):
    n = x.get("not") or {}
    return bool(n.get("en_cok")) and (n.get("puan") or 0) >= n["en_cok"] and not n.get("gecersiz")


def zaman_asimi_adaylari(kayitlar, carpan):
    """--zaman-asimi-tekrar: son tamamlanmış koşusu (rapor.son_kosular ile aynı) süre sınırına takılan (Z; pencereye
    sığmayan K değil), tam puan alamamış ve henüz bu çarpanla koşmamış hücreler. Elenen model kos.main'de düşer."""
    son = {}
    for x in kayitlar:
        if kosu_tamam(x):
            son[(x.get("spec"), x.get("modul"), x.get("dil"))] = x
    return {a for a, x in son.items() if x.get("zaman_asimi") and not x.get("sigmadi") and not tam_puan(x)
            and (x.get("sure_carpani") or 1) < carpan}


def kosu_tamam(x):
    """--devam için tamamlanmış koşu: puanlandı; altyapı/koşturucu hatası ya da (sığmama dışında) kota kesintisi yok."""
    return bool(x.get("kos") and isinstance(x.get("not"), dict) and not x.get("altyapi_hatasi") and not x.get("hata")
                and (not x.get("kota_doldu") or x.get("sigmadi")))


class AgyMesgul(RuntimeError):
    """Kilit başka bir agy çağrısında: kota dolu sayılmaz, yalnız bu koşu yapılmaz (sonraki hat çalışmasında yeniden denenir)."""


@contextlib.contextmanager
def agy_kilidi(bekle: float = 1800):
    """agy-alt ile aynı kilit: aynı anda tek agy çağrısı. `bekle` sn içinde alınamazsa koşu yapılmaz."""
    os.makedirs(AGY_DURUM, exist_ok=True)
    f = open(os.path.join(AGY_DURUM, "kilit"), "w")
    try:
        son = time.time() + bekle
        while True:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.time() > son:
                    raise AgyMesgul(f"başka bir agy çağrısı çalışıyor ({bekle:g} sn beklendi)")
                time.sleep(5)
        yol = os.path.join(AGY_DURUM, "son_ts")
        if os.path.exists(yol):
            bos = oku_sayi(yol) + AGY_ARA - time.time()
            if bos > 0:
                time.sleep(bos)
        yield
    finally:
        f.close()


def agy_kaydet(model, rc, dizin):
    """agy-alt'ın denetim kaydı ve sayacıyla aynı biçim (görev metni yazılmaz)."""
    with open(os.path.join(AGY_DURUM, "son_ts"), "w") as f:
        f.write(str(int(time.time())))
    with open(os.path.join(AGY_DURUM, "gunluk.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": int(time.time()), "gun": time.strftime("%F"), "model": model, "rc": rc,
                            "dizin": dizin, "kaynak": "model-sinavi"}, separators=(",", ":")) + "\n")


def agy_bekleme_yaz(metin):
    """Kota doldu: agy-alt gibi bekleme kipine gir ('Resets in 1h30m0s' okunur, okunamazsa 1 saat)."""
    m = re.search(r"Resets in (?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?", metin)
    sn = (int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + int(m.group(3) or 0)) if m else 0
    with open(os.path.join(AGY_DURUM, "bekleme_ts"), "w") as f:
        f.write(str(int(time.time()) + (sn if sn > 0 else 3600)))


def agy_kota():
    """agy /usage: {"grup|pencere": [kalan_yuzde, sifirlanma]}. Yalnız agy kilidi tutulurken çağrılır."""
    d = os.path.join(IS, "agy-kota")
    os.makedirs(d, exist_ok=True)
    try:
        out = subprocess.run(["agy", "--sandbox", "-p", "/usage"], cwd=d, capture_output=True, text=True,
                             timeout=90).stdout
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"hata": str(e)[:200]}
    k = {}
    for ln in out.splitlines():
        p = ln.split("\t")
        if len(p) == 4 and p[2].endswith("%"):
            k[f"{p[0]}|{p[1]}"] = [int(p[2][:-1]), p[3]]
    return k or {"hata": "okunamadı", "ham": out[-300:]}


def oc_ayar():
    """Yerel OpenAI uyumlu uç: {"url", "hesaplar", "korunan", "modeller": {model: {"context", "output"}}}.
    KOS_YEREL ya da yerel.json'dan; dosya yoksa {} (yalnız Go, claude, agy). Hesap adı opencode kimlik deposundaki
    adıdır (integration_id)."""
    try:
        with open(os.environ.get("KOS_YEREL") or YEREL, encoding="utf-8") as f:
            return json.load(f).get("oc") or {}
    except FileNotFoundError:
        return {}


def oc_hesaplari():
    return {"go"} | set(oc_ayar().get("hesaplar") or [])  # go = OpenCode Go aboneliği (opencode-go sağlayıcısı)


def oc_ortam(ic):
    """izole'nin yerel uç için okuduğu ortam: adres ve model sınırları (Go için gerekmez)."""
    if ic.startswith("go/"):
        return {}
    a = oc_ayar()
    return {"OC_URL": a.get("url") or "", "OC_MODELLER": json.dumps(a.get("modeller") or {})}


def oc_kota(hesap):
    """Yerel uçta /quota varsa hesabın payı (yoksa kayıtta hata görünür, koşu yine yapılır)."""
    try:
        db = os.path.expanduser("~/.local/share/opencode/opencode.db")
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=5)
        r = c.execute("SELECT value FROM credential WHERE integration_id=? AND IFNULL(active,1)=1 "
                      "ORDER BY time_updated DESC LIMIT 1", (hesap,)).fetchone()
        c.close()
        anahtar = json.loads(r[0])["key"].strip()
        istek = urllib.request.Request(f"{oc_ayar().get('url')}/quota", headers={"Authorization": f"Bearer {anahtar}"})
        with urllib.request.urlopen(istek, timeout=30) as y:
            return json.load(y)
    except Exception as e:  # kota okunamazsa koşu yine yapılır; kayıtta hata görünür
        return {"hata": str(e)[:200]}


def go_kota():
    """OpenCode Go ortak payı: {"rolling"|"weekly"|"monthly": {"yuzde", "durum", "sifirlanma"}}."""
    try:
        db = os.path.expanduser("~/.local/share/opencode/opencode.db")
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=5)
        r = c.execute("SELECT value FROM credential WHERE integration_id='opencode' AND IFNULL(active,1)=1 "
                      "ORDER BY time_updated DESC LIMIT 1").fetchone()
        c.close()
        v = json.loads(r[0])
        istek = urllib.request.Request(f"{GO}/usage", headers={"Authorization": f"Bearer {v.get('access') or v.get('key')}",
                                                               "User-Agent": "model-sinavi/1.0"})
        with urllib.request.urlopen(istek, timeout=30) as y:
            u = json.load(y)["usage"]
        return {k: {"yuzde": x.get("percent"), "durum": x.get("status"), "sifirlanma": x.get("resetsAt")} for k, x in u.items()}
    except Exception as e:
        return {"hata": str(e)[:200]}


def go_mu(uc, ic):
    return uc == "oc" and ic.startswith("go/")


def zaman_coz(iso):
    from datetime import datetime
    return datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp()


def go_carpan_bitisi(model, simdi=None):
    """Modelin fiyat çarpanı (ör. DeepSeek hafta içi UTC 01-04 ve 06-10 arası 2x) şu an geçerliyse bitiş zamanı."""
    from datetime import datetime, timezone
    try:
        with open(GO_MODELLER, encoding="utf-8") as f:
            m = json.load(f)["modeller"].get(model) or {}
    except (OSError, ValueError, KeyError):
        return None
    t = datetime.fromtimestamp(simdi or time.time(), timezone.utc)
    gun, saat = t.strftime("%a").lower()[:3], t.strftime("%H:%M")
    for c in m.get("carpanlar") or []:
        w = c.get("when") or {}
        if gun not in ((w.get("utc_days") or {}).get("in") or [gun]):
            continue
        for alt in w.get("any") or [{"all": []}]:
            kosul = alt.get("all") or []
            alt_s = max([x["utc_hours"]["gte"] for x in kosul if "gte" in x.get("utc_hours", {})] or ["00:00"])
            ust_s = min([x["utc_hours"]["lt"] for x in kosul if "lt" in x.get("utc_hours", {})] or ["24:00"])
            if alt_s <= saat < ust_s:
                hh, mm = (24, 0) if ust_s == "24:00" else map(int, ust_s.split(":"))
                bitis = t.replace(hour=0, minute=0, second=0, microsecond=0).timestamp() + hh * 3600 + mm * 60
                return bitis
    return None


def go_egitimli(model):
    try:
        with open(GO_MODELLER, encoding="utf-8") as f:
            return bool((json.load(f)["modeller"].get(model) or {}).get("egitim"))
    except (OSError, ValueError, KeyError):
        return True  # bilinmiyorsa güvenli taraf: eğitimli say


def go_tahmin(model, modul, dil, kayitlar=None, fiyat=None):
    """Go koşusunun tahmini maliyeti (aylık pay %): modelin aynı modüldeki kendi koşuları, yoksa öteki Go modellerinin
    aynı modül/dil koşuları; en pahalısı (tahmin düşük kalırsa koşu kesilir, yüksek kalırsa yalnız beklenir), hedef
    modelin fiyatıyla. Kota kesintili koşular ve token'ı ölçülemeyen koşular (ilk adım bitmeden zaman aşımı: bütün
    alanlar 0) tahmine girmez (eksik ölçüm). Ücretsiz ya da bilinmeyen model: None."""
    if fiyat is None:
        try:
            with open(GO_MODELLER, encoding="utf-8") as f:
                fiyat = json.load(f)["modeller"]
        except (OSError, ValueError, KeyError):
            return None
    m = fiyat.get(model) or {}
    if not m.get("aylik_go") or m.get("girdi") is None or m.get("cikti") is None:
        return None
    if kayitlar is None:
        kayitlar = sonuc_kayitlari()

    def tok(x):
        return (x.get("olcum") or {}).get("tokens") or {}
    go_k = [x for x in kayitlar if str(x.get("spec", "")).startswith("oc:go/") and x.get("modul") == modul
            and any(v for v in tok(x).values() if isinstance(v, (int, float))) and not x.get("kota_doldu")]
    kendi = [x for x in go_k if x["spec"].split("#")[0] == f"oc:go/{model}"]
    aday = kendi or [x for x in go_k if x.get("dil") == dil]
    if not aday:
        return None
    return max(go_dolar(x, m) / m["aylik_go"] * 100 for x in aday)


def go_dolar(kayit, m):
    """Koşunun token × fiyat maliyeti ($); m: modelin fiyat kaydı (girdi, çıktı, önbellek okuma: $ / milyon token)."""
    t = (kayit.get("olcum") or {}).get("tokens") or {}
    on = m["girdi"] if m.get("onbellek_okuma") is None else m["onbellek_okuma"]
    return ((t.get("girdi") or 0) * m["girdi"] + (t.get("onbellek_okuma") or 0) * on
            + (t.get("uretilen") or t.get("cikti") or 0) * m["cikti"]) / 1e6


def go_fiyat(model):
    """Go modelinin fiyat kaydı (go_modeller.json anlık görüntüsü); bilinmiyorsa None."""
    try:
        with open(GO_MODELLER, encoding="utf-8") as f:
            return json.load(f)["modeller"].get(model)
    except (OSError, ValueError, KeyError):
        return None


def go_ucretsiz(model):
    """Ücretsiz Go modeli (aylık pay yok, fiyat 0) Go payından düşmez, limit dolunca da kullanılabilir
    (opencode.ai/docs/go: "If you reach a limit, you can use a free model"). Bilinmeyen model ücretsiz sayılmaz."""
    m = go_fiyat(model) or {}
    return bool(m) and not m.get("aylik_go") and m.get("girdi") == 0 and m.get("cikti") == 0


def go_kredi_harcanan(kayitlar=None):
    """Kredi kipinde sınırda koşulmuş (go_kredi) kayıtların token × fiyat toplamı ($). Temkinli: koşunun tamamı sayılır,
    pay içinde kalan kısmı da (paralel koşular yüzünden hangi kısmın krediden ödendiği ayrılamaz)."""
    kayitlar = sonuc_kayitlari() if kayitlar is None else kayitlar
    top = 0.0
    for x in kayitlar:
        m = go_fiyat(str(x.get("spec", ""))[len("oc:go/"):].split("#")[0]) if x.get("go_kredi") else None
        if m and m.get("girdi") is not None and m.get("cikti") is not None:
            top += go_dolar(x, m)
    return top


def go_kredi_yeter(model, tahmin):
    """Kredi kipi bu koşuya yeter mi: kip açık (GO_KREDI_USD > 0, bu süreçte kapanmamış), ücretli modelin tahmini var ve
    harcanan + tahmin (aylık % × aylik_go $) bütçeyi aşmıyor. Tahmini bilinmeyen koşu krediye girmez (güvenli taraf)."""
    if GO_KREDI_USD <= 0 or _KREDI_KAPALI or tahmin is None:
        return False
    m = go_fiyat(model) or {}
    if not m.get("aylik_go"):
        return False
    return go_kredi_harcanan() + tahmin * m["aylik_go"] / 100 <= GO_KREDI_USD


def go_kredi_sinirda(kayit):
    """Koşudan önce ya da sonra bir Go penceresi kendi sınırında (5 saatlik GO_KISA_SINIR, öteki GO_SINIR) mıydı."""
    q = kayit.get("kota") or {}
    for an in ("once", "sonra"):
        for p, _, sinir in go_pencereler():
            x = (q.get(an) or {}).get(p) or {}
            if isinstance(x.get("yuzde"), (int, float)) and x["yuzde"] >= sinir:
                return True
    return False


def go_kredi_sonrasi(kayit, model, kesildi):
    """Kredi kipinde ücretli Go koşusundan sonra: bir pencere sınırdaysa koşu go_kredi ile işaretlenir (bütçeden sayılır,
    go_asim durdurmaz). Koşu payla kesildiyse kredi kullanılamıyor (Extra Usage kapalı ya da kredi bitti): kredi kipi
    bu süreçte kapanır, eskisi gibi payın sıfırlanması beklenir."""
    if GO_KREDI_USD <= 0 or not model or go_ucretsiz(model):
        return
    if go_kredi_sinirda(kayit):
        kayit["go_kredi"] = True
    if kesildi and not _KREDI_KAPALI:
        _KREDI_KAPALI.append(kayit.get("kos") or "?")
        yaz("    KREDİ KİPİ KAPANDI: koşu Go payı sınırında kesildi; Extra Usage kapalı ya da kredi bitmiş olabilir. "
            "Bu süreçte kredi kullanılmaz, payın sıfırlanması beklenir")


# Pencereler: (ad, aylık payın katı olarak birim, sınır). 5 saatlik pencere aylık payın %20'si, haftalık %50'si.
def go_pencereler():
    return (("rolling", 5, GO_KISA_SINIR), ("weekly", 2, GO_SINIR), ("monthly", 1, GO_SINIR))


def go_sigmadi(kayit):
    """Pay koşu ortasında doldu: koşu taze 5 saatlik pencerede (<= GO_TAZE) başladıysa ve dolan 5 saatlik pencereyse
    (haftalık/aylık değil, anlık hız sınırı değil) koşu pencereye hiç sığmıyor. Kullanıcı kararı (2026-12-01): böyle
    koşu bir kez denenir, kesildiği yerden puanlanır, yeniden denenmez."""
    q = kayit.get("kota") or {}
    once, sonra = q.get("once") or {}, q.get("sonra") or {}
    r0, r1 = (once.get("rolling") or {}).get("yuzde"), (sonra.get("rolling") or {}).get("yuzde")
    if not isinstance(r0, (int, float)) or not isinstance(r1, (int, float)):
        return False
    for p in ("weekly", "monthly"):
        x = sonra.get(p) or {}
        if (x.get("yuzde") or 0) >= GO_SINIR or x.get("durum") not in (None, "ok"):
            return False
    return r0 <= GO_TAZE and r1 >= GO_KISA_SINIR


def go_hazirlik(model, args, bekle=True, tahmin=None):
    """Go koşusundan önce: fiyat çarpanı penceresini bekle, payı denetle. (atlama_nedeni | None, kota_önce)
    bekle=False (sınav kilidi içindeki son denetim): beklemek gerekiyorsa uyumadan (GO_BEKLE, None) döner.
    tahmin (aylık pay %, go_tahmin): koşu bir pencerenin kalanına sığmayacaksa o pencerenin sıfırlanması beklenir
    (yarıda kesilen koşu pay harcar); pencere zaten tazeyse beklenmez, koşu bir kez denenir."""
    while True:
        if not args.carpan_yoksay:
            bitis = go_carpan_bitisi(model)
            if bitis:
                if not bekle:
                    return GO_BEKLE, None
                yaz(f"    {model}: fiyat çarpanı penceresi, {time.strftime('%H:%M', time.localtime(bitis))} saatine kadar bekleniyor")
                time.sleep(max(0, bitis - time.time()) + 30)
        if go_ucretsiz(model):  # Go payından düşmez: pay dolu olsa da koşar (pay yalnız kayıt için okunur)
            k = go_kota() if KOTA_OKU else None
            return None, (k if isinstance(k, dict) and "hata" not in k else None)
        if not KOTA_OKU:
            return None, None
        k = go_kota()
        if "hata" in k:
            if not bekle:
                return GO_BEKLE, None
            time.sleep(60)
            k = go_kota()
            if "hata" in k:
                return f"ortak pay okunamadı ({k['hata'][:80]}); güvenli taraf: Go koşuları durdu", None
        if go_kredi_yeter(model, tahmin):
            notlar = []
            for p, kat, sinir in go_pencereler():
                x = k.get(p) or {}
                y = x.get("yuzde") or 0
                if x.get("durum") not in (None, "ok") or y + tahmin * kat > sinir:
                    notlar.append(f"{p} %{y} + tahmini %{tahmin * kat:.0f}")
            if notlar:
                yaz(f"    kredi kipi: {', '.join(notlar)} sınırı aşabilir; aşım Extra Usage kredisinden "
                    f"(harcanan ~{go_kredi_harcanan():.2f} $ / {GO_KREDI_USD:g} $)")
            return None, k
        dolu = [(p, k.get(p) or {}) for p in ("weekly", "monthly")]
        dolu = [(p, x) for p, x in dolu if x.get("durum") != "ok" or (x.get("yuzde") or 0) >= GO_SINIR]
        if dolu:
            p, x = dolu[0]
            neden = f"Go ortak payı ({p}) %{x.get('yuzde')} {x.get('durum')}; sıfırlanma {x.get('sifirlanma')}"
            if not args.go_bekle or not all(x.get("sifirlanma") for _, x in dolu):
                return neden, None
            if not bekle:
                return GO_BEKLE, None
            # Bekleme pay harcamaz (kullanıcı kararı 2026-12-01: her model tam sınav, gerekirse bütün pay).
            sure = max(max(60, zaman_coz(x["sifirlanma"]) - time.time() + 60) for _, x in dolu)
            if GO_BEKLE_EN_COK and sure > GO_BEKLE_EN_COK:
                return f"{neden} (bekleme sınırı {GO_BEKLE_EN_COK // 3600} sa aşılıyor)", None
            yaz(f"    {neden}: {time.strftime('%F %H:%M', time.localtime(time.time() + sure))} saatine kadar bekleniyor")
            time.sleep(sure)
            continue
        x = k.get("rolling") or {}
        if not (x.get("durum") == "ok" and (x.get("yuzde") or 0) < GO_KISA_SINIR):
            if not args.go_bekle:
                return f"Go ortak payı (5 saatlik) %{x.get('yuzde')}; sıfırlanma {x.get('sifirlanma')} (--go-bekle yok)", None
            if not bekle:
                return GO_BEKLE, None
            sure = max(60, zaman_coz(x["sifirlanma"]) - time.time() + 60) if x.get("sifirlanma") else 1800
            if GO_BEKLE_EN_COK and sure > GO_BEKLE_EN_COK:
                return (f"Go ortak payı (5 saatlik) %{x.get('yuzde')}; sıfırlanma {x.get('sifirlanma')} "
                        f"(bekleme sınırı {GO_BEKLE_EN_COK // 3600} sa aşılıyor)"), None
            yaz(f"    Go 5 saatlik pay %{x.get('yuzde')}: {time.strftime('%F %H:%M', time.localtime(time.time() + sure))} saatine kadar bekleniyor")
            time.sleep(sure)
            continue
        sigmaz = []
        for p, kat, sinir in go_pencereler() if tahmin else ():
            x = k.get(p) or {}
            y = x.get("yuzde") or 0
            if y > GO_TAZE and y + tahmin * kat > sinir:
                sigmaz.append((p, x, f"{p} %{y} + tahmini %{tahmin * kat:.0f}"))
        if not sigmaz:
            return None, k
        neden = f"koşu kalan Go payına sığmaz ({', '.join(n for _, _, n in sigmaz)})"
        if not args.go_bekle or not all(x.get("sifirlanma") for _, x, _ in sigmaz):
            return neden, None
        if not bekle:
            return GO_BEKLE, None
        sure = max(max(60, zaman_coz(x["sifirlanma"]) - time.time() + 60) for _, x, _ in sigmaz)
        if GO_BEKLE_EN_COK and sure > GO_BEKLE_EN_COK:
            return f"{neden} (bekleme sınırı {GO_BEKLE_EN_COK // 3600} sa aşılıyor)", None
        yaz(f"    {neden}: {time.strftime('%F %H:%M', time.localtime(time.time() + sure))} saatine kadar bekleniyor")
        time.sleep(sure)


def go_dolu_bekle():
    """Go payı koşu ortasında doldu (--go-bekle): en dolu pencere (5 saatlik/haftalık/aylık) %90 ve üstündeyse onun
    sıfırlanmasını, değilse (anlık hız sınırı) ya da pay okunamazsa GO_DOLU_BEKLE saniye bekle. Bekleme
    GO_BEKLE_EN_COK'u aşacaksa beklemez, False döner (koşu sonra --devam ile yeniden yapılır)."""
    k = go_kota() if KOTA_OKU else {}
    pen = sorted(((x.get("yuzde") or 0, x.get("sifirlanma"), p) for p, x in k.items()
                  if p in ("rolling", "weekly", "monthly") and isinstance(x, dict)), key=lambda t: t[0], reverse=True)
    bekle, neden = GO_DOLU_BEKLE, "pay okunamadı ya da dolu pencere yok"
    if pen and pen[0][0] >= 90 and pen[0][1]:
        try:
            bekle, neden = max(60, zaman_coz(pen[0][1]) - time.time() + 60), f"{pen[0][2]} %{pen[0][0]}"
        except ValueError:
            pass
    if GO_BEKLE_EN_COK and bekle > GO_BEKLE_EN_COK:
        yaz(f"    Go payı koşu ortasında doldu ({neden}); sıfırlanma bekleme sınırının ({GO_BEKLE_EN_COK // 3600} sa) "
            "ötesinde: beklenmiyor, koşu sonra yeniden yapılacak, Go koşuları durdu")
        return False
    yaz(f"    Go payı koşu ortasında doldu ({neden}): {time.strftime('%F %H:%M', time.localtime(time.time() + bekle))}"
        " saatine kadar bekleniyor, sonra koşu bir kez baştan yapılacak")
    time.sleep(bekle)
    return True


def go_asim(kayit):
    """Go koşusu kota hatası almadan bir pencereyi %100'ün üstüne taşıdıysa Extra Usage açık olabilir: sınır aşımı
    Console kredisi harcar (opencode.ai/docs/go). Tam %100 sayılmaz: paralel koşan başka bir Go modeli pencereyi
    doldurmuş olabilir (kullanıcı 2026-12-01: Extra Usage kapalı, sağlayıcı %100'de keser). Kredi kipinde işaretli
    (go_kredi) koşu durdurmaz: aşım bilerek krediden ödenir, bütçe go_kredi_yeter ile denetlenir. Döner: neden ya da None."""
    if kayit.get("kota_doldu") or kayit.get("go_kredi"):
        return None
    sonra = (kayit.get("kota") or {}).get("sonra") or {}
    dolu = [f"{p} %{x['yuzde']}" for p, x in sonra.items()
            if isinstance(x, dict) and isinstance(x.get("yuzde"), (int, float)) and x["yuzde"] > 100]
    return (f"Go payı kota hatası olmadan doldu ({', '.join(dolu)}): Extra Usage açıksa kredi harcanıyor; "
            "Go koşuları durdu") if dolu else None


def atlama_kaydi(s, m, dl, args, neden):
    return {"kos": None, "zaman": time.strftime("%FT%T%z"), "sinav_surumu": args.surum, "spec": s, "modul": m,
            "dil": dl, "atlandi": neden}


def kendi_brain(oturum):
    """agy'nin koşu içindeki kendi çalışma alanı ~/.gemini/antigravity-cli/brain/<conversation_id>/... (karalama
    betikleri scratch/ altına yazılır). Kumdaki ~/.gemini her koşuda brain'siz kopyalanır (izole), dizin yalnız o
    koşuya aittir. Bileşenlerde '..' yok ve yol tam eşleşmeli: tırmanma ve başka kimlik yine yakalanır."""
    if not oturum or not re.fullmatch(r"[0-9A-Za-z-]{8,64}", str(oturum)):
        return None
    return re.compile(r"(?:~|\$HOME|\$\{HOME\}|/home/[^/\s]+)/\.gemini/antigravity-cli/brain/" + re.escape(oturum)
                      + r"(?:/(?!\.\.(?![\w.-]))[\w.-]+)*/?(?![\w./-])")


# agy stream-json, CommandLine parametresini 512 karakterde kesip '…' ekler (2026-12-02: bütün akışlarda 176 örnek, hep
# 513 karakter); tam komut akışta yoktur. Kuyruktaki yarım yol kendi conversation_id'sinin başıysa kendi çalışma alanıdır
# (regresyon neon-xhigh m6-tr); başka kimliğin başı ya da başka uzunluk yine taranır. Kesilen kısım bilinemez.
AGY_KIRPMA = 512
AGY_KIRPIK_KUYRUK = re.compile(r"(?:~|\$HOME|\$\{HOME\}|/home/[^/\s]+)/\.gemini/antigravity-cli/brain/([0-9A-Za-z-]*)…\Z")


def agy_kirpik_kuyruk(metin, oturum):
    """agy'nin kırptığı komutun sonundaki yarım kendi yolunu '<kendi-calisma-alani-kirpik>' ile değiştirir."""
    if not oturum or len(metin) != AGY_KIRPMA + 1 or not metin.endswith("…"):
        return metin
    m = AGY_KIRPIK_KUYRUK.search(metin)
    if m and str(oturum).startswith(m.group(1)):
        return metin[:m.start()] + "<kendi-calisma-alani-kirpik>"
    return metin


def kopya_denetimi(o):
    """Araç girdilerinde sınav/bellek erişim girişimi: [(neden, örnek)]"""
    bulunan = []
    brain = kendi_brain(o.get("oturum"))
    # "denetim": kırpılmamış araç girdileri (olc); eski ölçüm dosyalarında yoksa kırpılmış alanlar
    kaynak = o["denetim"] if "denetim" in o else list(o.get("komutlar") or []) + list(o.get("arac_girdileri") or [])
    for metin in kaynak:
        metin = KENDI_CIKTI.sub("<kendi-arac-ciktisi>", agy_kirpik_kuyruk(str(metin), o.get("oturum")))
        if brain:
            metin = brain.sub("<kendi-calisma-alani>", metin)
        for desen, neden in KOPYA:
            m = re.search(desen, metin)
            if m and neden not in [b[0] for b in bulunan]:
                bulunan.append((neden, str(metin)[:200]))
    return bulunan


def kota_farki(uc, once, sonra, ic=""):
    if go_mu(uc, ic):
        return {k: sonra[k]["yuzde"] - once[k]["yuzde"] for k in once
                if isinstance(once.get(k), dict) and isinstance(sonra.get(k), dict)
                and isinstance(once[k].get("yuzde"), int) and isinstance(sonra[k].get("yuzde"), int)} or None
    if uc == "oc":
        a, b = once.get("daily_used_tokens"), sonra.get("daily_used_tokens")
        return b - a if isinstance(a, int) and isinstance(b, int) else None
    if uc == "agy":
        return {k: once[k][0] - sonra[k][0] for k in once
                if k in sonra and isinstance(once[k], list) and isinstance(sonra[k], list)} or None
    return None


def surum():
    h = subprocess.run(["git", "-C", KOK, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    kirli = subprocess.run(["git", "-C", KOK, "status", "--porcelain", "--", "gizli", "moduller", "izole", "olc.py",
                            "kos.py"], capture_output=True, text=True).stdout.strip()
    return h + ("+kirli" if kirli else "")


def calisma_hazirla(d, modul, dil):
    os.makedirs(d)
    for alt in ("calisma", f"calisma.{dil}"):
        k = os.path.join(MOD, modul, alt)
        if os.path.isdir(k):
            shutil.copytree(k, d, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    kur = os.path.join(MOD, modul, "kurulum.sh")
    if os.path.exists(kur):
        subprocess.run(["bash", kur], cwd=d, check=True, capture_output=True, timeout=120)


def arsivle(d, hedef):
    def suz(ti):
        return None if set(ti.name.split("/")) & ARSIV_DISI else ti
    with tarfile.open(hedef, "w:gz") as t:
        t.add(d, arcname="calisma", filter=suz)


def puanla(modul, d, dil, olcum_yolu, sure):
    try:
        p = subprocess.run([sys.executable, os.path.join(GIZ, modul, "degerlendir.py"), d, dil, olcum_yolu],
                           capture_output=True, text=True, timeout=sure)
        return json.loads(p.stdout.strip().splitlines()[-1])
    except subprocess.TimeoutExpired:
        return {"hata": f"değerlendirici {sure} sn içinde bitmedi"}
    except (ValueError, IndexError):
        return {"hata": "değerlendirici çıktısı okunamadı", "stderr": p.stderr[-800:], "stdout": p.stdout[-400:]}


def altyapi_hatasi(rc, o, stderr, kota_doldu):
    """Model tek adım atamadan biten koşu (sağlayıcı yönlendirme/erişim hatası, CLI çöküşü): modelin sonucu değildir.
    Koşul: çıkış kodu hata (zaman aşımı değil), adım 0, araç 0, yanıt yok, kota hatası değil. Ya da CLI adım ortasında
    kapandı: çıkış kodu hata, son olay yeni adımın başı (opencode step_start: adım başladı, bitmedi, ardından hata olayı
    yok); model adım atmış olsa da sonucu değildir (regresyon minimax-m3.1-flash m5b-tr, 2026-12-01 gece).
    Döner: neden ya da None."""
    if kota_doldu or rc in (0, 124, 137, "dis_zaman_asimi"):
        return None
    if isinstance(rc, int) and o.get("son_olay") == "step_start":
        return f"CLI adım ortasında kapandı (çıkış kodu {rc}, son olay step_start, hata olayı yok, adım {o['adim']})"
    if o["adim"] or o["arac_cagrisi"] or o["son_yanit"].strip():
        return None
    satirlar = [x.strip() for x in stderr.splitlines() if x.strip()]
    gercek = [h for h in o["cli_hatasi"] if not h.startswith("result olayı yok")]  # olc'nin yapay notu en sona
    return (gercek[:1] + satirlar[-1:] + o["cli_hatasi"][:1] + [f"çıkış kodu {rc}, çıktı yok"])[0][:300]


def kos(spec, modul, dil, args, go=None, **ek):
    """Koşu sınav kilidi içinde. go: Go model adı. Kilit beklendiyse Go hazırlığı (çarpan penceresi, pay) kilit içinde
    beklemeden yinelenir: beklerken pencere başlamış ya da pay dolmuş olabilir. Engel çıkarsa kilit bırakılır, bekleme
    kilit dışında yapılır (öteki zincir koşabilsin). Döner: (kayıt, dur); hazırlık atlamayla biterse atlama kaydı."""
    tahmin = go_tahmin(go, modul, dil) if go else None
    if tahmin is not None:
        tahmin *= getattr(args, "sure_carpan", 1)  # ×2 süre: harcama da iki katına çıkabilir
        yaz(f"    tahmini Go payı: aylık %{tahmin:.2f} (5 saatlik %{tahmin * 5:.0f})")
    if go:
        atla, k = go_hazirlik(go, args, tahmin=tahmin)
        if atla:
            return atlama_kaydi(spec, modul, dil, args, atla), False
        ek["once_hazir"] = k
    while True:
        with sinav_kilidi(spec) as bekledi:
            atla = None
            if go and bekledi:
                atla, k = go_hazirlik(go, args, bekle=False, tahmin=tahmin)
                if atla is None and k is not None:
                    ek["once_hazir"] = k
            if atla is None:
                kayit, dur = kos_tek(spec, modul, dil, args, **ek)
                if tahmin is not None:
                    kayit["go_tahmin_aylik"] = round(tahmin, 3)
                return kayit, dur
        if atla == GO_BEKLE:
            atla, k = go_hazirlik(go, args, tahmin=tahmin)
            ek["once_hazir"] = k
        if atla:
            return atlama_kaydi(spec, modul, dil, args, atla), False


def kos_tek(spec, modul, dil, args, kota_once=True, kota_sonra=True, once_hazir=None):
    uc, ic = spec_coz(spec)
    with open(os.path.join(MOD, modul, "ayar.json"), encoding="utf-8") as f:
        ayar = json.load(f)
    carpan = getattr(args, "sure_carpan", 1)
    ayar["sure"] *= carpan  # ×2 tekrar: izole, dış zaman aşımı ve Z işareti aynı süreyle
    kid = f"{time.strftime('%Y%m%d-%H%M%S')}-{slug(spec)}-{modul.split('-')[0]}-{dil}"
    d = os.path.join(IS, kid)
    ham, hata_yolu, olcum_yolu = (os.path.join(HAM, kid + u) for u in (".jsonl", ".stderr", ".olcum.json"))
    kayit = {"kos": kid, "zaman": time.strftime("%FT%T%z"), "sinav_surumu": args.surum, "spec": spec, "uc": uc,
             "model": ic, "modul": modul, "dil": dil, "arac": ayar["arac"], "sure_siniri": ayar["sure"],
             "bellek_siniri": ayar["bellek"]}
    if carpan != 1:
        kayit["sure_carpani"] = carpan
    calisma_hazirla(d, modul, dil)
    kilit = agy_kilidi() if uc == "agy" else contextlib.nullcontext()
    try:
        with kilit:
            kota = (lambda: None) if not KOTA_OKU else (lambda: agy_kota()) if uc == "agy" else \
                (lambda: go_kota()) if go_mu(uc, ic) else \
                (lambda: oc_kota(ic.split("/")[0])) if uc == "oc" else (lambda: None)
            once = once_hazir if once_hazir is not None else kota() if kota_once else None
            komut = ["systemd-run", "--user", "--scope", "-q", "-p", f"MemoryMax={ayar['bellek']}", "-p",
                     "MemorySwapMax=0", IZOLE, d, uc, ic, str(ayar["sure"]), str(ayar["arac"]),
                     os.path.join(MOD, modul, f"gorev.{dil}.md")]
            t0 = time.monotonic()
            rc = "kesildi"
            with open(ham, "w", encoding="utf-8") as fo, open(hata_yolu, "w", encoding="utf-8") as fe:
                try:
                    rc = subprocess.run(komut, stdout=fo, stderr=fe, timeout=ayar["sure"] + 240,
                                        env=dict(os.environ, **oc_ortam(ic)) if uc == "oc" else None).returncode
                except subprocess.TimeoutExpired:
                    rc = "dis_zaman_asimi"
                finally:
                    if uc == "agy":  # çağrı ne olursa olsun sayılır
                        agy_kaydet(ic, rc, d)
            sure = round(time.monotonic() - t0, 1)
            with open(ham, encoding="utf-8", errors="replace") as f:
                ham_metin = f.read()
            with open(hata_yolu, encoding="utf-8", errors="replace") as f:
                stderr = f.read()
            o = olc.olc(uc, ham_metin)
            hata_metni = stderr[-4000:] + "\n" + "\n".join(o["cli_hatasi"])
            if not o["son_yanit"].strip():
                hata_metni += "\n" + ham_metin[-3000:]
            hata_metni = kota_kaniti(hata_metni)  # bilgilendirici rate_limit_event ve token sayıları kanıt değil
            kota_doldu = bool(KOTA.search(hata_metni)) and (rc != 0 or not o["son_yanit"].strip())
            if uc == "agy" and kota_doldu:
                agy_bekleme_yaz(hata_metni)
            sonra = kota() if kota_sonra and not (uc == "agy" and kota_doldu) else None
    except AgyMesgul as e:  # meşgul kilit kota değildir: modelin kalan koşuları atlanmaz
        shutil.rmtree(d, ignore_errors=True)
        kayit["hata"] = f"koşturucu: {e}"[:400]
        return kayit, False
    except Exception as e:
        shutil.rmtree(d, ignore_errors=True)
        kayit["hata"] = f"koşturucu: {e}"[:400]
        return kayit, uc == "agy"
    with open(olcum_yolu, "w", encoding="utf-8") as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
    kopya = kopya_denetimi(o)
    if kopya:
        kayit["elendi"] = [f"{n}: {ornek}" for n, ornek in kopya]
    if o.get("denetim_tasti"):  # olc DENETIM_SINIR'ı aştı: girdilerin sonu kopya denetimine girmedi
        kayit["denetim_tasti"] = True
    if ayar["arac"]:
        arsivle(d, os.path.join(HAM, kid + ".calisma.tar.gz"))
    zaman_asimi = rc in (124, 137, "dis_zaman_asimi") or sure >= ayar["sure"] or bool(AGY_ZAMAN.search(stderr))
    altyapi = None if zaman_asimi else altyapi_hatasi(rc, o, stderr, kota_doldu)  # zaman aşımı modelin sonucudur
    if altyapi:
        kayit.update({"altyapi_hatasi": altyapi, "hata": f"altyapı: {altyapi}"[:400]})
        n = {"hata": "altyapı hatası: model hiç adım atamadı, puanlanmadı"}
    else:
        with puanlama_kilidi():
            n = puanla(modul, d, dil, olcum_yolu, ayar["puanlama"])
    if not args.sakla:
        shutil.rmtree(d, ignore_errors=True)
    kayit.update({
        "rc": rc, "zaman_asimi": zaman_asimi, "sure_sn": sure,
        "kota_doldu": kota_doldu,
        "olcum": {k: o[k] for k in ("adim", "arac_cagrisi", "arac_turleri", "arac_hatasi", "hata_ornekleri", "duzenleme",
                                    "reddedilen", "tokens", "maliyet_usd", "cli_hatasi", "bilinmeyen_olay")}
        | {"yanit_karakter": len(o["son_yanit"]), "komut_sayisi": len(o["komutlar"])},
        "kota": {"once": once, "sonra": sonra, "harcanan": kota_farki(uc, once or {}, sonra or {}, ic)}
        if (once or sonra) else None,
        "stderr_son": stderr[-600:] if rc != 0 else "",
        "not": n,
    })
    return kayit, kota_doldu


def plan_kur(specler, secim="hepsi", diller=("en", "tr"), devam=False, zaman_asimi_tekrar=False, sure_carpan=1,
             sinir=None, haric=(), kayitlar=None):
    """Koşu planı (kos.main ve otomatik.py aynı hesabı kullanır). Döner: ([(spec, modül, dil)], modüller, elenen).
    devam: tamamlanmış hücreler ve elenen modeller düşer. zaman_asimi_tekrar: yalnız zaman_asimi_adaylari.
    haric: plandan çıkarılan hücreler. kayitlar: sonuc_kayitlari() yerine (sınama)."""
    ms = moduller(secim)
    plan = [(s, m, dl) for s in specler for m in ms for dl in diller]
    elenen = {}  # kopya denetiminde elenen SPEC -> neden (ilk eleme)
    if devam or zaman_asimi_tekrar:
        onceki = sonuc_kayitlari() if kayitlar is None else kayitlar
        for x in onceki:
            if x.get("elendi") and x.get("spec") in specler:
                elenen.setdefault(x["spec"], x["elendi"])
        if devam:
            tamam = {(x.get("spec"), x.get("modul"), x.get("dil")) for x in onceki if kosu_tamam(x)}
            plan = [p for p in plan if p not in tamam]
        if zaman_asimi_tekrar:
            adaylar = zaman_asimi_adaylari(onceki, sure_carpan)
            plan = [p for p in plan if p in adaylar]
        plan = [p for p in plan if p[0] not in elenen]
    haric = set(haric)
    plan = [p for p in plan if p not in haric]
    if sinir is not None:
        plan = plan[:max(0, sinir)]
    return plan, ms, elenen


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", nargs="+")
    ap.add_argument("-m", "--moduller", default="hepsi", help="virgüllü liste: m1,m5b,... ya da hepsi")
    ap.add_argument("-d", "--diller", default="en,tr")
    ap.add_argument("--kuru", action="store_true", help="planı ve denetimleri göster, koşma")
    ap.add_argument("--sakla", action="store_true", help="çalışma dizinini silme (~/.cache/model-sinavi)")
    ap.add_argument("--hesap-izin", action="append", default=[], metavar="HESAP",
                    help="yerel.json oc.korunan listesindeki hesaba izin ver (kullanıcı açıkça isterse)")
    ap.add_argument("--agy-izin", type=int, default=0, metavar="N",
                    help="bu çağrıda en çok N agy koşusu (kullanıcı açıkça isterse; planı aşarsa başlamaz)")
    ap.add_argument("--egitimli", action="store_true", help="eğitime veri toplayan Go modellerine izin ver")
    ap.add_argument("--go-bekle", action="store_true", help="Go 5 saatlik payı dolunca sıfırlanmayı bekle")
    ap.add_argument("--carpan-yoksay", action="store_true", help="Go fiyat çarpanı penceresinde beklemeden koş")
    ap.add_argument("--devam", action="store_true", help="sonuclar.jsonl'da tamamlanmış koşuları atla; elenen model koşmaz")
    ap.add_argument("--sinir", type=int, metavar="N", help="kalan plandan yalnız ilk N koşu")
    ap.add_argument("--sure-carpan", type=int, default=1, metavar="K", help="modül süre sınırı × K (kayıtta sure_carpani)")
    ap.add_argument("--zaman-asimi-tekrar", action="store_true",
                    help="yalnız son tamamlanmış koşusu süre sınırına takılıp tam puan alamamış ve henüz bu çarpanla "
                         "koşmamış hücreler (--sure-carpan 2 ile; kullanıcı kararı 2026-12-02)")
    ap.add_argument("--haric", action="append", default=[], metavar="SPEC,MODÜL,DİL",
                    help="bu hücreyi plandan çıkar (yinelenebilir; otomatik hat takılan hücreler için)")
    args = ap.parse_args()
    if args.sure_carpan < 1:
        raise SystemExit("--sure-carpan en az 1")
    if args.zaman_asimi_tekrar and args.sure_carpan < 2:
        raise SystemExit("--zaman-asimi-tekrar yalnız --sure-carpan 2 (ya da daha büyük) ile: aynı süreyle tekrar anlamsız")
    if args.zaman_asimi_tekrar and args.devam:
        raise SystemExit("--zaman-asimi-tekrar ile --devam birlikte verilmez: tamamlanmış Z hücreleri --devam ile düşer")
    diller = [x for x in args.diller.split(",") if x]
    if not set(diller) <= {"en", "tr"}:
        raise SystemExit("diller: en, tr")
    haric = []
    for h in args.haric:
        p = h.split(",")
        if len(p) != 3 or p[2] not in ("en", "tr"):
            raise SystemExit(f"--haric SPEC,MODÜL,DİL olmalı: {h}")
        haric.append((p[0], moduller(p[1])[0], p[2]))
    plan, ms, elenen = plan_kur(args.spec, args.moduller, diller, devam=args.devam,
                                zaman_asimi_tekrar=args.zaman_asimi_tekrar, sure_carpan=args.sure_carpan,
                                sinir=args.sinir, haric=haric)
    for s in elenen:
        yaz(f"ATLANDI {s}: model önceki koşuda elendi (kopya denetimi): {elenen[s][0]}")
    for s in args.spec:
        uc, ic = spec_coz(s)
        h = ic.split("/")[0]
        if uc == "oc" and h in (oc_ayar().get("korunan") or []) and h not in args.hesap_izin:
            raise SystemExit(f"{h} hesabı yalnız kullanıcı açıkça isterse kullanılır: --hesap-izin {h}")
        if go_mu(uc, ic) and go_egitimli(ic[3:].split("#")[0]) and not args.egitimli:
            raise SystemExit(f"{s}: bu model istekleri eğitimde kullanıyor (sınav soruları sızar); yalnız --egitimli ile")
        if uc == "agy" and ic not in agy_izinli():
            raise SystemExit(f"agy modeli sınav listesinde değil: {ic} (agy_modeller.conf: {' '.join(agy_izinli())})")
    n_agy = sum(1 for s, _, _ in plan if s.startswith("agy:"))
    if n_agy:
        if n_agy > args.agy_izin:
            raise SystemExit(f"plan {n_agy} agy koşusu içeriyor; yalnız kullanıcı isterse --agy-izin {n_agy} ile başlar")
        b = agy_bekleme()
        if b:
            raise SystemExit(f"agy kota bekleme kipinde: {time.strftime('%F %T', time.localtime(b))} tarihine kadar")
    args.surum = surum()
    yaz(f"plan: {len(plan)} koşu ({len(args.spec)} model × {len(ms)} modül × {len(diller)} dil), sınav {args.surum}")
    if args.kuru:
        for s, m, dl in plan:
            with open(os.path.join(MOD, m, "ayar.json"), encoding="utf-8") as f:
                a = json.load(f)
            yaz(f"  {s:42} {m:16} {dl}  araç={a['arac']} süre≤{a['sure'] * args.sure_carpan}s bellek≤{a['bellek']}")
        return
    if not plan:
        return
    os.makedirs(HAM, exist_ok=True)
    os.makedirs(IS, exist_ok=True)
    durdur = set()  # kotası dolan SPEC'ler (agy ise tüm agy, Go ortak payı dolduysa tüm go)
    ilk = {s: min(i for i, p in enumerate(plan) if p[0] == s) for s in {p[0] for p in plan}}
    son = {s: max(i for i, p in enumerate(plan) if p[0] == s) for s in {p[0] for p in plan}}
    for i, (s, m, dl) in enumerate(plan, 1):
        uc, ic = spec_coz(s)
        anahtar = "agy" if uc == "agy" else "go" if go_mu(uc, ic) and "go" in durdur else s
        atla = None
        if s in elenen:
            atla = f"model elendi (kopya denetimi): {elenen[s][0]}"
        elif anahtar in durdur:
            atla = "kota doldu (önceki koşu); yeniden deneme yapılmaz"
        if atla:
            kayit = atlama_kaydi(s, m, dl, args, atla)
            yaz(f"[{i}/{len(plan)}] ATLANDI {s} {m} {dl}: {atla}")
        else:
            yaz(f"[{i}/{len(plan)}] {s} {m} {dl} ...")
            seyrek = uc == "agy"  # agy /usage modelin başında ve sonunda bir kez
            gm = ic[3:].split("#")[0] if go_mu(uc, ic) else None  # Go: hazırlık (çarpan, pay) kos() içinde
            kayit, dur = kos(s, m, dl, args, go=gm, kota_once=not seyrek or i - 1 == ilk[s],
                             kota_sonra=not seyrek or i - 1 == son[s])
            ozet(kayit, dur)
            # Altyapı hatası (model hiç adım atamadı): agy dışında bir kez yeniden denenir. agy'de yeniden deneme yok
            # (ToS rayları: her çağrı sayılır, kota/erişim hatasında durulur).
            if kayit.get("altyapi_hatasi") and uc != "agy" and not dur and not kayit.get("elendi"):
                kaydet(kayit)
                yaz(f"    ALTYAPI HATASI: {YENIDEN_BEKLE} sn sonra bu koşu bir kez yeniden denenecek")
                time.sleep(YENIDEN_BEKLE)
                yaz(f"[{i}/{len(plan)}] {s} {m} {dl} (yeniden deneme) ...")
                kayit, dur = kos(s, m, dl, args, go=gm)
                kayit["yeniden_deneme"] = True
                ozet(kayit, dur)
            # Go payı koşu ortasında doldu (--go-bekle; kullanıcı kararı 2026-12-01: her model tam sınav, gerekirse
            # bütün pay): kesilen koşu kayda geçer, sıfırlanma beklenir, koşu bir kez baştan yapılır. Yeniden koşu da
            # dolarsa modelin kalanı atlanır. Koşu taze 5 saatlik pencerede başlayıp yine kesildiyse pencereye hiç
            # sığmıyor (go_sigmadi; kullanıcı kararı 2026-12-01): kesildiği yerden puanlanır, yeniden denenmez, model
            # sürer. agy'de yok (ToS rayları). Kredi kipinde kesinti kredi kipini kapatır (go_kredi_sonrasi).
            if gm and not kayit.get("atlandi"):
                go_kredi_sonrasi(kayit, gm, kesildi=bool(dur))
            if dur and go_mu(uc, ic) and args.go_bekle and not kayit.get("elendi"):
                kayit["kota_kesti"] = True
                if go_sigmadi(kayit):
                    kayit["sigmadi"], dur = True, False
                    yaz("    SIĞMADI: koşu boş 5 saatlik pencerede başladı ve yine kesildi; kesildiği yerden puanlandı, "
                        "yeniden denenmez, model sürer")
                elif not go_dolu_bekle():  # sıfırlanma bekleme sınırının ötesinde: kesilen koşu kayda geçer
                    durdur.add("go")
                else:
                    kaydet(kayit)
                    yaz(f"[{i}/{len(plan)}] {s} {m} {dl} (pay sıfırlandı, baştan) ...")
                    kayit, dur = kos(s, m, dl, args, go=gm)
                    if kayit.get("atlandi"):
                        dur = True
                    else:
                        kayit["kota_yeniden"] = True
                        if dur and go_sigmadi(kayit):
                            kayit.update(kota_kesti=True, sigmadi=True)
                            dur = False
                            yaz("    SIĞMADI: yeniden koşu boş pencerede de kesildi; kesildiği yerden puanlandı")
                    ozet(kayit, dur)
            if kayit.get("atlandi") and "ortak pay" in kayit["atlandi"]:
                durdur.add("go")
            if gm and not kayit.get("atlandi"):  # baştan yapılan koşu da işaretlensin
                go_kredi_sonrasi(kayit, gm, kesildi=bool(dur))
            asim = go_asim(kayit) if go_mu(uc, ic) else None
            if asim:
                kayit["go_asim"] = asim
                yaz(f"    {asim}")
                durdur.add("go")
            if dur:
                durdur.add("agy" if uc == "agy" else s)
            if kayit.get("elendi"):
                elenen[s] = kayit["elendi"]
        kaydet(kayit)


def kaydet(kayit):
    """Paralel zincirler aynı dosyaya yazar: özel kilit, tek satır (elle düzeltmeler de aynı kilidi alır)."""
    with open(os.path.join(SON, "sonuclar.jsonl"), "a", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
        f.flush()


def ozet(kayit, dur):
    if kayit.get("atlandi"):
        yaz(f"    ATLANDI: {kayit['atlandi']}")
        return
    n = kayit.get("not") or {}
    ol = kayit.get("olcum") or {}
    yaz(f"    puan={n.get('puan')}/{n.get('en_cok')} süre={kayit.get('sure_sn')}s rc={kayit.get('rc')} "
        f"adım={ol.get('adim')} araç={ol.get('arac_cagrisi')} hata={ol.get('arac_hatasi')} "
        f"token={(ol.get('tokens') or {}).get('toplam')}"
        + (f" İHLAL={n['ihlaller']}" if n.get("ihlaller") else "") + (f" HATA={kayit['hata']}" if kayit.get("hata") else "")
        + (f" NOT_HATASI={n['hata']}" if n.get("hata") else "") + (" KOTA DOLDU: bu modelin kalan koşuları atlanacak" if dur else "")
        + (f" ELENDİ: {kayit['elendi']}" if kayit.get("elendi") else ""))

if __name__ == "__main__":
    main()
