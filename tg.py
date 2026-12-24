# ربط قناة تليجرام بموقع مفروشات الأمل، في الاتجاهين.
#   python tg.py pull : منشورات القناة الجديدة تصير موديلات في products.json
#   python tg.py push : الموديلات الجديدة المضافة من لوحة التحكم تُنشر في القناة
# يعمل داخل GitHub Actions. رمز البوت يأتي من الخانة السرية TELEGRAM_BOT_TOKEN فقط.
import hashlib, html, io, json, os, re, sys, time
import requests
from PIL import Image, ImageOps

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
CHANNEL = os.environ.get("TG_CHANNEL", "abohasanmafrushat").lstrip("@")
SITE = "https://amal-furniture.mafroshat-alamal.workers.dev/"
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
                            "price": "", "offer": False, "sale": False, "tg": first}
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
        if re.search(r"#(?:للبيع|بيع|متوفر)", caption or ""):
            item["sale"] = True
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
    pages()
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
        parts.append("🛒 متوفر للبيع الآن" if p.get("sale") else "🖼️ من أعمالنا — نفصّل لك مثله")
        if p.get("offer"):
            parts.append("🔥 عرض خاص")
        if p.get("d"):
            parts.append(p["d"])
        if p.get("price") and p.get("sale"):
            parts.append(f"💰 {p['price']}")
        parts.append(f"🔗 {SITE}m/{mid(p)}.html")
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


# ---------- صفحة معاينة لكل موديل (تظهر صورته ووصفه عند مشاركة الرابط في فيسبوك وواتساب) ----------
def mid(p):
    return hashlib.sha1(key(p).encode("utf-8")).hexdigest()[:10]


def pages():
    products = load("products.json", [])
    os.makedirs("m", exist_ok=True)
    keep = set()
    for i, p in enumerate(products):
        name = f"{mid(p)}.html"
        names = [name]
        k = key(p)
        if re.fullmatch(r"p\d+\.jpg", k):  # روابط قديمة نُشرت قبل تصحيح مسار الصورة
            names.append(hashlib.sha1(("img/" + k).encode("utf-8")).hexdigest()[:10] + ".html")
        keep.update(names)
        img = next((x for x in (p.get("img") or []) if os.path.exists(x)), None) or \
            next((x.replace("img/", "") for x in (p.get("img") or []) if os.path.exists(x.replace("img/", ""))), "icon-512.png")
        title = html.escape(p.get("name") or "مفروشات الأمل")
        desc_parts = [p.get("d") or ""]
        if p.get("price"):
            desc_parts.append("السعر: " + p["price"])
        desc = html.escape(" — ".join(x for x in desc_parts if x)[:300] or "مفروشات الأمل")
        target = f"../#model-{mid(p)}"
        page = f"""<!DOCTYPE html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | مفروشات الأمل</title>
<meta name="description" content="{desc}">
<meta property="og:type" content="product">
<meta property="og:site_name" content="مفروشات الأمل">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{SITE}{img}">
<meta property="og:url" content="{SITE}m/{name[:-5]}">
<meta name="twitter:card" content="summary_large_image">
<meta http-equiv="refresh" content="0; url={target}">
<link rel="canonical" href="{SITE}m/{name[:-5]}">
</head><body style="font-family:sans-serif;text-align:center;padding:40px">
<p><a href="{target}">{title}</a></p>
<script>location.replace("{target}")</script>
</body></html>
"""
        for nm in names:
            path = os.path.join("m", nm)
            old = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
            if old != page:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(page)
    for f in os.listdir("m"):
        if f.endswith(".html") and f not in keep:
            os.remove(os.path.join("m", f))
    print(f"صفحات المعاينة: {len(keep)}")
    thumbs()
    sitemap()
    seo()


def real(x):
    return x if os.path.exists(x) else x.replace("img/", "") if os.path.exists(x.replace("img/", "")) else None


def thumbs():
    """صور مصغّرة (عرض 640) للصفحة الرئيسية في مجلد t/ ليفتح الموقع أسرع."""
    products = load("products.json", [])
    site = load("site.json", {}) or {}
    paths = [x for p in products for x in (p.get("img") or [])]
    if (site.get("hero") or {}).get("img"):
        paths.append(site["hero"]["img"])
    os.makedirs("t", exist_ok=True)
    keep, made = set(), 0
    for x in paths:
        name = x.lstrip("/").replace("/", "_")
        name = re.sub(r"\.\w+$", "", name) + ".jpg"
        keep.add(name)
        out = os.path.join("t", name)
        f = real(x.lstrip("/"))
        if not f or os.path.exists(out):
            continue
        try:
            im = ImageOps.exif_transpose(Image.open(f)).convert("RGB")
            im.thumbnail((640, 640))
            im.save(out, "JPEG", quality=78, optimize=True, progressive=True)
            made += 1
        except Exception as e:
            print("تعذّر تصغير", x, e)
    for f in os.listdir("t"):
        if f not in keep:
            os.remove(os.path.join("t", f))
    print(f"صور مصغّرة جديدة: {made}")


CANON = "https://amal-furniture.mafroshat-alamal.workers.dev/"  # العنوان المسجّل في Google Search Console


def sitemap():
    day = time.strftime("%Y-%m-%d")
    body = f'''<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
<url><loc>{CANON}</loc><lastmod>{day}</lastmod><changefreq>weekly</changefreq></url>
</urlset>
'''
    old = open("sitemap.xml", encoding="utf-8").read() if os.path.exists("sitemap.xml") else ""
    if old.split("<lastmod>")[0] != body.split("<lastmod>")[0] or not old:
        open("sitemap.xml", "w", encoding="utf-8").write(body)



def seo():
    """يكتب عنوان الصفحة الرئيسية ووصفها وبياناتها لـGoogle من site.json (اسم المحل والمدينة)."""
    site = load("site.json", {}) or {}
    pl = {"city": "إعزاز", "alt": "اعزاز", "region": "حلب"}
    pl.update({k: str(v).strip() for k, v in (site.get("place") or {}).items() if isinstance(v, str)})
    brand = (site.get("brand") or "مفروشات الأمل").strip()
    city, alt, region = pl["city"], pl["alt"], pl["region"]
    phone = re.sub(r"\D", "", str((site.get("contact") or {}).get("phone") or ""))
    hero = ((site.get("hero") or {}).get("img") or "p5.jpg").lstrip("/")
    e = lambda x: html.escape(x, quote=True)
    cities = [c for c in dict.fromkeys([city, alt]) if c]
    both = f"{city} ({alt})" if alt and alt != city else city
    where = f"في مدينة {both}" + (f"، محافظة {region}" if region and region != city else "") if city else ""
    title = f"{brand}" + (f" في {city}" if city else "") + " | كنب وصوفايات وأطقم زاوية وطراريح"
    desc = f"{brand} {where}: كنب وصوفايات وأطقم زاوية وطراريح، تفصيل حسب الطلب بالمقاس والقماش واللون، وتجديد الأطقم القديمة. اطلب عبر واتساب.".replace("  ", " ")
    own = str((site.get("seo") or {}).get("description") or "").strip()
    if own:
        desc = own[:300]
    kw = ", ".join(dict.fromkeys([brand] + [f"{brand} {c}" for c in cities] + [f"مفروشات {c}" for c in cities] + [f"كنب {c}" for c in cities] + ["صوفايات", "طقم زاوية", "طراريح", "مفروشات سوريا"]))
    og = f"{brand}" + (f" في {city}" if city else "") + ": كنب وصوفايات وأطقم زاوية وطراريح بتفصيل حسب الطلب."
    website = {"@context": "https://schema.org", "@type": "WebSite", "name": brand,
               "alternateName": [f"{brand} {c}" for c in cities[:1]] + ["Amal Furniture"], "url": CANON}
    store = {"@context": "https://schema.org", "@type": "FurnitureStore", "name": brand, "url": CANON,
             "image": CANON + hero, "logo": CANON + "icon-512.png",
             "address": {"@type": "PostalAddress", "addressLocality": city, "addressRegion": region, "addressCountry": "SY"},
             "areaServed": cities, "alternateName": [f"{brand} {c}" for c in cities], "priceRange": "$$"}
    if phone:
        store["telephone"] = "+" + phone
    J = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    block = f"""<!--SEO:START (يكتبه tg.py من site.json: اسم المحل والمدينة)-->
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="keywords" content="{e(kw)}">
<link rel="canonical" href="{CANON}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta property="og:locale" content="ar_SY">
<meta property="og:site_name" content="{e(brand)}">
<script type="application/ld+json">{J(website)}</script>
<script type="application/ld+json" id="ldStore">{J(store)}</script>
<meta property="og:type" content="website">
<meta property="og:title" content="{e(brand)}">
<meta property="og:description" content="{e(og)}">
<meta property="og:image" content="{CANON}{hero}">
<meta property="og:url" content="{CANON}">
<!--SEO:END-->"""
    page = open("index.html", encoding="utf-8").read()
    new = re.sub(r"<!--SEO:START.*?<!--SEO:END-->", lambda m: block, page, count=1, flags=re.S)
    brandline = f"{brand} · {city}" if city else brand
    h1 = f"{brand}" + (f" في {city}" if city else "") + ": كنب وصوفايات وأطقم زاوية وطراريح"
    new = re.sub(r'(<p class="eyebrow" id="heroBrand">).*?(</p>)', lambda m: m.group(1) + e(brandline) + m.group(2), new, count=1)
    new = re.sub(r'(<h1 id="heroTitle">).*?(</h1>)', lambda m: m.group(1) + e(h1) + m.group(2), new, count=1)
    if new != page:
        open("index.html", "w", encoding="utf-8").write(new)
        print("حُدّثت بيانات الصفحة الرئيسية لـGoogle")

if __name__ == "__main__":
    if not TOKEN and sys.argv[1] != "pages":
        sys.exit("أضف رمز البوت في الخانة السرية TELEGRAM_BOT_TOKEN أولًا")
    {"pull": pull, "push": push, "pages": pages}[sys.argv[1]]()
