#!/usr/bin/env python3
"""从 ATUS 2024 抽样单日日记生成紧凑四层 persona（persona_hierarchy_v3_compact）。
假设：ATUS 抽样单日 = 理想每日计划。输出简短 JSON，无中文标签和重复字段。
"""
import os, json
import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(BASE)
ATU = os.path.join(REPO, "data/homecare/package1_raw/atus/data")
OUT = os.path.join(BASE, "personas")
os.makedirs(OUT, exist_ok=True)
CASE_IDS = ["20240907241916", "20240907240849", "20240806242265"]
ROUTINE_IDS = ["sleep", "washing_up", "breakfast", "lunch", "dinner", "meal_preparation", "plating_serving", "kitchen_cleanup"]
MED_CFG = {"before_meal_max": 60, "after_meal_max": 60, "empty_before_min": 60,
           "empty_after_center": 120, "empty_after_tol": 30, "before_sleep_max": 60}

act = pd.read_csv(f"{ATU}/atusact_2024.dat", dtype={"TUCASEID": str})
summ = pd.read_csv(f"{ATU}/atussum_2024.dat", usecols=["TUCASEID", "TEAGE", "TESEX"], dtype={"TUCASEID": str})
resp = pd.read_csv(f"{ATU}/atusresp_2024.dat", usecols=["TUCASEID", "TUDIARYDAY", "TUDIARYDATE"], dtype={"TUCASEID": str})
act = act.merge(summ, on="TUCASEID").merge(resp, on="TUCASEID")
act["T2"] = act.TRTIER2.astype(str).str.zfill(4)
act["TR6"] = act.TRCODE.astype(str).str.zfill(6)
act["start_min"] = act.TUSTARTTIM.map(lambda s: int(s[:2])*60 + int(s[3:5]) + int(s[6:8])/60)
mp = pd.read_csv(os.path.join(BASE, "atus_tier2_schedule_mapping.csv"), dtype={"TRTIER2_4D": str})
mrec = {r.TRTIER2_4D: r for r in mp.itertuples(index=False)}

def resolve(r):
    t2 = r.T2
    if t2 == "1101":
        h = r.start_min
        return "breakfast" if 240 <= h < 660 else ("lunch" if 660 <= h < 960 else "dinner")
    if t2 == "0202":
        return {"020202": "plating_serving", "020203": "kitchen_cleanup"}.get(r.TR6, "meal_preparation")
    if t2.startswith("15"):
        return "blacklist" if r.TEWHERE == 1 else "outdoor_service"
    return str(mrec[t2].schedule_activity_id).split("|")[0]

act["activity_id"] = [resolve(r) for r in act.itertuples(index=False)]

def classify_med_timing(ms, dur, meals, bedtime):
    me = ms + dur
    matches = []
    bef = [m for m in meals if 0 <= (m["start_min"] - me) <= MED_CFG["before_meal_max"]]
    if bef: matches.append("before_meal")
    aft = [m for m in meals if 0 <= (ms - (m["start_min"] + m["duration_min"])) <= MED_CFG["after_meal_max"]]
    if aft: matches.append("after_meal")
    empty = []
    prev = [m for m in meals if ms >= (m["start_min"] + m["duration_min"])]
    nxt = [m for m in meals if me <= m["start_min"]]
    if prev:
        pm = max(prev, key=lambda x: x["start_min"] + x["duration_min"])
        gap_after = ms - (pm["start_min"] + pm["duration_min"])
        lo = MED_CFG["empty_after_center"] - MED_CFG["empty_after_tol"]
        hi = MED_CFG["empty_after_center"] + MED_CFG["empty_after_tol"]
        if lo <= gap_after <= hi: empty.append("after_previous_meal_about_2h")
    if nxt:
        nm = min(nxt, key=lambda x: x["start_min"])
        gap_before = nm["start_min"] - me
        if gap_before >= MED_CFG["empty_before_min"] and not aft:
            empty.append("before_next_meal_ge_1h")
    if empty: matches.append("empty_stomach")
    if bedtime is not None and 0 <= (bedtime - me) <= MED_CFG["before_sleep_max"]:
        matches.append("before_sleep")
    order = ["before_meal", "after_meal", "before_sleep", "empty_stomach"]
    matched = [x for x in order if x in matches]
    primary = matched[0] if matched else "unclassified"
    return primary, matched

def build(cid):
    d = act[act.TUCASEID == cid].copy()
    age = int(d.TEAGE.iloc[0]); sex = "male" if int(d.TESEX.iloc[0]) == 1 else "female"
    diary_date = str(int(d.TUDIARYDATE.iloc[0]))
    d["rel_min"] = (d.start_min - 240) % 1440
    d = d.sort_values("rel_min").reset_index(drop=True)
    eps = [{"activity_id": r.activity_id, "start_min": round(float(r.start_min), 1),
            "duration_min": int(r.TUACTDUR24)} for _, r in d.iterrows()]
    meals = [e for e in eps if e["activity_id"] in ("breakfast", "lunch", "dinner")]
    sleeps = [e for e in eps if e["activity_id"] == "sleep"]
    main_sleep = max(sleeps, key=lambda x: x["duration_min"]) if sleeps else None
    bedtime = main_sleep["start_min"] if main_sleep else None

    # medical_persona
    med_slots = [e for e in eps if e["activity_id"] == "medication"]
    doses = []
    for e in med_slots:
        primary, matched = classify_med_timing(e["start_min"], e["duration_min"], meals, bedtime)
        doses.append({"start_min": e["start_min"], "duration_min": e["duration_min"],
                      "timing_category": primary, "timing_matches": matched})
    # 四层统一结构：每层都是 {"events": {activity_id: [slots...]}}
    medical_events = {"medication": doses} if doses else {}

    # routine_persona: activity -> list of slots (sleep uses main night sleep slot)
    routine_events = {}
    for aid in ROUTINE_IDS:
        sl = [{"start_min": e["start_min"], "duration_min": e["duration_min"]} for e in eps if e["activity_id"] == aid]
        if not sl: continue
        if aid == "sleep":
            sl = [{"start_min": main_sleep["start_min"], "duration_min": main_sleep["duration_min"]}]
        routine_events[aid] = sl

    # daily_persona: 通用连续性/固定日常事件容器（当前常见来源如 pet_companionship，结构不绑定 pet）
    DAILY_IDS = {"pet_companionship"}  # 未来可扩展其他连续性日常活动
    daily_events = {}
    for e in eps:
        aid = e["activity_id"]
        if aid in DAILY_IDS:
            daily_events.setdefault(aid, []).append({"start_min": e["start_min"], "duration_min": e["duration_min"]})

    # preference_persona
    used = {"medication", "blacklist"} | set(ROUTINE_IDS) | DAILY_IDS
    pref_events = {}
    for e in eps:
        aid = e["activity_id"]
        if aid in used: continue
        pref_events.setdefault(aid, []).append({"start_min": e["start_min"], "duration_min": e["duration_min"]})

    return {
        "persona_id": f"persona_{cid}",
        "synthetic": True,
        "atus_case_id": cid,
        "age": age,
        "sex": sex,
        "diary_date": diary_date,
        "layers": {
            "medical_persona": {"events": medical_events},
            "routine_persona": {"events": routine_events},
            "daily_persona": {"events": daily_events},
            "preference_persona": {"events": pref_events},
        },
    }

for cid in CASE_IDS:
    p = build(cid)
    json.dump(p, open(f"{OUT}/persona_{cid}.json", "w"), ensure_ascii=False, indent=2)
    print(cid, json.dumps(p, ensure_ascii=False))
