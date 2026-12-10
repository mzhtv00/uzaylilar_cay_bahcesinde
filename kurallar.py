from __future__ import annotations
import csv
import json
import math
import sys
from copy import deepcopy
from pathlib import Path
from typing import Any, Iterable


MAX_TICK = 2000

def _json_oku(yol: str | Path) -> Any:
    with open(yol, "r", encoding="utf-8-sig") as f:
        return json.load(f)

def seviye_oku(yol: str | Path) -> dict:
    data = _json_oku(yol)
    if not isinstance(data, dict):
        raise ValueError("seviye dosyasının kökü sözlük olmalı")
    return data

def ayarlari_oku(yol: str | Path) -> dict:
    data = _json_oku(yol)
    if not isinstance(data, dict):
        raise ValueError("ayarlar dosyasının kökü sözlük olmalı")
    return data

def _tam_sayi(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)

def _nokta(value: Any) -> tuple[float, float]:
    if isinstance(value, dict):
        if "konum" in value:
            return _nokta(value["konum"])
        if "x" in value and "y" in value:
            return float(value["x"]), float(value["y"])
    if isinstance(value, (list, tuple)) and len(value) >= 2:
        return float(value[0]), float(value[1])
    raise ValueError("geçersiz nokta")

def _yol_noktalari(seviye: dict) -> list[tuple[float, float]]:
    raw = seviye.get("yol", [])
    if isinstance(raw, dict):
        raw = raw.get("noktalar", raw.get("koordinatlar", raw.get("points", [])))
    if not isinstance(raw, (list, tuple)):
        raise ValueError("yol nokta listesi olmalı")
    points = [_nokta(p) for p in raw]
    if len(points) < 2:
        raise ValueError("yol en az iki nokta içermeli")
    return points

def _yuva_kayitlari(seviye: dict) -> list[dict]:
    raw = seviye.get("yuvalar", [])
    if isinstance(raw, dict):
        result = []
        for no, value in raw.items():
            if isinstance(value, dict):
                rec = dict(value)
                rec.setdefault("no", int(no))
            else:
                x, y = _nokta(value)
                rec = {"no": int(no), "x": x, "y": y}
            result.append(rec)
        raw = result
    if not isinstance(raw, (list, tuple)):
        raise ValueError("yuvalar liste veya sözlük olmalı")
    result = []
    for i, item in enumerate(raw, 1):
        if isinstance(item, dict):
            rec = dict(item)
            rec.setdefault("no", i)
            x, y = _nokta(rec)
        else:
            x, y = _nokta(item)
            rec = {"no": i, "x": x, "y": y}
        rec["x"], rec["y"] = x, y
        result.append(rec)
    return result

def _ayar_grubu(ayarlar: dict, anahtarlar: Iterable[str]) -> dict:
    for key in anahtarlar:
        value = ayarlar.get(key)
        if isinstance(value, dict):
            return value
    return {}

def _uzayli_ayarlari(ayarlar: dict) -> dict:
    # Örnek paket ve deneme seviyeleri anahtarı "dusmanlar" olarak verir.
    found = _ayar_grubu(
        ayarlar,
        ("uzaylilar", "uzayli", "uzaylılar", "uzaylı", "dusmanlar", "dusman"),
    )
    if found:
        return found
    for value in ayarlar.values():
        if (
            isinstance(value, dict)
            and value
            and all(isinstance(item, dict) and ("can" in item or "hiz" in item) for item in value.values())
        ):
            return value
    return {}

def _kule_ayarlari(ayarlar: dict) -> dict:
    return _ayar_grubu(ayarlar, ("kuleler", "kule", "savunmalar"))

def _sayisal_alan(record: dict, names: tuple[str, ...], default: float = 0) -> float:
    for name in names:
        if name in record:
            try:
                return float(record[name])
            except (TypeError, ValueError):
                return default
    return default

def dalgalari_oku(yol: str | Path, ayarlar: dict) -> tuple[list[dict], list[list[Any]]]:
    data = _json_oku(yol)
    if isinstance(data, dict):
        data = data.get("dalgalar", data.get("dalga", []))
    if not isinstance(data, list):
        return [], [[1, "gecersiz kayit"]]
    valid: list[dict] = []
    errors: list[list[Any]] = []
    alien_types = _uzayli_ayarlari(ayarlar)
    required = ("tick", "tip", "adet", "aralik")
    for no, item in enumerate(data, 1):
        if not isinstance(item, dict) or any(k not in item for k in required):
            errors.append([no, "eksik alan"])
            continue
        if not isinstance(item["tip"], str) or item["tip"] not in alien_types:
            errors.append([no, "bilinmeyen tip"])
            continue
        tick, count, interval = item["tick"], item["adet"], item["aralik"]
        if not all(_tam_sayi(v) for v in (tick, count, interval)) or tick < 0 or count < 1 or interval < 1:
            errors.append([no, "gecersiz sayi"])
            continue
        valid.append({"tick": tick, "tip": item["tip"], "adet": count, "aralik": interval})
    return valid, errors

def hamleleri_oku(yol: str | Path, seviye: dict, ayarlar: dict) -> tuple[list[dict], list[list[Any]]]:
    path = Path(yol)
    if not path.exists():
        return [], [[1, "dosya bulunamadi"]]
    slots = {rec["no"] for rec in _yuva_kayitlari(seviye)}
    tower_types = set(_kule_ayarlari(ayarlar))
    moves: list[dict] = []
    errors: list[list[Any]] = []
    previous_valid_tick: int | None = None
    with path.open("r", encoding="utf-8-sig") as f:
        for no, raw in enumerate(f, 1):
            line = raw.strip()
            if not line:
                continue
            parts = line.split()
            if len(parts) >= 2 and parts[1] != "KUR":
                errors.append([no, "bilinmeyen komut"])
                continue
            if len(parts) < 4:
                errors.append([no, "eksik parametre"])
                continue
            if len(parts) > 4:
                errors.append([no, "fazla parametre"])
                continue
            tick_text, command, slot_text, tower = parts
            if command != "KUR":
                errors.append([no, "bilinmeyen komut"])
                continue
            try:
                if not tick_text.lstrip("+-").isdigit() or not slot_text.lstrip("+-").isdigit():
                    raise ValueError
                tick, slot = int(tick_text), int(slot_text)
            except ValueError:
                errors.append([no, "gecersiz sayi"])
                continue
            if tick < 0 or slot < 0:
                errors.append([no, "gecersiz sayi"])
                continue
            if tower not in tower_types:
                errors.append([no, "bilinmeyen kule"])
                continue
            if slot not in slots:
                errors.append([no, "gecersiz yuva"])
                continue
            if previous_valid_tick is not None and tick < previous_valid_tick:
                errors.append([no, "sira hatasi"])
                continue
            moves.append({"tick": tick, "yuva": slot, "tip": tower, "no": no})
            previous_valid_tick = tick
    return moves, errors

def yeni_oyun(seviye: dict, ayarlar: dict, dalgalar: list[dict]) -> dict:
    points = _yol_noktalari(seviye)
    slots = _yuva_kayitlari(seviye)
    wave_records = dalgalar[0] if isinstance(dalgalar, tuple) else dalgalar
    alien_config = deepcopy(_uzayli_ayarlari(ayarlar))
    tower_config = deepcopy(_kule_ayarlari(ayarlar))
    spawn_schedule: dict[int, list[str]] = {}
    for wave in wave_records or []:
        for n in range(wave["adet"]):
            at_tick = wave["tick"] + n * wave["aralik"]
            spawn_schedule.setdefault(at_tick, []).append(wave["tip"])
    return {
        "tick": 0,
        "para": _sayisal_alan(seviye, ("para", "baslangic_parasi"), 0),
        "cay": _sayisal_alan(seviye, ("cay", "çay", "cay_bardagi"), 0),
        "durum": "OYUNDA",
        "yol": points,
        "yol_uzunlugu": sum(math.dist(a, b) for a, b in zip(points, points[1:])),
        "yuvalar": {rec["no"]: {"no": rec["no"], "x": rec["x"], "y": rec["y"]} for rec in slots},
        "ayarlar": {"uzaylilar": alien_config, "kuleler": tower_config},
        "dalgalar": deepcopy(wave_records or []),
        "dogum_plani": spawn_schedule,
        "uzaylilar": [],
        "kuleler": {},
        "sonraki_uzayli_id": 1,
        "oldurulen": {name: 0 for name in alien_config},
        "basarisiz_hamleler": 0,
        "hatali_hamleler": [],
        "hatali_dalgalar": [],
        "islenen_tick": -1,
        "olaylar": [],
    }

def kule_kur(durum: dict, yuva_no: int, tip: str) -> str:
    if yuva_no not in durum["yuvalar"]:
        return "GECERSIZ_YUVA"
    if yuva_no in durum["kuleler"]:
        return "YUVA_DOLU"
    config = durum["ayarlar"]["kuleler"].get(tip)
    if config is None:
        return "BILINMEYEN_KULE"
    cost = _sayisal_alan(config, ("maliyet", "fiyat"), 0)
    if durum["para"] < cost:
        return "PARA_YETERSIZ"
    durum["para"] -= cost
    durum["kuleler"][yuva_no] = {"tip": tip, "son_atis_tick": None}
    return "KURULDU"

def konum_hesapla(yol: list, ilerleme: float) -> tuple[float, float]:
    points = [_nokta(p) for p in yol]
    if len(points) < 2:
        raise ValueError("yol en az iki nokta içermeli")
    distance = max(0.0, float(ilerleme))
    for a, b in zip(points, points[1:]):
        length = math.dist(a, b)
        if length == 0:
            continue
        if distance <= length:
            ratio = distance / length
            return a[0] + (b[0] - a[0]) * ratio, a[1] + (b[1] - a[1]) * ratio
        distance -= length
    return points[-1]

def _alien_position(alien: dict, durum: dict) -> tuple[float, float]:
    return konum_hesapla(durum["yol"], alien["ilerleme"])

def hedef_sec(durum: dict, yuva_no: int) -> dict | None:
    tower = durum["kuleler"].get(yuva_no)
    slot = durum["yuvalar"].get(yuva_no)
    if not tower or not slot:
        return None
    config = durum["ayarlar"]["kuleler"].get(tower["tip"], {})
    range_ = _sayisal_alan(config, ("menzil",), 0)
    eligible = []
    for alien in durum["uzaylilar"]:
        if alien.get("can", 0) <= 0 or alien.get("ulasti"):
            continue
        pos = _alien_position(alien, durum)
        if math.dist((slot["x"], slot["y"]), pos) <= range_ + 1e-9:
            eligible.append(alien)
    return max(eligible, key=lambda a: (a["ilerleme"], -a["id"])) if eligible else None

def hasar_hesapla(kule_ayari: dict, uzayli: dict, ayarlar: dict) -> int:
    damage = _sayisal_alan(kule_ayari, ("hasar",), 0)
    armor = uzayli.get("zirh")
    if armor is None:
        alien_config = _uzayli_ayarlari(ayarlar).get(uzayli.get("tip"), {})
        armor = _sayisal_alan(alien_config, ("zirh",), 0)
    return max(1, int(damage - float(armor or 0)))

def _olay(durum: dict, olay: str, detay: str = "") -> None:
    durum["olaylar"].append({"tick": durum["tick"], "olay": olay, "detay": detay})

def _uygula_hamle(durum: dict, move: dict) -> None:
    result = kule_kur(durum, move["yuva"], move["tip"])
    if result == "KURULDU":
        _olay(durum, "KURULDU", f"yuva={move['yuva']};tip={move['tip']}")
    elif result == "YUVA_DOLU":
        durum["basarisiz_hamleler"] += 1
        _olay(durum, "YUVA_DOLU", f"yuva={move['yuva']}")
    elif result == "PARA_YETERSIZ":
        durum["basarisiz_hamleler"] += 1
        _olay(durum, "PARA_YETERSIZ", f"yuva={move['yuva']};tip={move['tip']}")
    else:
        durum["basarisiz_hamleler"] += 1
        _olay(durum, result, f"yuva={move['yuva']};tip={move['tip']}")

def _dogurt(durum: dict) -> None:
    for alien_type in durum["dogum_plani"].get(durum["tick"], []):
        config = deepcopy(durum["ayarlar"]["uzaylilar"][alien_type])
        alien_id = durum["sonraki_uzayli_id"]
        durum["sonraki_uzayli_id"] += 1
        alien = {
            "id": alien_id,
            "tip": alien_type,
            "can": _sayisal_alan(config, ("can",), 1),
            "zirh": _sayisal_alan(config, ("zirh",), 0),
            "hiz": _sayisal_alan(config, ("hiz",), 0),
            "odul": _sayisal_alan(config, ("odul",), 0),
            "ilerleme": 0.0,
            "yavaslatma_kalan": 0,
            "ulasti": False,
        }
        durum["uzaylilar"].append(alien)
        _olay(durum, "DOGDU", f"id={alien_id};tip={alien_type}")

def _hareket_et(durum: dict) -> None:
    for alien in durum["uzaylilar"]:
        if alien["can"] <= 0:
            continue
        speed = float(alien["hiz"])
        if alien["yavaslatma_kalan"] > 0:
            speed *= 0.5
            alien["yavaslatma_kalan"] -= 1
        alien["ilerleme"] += speed
        if alien["ilerleme"] >= durum["yol_uzunlugu"]:
            alien["ilerleme"] = durum["yol_uzunlugu"]
            alien["ulasti"] = True

def _ates_et(durum: dict) -> None:
    for slot_no in sorted(durum["kuleler"]):
        tower = durum["kuleler"][slot_no]
        config = durum["ayarlar"]["kuleler"][tower["tip"]]
        wait = int(_sayisal_alan(config, ("bekleme", "bekleme_tick"), 1))
        last = tower["son_atis_tick"]
        if last is not None and durum["tick"] - last < wait:
            continue
        target = hedef_sec(durum, slot_no)
        if target is None:
            continue
        hits = [target]
        area = _sayisal_alan(config, ("alan",), 0)
        if area > 0:
            target_pos = _alien_position(target, durum)
            hits = [
                a for a in durum["uzaylilar"]
                if a["can"] > 0 and not a["ulasti"]
                and math.dist(_alien_position(a, durum), target_pos) <= area + 1e-9
            ]
        for alien in hits:
            dealt = hasar_hesapla(config, alien, durum["ayarlar"])
            alien["can"] -= dealt
            _olay(durum, "ATES", f"yuva={slot_no};hedef={alien['id']};hasar={dealt}")
            slow_duration = int(_sayisal_alan(config, ("yavaslatma", "yavaslatma_suresi"), 0))
            if slow_duration > 0 and alien["can"] > 0:
                alien["yavaslatma_kalan"] = max(alien["yavaslatma_kalan"], slow_duration)
        tower["son_atis_tick"] = durum["tick"]

def _oluleri_kaldir(durum: dict) -> None:
    survivors = []
    for alien in durum["uzaylilar"]:
        if alien["can"] <= 0:
            durum["para"] += alien["odul"]
            durum["oldurulen"].setdefault(alien["tip"], 0)
            durum["oldurulen"][alien["tip"]] += 1
            _olay(durum, "OLDU", f"id={alien['id']};tip={alien['tip']};odul={alien['odul']}")
        else:
            survivors.append(alien)
    durum["uzaylilar"] = survivors

def _semavere_ulasani_kaldir(durum: dict) -> None:
    survivors = []
    for alien in durum["uzaylilar"]:
        if alien["ulasti"]:
            durum["cay"] = max(0, durum["cay"] - 1)
            _olay(durum, "ULASTI", f"id={alien['id']};cay={durum['cay']}")
        else:
            survivors.append(alien)
    durum["uzaylilar"] = survivors

def _oyun_bitti_mi(durum: dict) -> bool:
    if durum["cay"] <= 0:
        durum["durum"] = "KAYBETTI"
    elif not durum["uzaylilar"] and not any(t >= durum["tick"] + 1 for t in durum["dogum_plani"]):
        durum["durum"] = "KAZANDI"
    elif durum["tick"] == MAX_TICK - 1:
        durum["durum"] = "SURE_DOLDU"
    if durum["durum"] != "OYUNDA":
        _olay(durum, durum["durum"])
        return True
    return False

def tick_ilerlet(durum: dict, hamleler: list[dict]) -> list[dict]:
    if durum.get("durum") != "OYUNDA":
        return []
    before = len(durum["olaylar"])
    tick = durum["tick"]
    for move in hamleler or []:
        if not isinstance(move, dict):
            continue
        if move.get("tick", tick) == tick:
            _uygula_hamle(durum, move)
    _dogurt(durum)
    _hareket_et(durum)
    _ates_et(durum)
    _oluleri_kaldir(durum)
    _semavere_ulasani_kaldir(durum)
    durum["islenen_tick"] = tick
    _oyun_bitti_mi(durum)
    durum["tick"] = tick + 1
    return deepcopy(durum["olaylar"][before:])

def _json_sayi(value: float) -> int | float:
    number = round(float(value), 2)
    if number == int(number):
        return int(number)
    return number


def _sonuc(durum: dict, hatalar: dict | None) -> dict:
    hata = hatalar or {}
    killed = {name: int(durum["oldurulen"].get(name, 0)) for name in durum["ayarlar"]["uzaylilar"]}
    towers = {str(slot): data["tip"] for slot, data in sorted(durum["kuleler"].items())}
    return {
        "durum": durum["durum"],
        "tick": durum["islenen_tick"],
        "para": _json_sayi(durum["para"]),
        "cay": _json_sayi(durum["cay"]),
        "oldurulen": killed,
        "kurulan_kuleler": towers,
        "basarisiz_hamleler": int(durum["basarisiz_hamleler"]),
        "hatali_hamleler": deepcopy(hata.get("hamle", durum.get("hatali_hamleler", []))),
        "hatali_dalgalar": deepcopy(hata.get("dalga", durum.get("hatali_dalgalar", []))),
    }

def oyunu_oynat(seviye: dict, ayarlar: dict, dalgalar: list, hamleler: list,
                 hatalar: dict | None) -> tuple[dict, list[dict]]:
    durum = yeni_oyun(seviye, ayarlar, dalgalar)
    error_data = hatalar or {}
    moves = sorted((hamleler or []), key=lambda x: (x.get("tick", 0), x.get("no", 0)))
    durum["hatali_hamleler"] = deepcopy(error_data.get("hamle", []))
    durum["hatali_dalgalar"] = deepcopy(error_data.get("dalga", []))
    while durum["durum"] == "OYUNDA" and durum["tick"] < MAX_TICK:
        tick_ilerlet(durum, moves)
    if durum["durum"] == "OYUNDA":
        durum["durum"] = "SURE_DOLDU"
    return _sonuc(durum, error_data), deepcopy(durum["olaylar"])

def sonuc_yaz(sonuc: dict, yol: str | Path) -> None:
    with open(yol, "w", encoding="utf-8", newline="\n") as f:
        json.dump(sonuc, f, ensure_ascii=False, indent=2)
        f.write("\n")

def log_yaz(log: list[dict], yol: str | Path) -> None:
    with open(yol, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=("tick", "olay", "detay"))
        writer.writeheader()
        for row in log:
            writer.writerow({
                "tick": row.get("tick", ""),
                "olay": row.get("olay", ""),
                "detay": row.get("detay", ""),
            })

def _cli(argv: list[str]) -> int:
    if len(argv) < 2:
        print("Kullanım: python kurallar.py <veri_klasoru> [sonuc.json] [log.csv]")
        return 2
    folder = Path(argv[1])
    result_path = Path(argv[2]) if len(argv) > 2 else Path("sonuc.json")
    log_path = Path(argv[3]) if len(argv) > 3 else result_path.with_name("log.csv")
    try:
        level = seviye_oku(folder / "seviye.json")
        settings = ayarlari_oku(folder / "ayarlar.json")
        waves, wave_errors = dalgalari_oku(folder / "dalgalar.json", settings)
        moves, move_errors = hamleleri_oku(folder / "hamleler.txt", level, settings)
        result, log = oyunu_oynat(
            level,
            settings,
            waves,
            moves,
            {"hamle": move_errors, "dalga": wave_errors},
        )
        result_path.parent.mkdir(parents=True, exist_ok=True)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        sonuc_yaz(result, result_path)
        log_yaz(log, log_path)
    except (OSError, ValueError, json.JSONDecodeError, KeyError, TypeError) as exc:
        print(f"Proje dosyası okunamadı: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print(f"Yazıldı: {result_path} ve {log_path}")
    return 0

if __name__ == "__main__":
    raise SystemExit(_cli(sys.argv))