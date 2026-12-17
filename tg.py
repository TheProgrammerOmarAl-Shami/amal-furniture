# ربط قناة تليجرام بموقع مفروشات الأمل، في الاتجاهين.
#   python tg.py pull : منشورات القناة الجديدة تصير موديلات في products.json
#   python tg.py push : الموديلات الجديدة المضافة من لوحة التحكم تُنشر في القناة
# يعمل داخل GitHub Actions. رمز البوت يأتي من الخانة السرية TELEGRAM_BOT_TOKEN فقط.
import io, json, os, re, sys, time
import requests
from PIL import Image, ImageOps

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
CHANNEL = os.environ.get("TG_CHANNEL", "abohasanmafrushat").lstrip("@")
SITE = "https://theprogrammeromaral-shami.github.io/amal-furniture/"
API = f"https://api.telegram.org/bot{TOKEN}/"
FILES = f"https://api.telegram.org/file/bot{TOKEN}/"
STATE = "tg-state.json"
DEFAULT_CATS = [{"id": "kanab", "name": "كنب"}, {"id": "sofa", "name": "صوفايات"},
                {"id": "corner", "name": "طقم زاوية"}, {"id": "tarr", "name": "طقم طراريح"}]


def load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def save(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def tg(method, **kw):
    for attempt in range(4):
        r = requests.post(API + method, timeout=120, **kw)
        j = r.json()
        if j.get("ok"):
            return j["result"]
        wait = (j.get("parameters") or {}).get("retry_after")
        if wait:
            time.sleep(wait + 1)
            continue
        raise RuntimeError(f"{method}: {j.get('description')}")
    raise RuntimeError(f"{method}: too many retries")


def key(p):
    return (p.get("img") or [""])[0] or p.get("videoFile") or p.get("video") or p.get("name", "")


def categories():
    site = load("site.json", {}) or {}
    return site.get("categories") or DEFAULT_CATS


def pick_cat(text):
    cats = categories()
    tags = [t.replace("_", " ").strip() for t in re.findall(r"#([^\s#]+)", text or "")]
    for t in tags:
        for c in cats:
            if t in (c.get("name", "").strip(), c.get("id")):
                return c["id"]
    return cats[0]["id"] if cats else ""


def stamp(raw):
    """يصغّر الصورة إلى 1400 بكسل ويضع شعار المحل في الزاوية، كما تفعل لوحة التحكم."""
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB")
    if max(im.size) > 1400:
        k = 1400 / max(im.size)
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    badge = Image.open("logo-badge.png").convert("RGBA")
    bw = round(im.width * 0.362)
    badge = badge.resize((bw, round(badge.height * bw / badge.width)), Image.LANCZOS)
    m = round(im.width * 0.025)
    im.paste(badge, (im.width - badge.width - m, im.height - badge.height - m), badge)
    out = io.BytesIO()
    im.save(out, "JPEG", quality=82, optimize=True, progressive=True)
    return out.getvalue()


def download(file_id):
    f = tg("getFile", data={"file_id": file_id})
    r = requests.get(FILES + f["file_path"], timeout=300)
    r.raise_for_status()
    return r.content


# ---------- من القناة إلى الموقع ----------
def pull():
    st = load(STATE, {})
    products = load("products.json", [])
    updates = tg("getUpdates", data={"offset": st.get("offset", 0), "timeout": 0,
                                     "allowed_updates": json.dumps(["channel_post"])})
    sent = set(st.get("sent", []))
    groups = {}  # المنشور الواحد قد يكون ألبومًا من عدة صور
    for u in updates:
        st["offset"] = u["update_id"] + 1
        m = u.get("channel_post")
        if not m or (m.get("chat", {}).get("username") or "").lower() != CHANNEL.lower():
            continue
        if m["message_id"] in sent or m.get("via_bot") or (m.get("from") or {}).get("is_bot"):
            continue
        if not (m.get("photo") or m.get("video")):
            continue
        g = m.get("media_group_id") or f"m{m['message_id']}"
        groups.setdefault(g, []).append(m)

    added = 0
    by_group = st.setdefault("groups", {})
    for g, msgs in groups.items():
        msgs.sort(key=lambda x: x["message_id"])
        caption = next((x.get("caption") for x in msgs if x.get("caption")), "")
        first = msgs[0]["message_id"]
        # ألبوم وصل جزء منه في مرة سابقة: نكمل نفس الموديل
        existing = next((p for p in products if by_group.get(g) and p.get("tg") == by_group[g]), None)
        item = existing or {"name": "", "cat": "", "d": "", "img": [], "video": "", "videoFile": "",
                            "price": "", "offer": False, "tg": first}
        for x in msgs:
            try:
                if x.get("photo"):
                    best = x["photo"][-1]
                    path = f"img/tg-{x['message_id']}.jpg"
                    os.makedirs("img", exist_ok=True)
                    with open(path, "wb") as f:
                        f.write(stamp(download(best["file_id"])))
                    item["img"].append(path)
                elif x.get("video"):
                    v = x["video"]
                    if v.get("file_size", 0) <= 20 * 1024 * 1024 and not item["videoFile"]:
                        path = f"img/tg-{x['message_id']}.mp4"
                        os.makedirs("img", exist_ok=True)
                        with open(path, "wb") as f:
                            f.write(download(v["file_id"]))
                        item["videoFile"] = path
                    elif not item["video"]:
                        item["video"] = f"https://t.me/{CHANNEL}/{x['message_id']}"
            except Exception as e:  # ملف واحد فشل لا يوقف الباقي
                print("تعذّر تنزيل ملف:", x["message_id"], e)
        if not item["img"] and not item["videoFile"] and not item["video"]:
            continue
        if caption and not item["name"]:
            text = re.sub(r"#[^\s#]+", "", caption).strip()
            lines = [l.strip() for l in text.splitlines() if l.strip()]
            item["name"] = (lines[0] if lines else "موديل جديد")[:80]
            rest = []
            for l in lines[1:]:
                price = re.match(r"(?:السعر|سعر)\s*[:：]?\s*(.+)", l)
                if price and not item["price"]:
                    item["price"] = price.group(1).strip()[:60]
                else:
                    rest.append(l)
            item["d"] = "\n".join(rest)
        if not item["name"]:
            item["name"] = "موديل جديد"
        if not item["cat"]:
            item["cat"] = pick_cat(caption)
        if not existing:
            products.insert(0, item)
            added += 1
        by_group[g] = item["tg"]
        st.setdefault("posted", []).append(key(item))  # لا نعيد نشره في القناة

    save("products.json", products)
    save(STATE, st)
    print(f"أضيف {added} موديل من القناة")


# ---------- من الموقع إلى القناة ----------
def push():
    st = load(STATE, {})
    products = load("products.json", [])
    if "posted" not in st:  # أول تشغيل: لا ننشر الموديلات القديمة
        st["posted"] = [key(p) for p in products]
        save(STATE, st)
        print("أول تشغيل: سُجّلت الموديلات الحالية دون نشر")
        return
    posted = set(st["posted"])
    sent = st.setdefault("sent", [])
    count = 0
    for i, p in enumerate(products):
        k = key(p)
        if not k or k in posted or p.get("tg"):
            continue
        parts = [f"🛋️ {p.get('name', '')}"]
        if p.get("offer"):
            parts.append("🔥 عرض خاص")
        if p.get("d"):
            parts.append(p["d"])
        if p.get("price"):
            parts.append(f"💰 {p['price']}")
        parts.append(f"🔗 {SITE}#model-{i}")
        caption = "\n\n".join(parts)[:1024]
        imgs = [x for x in (p.get("img") or []) if os.path.exists(x) or os.path.exists(x.replace("img/", ""))][:10]
        imgs = [x if os.path.exists(x) else x.replace("img/", "") for x in imgs]
        try:
            if len(imgs) >= 2:
                media, files = [], {}
                for n, path in enumerate(imgs):
                    media.append({"type": "photo", "media": f"attach://f{n}", **({"caption": caption} if n == 0 else {})})
                    files[f"f{n}"] = open(path, "rb")
                res = tg("sendMediaGroup", data={"chat_id": "@" + CHANNEL, "media": json.dumps(media)}, files=files)
                sent += [r["message_id"] for r in res]
            elif imgs:
                res = tg("sendPhoto", data={"chat_id": "@" + CHANNEL, "caption": caption}, files={"photo": open(imgs[0], "rb")})
                sent.append(res["message_id"])
            else:
                res = tg("sendMessage", data={"chat_id": "@" + CHANNEL, "text": caption})
                sent.append(res["message_id"])
            vf = p.get("videoFile")
            if vf and (os.path.exists(vf) or os.path.exists(vf.replace("img/", ""))):
                vf = vf if os.path.exists(vf) else vf.replace("img/", "")
                res = tg("sendVideo", data={"chat_id": "@" + CHANNEL, "caption": p.get("name", "")}, files={"video": open(vf, "rb")})
                sent.append(res["message_id"])
        except Exception as e:
            print("تعذّر نشر:", p.get("name"), e)
            continue
        st["posted"].append(k)
        posted.add(k)
        count += 1
    st["sent"] = sent[-500:]
    save(STATE, st)
    print(f"نُشر {count} موديل في القناة")


if __name__ == "__main__":
    if not TOKEN:
        sys.exit("أضف رمز البوت في الخانة السرية TELEGRAM_BOT_TOKEN أولًا")
    {"pull": pull, "push": push}[sys.argv[1]]()
