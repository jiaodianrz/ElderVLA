#!/usr/bin/env python3
"""将 ATUS 2024 tier2（99 类）重聚类为 25 个适合日程表的行为簇。
输入: package1/atus_tier2_categories.csv
输出: package1/atus_activity_clusters.csv, package1/atus_tier2_cluster_mapping.csv
"""
import csv, os
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(BASE, "atus_tier2_categories.csv")

CLUSTERS = {
 "C01": ("sleep", "睡眠", "夜间睡眠、失眠、未另分类睡眠"),
 "C02": ("hygiene_grooming", "洗漱与个人修饰", "洗漱、穿衣、修饰及个人护理服务"),
 "C03": ("personal_other", "个人私密事务及其他个人护理", "私人活动、个人紧急事件、其他个人护理"),
 "C04": ("health_selfcare", "健康自我管理（含服药代理）", "健康相关自我照护；ATUS 无独立服药/如厕类别，服药仅可作代理"),
 "C05": ("eating_drinking", "进餐与饮水", "进餐、饮水及饮食相关等待"),
 "C06": ("meal_preparation", "备餐与餐后清理", "食物准备、摆盘、厨房清理"),
 "C07": ("housework", "日常家务与清洁", "室内清洁、洗衣、收纳、其他家务及家政服务"),
 "C08": ("home_maintenance", "房屋车辆设备维护", "室内外维护维修、车辆、家电工具、相关服务"),
 "C09": ("gardening", "园艺与植物照料", "草坪、花园、室内植物及相关服务"),
 "C10": ("pet_care", "宠物照料", "宠物日常照护、宠物服务与兽医服务"),
 "C11": ("household_management", "家庭、财务与公共事务办理", "家庭管理、银行金融、法律、房地产、政府服务与公民义务"),
 "C12": ("childcare", "照看儿童/孙辈", "照顾和帮助家庭及非家庭儿童、儿童教育与健康、托育服务"),
 "C13": ("adult_care", "照看/帮助成年人", "照顾和帮助家庭及非家庭成年人、其他照护"),
 "C14": ("work_income", "工作与创收", "工作、工作相关活动、创收、求职面试"),
 "C15": ("education", "学习与培训", "上课、课外活动、研究或作业、注册行政及其他教育"),
 "C16": ("shopping", "购物与采购", "商店/电话/网络购物、购物调研"),
 "C17": ("medical_services", "就医与医疗护理服务", "医疗与护理服务"),
 "C18": ("social", "社交与走亲访友", "社交交流、参加/举办社交活动、相关等待及其他社交"),
 "C19": ("leisure_relax", "休闲放松与文体娱乐", "放松休闲、艺术娱乐、观看体育或娱乐赛事"),
 "C20": ("exercise", "体育锻炼", "参加体育/锻炼/娱乐活动及等待"),
 "C21": ("religious", "宗教与灵性活动", "宗教或灵性实践"),
 "C22": ("volunteer_community", "志愿服务与社区参与", "行政支持、社会服务、文化表演、会议培训、公共安全等志愿活动"),
 "C23": ("phone_online", "电话与远程联系", "电话沟通及等待"),
 "C24": ("travel_mobility", "出行与交通", "各类目的出行、交通及出行安检"),
 "C25": ("unknown", "无法编码/未知", "ATUS 数据编码，不得自动归为睡眠或休息"),
}

M = {}
def add(cid, codes):
    for c in codes: M[c] = cid
add("C01", ["0101"])
add("C02", ["0102", "0805"])
add("C03", ["0104", "0105", "0199"])
add("C04", ["0103"])
add("C05", ["1101", "1102"])
add("C06", ["0202"])
add("C07", ["0201", "0299", "0901"])
add("C08", ["0203", "0204", "0207", "0208", "0902", "0905"])
add("C09", ["0205", "0904"])
add("C10", ["0206", "0903", "0807"])
add("C11", ["0209", "0802", "0803", "0806", "0899", "1001", "1002", "1003"])
add("C12", ["0301", "0302", "0303", "0401", "0402", "0403", "0801"])
add("C13", ["0304", "0305", "0399", "0404", "0405", "0499"])
add("C14", ["0501", "0502", "0503", "0504", "0599"])
add("C15", ["0601", "0602", "0603", "0604", "0699"])
add("C16", ["0701", "0702"])
add("C17", ["0804"])
add("C18", ["1201", "1202", "1205", "1299"])
add("C19", ["1203", "1204", "1302"])
add("C20", ["1301", "1303"])
add("C21", ["1401"])
add("C22", ["1501", "1502", "1503", "1504", "1505", "1506", "1507", "1508", "1599"])
add("C23", ["1601", "1602"])
add("C24", ["1801","1802","1803","1804","1805","1806","1807","1808","1809","1810","1811","1812","1813","1814","1815","1816","1818","1899"])
add("C25", ["5001", "5099"])

rows = list(csv.DictReader(open(SRC, encoding="utf-8")))
missing = [r["TRTIER2_4D"] for r in rows if r["TRTIER2_4D"] not in M]
assert not missing, missing
extra = set(M) - {r["TRTIER2_4D"] for r in rows}
assert not extra, extra

out_map = []
summary = {cid: {"rows": 0, "persons": 0, "hours": 0.0, "codes": []} for cid in CLUSTERS}
total_rows = sum(int(r["rows"]) for r in rows)
total_hours = sum(float(r["total_hours"]) for r in rows)
# persons cannot sum across categories (overlap); use per-row persons only and note
for r in rows:
    cid = M[r["TRTIER2_4D"]]
    en, zh, desc = CLUSTERS[cid]
    out_map.append({
        "TRTIER2_4D": r["TRTIER2_4D"], "tier1_code": r["tier1_code"],
        "tier1_label": r["tier1_label"], "nl_label": r["nl_label"],
        "nl_label_zh": r["nl_label_zh"], "cluster_id": cid,
        "cluster_label_en": en, "cluster_label_zh": zh,
        "mapping_note": desc,
    })
    s = summary[cid]
    s["rows"] += int(r["rows"]); s["hours"] += float(r["total_hours"])
    s["codes"].append(r["TRTIER2_4D"])
out_map.sort(key=lambda x: (x["cluster_id"], -int(next(r["rows"] for r in rows if r["TRTIER2_4D"] == x["TRTIER2_4D"]))))

with open(os.path.join(BASE, "atus_tier2_cluster_mapping.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(out_map[0].keys())); w.writeheader(); w.writerows(out_map)

with open(os.path.join(BASE, "atus_activity_clusters.csv"), "w", newline="", encoding="utf-8") as f:
    fields = ["cluster_id", "cluster_label_en", "cluster_label_zh", "description", "n_tier2", "tier2_codes", "rows", "row_share_pct", "total_hours", "time_share_pct"]
    w = csv.DictWriter(f, fieldnames=fields); w.writeheader()
    for cid, (en, zh, desc) in CLUSTERS.items():
        s = summary[cid]
        w.writerow({"cluster_id": cid, "cluster_label_en": en, "cluster_label_zh": zh, "description": desc,
            "n_tier2": len(s["codes"]), "tier2_codes": "|".join(s["codes"]),
            "rows": s["rows"], "row_share_pct": round(s["rows"]/total_rows*100, 2),
            "total_hours": round(s["hours"], 2), "time_share_pct": round(s["hours"]/total_hours*100, 2)})
print("mapped", len(out_map), "tier2 ->", len(CLUSTERS), "clusters")
