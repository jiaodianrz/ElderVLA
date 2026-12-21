#!/usr/bin/env python3
"""在 ATUS 25 簇基础上，按 Habitat 3.0 室内仿真约束生成日程活动分类与映射。
输出:
  package1/schedule_activity_taxonomy.csv
  package1/atus_tier2_schedule_mapping.csv
  package1/atus_schedule_activity_summary.csv
"""
import os, pandas as pd
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = "/home2/jiaodian/Habitat/data/homecare/package1_raw/atus/data/atusact_2024.dat"

# activity_id: (label_en, label_zh, location, blacklist, support, description)
TAX = {
 "sleep": ("sleep", "睡眠", "bedroom", False, "ATUS direct", "C01 保留"),
 "washing_up": ("washing_up", "洗漱与个人护理", "bathroom", False, "ATUS direct", "C02 统一为洗漱，默认发生在洗手间"),
 "medication": ("medication", "服药/健康自我管理", "indoor_unspecified", False, "ATUS proxy", "C04 health-related self care 作为服药代理"),
 "breakfast": ("breakfast", "早餐", "dining_room", False, "ATUS time-split", "1101 按开始时间拆分；04:00-10:59"),
 "lunch": ("lunch", "午餐", "dining_room", False, "ATUS time-split", "1101 按开始时间拆分；11:00-15:59"),
 "dinner": ("dinner", "晚餐/夜间进食", "dining_room", False, "ATUS time-split", "1101 按开始时间拆分；16:00-03:59"),
 "drinking": ("drinking", "饮水", "indoor_unspecified", False, "expert rule only", "ATUS 1101 无法拆分饮水，需专家规则或补充数据"),
 "meal_preparation": ("meal_preparation", "备餐", "kitchen", False, "ATUS detailed 020201", "C06 拆分：厨房内食物准备"),
 "plating_serving": ("plating_serving", "摆盘上菜", "kitchen_dining", False, "ATUS detailed 020202", "C06 拆分：厨房-餐厅交互"),
 "kitchen_cleanup": ("kitchen_cleanup", "餐后清理", "kitchen_dining", False, "ATUS detailed 020203", "C06 拆分：厨房-餐厅交互"),
 "housework": ("housework", "日常家务与清洁", "indoor_unspecified", False, "ATUS direct", "C07 保留"),
 "indoor_home_maintenance": ("indoor_home_maintenance", "室内维护", "indoor_unspecified", False, "ATUS direct", "C08 仅保留室内维护；室外/车辆/不确定服务入黑名单"),
 "indoor_gardening": ("indoor_gardening", "室内园艺", "indoor_unspecified", False, "ATUS direct/rule", "C09 园艺服务按室内园艺处理"),
 "pet_companionship": ("pet_companionship", "宠物陪伴", "indoor_unspecified", False, "ATUS direct", "C10 动物与宠物归为宠物陪伴"),
 "work_from_home": ("work_from_home", "居家办公", "indoor_unspecified", False, "ATUS direct", "C11+C14+C15 统一归类为居家办公"),
 "watch_tv": ("watch_tv", "看电视", "living_room", False, "ATUS direct", "C19 统一归类为看电视"),
 "exercise": ("exercise", "体育锻炼", "indoor_unspecified", False, "ATUS direct", "C20 保留"),
 "phone_call": ("phone_call", "打电话", "indoor_unspecified", False, "ATUS direct", "C23 电话与远程联系；商店购物中的电话购物无法区分"),
 "internet_use": ("internet_use", "上网", "indoor_unspecified", False, "ATUS partial", "C16 购物调研=0702→上网；网络购物无法从0701拆分"),
 "outdoor_service": ("outdoor_service", "外出服务", "outdoor/off-scene", False, "ATUS direct/conditional", "C10兽医、C16商店购物、C17就医、C18社交、C22室外志愿服务、C24出行（带二级标签）"),
 "blacklist": ("blacklist", "黑名单（不模拟）", "not_simulated", True, "excluded", "C03/C12/C13/C21/C25、C08室外、C22室内志愿、等待等"),
}

# base mapping from tier2 code -> (activity_id, sub_label_en, sub_label_zh, split_rule, condition, note)
M = {}
def put(codes, aid, sub_en="", sub_zh="", rule="", cond="", note=""):
    for c in codes:
        M[c] = (aid, sub_en, sub_zh, rule, cond, note)

put(["0101"], "sleep")
put(["0102","0805"], "washing_up", note="0805 个人护理服务按洗漱处理，默认洗手间")
put(["0104","0105","0199"], "blacklist", note="C03 个人私密事务，难以模拟")
put(["0103"], "medication", note="服药代理")
put(["1101"], "breakfast|lunch|dinner", rule="by TUSTARTTIM: breakfast 04:00-10:59; lunch 11:00-15:59; dinner 16:00-03:59", note="ATUS 未区分三餐/饮水，饮水和具体餐别需规则拆分")
put(["1102"], "blacklist", note="饮食相关等待行为")
put(["0202"], "meal_preparation|plating_serving|kitchen_cleanup", rule="by TRCODE: 020201→meal_preparation(kitchen); 020202→plating_serving(kitchen-dining); 020203→kitchen_cleanup(kitchen-dining)", note="C06 拆为三个行为")
put(["0201","0299","0901"], "housework")
put(["0203","0208"], "indoor_home_maintenance", note="仅室内维护")
put(["0204","0207","0902","0905"], "blacklist", note="C08 室外维护/车辆/非自做且无法确认室内，入黑名单")
put(["0205","0904"], "indoor_gardening", note="按室内园艺处理；原类别含室外草坪/水池，需在生成器中限制")
put(["0206"], "pet_companionship")
put(["0807"], "outdoor_service", "veterinary", "兽医", note="C10 兽医服务→外出服务/兽医")
put(["0903"], "outdoor_service", "pet_service", "宠物服务", note="C10 宠物服务（非兽医）按外出服务处理")
put(["0209","0802","0803","0806","0899","1001","1002","1003","0501","0502","0503","0504","0599","0601","0602","0603","0604","0699"], "work_from_home", note="C11/C14/C15 统一居家办公")
put(["0301","0302","0303","0401","0402","0403","0801","0304","0305","0399","0404","0405","0499"], "blacklist", note="C12/C13 引入第三者")
put(["0701"], "outdoor_service", "store_shopping", "商店购物", rule="ATUS 无渠道字段；0701 默认整体→outdoor_service/商店购物；电话购物/网络购物需外部规则拆分", note="含 telephone/internet 购物，不可由 ATUS 直接区分")
put(["0702"], "internet_use", note="购物调研→上网")
put(["0804"], "outdoor_service", "medical_care", "就医与医疗护理", note="C17")
put(["1201","1202","1205","1299"], "outdoor_service", "social", "社交", note="C18 统一二级标签社交")
put(["1203","1204","1302"], "watch_tv")
put(["1301","1303"], "exercise")
put(["1401"], "blacklist", note="C21 宗教活动不模拟")
put(["1501","1502","1503","1504","1505","1506","1507","1508","1599"], "outdoor_service|blacklist", "volunteering", "志愿服务", rule="by TEWHERE: if TEWHERE==1 (respondent home/yard)→blacklist; else→outdoor_service/志愿服务", note="C22 按是否外出分流")
put(["1601","1602"], "phone_call")

TRAVEL_SUB = {
 "1801": ("personal_care", "个人护理"), "1802": ("household_activities", "家务"),
 "1803": ("care_household_members", "照顾家庭成员"), "1804": ("care_nonhousehold_members", "照顾非家庭成员"),
 "1805": ("work", "工作"), "1806": ("education", "教育"), "1807": ("consumer_purchases", "消费购物"),
 "1808": ("personal_care_services", "个人护理服务"), "1809": ("household_services", "家政服务"),
 "1810": ("government_services", "政府与公共事务"), "1811": ("eating_drinking", "饮食"),
 "1812": ("social_leisure", "社交休闲"), "1813": ("sports_recreation", "体育娱乐"),
 "1814": ("religious_spiritual", "宗教灵性"), "1815": ("volunteering", "志愿服务"),
 "1816": ("telephone_calls", "打电话"), "1818": ("travel_security", "出行安检"),
 "1899": ("other_travel", "其他出行"),
}
for code,(se,sz) in TRAVEL_SUB.items():
    put([code], "outdoor_service", se, sz, note="C24 出行按出行类别保留二级标签")
put(["5001","5099"], "blacklist", note="C25 无法编码/未知")

# ---- Build tier2 mapping ----
t2 = pd.read_csv(os.path.join(BASE, "atus_tier2_categories.csv"), dtype={"TRTIER2":str,"TRTIER2_4D":str})
old = pd.read_csv(os.path.join(BASE, "atus_tier2_cluster_mapping.csv"), dtype={"TRTIER2_4D":str})
oldmap = dict(zip(old.TRTIER2_4D, old.cluster_id))
missing = [c for c in t2.TRTIER2_4D if c not in M]
assert not missing, missing
rows=[]
for _,r in t2.iterrows():
    code=r.TRTIER2_4D; aid,se,sz,rule,cond,note=M[code]
    primary=aid.split("|")[0]
    rows.append({
      "TRTIER2_4D":code, "tier1_code":r.tier1_code, "nl_label":r.nl_label,
      "nl_label_zh":r.nl_label_zh, "old_cluster_id":oldmap[code],
      "schedule_activity_id":aid, "schedule_activity_label_en":TAX[primary][0],
      "schedule_activity_label_zh":TAX[primary][1],
      "sub_label_en":se, "sub_label_zh":sz,
      "split_rule":rule, "condition":cond, "note":note,
      "status": "blacklist" if all(a=="blacklist" for a in aid.split("|")) else ("split/conditional" if "|" in aid or rule else "keep")
    })
pd.DataFrame(rows).to_csv(os.path.join(BASE,"atus_tier2_schedule_mapping.csv"),index=False,encoding="utf-8")

# ---- Compute actual summary from raw ATUS ----
act = pd.read_csv(RAW, dtype={"TUCASEID":str})
act["T2"] = act.TRTIER2.astype(str).str.zfill(4)
act["TR6"] = act.TRCODE.astype(str).str.zfill(6)
act["start_min"] = act.TUSTARTTIM.map(lambda s:int(s[:2])*60+int(s[3:5])+int(s[6:8])/60)

def assign_to_activity(row):
    t2=row.T2; a=row.schedule_activity_id
    if t2=="1101":
        h=row.start_min
        if 240<=h<660: return "breakfast"
        if 660<=h<960: return "lunch"
        return "dinner"
    if t2=="0202":
        tr=row.TR6
        if tr=="020202": return "plating_serving"
        if tr=="020203": return "kitchen_cleanup"
        return "meal_preparation"
    if t2.startswith("15"):
        return "blacklist" if row.TEWHERE==1 else "outdoor_service"
    if "|" in a:
        return a.split("|")[0]
    return a

# attach mapping id for fast apply
key = {(r["TRTIER2_4D"]): r for r in rows}
# map: use act T2 only except split conditions
out=[]
for row in act.itertuples(index=False):
    m=key[row.T2]
    if row.T2=="1101":
        h=row.start_min
        aid="breakfast" if 240<=h<660 else ("lunch" if 660<=h<960 else "dinner")
    elif row.T2=="0202":
        aid={"020202":"plating_serving","020203":"kitchen_cleanup"}.get(row.TR6,"meal_preparation")
    elif row.T2.startswith("15"):
        aid="blacklist" if row.TEWHERE==1 else "outdoor_service"
    else:
        aid=m["schedule_activity_id"].split("|")[0]
    out.append(aid)
act["final_activity"]=out

s=act.groupby("final_activity").agg(rows=("TUACTDUR24","size"),persons=("TUCASEID","nunique"),total_hours=("TUACTDUR24",lambda x:x.sum()/60)).reset_index()
# ensure all taxonomy rows present
all_ids=list(TAX)
s=pd.DataFrame({"activity_id":all_ids}).merge(s,left_on="activity_id",right_on="final_activity",how="left").drop(columns=["final_activity"])
s["rows"]=s.rows.fillna(0).astype(int); s["persons"]=s.persons.fillna(0).astype(int); s["total_hours"]=s.total_hours.fillna(0)
s["row_share_pct"]=(s.rows/len(act)*100).round(3); s["time_share_pct"]=(s.total_hours/(act.TUACTDUR24.sum()/60)*100).round(3)
s["label_en"]=s.activity_id.map(lambda x:TAX[x][0]); s["label_zh"]=s.activity_id.map(lambda x:TAX[x][1])
s["location"]=s.activity_id.map(lambda x:TAX[x][2]); s["blacklist"]=s.activity_id.map(lambda x:TAX[x][3])
s["support"]=s.activity_id.map(lambda x:TAX[x][4]); s["description"]=s.activity_id.map(lambda x:TAX[x][5])
s=s[["activity_id","label_en","label_zh","location","blacklist","support","rows","row_share_pct","persons","total_hours","time_share_pct","description"]]
s.to_csv(os.path.join(BASE,"atus_schedule_activity_summary.csv"),index=False)

t=pd.DataFrame([{"activity_id":k,"label_en":v[0],"label_zh":v[1],"location":v[2],"blacklist":v[3],"support":v[4],"description":v[5]} for k,v in TAX.items()])
t.to_csv(os.path.join(BASE,"schedule_activity_taxonomy.csv"),index=False)
print("tier2 mapped:",len(rows),"taxonomy activities:",len(TAX))
print(s.sort_values("time_share_pct",ascending=False)[["activity_id","label_zh","location","rows","row_share_pct","time_share_pct","support"]].to_string(index=False))
