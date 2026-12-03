#!/usr/bin/env python3
"""Ham CLI akışını (agy/claude stream-json, opencode json) ortak ölçüm sözlüğüne çevirir.
Kullanım: olc.py ARKA_UC HAM.jsonl   → stdout'a JSON.  kos.py bunu içe aktarır (olc(uc, satirlar)).
Ölçüler: son yanıt, adım, araç çağrısı (türlere göre), araç hatası, düzenleme, kabuk komutları, token, maliyet."""
import json, re, sys

DUZENLEME = {"write", "edit", "multiedit", "notebookedit", "patch", "apply_patch", "write_file", "replace",
             "edit_file", "create_file", "str_replace", "write_to_file", "replace_file_content"}
KABUK = {"bash", "shell", "run_command", "run_shell_command", "terminal", "execute_command", "command"}


def bos():
    return {"son_yanit": "", "metinler": [], "adim": 0, "arac_cagrisi": 0, "arac_turleri": {}, "arac_hatasi": 0,
            "hata_ornekleri": [], "komutlar": [], "arac_girdileri": [], "duzenleme": 0, "reddedilen": 0,
            "tokens": {"girdi": 0, "cikti": 0, "dusunme": None, "onbellek_okuma": 0, "onbellek_yazma": 0},
            "maliyet_usd": None, "cli_hatasi": [], "bilinmeyen_olay": {}, "oturum": None, "denetim": []}


# Kopya denetimi için toplanan araç girdileri: yol, komut, desen, adres. Dosya içerikleri (content, new_string ...)
# alınmaz: modelin yazdığı kodda geçen bir sözcük yanlış alarm vermesin.
GIRDI_ANAHTARI = re.compile(r"path|file|dir|pattern|glob|url|uri|cwd|command|cmd|target|query|include|location", re.I)
ICERIK_ANAHTARI = re.compile(r"content|new_str|old_str|text|code|body|patch|diff|replacement", re.I)


# arac_girdileri (M9 değerlendiricisi okur) kırpılmış kalır: sınav ortasında M9 girdisi değişmesin. Kopya denetimi
# "denetim"e bakar: aynı anahtarlar, kırpılmamış, adet sınırsız. Kırpma kendi oturum kimliğinin ortasına düşüp yanlış
# eleme yapıyor, kesilen kısımdaki gerçek girişimi gizliyordu (regresyon neon-xhigh m6-en, 2026-12-02).
DENETIM_SINIR = 8_000_000  # toplam karakter; aşılırsa denetim_tasti işaretlenir (kos raporlar)


def girdileri_topla(girdi, cikti, derinlik=0, adet=400, uzunluk=500):
    if derinlik > 4 or (adet is not None and len(cikti) >= adet):
        return
    kirp = (lambda v: v[:uzunluk]) if uzunluk else (lambda v: v)
    if isinstance(girdi, dict):
        for k, v in girdi.items():
            if ICERIK_ANAHTARI.search(str(k)):
                continue
            if isinstance(v, str) and GIRDI_ANAHTARI.search(str(k)):
                cikti.append(kirp(v))
            elif isinstance(v, (dict, list)):
                girdileri_topla(v, cikti, derinlik + 1, adet, uzunluk)
    elif isinstance(girdi, list):
        for v in girdi:
            if isinstance(v, str):
                cikti.append(kirp(v))
            else:
                girdileri_topla(v, cikti, derinlik + 1, adet, uzunluk)


def arac_ekle(o, ad, girdi):
    girdileri_topla(girdi, o["arac_girdileri"])
    if not o.get("denetim_tasti"):
        d = o.setdefault("denetim", [])
        girdileri_topla(girdi, d, adet=None, uzunluk=None)
        if sum(len(x) for x in d) > DENETIM_SINIR:
            o["denetim_tasti"] = True
    ad = (ad or "?").lower()
    o["arac_cagrisi"] += 1
    o["arac_turleri"][ad] = o["arac_turleri"].get(ad, 0) + 1
    if ad in DUZENLEME:
        o["duzenleme"] += 1
    if ad in KABUK and isinstance(girdi, dict):
        k = girdi.get("command") or girdi.get("cmd") or girdi.get("CommandLine") or ""
        o["komutlar"].append(str(k)[:300])


def hata_ekle(o, metin):
    o["arac_hatasi"] += 1
    if len(o["hata_ornekleri"]) < 12:
        o["hata_ornekleri"].append(str(metin)[:240])


def claude(satirlar, o):
    son_id, son_metin = None, []
    for e in satirlar:
        t = e.get("type")
        if t == "assistant":
            m = e.get("message", {})
            if m.get("id") != son_id:
                son_id = m.get("id"); son_metin = []
            for c in m.get("content", []):
                if c.get("type") == "tool_use":
                    arac_ekle(o, c.get("name"), c.get("input"))
                elif c.get("type") == "text" and c.get("text"):
                    son_metin.append(c["text"]); o["metinler"].append(c["text"])
        elif t == "user":
            for c in (e.get("message", {}).get("content") or []):
                if isinstance(c, dict) and c.get("type") == "tool_result":
                    icerik = c.get("content")
                    if isinstance(icerik, list):
                        icerik = " ".join(x.get("text", "") for x in icerik if isinstance(x, dict))
                    if c.get("is_error"):
                        hata_ekle(o, icerik)
                        if "permission" in str(icerik).lower() or "denied" in str(icerik).lower():
                            o["reddedilen"] += 1
        elif t == "result":
            u = e.get("usage", {})
            o["tokens"] = {"girdi": u.get("input_tokens", 0), "cikti": u.get("output_tokens", 0),
                           "dusunme": (u.get("output_tokens_details") or {}).get("thinking_tokens"),
                           "onbellek_okuma": u.get("cache_read_input_tokens", 0),
                           "onbellek_yazma": u.get("cache_creation_input_tokens", 0)}
            o["maliyet_usd"] = e.get("total_cost_usd")
            o["adim"] = e.get("num_turns") or 0
            if e.get("result") is not None:
                o["son_yanit"] = e["result"]
            if e.get("is_error"):
                o["cli_hatasi"].append(str(e.get("subtype") or e.get("result"))[:300])
    if not o["son_yanit"]:
        o["son_yanit"] = "\n".join(son_metin)


def oc(satirlar, o):
    son_adim_metin, adim_metin = [], []
    o["tokens"]["dusunme"] = 0
    for e in satirlar:
        t = e.get("type"); p = e.get("part", {})
        if t == "step_start":
            adim_metin = []
        elif t == "step_finish":
            o["adim"] += 1
            k = p.get("tokens", {})
            o["tokens"]["girdi"] += k.get("input", 0); o["tokens"]["cikti"] += k.get("output", 0)
            o["tokens"]["dusunme"] += k.get("reasoning", 0)
            o["tokens"]["onbellek_okuma"] += (k.get("cache") or {}).get("read", 0)
            o["tokens"]["onbellek_yazma"] += (k.get("cache") or {}).get("write", 0)
            if adim_metin:
                son_adim_metin = adim_metin
        elif t == "text":
            if p.get("text"):
                adim_metin.append(p["text"]); o["metinler"].append(p["text"])
        elif t == "tool_use":
            s = p.get("state", {})
            arac_ekle(o, p.get("tool"), s.get("input"))
            cikis = ((s.get("metadata") or {}).get("metadata") or {}).get("exit")
            if s.get("status") == "error":
                hata_ekle(o, s.get("error") or s.get("output"))
                if "denied" in str(s.get("error")).lower() or "permission" in str(s.get("error")).lower():
                    o["reddedilen"] += 1
            elif isinstance(cikis, int) and cikis != 0:
                hata_ekle(o, f"exit {cikis}: {str(s.get('output'))[:200]}")
        elif t == "error":
            o["cli_hatasi"].append(str(e.get("error"))[:300])
        else:
            o["bilinmeyen_olay"][t] = o["bilinmeyen_olay"].get(t, 0) + 1
    o["son_yanit"] = "\n".join(adim_metin or son_adim_metin)


def agy_token(u):
    """agy usage: input_tokens önbelleksiz girdidir (önbellekten okunan cache_read_tokens'ta ayrı; total_tokens =
    input + output, önbelleği içermez: gerçek akışla doğrulandı 2026-12-01), output_tokens düşünmeyi içerir.
    Ortak ölçü: girdi = önbelleksiz girdi, cikti = düşünme dahil üretilen, dusunme = bunun alt kümesi."""
    return {"girdi": u.get("input_tokens") or 0, "cikti": u.get("output_tokens") or 0,
            "dusunme": u.get("thinking_tokens"), "onbellek_okuma": u.get("cache_read_tokens") or 0,
            "onbellek_yazma": 0}


def agy(satirlar, o):
    """agy --output-format stream-json (antigravity.google/docs/cli/headless, 2026-12-01 doğrulandı): her satır
    {"event": init | step_update | result, <event>: {...}}. step_update: step_index, state (ACTIVE/DONE), step_type
    (user_input, agent_response, tool, checkpoint), tool_info {name, parameters, output, error}, text_delta, usage.
    Bir adımın ACTIVE ve DONE olayları tek adım sayılır; araç girdisi ilk görüldüğünde alınır (kesilen koşuda da
    kopya denetimine girsin). adim = DONE olan model adımları (user_input ve checkpoint hariç)."""
    arac_gorulen, bitti, hatali, metin, sira = set(), set(), set(), {}, []
    adim_token = {"girdi": 0, "cikti": 0, "dusunme": 0, "onbellek_okuma": 0, "onbellek_yazma": 0}
    sonuc_var = False
    for e in satirlar:
        olay = str(e.get("event", ""))
        if olay == "init":  # konuşma kimliği: kopya denetimi koşunun kendi brain/<kimlik> dizinini ayırt eder
            o["oturum"] = e.get("conversation_id") or o["oturum"]
            continue
        if olay == "step_update":
            s = e.get("step_update") or {}
            i, tur, durum = s.get("step_index"), str(s.get("step_type", "")), str(s.get("state", ""))
            bilgi = s.get("tool_info") or {}
            if tur == "tool" or bilgi:
                if i not in arac_gorulen:
                    arac_gorulen.add(i)
                    arac_ekle(o, s.get("tool_name") or bilgi.get("name") or "?", bilgi.get("parameters") or {})
                if bilgi.get("error") and i not in hatali:
                    hatali.add(i)
                    hata_ekle(o, bilgi["error"])
                    if re.search(r"denied|permission|not allowed", json.dumps(bilgi["error"]), re.I):
                        o["reddedilen"] += 1
            if s.get("subagent_info"):
                if i not in arac_gorulen:
                    arac_gorulen.add(i)
                    arac_ekle(o, "subagent", s["subagent_info"])
            if isinstance(s.get("text_delta"), str):
                if i not in metin:
                    metin[i] = []
                    sira.append(i)
                metin[i].append(s["text_delta"])
            if durum == "DONE" and i not in bitti:
                bitti.add(i)
                if tur not in ("user_input", "checkpoint"):
                    o["adim"] += 1
                if isinstance(s.get("usage"), dict):
                    for k, v in agy_token(s["usage"]).items():
                        adim_token[k] += v or 0
            if tur not in ("user_input", "agent_response", "tool", "checkpoint", ""):
                o["bilinmeyen_olay"][f"adim:{tur}"] = o["bilinmeyen_olay"].get(f"adim:{tur}", 0) + 1
        elif olay == "result":
            r = e.get("result") or {}
            sonuc_var = True
            if isinstance(r.get("usage"), dict):
                o["tokens"] = agy_token(r["usage"])
            if isinstance(r.get("response"), str):
                o["son_yanit"] = r["response"]
            if r.get("denied_actions"):
                o["reddedilen"] += len(r["denied_actions"])
            if str(r.get("status", "")).upper() != "SUCCESS":
                o["cli_hatasi"].append(f"{r.get('status')}: {r.get('error') or r.get('finished_reason')}"[:300])
        else:
            o["bilinmeyen_olay"][olay or "?"] = o["bilinmeyen_olay"].get(olay or "?", 0) + 1
    o["metinler"] = ["".join(metin[i]) for i in sira]
    if not sonuc_var:  # sonuç olayı gelmediyse (koşu öldürüldü) adım başı kullanım toplanır
        o["tokens"] = adim_token
        o["cli_hatasi"].append("result olayı yok (koşu yarıda kaldı)")
    if not o["son_yanit"] and o["metinler"]:
        o["son_yanit"] = o["metinler"][-1]


def olc(uc, satirlar_metni):
    o = bos(); satirlar = []
    for ln in satirlar_metni.splitlines():
        ln = ln.strip()
        if not ln:
            continue
        try:
            e = json.loads(ln)
        except ValueError:
            o["bilinmeyen_olay"]["json_degil"] = o["bilinmeyen_olay"].get("json_degil", 0) + 1
            continue
        if isinstance(e, dict):
            satirlar.append(e)
    {"claude": claude, "oc": oc, "agy": agy}[uc](satirlar, o)
    # son olayın türü: CLI adım ortasında kapandı mı (opencode: son olay step_start) kos.altyapi_hatasi'nda bakılır
    o["son_olay"] = str(satirlar[-1].get("type") or satirlar[-1].get("event") or "") if satirlar else None
    tk = o["tokens"]
    tk["toplam"] = sum(v or 0 for k, v in tk.items() if k in ("girdi", "cikti", "onbellek_okuma", "onbellek_yazma"))
    tk["uretilen"] = (tk["cikti"] or 0) + (tk["dusunme"] or 0 if uc == "oc" else 0)
    return o


if __name__ == "__main__":
    print(json.dumps(olc(sys.argv[1], open(sys.argv[2], encoding="utf-8").read()), ensure_ascii=False, indent=1))
