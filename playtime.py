import json, os, glob, datetime

ROOT    = "pull"                    # SFTP 拉下来的根目录
OUT_H   = "tools/history.json"       # 每日快照，跟着仓库走
OUT_R   = "ranking.json"
NAMES   = os.path.join(ROOT, "usercache.json")

def key(s): return s.replace("-", "").lower()

names = {}
if os.path.exists(NAMES):
    with open(NAMES, encoding="utf-8") as f:
        for row in json.load(f):
            names[key(row["uuid"])] = row["name"]

def read_ticks():
    out = {}
    # 拉取时可能只有 world/stats，也可能多个维度世界都有
    for p in glob.glob(os.path.join(ROOT, "**", "stats", "*.json"), recursive=True):
        u = key(os.path.basename(p)[:-5])
        try:
            with open(p, encoding="utf-8") as f: d = json.load(f)
        except Exception:
            continue
        c = d.get("stats", {}).get("minecraft:custom", {})
        t = c.get("minecraft:play_time", c.get("minecraft:play_one_minute"))
        if isinstance(t, int) and t > out.get(u, -1):
            out[u] = t          # 多个世界都记了同名统计时取最大值
    return out

history = {}
if os.path.exists(OUT_H):
    with open(OUT_H, encoding="utf-8") as f: history = json.load(f)

today = datetime.date.today()
history[today.isoformat()] = read_ticks()

def diff(days):
    target = (today - datetime.timedelta(days=days)).isoformat()
    older  = sorted(k for k in history if k <= target)
    base   = history[older[-1]] if older else {}
    now    = history[today.isoformat()]
    rows = []
    for u, t in now.items():
        b = base.get(u)
        if b is None or t <= b: continue
        rows.append({"name": names.get(u, u[:8]), "minutes": round((t - b) / 20 / 60, 1)})
    rows.sort(key=lambda r: r["minutes"], reverse=True)
    return rows[:20]

result = {"week": diff(7), "month": diff(30),
          "updated": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}

keep = sorted(history)[-60:]
history = {k: history[k] for k in keep}

for path, obj in ((OUT_H, history), (OUT_R, result)):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)
print("week:", len(result["week"]), "month:", len(result["month"]))
