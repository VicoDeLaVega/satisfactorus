"""Builds index.html: a self-contained Satisfactory production planner.

Game data comes from satisfactory-calculator.com (Stable branch) and is downloaded to
gameData.json on first run. Icons are cached in icons_cache/, resized and inlined as base64.
"""
import base64, io, json, pathlib, urllib.request
from PIL import Image

HERE = pathlib.Path(__file__).parent
CACHE = HERE / "icons_cache"
CACHE.mkdir(exist_ok=True)
ICON_PX = int(__import__("os").environ.get("ICON_PX", 64))

# Buildings that are not part of an automated production chain.
SKIP_BUILDINGS = {"BP_WorkshopComponent_C", "Build_AutomatedWorkBench_C", "FGBuildGun", "Build_GeneratorNuclear_C"}
FLUID_CATEGORIES = {"liquid", "gas"}
STORAGE = ["Build_StorageContainerMk1_C", "Build_StorageContainerMk2_C", "Build_PipeStorageTank_C", "Build_IndustrialTank_C"]


def short(path):
    return path.split(".")[-1]


def icon_data_uri(url):
    name = url.split("/")[-1].split("?")[0]
    path = CACHE / name
    if not path.exists():
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        path.write_bytes(urllib.request.urlopen(req).read())
        print("icon", name)
    img = Image.open(path).convert("RGBA").resize((ICON_PX, ICON_PX), Image.LANCZOS)
    img = img.quantize(256, method=Image.FASTOCTREE)
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


GAME_DATA_URL = "https://static.satisfactory-calculator.com/data/json/gameData/en-Stable.json"


def main():
    game_data = HERE / "gameData.json"
    if not game_data.exists():
        req = urllib.request.Request(GAME_DATA_URL, headers={"User-Agent": "Mozilla/5.0"})
        game_data.write_bytes(urllib.request.urlopen(req).read())
    gd = json.loads(game_data.read_text(encoding="utf-8"))
    items_src, buildings_src = gd["itemsData"], gd["buildingsData"]

    icons, icon_index = [], {}

    def icon(url):
        if url not in icon_index:
            icon_index[url] = len(icons)
            icons.append(icon_data_uri(url))
        return icon_index[url]

    recipes, extract, used_items, used_buildings = {}, {}, set(), set()
    for rid, r in gd["recipesData"].items():
        made_in = [short(b) for b in (r.get("mProducedIn") or []) if short(b) not in SKIP_BUILDINGS]
        if not made_in:
            continue
        ins = [[short(k), v] for k, v in (r["ingredients"] or {}).items()]
        outs = [[short(k), v] for k, v in (r["produce"] or {}).items()]
        if not outs:
            continue
        # Extraction recipe (the ore "produces itself"): a raw resource.
        if len(ins) == 1 and len(outs) == 1 and ins[0][0] == outs[0][0]:
            extract[outs[0][0]] = made_in
            used_items.add(outs[0][0])
            used_buildings.update(made_in)
            continue
        b = made_in[0]
        rec = dict(n=r["name"], a=int("Alternate" in r["className"]), b=b, t=r["mManufactoringDuration"], i=ins, o=outs)
        variable = buildings_src.get(b, {}).get("powerUsedRecipes", {}).get(rid)
        if variable:
            rec["p"] = sum(variable) / 2  # variable power: use the average
        recipes[rid] = rec
        used_buildings.add(b)
        used_items.update(x for x, _ in ins + outs)

    items = {}
    for iid in sorted(used_items):
        it = items_src.get(iid)
        if not it:
            continue
        items[iid] = dict(n=it["name"], c=it["category"], i=icon(it["image"]), f=int(it["category"] in FLUID_CATEGORIES),
                          s=it.get("stack"))

    buildings = {}
    for bid in sorted(used_buildings):
        b = buildings_src.get(bid)
        if not b:
            continue
        buildings[bid] = dict(n=b["name"], i=icon(b["image"]), p=b.get("powerUsed"))

    # Storage used for the "how many slots / containers" totals: item slots, or fluid capacity in m³.
    storage = []
    for bid in STORAGE:
        b = buildings_src[bid]
        storage.append(dict(n=b["name"], i=icon(b["image"]),
                            slots=b.get("maxSlot"), m3=b["maxFluid"] / 1000 if b.get("maxFluid") else None))

    data = dict(items=items, buildings=buildings, recipes=recipes, extract=extract, icons=icons, storage=storage,
                categories=gd["itemsCategories"], branch=gd["branch"])
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    (HERE / "planner-data.js").write_text("window.PLAN_DATA = " + payload + ";", encoding="utf-8")
    tpl = (HERE / "planner_template.html").read_text(encoding="utf-8")
    out = tpl.replace('<script src="planner-data.js"></script>\n', "").replace("/*__DATA__*/null", payload)
    # GoatCounter analytics: put the site code (the part before .goatcounter.com) in goatcounter.txt.
    code_file = HERE / "goatcounter.txt"
    code = code_file.read_text().strip() if code_file.exists() else ""
    analytics = (f'<script data-goatcounter="https://{code}.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>'
                 if code else "")
    out = out.replace("<!--__ANALYTICS__-->", analytics)
    (HERE / __import__("os").environ.get("OUT", "index.html")).write_text(out, encoding="utf-8")
    print(f"ok: {len(items)} items, {len(recipes)} recipes, {len(buildings)} buildings, {len(out) // 1024} KB")


if __name__ == "__main__":
    main()
