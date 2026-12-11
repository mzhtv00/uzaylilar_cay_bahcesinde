import json
import os
import math

import bge
from mathutils import Euler

import kurallar

TICK_SECONDS = 0.1
TEMPLATE_NAMES = {
    "road": "YOL_SABLON",
    "slot": "YUVA_SABLON",
    "yesil": "YESIL_SABLON",
    "ufo": "UFO_SABLON",
    "robot": "ROBOT_SABLON",
    "simit": "SIMIT_SABLON",
    "caydanlik": "CAYDANLIK_SABLON",
    "lokum": "LOKUM_SABLON",
    "semaver": "SEMAVER_SABLON",
}


def _read_json(folder, name):
    with open(os.path.join(folder, name), "r", encoding="utf-8-sig") as f:
        return json.load(f)


def _add(scene, name, owner, full_copy=False):
    """UPBGE 0.50 için önceden oluşturulan görünür/gizli havuzdan nesne seçer."""
    used = list(owner.get("_pool_used_names") or [])
    prefix = name + "_POOL_"
    for obj in scene.objects:
        if obj.name.startswith(prefix) and obj.name not in used:
            used.append(obj.name)
            owner["_pool_used_names"] = used
            obj.visible = True
            obj.worldPosition = (0, -100, -100)
            return obj
    raise RuntimeError("Nesne havuzu dolu: " + name)


def _release(obj, owner):
    if obj is None:
        return
    obj.visible = False
    obj.worldPosition = (0, -100, -100)
    used = list(owner.get("_pool_used_names") or [])
    if obj.name in used:
        used.remove(obj.name)
    owner["_pool_used_names"] = used


def _build_level(runtime):
    scene, owner, level = runtime["scene"], runtime["owner"], runtime["level"]
    points = kurallar._yol_noktalari(level)
    for a, b in zip(points, points[1:]):
        obj = _add(scene, TEMPLATE_NAMES["road"], owner)
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = (dx * dx + dy * dy) ** 0.5
        obj.worldPosition = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0.16)
        obj.localScale = (length, 0.8, 0.18)
        obj.worldOrientation = Euler((0.0, 0.0, math.atan2(dy, dx))).to_matrix()
        runtime["roads"].append(obj)

    for slot in kurallar._yuva_kayitlari(level):
        obj = _add(scene, TEMPLATE_NAMES["slot"], owner)
        obj["yuva_no"] = int(slot["no"])
        obj.worldPosition = (slot["x"], slot["y"], 0.35)
        runtime["slots"][int(slot["no"])] = obj

        # Yuva numarası nesne özelliklerinde saklı; tıklama bununla eşleşir.
        label = _add(scene, "ETIKET_SABLON", owner, True)
        label.worldPosition = (slot["x"] - 0.16, slot["y"] - 0.18, 0.85)
        _show_text(label, str(slot["no"]))
        runtime["labels"].append(label)

    end = points[-1]
    kettle = _add(scene, TEMPLATE_NAMES["semaver"], owner)
    kettle.worldPosition = (end[0], end[1], 0.65)
    runtime["semaver"] = kettle


def _start(cont):
    scene = bge.logic.getCurrentScene()
    owner = cont.owner
    bge.logic.mouse.visible = True
    # Yol, yuva ve semaver seçilen seviye.json'dan kurulur. Canlı oyunda kuleyi oyuncu kurar.
    folder = _veri_klasoru(owner)
    level = _read_json(folder, "seviye.json")
    settings = _read_json(folder, "ayarlar.json")
    wave_records, wave_errors = kurallar.dalgalari_oku(os.path.join(folder, "dalgalar.json"), settings)
    game_state = kurallar.yeni_oyun(level, settings, wave_records)
    game_state["hatali_dalgalar"] = wave_errors
    runtime = {
        "scene": scene,
        "owner": owner,
        "folder": folder,
        "level": level,
        "settings": settings,
        "waves": wave_records,
        "state": game_state,
        "acc": 0.0,
        "last": bge.logic.getRealTime(),
        "selected": "simit",
        "pending": [],
        "roads": [],
        "slots": {},
        "labels": [],
        "aliens": {},
        "towers": {},
        "semaver": None,
        "finished_at": None,
    }
    bge.logic.globalDict["tea_garden_runtime"] = runtime
    _build_level(runtime)
    _sync(runtime)


def baslat(cont):
    """Always sensörünün çağırdığı başlangıç fonksiyonu."""
    if "tea_garden_runtime" not in bge.logic.globalDict:
        try:
            _start(cont)
        except Exception as exc:
            print("Oyun başlatılamadı:", repr(exc))
            raise


def _show_text(obj, body):
    if not obj:
        return
    if hasattr(obj, "text"):
        obj.text = body
    blender_obj = getattr(obj, "blenderObject", None)
    data = getattr(blender_obj, "data", None)
    if data is not None and hasattr(data, "body"):
        data.body = body


def _veri_klasoru(owner):
    """Demo başka bir seviye klasörü verebilir: veri_klasoru.txt veya nesne özelliği."""
    base = bge.logic.expandPath("//")
    name = ""
    pointer = os.path.join(base, "veri_klasoru.txt")
    if os.path.isfile(pointer):
        with open(pointer, "r", encoding="utf-8-sig") as handle:
            name = handle.read().strip()
    if not name:
        name = owner.get("veri_klasoru") or "veri_1"
    if os.path.isabs(name):
        return name
    folder = os.path.normpath(os.path.join(base, name))
    if os.path.isdir(folder):
        return folder
    nested_folder = os.path.normpath(os.path.join(base, "deneme_verileri", name))
    if os.path.isdir(nested_folder):
        return nested_folder
    return folder


def _sync(runtime):
    state, scene, owner = runtime["state"], runtime["scene"], runtime["owner"]
    active_ids = set()
    for alien in state["uzaylilar"]:
        ident = alien["id"]
        active_ids.add(ident)
        obj = runtime["aliens"].get(ident)
        if obj is None:
            obj = _add(scene, TEMPLATE_NAMES.get(alien["tip"], "YESIL_SABLON"), owner)
            runtime["aliens"][ident] = obj
        x, y = kurallar._alien_position(alien, state)
        obj.worldPosition = (x, y, 0.75)

    for ident in list(runtime["aliens"]):
        if ident not in active_ids:
            _release(runtime["aliens"][ident], owner)
            del runtime["aliens"][ident]

    for slot_no, tower in state["kuleler"].items():
        if slot_no not in runtime["towers"]:
            obj = _add(scene, TEMPLATE_NAMES[tower["tip"]], owner)
            slot = state["yuvalar"][slot_no]
            obj.worldPosition = (slot["x"], slot["y"], 0.9)
            runtime["towers"][slot_no] = obj

    ui = scene.objects
    _show_text(ui.get("HUD_Para"), "Para: {}".format(int(state["para"])))
    _show_text(ui.get("HUD_Cay"), "Çay bardağı: {}".format(int(state["cay"])))
    total = len(runtime["waves"])
    done = sum(1 for w in runtime["waves"] if w["tick"] <= state["islenen_tick"])
    _show_text(ui.get("HUD_Dalga"), "Dalga: {}/{}".format(min(done, total), total))
    _show_text(ui.get("HUD_Tick"), "Tick: {}".format(max(0, state["islenen_tick"])))
    _show_text(
        ui.get("HUD_Secim"),
        "1 Simit 2 Çaydanlık 3 Lokum | Seçili: {} | Yuvaya tıkla".format(runtime["selected"]),
    )
    _show_text(
        ui.get("HUD_Son"),
        state["durum"] if state["durum"] != "OYUNDA" else "",
    )


def _read_input(runtime):
    events = bge.logic.keyboard.events
    just = bge.logic.KX_INPUT_JUST_ACTIVATED
    key_map = {}
    for event_name, tower in (
        ("ONEKEY", "simit"),
        ("TWOKEY", "caydanlik"),
        ("THREEKEY", "lokum"),
        ("PAD1", "simit"),
        ("PAD2", "caydanlik"),
        ("PAD3", "lokum"),
    ):
        code = getattr(bge.events, event_name, None)
        if code is not None:
            key_map[code] = tower
    for key, tower in key_map.items():
        if events.get(key) == just:
            runtime["selected"] = tower

    mouse_events = bge.logic.mouse.events
    if mouse_events.get(bge.events.LEFTMOUSE) != just:
        return
    if runtime["state"]["durum"] != "OYUNDA":
        return
    mx, my = bge.logic.mouse.position
    hit = runtime["scene"].active_camera.getScreenRay(mx, my, 1000)
    if not hit:
        return
    target = hit[0] if isinstance(hit, (tuple, list)) else hit
    if target is None:
        return
    slot_no = target.get("yuva_no")
    if slot_no is None:
        return
    runtime["pending"].append({
        "tick": runtime["state"]["tick"],
        "yuva": int(slot_no),
        "tip": runtime["selected"],
        "no": len(runtime["pending"]) + 1,
    })


def guncelle(cont):
    """Her logic karede input alır; kural motorunu tam 10 Hz'de çağırır."""
    runtime = bge.logic.globalDict.get("tea_garden_runtime")
    if runtime is None:
        baslat(cont)
        runtime = bge.logic.globalDict["tea_garden_runtime"]
    _read_input(runtime)
    now = bge.logic.getRealTime()
    runtime["acc"] += max(0.0, now - runtime["last"])
    runtime["last"] = now
    while runtime["acc"] >= TICK_SECONDS and runtime["state"]["durum"] == "OYUNDA":
        runtime["acc"] -= TICK_SECONDS
        current = runtime["state"]["tick"]
        pending = [m for m in runtime["pending"] if m["tick"] == current]
        runtime["pending"] = [m for m in runtime["pending"] if m["tick"] > current]
        kurallar.tick_ilerlet(runtime["state"], pending)
        _sync(runtime)

    if runtime["state"]["durum"] != "OYUNDA" and runtime["finished_at"] is None:
        runtime["finished_at"] = now
        sonuc = kurallar._sonuc(runtime["state"], {
            "hamle": runtime["state"].get("hatali_hamleler", []),
            "dalga": runtime["state"].get("hatali_dalgalar", []),
        })
        base = bge.logic.expandPath("//")
        kurallar.sonuc_yaz(sonuc, os.path.join(base, "sonuc.json"))
        kurallar.log_yaz(runtime["state"]["olaylar"], os.path.join(base, "log.csv"))
