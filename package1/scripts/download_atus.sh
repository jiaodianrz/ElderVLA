#!/usr/bin/env bash
# 下载 ATUS 2024 微数据与官方文档
# 官方来源 bls.gov 在本机返回 HTTP 403，这里使用 hf-mirror 上的公开镜像：
#   https://hf-mirror.com/datasets/Yiyang-Ian-Li/LongDA  (ATUS/data, ATUS/docs)
# 用法: bash download_atus.sh [输出目录]
set -euo pipefail

OUT_DIR="${1:-/home2/jiaodian/Habitat/data/homecare/package1_raw/atus}"
REPO="Yiyang-Ian-Li/LongDA"
HF_BASE="https://hf-mirror.com/datasets/${REPO}/resolve/main"

mkdir -p "$OUT_DIR/data" "$OUT_DIR/docs"

python3 - "$HF_BASE" "$OUT_DIR" <<'EOF'
import os, sys, urllib.parse
base, out = sys.argv[1], sys.argv[2]

data_files = [
    "atusact_2024.dat",
    "atuscps_2024.dat",
    "atusresp_2024.dat",
    "atusrost_2024.dat",
    "atusrostec_2024.dat",
    "atussum_2024.dat",
    "atuswho_2024.dat",
]
doc_files = [
    "ATUS-CPS2024_info.txt",
    "Activity2024_info.txt",
    "Resp2024_info.txt",
    "Rost2024_info.txt",
    "Rostec2024_info.txt",
    "Sum2024_info.txt",
    "Who2024_info.txt",
    "atuscpscodebk24.pdf",
    "atusintcodebk24.pdf",
    "atususersguide.pdf",
    "freqvariables.pdf",
    "American Time Use Survey—2024 Microdata Files _ U.S. Bureau of Labor Statistics.pdf",
    "How to use ATUS microdata files _ U.S. Bureau of Labor Statistics.pdf",
]
for sub, files in (("data", data_files), ("docs", doc_files)):
    inp = os.path.join(out, f".{sub}_aria2_input.txt")
    with open(inp, "w") as fh:
        for name in files:
            fh.write(f"{base}/ATUS/{sub}/{urllib.parse.quote(name)}\n")
            fh.write(f"  out={sub}/{name}\n")
EOF

aria2c -i "$OUT_DIR/.data_aria2_input.txt" --dir "$OUT_DIR" \
  -j 4 -x 8 -s 8 -k 1M --file-allocation=none \
  --console-log-level=warn --summary-interval=0
aria2c -i "$OUT_DIR/.docs_aria2_input.txt" --dir "$OUT_DIR" \
  -j 4 -x 4 -s 4 --file-allocation=none \
  --console-log-level=warn --summary-interval=0
rm -f "$OUT_DIR"/.*_aria2_input.txt

( cd "$OUT_DIR" && sha256sum data/* docs/* > SHA256SUMS.txt )
echo "[ATUS] done"
