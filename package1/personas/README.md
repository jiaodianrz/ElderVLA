# 四层 Persona 生成结果（紧凑版）

生成日期：2026-12-25
生成脚本：[../scripts/build_persona_hierarchy.py](../scripts/build_persona_hierarchy.py)

**核心假设：ATUS 抽样单日作息即该人物的理想每日计划。** 四层结构只保存分层后的事件数据，不内嵌规则引擎。

## JSON 结构（schema v3_unified）

四层结构完全统一：每一层都是 `{"events": {<activity_id>: [{start_min, duration_min}, ...]}}`。

```json
{
  "persona_id": "persona_<TUCASEID>",
  "synthetic": true,
  "atus_case_id": "<TUCASEID>",
  "age": 67,
  "sex": "male",
  "diary_date": "20240912",
  "layers": {
    "medical_persona": {
      "events": {
        "medication": [
          {"start_min": 1265, "duration_min": 30,
           "timing_category": "before_sleep",
           "timing_matches": ["before_sleep", "empty_stomach"]}
        ]
      }
    },
    "routine_persona": {
      "events": {
        "sleep": [{"start_min": 1320, "duration_min": 360}],
        "washing_up": [{"start_min": 415, "duration_min": 35}]
      }
    },
    "daily_persona": {
      "events": {}
    },
    "preference_persona": {
      "events": {
        "watch_tv": [{"start_min": 1145, "duration_min": 90}]
      }
    }
  }
}
```

## 分层内容

| 层级 | `events` 中的活动 |
|---|---|
| `medical_persona` | `medication`（每条附带服药时机字段） |
| `routine_persona` | 固定事件：`sleep`（主夜间睡眠槽位）、`washing_up`、`breakfast`、`lunch`、`dinner`、`meal_preparation`、`plating_serving`、`kitchen_cleanup` |
| `daily_persona` | 通用固定出现日常事件容器（可放连续性行为如 `pet_companionship`，也可扩展其他固定日常活动；不绑定宠物字段） |
| `preference_persona` | 剩余活动（如 `watch_tv`、`work_from_home`、`exercise`、`outdoor_service` 等）的观测槽位 |

所有槽位统一为 `{"start_min", "duration_min"}`（`start_min` 为当日 00:00 起的分钟数）。服药次数 = `len(events["medication"])`，服药节律由每条事件的 `timing_category` 决定。

## 服药时机分类（当前实现）

- `before_meal`：饭前 60 分钟内
- `empty_stomach`：饭前至少 1 小时，或饭后约 2 小时（90–150 分钟窗口）
- `after_meal`：饭后 1 小时内
- `before_sleep`：主睡眠开始前 1 小时内
- `unclassified`

主分类优先级：`before_meal > after_meal > before_sleep > empty_stomach > unclassified`，多义情况保存在 `timing_matches`。

## 已生成 persona

| 文件 | 案例 | 年龄/性别 | 医疗层 | 作息层 | 日常层 | 偏好层 |
|---|---|---|---|---|---|---|
| `persona_20240907241916.json` | 20240907241916 | 67 男 | 1 次/日，`before_sleep` | sleep、washing_up、breakfast、lunch、dinner、meal_preparation、kitchen_cleanup | `{}` | work_from_home、exercise、watch_tv |
| `persona_20240907240849.json` | 20240907240849 | 80 女 | 2 次/日，`after_meal` | sleep、washing_up、breakfast、lunch、dinner、meal_preparation、kitchen_cleanup | `daily_persona.events.pet_companionship` | watch_tv、outdoor_service |
| `persona_20240806242265.json` | 20240806242265 | 77 男 | 0 次/日 | sleep、washing_up、breakfast、lunch、dinner、meal_preparation | `{}` | watch_tv、outdoor_service、indoor_gardening、indoor_home_maintenance |
