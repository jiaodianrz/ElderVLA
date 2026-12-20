#!/usr/bin/env bash
# 下载 CASAS Smart Home 数据集的活动标注包 labeled_data.zip 并解压
# 来源：Zenodo record 15708568（DOI: 10.5281/zenodo.15708568），CC-BY-4.0
# 用法: bash download_casas.sh [输出目录]
set -euo pipefail

OUT_DIR="${1:-/home2/jiaodian/Habitat/data/homecare/package1_raw/casas}"
URL="https://zenodo.org/api/records/15708568/files/labeled_data.zip/content"
EXPECTED_MD5="ec37d679e85a6ae39e84994888afd514"

mkdir -p "$OUT_DIR"
aria2c -c -x 8 -s 8 -k 1M --file-allocation=none \
  --console-log-level=warn --summary-interval=0 \
  -d "$OUT_DIR" -o labeled_data.zip "$URL"

ACTUAL_MD5="$(md5sum "$OUT_DIR/labeled_data.zip" | awk '{print $1}')"
if [ "$ACTUAL_MD5" != "$EXPECTED_MD5" ]; then
  echo "[CASAS] MD5 mismatch: expected $EXPECTED_MD5 got $ACTUAL_MD5" >&2
  exit 1
fi
sha256sum "$OUT_DIR/labeled_data.zip" > "$OUT_DIR/SHA256SUMS.txt"
python3 - "$OUT_DIR" <<'EOF'
import os, sys, zipfile
out = sys.argv[1]
with zipfile.ZipFile(os.path.join(out, "labeled_data.zip")) as z:
    bad = [n for n in z.namelist() if n.startswith("/") or ".." in n.split("/")]
    if bad:
        raise SystemExit(f"unsafe paths in zip: {bad}")
    z.extractall(out)
print("extracted:", len(z.namelist()), "entries")
EOF
curl -fsSL -o "$OUT_DIR/zenodo_record_15708568.json" \
  "https://zenodo.org/api/records/15708568"
echo "[CASAS] done"
