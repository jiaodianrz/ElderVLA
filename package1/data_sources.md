# 版本包一数据源调研说明

调研日期：2026-12-18

## 汇总

| 来源 | 文档用途 | 获取状态 | 许可/访问条件 |
|---|---|---|---|
| ATUS 2024 | 活动开始时间、持续时间、活动顺序、地点分布 | 已通过 hf-mirror 公开镜像下载（官方站点本机 403） | 美国政府公开数据 |
| CASAS Smart Home (free living) | 活动转移、传感器事件序列、长时行为变化 | 已下载活动标注包 `labeled_data.zip` | CC-BY-4.0 |
| NHATS | 行动/认知能力、ADL/IADL 困难、辅助需求 | 未下载：需要免费注册；nhats.org 本机连接超时 | 公共使用文件注册后免费下载；敏感/受限数据需申请 |
| 护理/专家规则 | 服药、饮食、夜间巡视等实验性约束 | 无公开数据集，后续以人工规则表形式登记 | 自建 |

## ATUS

- 官方入口：<https://www.bls.gov/tus/data/datafiles-2024.htm>、活动编码词典 <https://www.bls.gov/tus/lexicons.htm>。
- 本机访问 `www.bls.gov` / `download.bls.gov` / `api.bls.gov` 均被 Akamai 返回 HTTP 403。
- 替代镜像：HuggingFace 数据集 `Yiyang-Ian-Li/LongDA` 的 `ATUS/` 目录（经 `hf-mirror.com` 访问），包含 2024 年原始微数据文件（`atusact_2024.dat`、`atusresp_2024.dat`、`atusrost_2024.dat`、`atusrostec_2024.dat`、`atussum_2024.dat`、`atuswho_2024.dat`、`atuscps_2024.dat`）及 BLS 官方文档与数据字典 PDF。
- 下载脚本：`scripts/download_atus.sh`。
- 已下载并验证：`data/` 7 个 `.dat` 文件共 95 MB（2024 activity 文件 139,535 条观测、30 个变量；respondent 文件 7,669 条），`docs/` 13 个官方说明与数据字典 PDF/TXT；哈希见 `atus/SHA256SUMS.txt`。
- 注意：正式产物应复核数据文件与 BLS 官方发布的一致性（如后续能访问 BLS，建议重新从官方源校验哈希）。

## CASAS

- 官网：<https://casas.wsu.edu/datasets/>，官方数据已迁移至 Zenodo record 15708568（DOI: 10.5281/zenodo.15708568），标题 *CASAS Smart Home dataset - free living, motion, door, activity labels*，CC-BY-4.0。
- 该记录含三个文件：`data.zip`（2.7 GB 原始传感器流）、`labeled_data.zip`（236 MB 活动标注）、`floorplans.zip`（15 MB 户型图）。
- 按当前要求**仅下载 `labeled_data.zip`（活动标注）**。下载脚本：`scripts/download_casas.sh`。
- 已下载并验证：`labeled_data.zip` 236,037,656 字节，MD5 `ec37d679e85a6ae39e84994888afd514` 与 Zenodo 记录一致，SHA256 `7d9e9763…4b0091`；已安全解压到 `data/homecare/package1_raw/casas/labeled/`，共 82 个 CSV（约 1.2 GB，约 2635 万行传感器/活动事件）。
- 该数据集仅提供传感器事件与活动标签，不提供视觉动作与护理决策真值。

## NHATS

- 官网：<https://www.nhats.org/>，公共使用文件入口：<https://nhats.org/researcher/data-access/public-use-files>。
- 本机实测：`www.nhats.org` 连接超时，`www.icpsr.umich.edu` HTTP 403，`nhatsannex.org` 被 Cloudflare 拦截。
- 官方要求：免费注册账号并同意使用条款后下载各轮次 SAS/Stata 压缩包（SP/OP/Tracker 等文件）。
- 处理方式：暂列入 `source_registry.csv` 为 `pending_registration`，注册步骤见 `scripts/download_nhats.md`；在拿到 NHATS 前，人物功能约束字段不得用年龄或疾病名称臆造。
