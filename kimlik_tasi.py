#!/usr/bin/env python3
"""izole yardımcısı: kum içindeki claude erişim belirtecini yenilediyse yeni kimliği ana dosyaya yazar.
Yenileme belirteci dönüşebildiği için bu yapılmazsa ana dosyada geçersiz bir yenileme belirteci kalabilir.
Kullanım: kimlik_tasi.py KUM_KIMLIK ANA_KIMLIK   (yalnız kumdaki daha yeniyse yazar; atomik, 0600)"""
import json, os, sys


def tasi(yeni, ana):
    try:
        with open(yeni) as f:
            metin = f.read()
        y = json.loads(metin)["claudeAiOauth"]
        with open(ana) as f:
            a = json.load(f)["claudeAiOauth"]
    except (OSError, ValueError, KeyError, TypeError):
        return False
    if not (y.get("refreshToken") and y.get("accessToken") and y.get("expiresAt", 0) > a.get("expiresAt", 0)):
        return False
    gecici = ana + ".izole"
    fd = os.open(gecici, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(metin)
    os.replace(gecici, ana)
    return True


if __name__ == "__main__":
    if tasi(sys.argv[1], sys.argv[2]):
        print("izole: claude kimliği kum içinde yenilenmişti; ana kimlik dosyası güncellendi", file=sys.stderr)
