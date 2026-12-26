#!/usr/bin/env python3
"""產生 App 的正式版簽章金鑰（一個 App 只做一次），可選擇直接寫進 GitHub Secrets。

為什麼要：Android 只讓「同一把簽章」的新版覆蓋舊版。簽章固定，學生更新 App 時紀錄和金鑰都會留著。
需要：Python 3 和 cryptography 套件（pip install cryptography）。要寫進 GitHub 的話，還要已登入的 gh（GitHub CLI）。

用法（在專案資料夾執行）：
  python tools/make-keystore.py        產生 signing/release.p12 和 signing/簽章資料.txt
  python tools/make-keystore.py --gh   另外把三個 Secrets 寫進目前這個 GitHub 專案（之後 GitHub 打包就會簽成正式版）

signing/ 資料夾已列在 .gitignore，不會被推上 GitHub。請另外備份到安全的地方：弄丟就無法再更新已經裝好的 App。
"""
import argparse, base64, datetime, secrets, shutil, subprocess, sys
from pathlib import Path

try:
    from cryptography import x509
    from cryptography.x509.oid import NameOID
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives.serialization import pkcs12
except ImportError:
    sys.exit("缺少 cryptography 套件：先執行  pip install cryptography  再重跑這個指令。")

ALIAS = "aixiangjie"
ap = argparse.ArgumentParser(description="產生 AI 電子詳解 App 的簽章金鑰")
ap.add_argument("--gh", action="store_true", help="用 gh 把金鑰寫進目前 GitHub 專案的 Secrets")
ap.add_argument("--force", action="store_true", help="已經有金鑰時也重新產生（會讓舊版 App 無法直接更新，不建議）")
a = ap.parse_args()

out = Path("signing"); out.mkdir(exist_ok=True)
p12_path, info_path = out / "release.p12", out / "簽章資料.txt"
if p12_path.exists() and not a.force:
    print(f"已經有 {p12_path}，沿用它（不重新產生）。")
    pw = next((l.split("：", 1)[1].strip() for l in info_path.read_text(encoding="utf-8").splitlines() if l.startswith("密碼：")), "")
    if not pw: sys.exit("找不到 signing/簽章資料.txt 裡的密碼，無法沿用。")
    data = p12_path.read_bytes()
else:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "AI 電子詳解"), x509.NameAttribute(NameOID.COUNTRY_NAME, "TW")])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - datetime.timedelta(days=1))
            .not_valid_after(now + datetime.timedelta(days=365 * 30))
            .sign(key, hashes.SHA256()))
    pw = secrets.token_urlsafe(24)
    enc = (serialization.PrivateFormat.PKCS12.encryption_builder()
           .kdf_rounds(100000).key_cert_algorithm(pkcs12.PBES.PBESv2SHA256AndAES256CBC).hmac_hash(hashes.SHA256())
           .build(pw.encode()))
    data = pkcs12.serialize_key_and_certificates(ALIAS.encode(), key, cert, None, enc)
    p12_path.write_bytes(data)
    info_path.write_text(
        "AI 電子詳解 App 正式版簽章（請備份到安全的地方，不要傳給別人、不要放上 GitHub）\n"
        f"檔案：{p12_path}\n別名：{ALIAS}\n密碼：{pw}\n"
        "格式：PKCS12；有效 30 年\n", encoding="utf-8")
    print(f"已產生 {p12_path} 和 {info_path}")

# 自我檢查：讀得回來、別名正確
k, c, _ = pkcs12.load_key_and_certificates(data, pw.encode())
assert k is not None and c is not None, "金鑰檔讀不回來"
print("✓ 金鑰檔讀得回來，有效到", c.not_valid_after_utc.date())

if a.gh:
    if not shutil.which("gh"):
        sys.exit("找不到 gh（GitHub CLI）。先安裝並執行  gh auth login，或到 GitHub 專案的 Settings → Secrets and variables → Actions 手動新增三個 Secrets（見 CLAUDE.md）。")
    for name, val in [("ANDROID_KEYSTORE_BASE64", base64.b64encode(data).decode()), ("ANDROID_KEYSTORE_PASSWORD", pw), ("ANDROID_KEY_ALIAS", ALIAS)]:
        r = subprocess.run(["gh", "secret", "set", name], input=val, text=True, capture_output=True)
        if r.returncode != 0:
            sys.exit(f"寫入 {name} 失敗：{r.stderr.strip() or r.stdout.strip()}")
        print(f"✓ 已寫入 GitHub Secret：{name}")
    print("完成。之後每次推上 GitHub，自動打包出來的都是正式簽章版。")
else:
    print("下一步：加上 --gh 重跑，把金鑰寫進 GitHub Secrets；或手動新增 ANDROID_KEYSTORE_BASE64（release.p12 的 base64）、ANDROID_KEYSTORE_PASSWORD、ANDROID_KEY_ALIAS。")
