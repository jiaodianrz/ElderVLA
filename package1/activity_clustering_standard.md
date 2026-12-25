# 版本包一：ATUS 标签聚类与日程活动标准

更新日期：2026-12-24

本标准基于 ATUS 2024 活动微数据，并针对 Habitat 3.0 以室内空间仿真为主、外部场景和第三者模拟能力有限的约束制定。

## 1. 标准产物

| 文件 | 内容 |
|---|---|
| `schedule_activity_taxonomy.csv` | 21 个最终日程活动类别（20 个可模拟 + 1 个黑名单） |
| `atus_tier2_schedule_mapping.csv` | 99 个 ATUS tier2 类别到最终活动、二级标签、拆分规则和条件的完整映射 |
| `atus_schedule_activity_summary.csv` | 按最终规则统计的 ATUS 条数、人数、时长占比 |
| `atus_tier2_categories.csv` | tier2 类别统计与 NL 标签（映射脚本输入） |
| `scripts/build_schedule_activity_mapping.py` | 从 tier2 统计与 ATUS 原始数据生成最终活动映射与统计 |

## 2. 最终日程活动类别（21 类）

| activity_id | 中文标签 | 默认位置 | 是否模拟 | ATUS 依据/处理 |
|---|---|---|---|---|
| `sleep` | 睡眠 | bedroom | 是 | C01；TRCODE 0101 |
| `washing_up` | 洗漱与个人护理 | bathroom | 是 | C02；0102 + 0805，统一归为洗漱，默认洗手间 |
| `medication` | 服药/健康自我管理 | indoor_unspecified | 是 | C04；0103 Health-Related Self Care 作为服药代理 |
| `breakfast` | 早餐 | dining_room | 是 | C05；1101 按开始时间 04:00–10:59 拆分 |
| `lunch` | 午餐 | dining_room | 是 | C05；1101 按开始时间 11:00–15:59 拆分 |
| `dinner` | 晚餐/夜间进食 | dining_room | 是 | C05；1101 按开始时间 16:00–03:59 拆分 |
| `drinking` | 饮水 | indoor_unspecified | 是 | C05；ATUS 无独立饮水字段，标记为 expert rule only |
| `meal_preparation` | 备餐 | kitchen | 是 | C06；TRCODE 020201 |
| `plating_serving` | 摆盘上菜 | kitchen_dining | 是 | C06；TRCODE 020202，厨房—餐厅交互 |
| `kitchen_cleanup` | 餐后清理 | kitchen_dining | 是 | C06；TRCODE 020203，厨房—餐厅交互 |
| `housework` | 日常家务与清洁 | indoor_unspecified | 是 | C07；0201 + 0299 + 0901 |
| `indoor_home_maintenance` | 室内维护 | indoor_unspecified | 是 | C08；仅保留 0203、0208；室外/车辆/不确定服务入黑名单 |
| `indoor_gardening` | 室内园艺 | indoor_unspecified | 是 | C09；0205 + 0904 按室内园艺处理，生成器需限制为室内植物 |
| `pet_companionship` | 宠物陪伴 | indoor_unspecified | 是 | C10；0206 动物与宠物 |
| `work_from_home` | 居家办公 | indoor_unspecified | 是 | C11 + C14 + C15 统一合并 |
| `watch_tv` | 看电视 | living_room | 是 | C19 统一归类 |
| `exercise` | 体育锻炼 | indoor_unspecified | 是 | C20 保留 |
| `phone_call` | 打电话 | indoor_unspecified | 是 | C23；1601/1602 |
| `internet_use` | 上网 | indoor_unspecified | 是 | C16；0702 购物调研；0701 网络购物无法拆分 |
| `outdoor_service` | 外出服务 | outdoor/off-scene | 是（按外出事件处理） | C10/C16/C17/C18/C22/C24，带二级标签 |
| `blacklist` | 黑名单（不模拟） | not_simulated | 否 | 不进入日程模拟，不生成模型观察 |

## 3. `outdoor_service` 二级标签

| 来源 tier2 | sub_label_en | sub_label_zh |
|---|---|---|
| 0807 兽医服务 | `veterinary` | 兽医 |
| 0903 宠物服务 | `pet_service` | 宠物服务 |
| 0701 购物（默认商店购物） | `store_shopping` | 商店购物 |
| 0804 就医与医疗护理服务 | `medical_care` | 就医与医疗护理 |
| 1201/1202/1205/1299 社交 | `social` | 社交 |
| 1501–1508/1599 中非居家志愿服务 | `volunteering` | 志愿服务 |
| 1801 出行 | `personal_care` | 个人护理 |
| 1802 出行 | `household_activities` | 家务 |
| 1803 出行 | `care_household_members` | 照顾家庭成员 |
| 1804 出行 | `care_nonhousehold_members` | 照顾非家庭成员 |
| 1805 出行 | `work` | 工作 |
| 1806 出行 | `education` | 教育 |
| 1807 出行 | `consumer_purchases` | 消费购物 |
| 1808 出行 | `personal_care_services` | 个人护理服务 |
| 1809 出行 | `household_services` | 家政服务 |
| 1810 出行 | `government_services` | 政府与公共事务 |
| 1811 出行 | `eating_drinking` | 饮食 |
| 1812 出行 | `social_leisure` | 社交休闲 |
| 1813 出行 | `sports_recreation` | 体育娱乐 |
| 1814 出行 | `religious_spiritual` | 宗教灵性 |
| 1815 出行 | `volunteering` | 志愿服务 |
| 1816 出行 | `telephone_calls` | 打电话 |
| 1818 出行 | `travel_security` | 出行安检 |
| 1899 出行 | `other_travel` | 其他出行 |

## 4. 拆分、条件与黑名单规则

### 4.1 需要拆分的 tier2 类别

1. **1101 Eating and Drinking → breakfast / lunch / dinner**：按活动开始时间而非 tier2 编码拆分；`drinking` 无法从 ATUS 1101 中拆出，需专家规则或补充数据。`1102`（饮食等待）入黑名单。
2. **0202 Food and Drink Preparation, Presentation, and Clean-up → 三个行为**：按 TRCODE 拆分：
   - `020201` 食物准备 → `meal_preparation`（kitchen）
   - `020202` 食物摆盘 → `plating_serving`（kitchen_dining）
   - `020203` 厨房食品清理 → `kitchen_cleanup`（kitchen_dining）
3. **1501–1508/1599 志愿服务**：按 `TEWHERE` 条件分流：
   - `TEWHERE == 1`（受访者家中/院子）→ `blacklist`
   - 否则 → `outdoor_service` / `volunteering`
4. **0701 Shopping**：ATUS 没有购买渠道字段，无法把电话购物/网络购物从 0701 拆出；当前默认整体 → `outdoor_service` / `store_shopping`。`0702` 购物调研 → `internet_use`。若需严格区分电话/网络购物，需要外部规则或补充数据。

### 4.2 黑名单（不模拟）

- C03 个人私密事务：`0104`、`0105`、`0199`
- C12/C13 照看儿童/孙辈及照看成年人（会引入第三者）：`0301–0305`、`0399`、`0401–0405`、`0499`、`0801`
- C21 宗教/灵性活动：`1401`
- C25 无法编码/未知：`5001`、`5099`
- C08 室外维护、车辆及无法确认室内的维修服务：`0204`、`0207`、`0902`、`0905`
- C22 中 `TEWHERE == 1` 的室内志愿服务
- 饮食等待：`1102`

## 5. ATUS 数据限制与代理说明

- ATUS 2024 中所有 09 类外的映射均以 4 位 tier2 编码为主，只有 0202 使用 6 位 TRCODE 拆分。
- `medication` 来源于 `0103 Health-Related Self Care`，不是独立的服药编码；同一个代理类别中可能存在其他健康自我照护行为。
- ATUS 无独立 `toileting`、`hydration`、`medication` 类别：如厕需专家规则/其他数据源；饮水无法由 ATUS 拆分；服药以 0103 代理。
- ATUS 无购物渠道字段（电话/网络购物无法拆分）。
- 单日日记无法直接估计同一个人的跨日作息变化；当前 package1 以抽样单日作为该人物理想每日计划生成 persona。

## 6. 服药代理类别（0103）统计摘要

- 632 名受访者、909 条 medication 记录；人均 1.44 条、最多 11 条/天；26.4% 的人（167 人）单日 ≥2 次。
- 与进餐关系：432 条饭前、455 条饭后、0 条与进餐重叠、22 条当天无进餐；饭前和饭后两种模式均存在。


## 7. 时间模型、日志字段与采样日志规范（2026-12-24 修正）

### 7.1 ATUS 日记日边界与绝对时间戳

- ATUS 日记日窗口为 **当日 04:00 到次日 04:00**。例如 `TUDIARYDATE=20240519` 的日记从 `2024-05-19T04:00:00` 开始，到 `2024-05-20T04:00:00` 结束。
- `00:00–04:00` 的活动属于日记次日凌晨，不是日记日开头；不得只用 `HH:MM` 排序或判断先后。
- 内部日志每条记录必须保存绝对时间：
  - `start_ts`、`end_ts`（ISO 8601 本地时间，`YYYY-MM-DDTHH:MM:SS`）
  - `diary_day_index`（连续多日序列从 0 开始）
  - `diary_date`（日记日 04:00 所在日历日期）
  - `calendar_date`（活动实际发生日历日期；跨午夜可为 `diary_date + 1`）
- 单个日记日窗口必须覆盖 **1440 分钟** 且无重叠、无空档；连续 7 个日记日窗口总长必须为 **7 × 1440 = 10080 分钟**，`diary_day_index=0..6` 连续。

### 7.2 合并相邻同标签碎片

- 仅当相邻记录 **活动 activity_id、二级标签、观测位置和默认位置相同且时间连续** 时合并。
- 合并记录必须保留原始 ATUS 索引：
  - `source_indices`：原始 ATUS 日记内序号列表；
  - `source_trcodes`：原始 6 位 TRCODE 列表；
  - `source_breakdown`：每个源片段的索引、TRCODE、标签、时长与绝对时间。
- 示例：样本 2 的 07:00–07:05 与 07:05–07:15 两条 `meal_preparation` 合并为 07:00–07:15（15 分钟），`source_indices=[2,3]`。

### 7.3 TEWHERE 与外出包络（Leave → Outing → Return）

- 记录 ATUS `TEWHERE` 原始值及映射（例如 1=home_or_yard、11=other_place、12=car_driver）。`TEWHERE` 未采集（`-1`，主要见于睡眠/个人护理）时，才使用聚类标准的默认室内房间。
- 当 `TEWHERE` 表示非家居位置（`TEWHERE ∉ {1, -1}`）时，不得套用室内默认位置；应使用观测位置（如 `other_place`、`car_driver`）。
- 连续非家居时段形成外出包络：
  - `start_event=leave_home`、`end_event=return_home`
  - `leave_ts`、`return_ts`、`duration_min`
  - 顶层行程活动为 `outdoor_service`，内部购物/个人护理/交通等子活动保存在 `secondary_records`，并保留每个子记录的 `source_index`、`source_trcode`、`location_observed`、`tewhere_code` 和绝对时间。
- 例如样本 2 的 09:00–09:45 全部为非家居 TEWHERE（12 车辆驾驶 / 11 其他场所），合并为外出包络 O1；其中 09:20–09:35 的 `080501`（标准映射为 `washing_up`）实际位于 `other_place`，不得放在 `bathroom`，而是作为外出包络内部次级记录并标记位置冲突。
- 若聚类标签与 `TEWHERE` 冲突（如样本 3 的 `120101` 社交标准映射为 `outdoor_service`，但 `TEWHERE=1` 表示在家中/院子），保留 `location_observed=home_or_yard` 并标记 `location_conflict=true`，不得静默改写为外出。

### 7.4 主餐角色与睡眠角色（辅助字段，不改变聚类本体）

- 聚类 `activity_id` 保持不变；额外增加辅助角色字段：
  - `meal_role`: `main_breakfast` / `main_lunch` / `main_dinner` / `other_eating`
  - `sleep_role`: `night_sleep` / `nap`
- 主餐锚点规则：同一餐别标签内取时长最长的一段作为 `main_*`（并列取最早），其余进食片段为 `other_eating`。例如样本 3 的 11:00–12:30（90 分钟）为 `main_lunch`，15:45–16:45（60 分钟）为 `other_eating`，不得作为第二个主午餐锚点。
- 主餐角色仅用于护理规则锚定：`care_anchor_eligible=true` 仅针对显式进食事件；护理规则只能锚定 `main_*` 主餐锚点或明确的进食事件，不能把固定时间窗推断出的 `other_eating` 当成主餐。
- 睡眠角色规则：睡眠活动与夜间窗口 20:00–06:00 重叠 ≥60 分钟，或时长 ≥180 分钟且有夜间重叠，标为 `night_sleep`；其余标为 `nap`。示例：样本 3 的 09:00–10:00、15:00–15:45 为 `nap`，其余夜间/晨间睡眠为 `night_sleep`。

### 7.5 长期静止休闲审计（watch_tv 等）

- 生成前必须检查：未映射活动数、黑名单活动数、日记空档分钟数、合并后同标签总时长与最长连续片段。
- 样本 1 审计结果：原始 10 条全部映射，未映射=0、黑名单=0、空档=0；`watch_tv` 合计 **880 分钟**（14 小时 40 分），原始来源为 `120312 Reading for personal interest` 105 分钟、`120303 Television and movies (not religious)` 755 分钟、`120301 Relaxing, thinking` 20 分钟；合并后最长连续 `watch_tv` 为 570 分钟（08:30–18:00，其中单一原始最长 465 分钟）。
- 该样本不是空档被填成 `watch_tv`，但属于长时静止休闲异常日，必须标记 `watch_tv_outlier_flag=true`；**不得直接当作稳定正常习惯复制七天**。生成 7 天序列时应按人群分布重新采样日间变化或对该样本降权/标注。
