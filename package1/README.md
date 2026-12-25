# 版本包一：作息与人物包（package1）

对应 [HomecareVLA 技术 Pipeline：五个版本包](../docs/HomecareVLA技术Pipeline_五版本包.md) 中的「版本包一：作息与人物包」。

## 当前内容

```text
package1/
├── README.md
├── activity_clustering_standard.md    # ATUS 标签聚类与日程活动标准
├── data_sources.md                    # 数据源调研与获取方式
├── source_registry.csv                # 数据源注册表
├── schedule_activity_taxonomy.csv     # 21 个日程活动类别
├── atus_tier2_categories.csv          # ATUS tier2 统计 + NL 标签
├── atus_tier2_schedule_mapping.csv    # 99 个 tier2 → 日程活动/二级标签/拆分规则
├── atus_schedule_activity_summary.csv # 最终规则的 ATUS 分布统计
├── personas/
│   ├── README.md                      # 四层 persona 结构与示例说明
│   ├── persona_20240806242265.json
│   ├── persona_20240907240849.json
│   └── persona_20240907241916.json
└── scripts/
    ├── download_atus.sh               # ATUS 2024 微数据下载
    ├── download_casas.sh              # CASAS 活动标注数据下载
    ├── download_nhats.md              # NHATS 注册后手工下载步骤
    ├── build_schedule_activity_mapping.py # 生成活动分类/映射/统计
    └── build_persona_hierarchy.py     # 从 ATUS 单日生成四层 persona
```

## 使用流程

```bash
# 1. 下载 ATUS 2024 原始数据（若尚未下载）
bash package1/scripts/download_atus.sh

# 2. 生成活动分类标准、tier2 映射与统计
python3 package1/scripts/build_schedule_activity_mapping.py

# 3. 生成四层 persona
python3 package1/scripts/build_persona_hierarchy.py
```

原始数据位于 `data/homecare/package1_raw/`（不入 Git）：

```text
data/homecare/package1_raw/
├── atus/    # ATUS 2024 微数据与官方文档
└── casas/   # CASAS labeled_data.zip（活动标注包）及解压文件
```

## 说明

- **核心假设**：ATUS 抽样得到的单日作息即该人物的理想每日计划。
- 四层 persona 结构统一为 `layers.<layer>.events.<activity_id> = [{start_min, duration_min}, ...]`。
- 服药事件额外携带 `timing_category`（`before_meal` / `empty_stomach` / `after_meal` / `before_sleep` / `unclassified`）与 `timing_matches`。
- 早期的 25 簇聚类、CASAS 探索脚本/中间输出、采样日志和服药明细等已归档到本地 `data/homecare/package1_archive/`，不进入 Git。
