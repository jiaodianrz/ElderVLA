# 版本包一：作息与人物包（package1）

对应 [HomecareVLA 技术 Pipeline：五个版本包](../docs/HomecareVLA技术Pipeline_五版本包.md) 中的「版本包一：作息与人物包」。

## 目录结构

```text
package1/
├── README.md
├── data_sources.md                  # 数据源调研与获取方式（含不可达/需注册说明）
├── source_registry.csv              # P1-S1 数据源注册表
├── activity_ontology.json           # P1-S1 统一活动本体（待建）
├── activity_mapping.csv             # P1-S1 活动映射表（待建）
├── activity_mapping_test.json       # P1-S1 活动映射测试（待建）
├── normalized_schedules/            # P1-S1 标准化作息日志（待建）
├── personas/                        # P1-S2 人物画像（待建）
├── schedules/                       # P1-S2 基准作息、历史作息（待建）
├── schedule_generator_config.yaml   # P1-S2 生成器配置（待建）
├── constraint_validation_report.json # P1-S2 约束校验报告（待建）
├── distribution_comparison_report.html # P1-S2 经验分布对照报告（待建）
└── scripts/
    ├── download_casas.sh
    ├── download_atus.sh
    └── download_nhats.md            # NHATS 注册后手工下载步骤
```

## 原始数据位置

原始数据不入 Git，统一存放在：

```text
data/homecare/package1_raw/
├── atus/        # ATUS 2024 微数据（data/）与官方文档/数据字典（docs/）
└── casas/       # CASAS labeled_data.zip（仅活动标注包）及解压后的 labeled/*.csv
```

下载脚本见 `package1/scripts/`，均支持断点续传与 SHA256 校验。
