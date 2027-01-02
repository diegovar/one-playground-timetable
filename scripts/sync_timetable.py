#!/usr/bin/env python3
"""Sync live 4-week timetable from One Playground's public Strapi API.

Uses only Python stdlib so GitHub Actions runs cleanly with zero extra installs.
Fetches Surry Hills (101), Bunker (102), and Haymarket (105), normalizes and
categorizes every active session with emojis, writes data/timetable.json and
data/compact_payload.json, and injects RAW_DATA into index.html.
"""

import json
import re
import sys
import urllib.request
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

API_URL = "https://cms.oneplayground.com.au/api/timetable/get-sessions-by-center-and-date"
SYDNEY_TZ = ZoneInfo("Australia/Sydney")

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
TIMETABLE_FILE = DATA_DIR / "timetable.json"
COMPACT_FILE = DATA_DIR / "compact_payload.json"
INDEX_FILE = ROOT / "index.html"

CENTERS = [
    (101, "Surry Hills"),
    (102, "Bunker"),
    (105, "Haymarket"),
]

WEEKS_TO_FETCH = 4
DAY_ORDER = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
DAY_FULL = {
    "Mon": "Monday",
    "Tue": "Tuesday",
    "Wed": "Wednesday",
    "Thu": "Thursday",
    "Fri": "Friday",
    "Sat": "Saturday",
    "Sun": "Sunday",
}

CATEGORIES = [
    {
        "id": "spin",
        "label": "Spin",
        "fullLabel": "Spin / Indoor Cycle",
        "emoji": "🚴",
        "color": "#f97316",
        "trainingGroup": "Cardio",
    },
    {
        "id": "strength",
        "label": "Strength",
        "fullLabel": "Strength & Lifting",
        "emoji": "🏋️",
        "color": "#ef4444",
        "trainingGroup": "Strength",
    },
    {
        "id": "hiit",
        "label": "HIIT",
        "fullLabel": "HIIT & Conditioning",
        "emoji": "⚡",
        "color": "#eab308",
        "trainingGroup": "Cardio & Strength",
    },
    {
        "id": "reformer",
        "label": "Reformer",
        "fullLabel": "Reformer Pilates",
        "emoji": "🤸",
        "color": "#a855f7",
        "trainingGroup": "Pilates & Mobility",
    },
    {
        "id": "mat_pilates",
        "label": "Mat Pilates",
        "fullLabel": "Mat Pilates & Sculpt",
        "emoji": "🪷",
        "color": "#ec4899",
        "trainingGroup": "Pilates & Mobility",
    },
    {
        "id": "yoga",
        "label": "Yoga",
        "fullLabel": "Yoga",
        "emoji": "🧘",
        "color": "#10b981",
        "trainingGroup": "Mind & Mobility",
    },
    {
        "id": "wellness",
        "label": "Wellness",
        "fullLabel": "Wellness, Breath & Sound",
        "emoji": "🌬️",
        "color": "#06b6d4",
        "trainingGroup": "Recovery",
    },
    {
        "id": "dance",
        "label": "Dance",
        "fullLabel": "Dance",
        "emoji": "💃",
        "color": "#3b82f6",
        "trainingGroup": "Cardio",
    },
    {
        "id": "run",
        "label": "Run",
        "fullLabel": "Run / Outdoor",
        "emoji": "🏃",
        "color": "#14b8a6",
        "trainingGroup": "Cardio",
    },
]

EXACT_CATEGORY = {
    # Spin / Indoor Cycle
    "Beatbox": "spin",
    "Blackout": "spin",
    "Squad": "spin",
    "Surge": "spin",
    "The Zone": "spin",
    # Strength
    "Lower Force": "strength",
    "Upper Force": "strength",
    "Total Force": "strength",
    "Lower Build": "strength",
    "Upper Build": "strength",
    "Total Build": "strength",
    "Strong": "strength",
    "Badass": "strength",
    "Gun Show": "strength",
    "Pump'd": "strength",
    # HIIT & Conditioning
    "Athletica": "hiit",
    "Hour of Power": "hiit",
    "Hour Of Power": "hiit",
    "OUTSIDE THE BOX": "hiit",
    "Pulse": "hiit",
    "Unity": "hiit",
    "Limitless": "hiit",
    # Reformer Pilates
    "Reformer: Signature": "reformer",
    "Reformer: Sculpt": "reformer",
    "Reformer: Strong": "reformer",
    "Reformer: Athletic": "reformer",
    "Reformer: Jump Board (Lower Body)": "reformer",
    "Reformer: Tempo": "reformer",
    "Reformer: Origins": "reformer",
    # Mat Pilates & Sculpt
    "Mat Pilates": "mat_pilates",
    "Hot Mat": "mat_pilates",
    "Power Pilates": "mat_pilates",
    "BodySculpt": "mat_pilates",
    "BodyBurn": "mat_pilates",
    "BodyBlast": "mat_pilates",
    "Barre Signature": "mat_pilates",
    "Barre HIIT": "mat_pilates",
    "Mobility": "mat_pilates",
    "Rise": "mat_pilates",
    # Yoga
    "Hot Yoga": "yoga",
    "Yoga: Empower": "yoga",
    "Yoga: Flowstate": "yoga",
    "Yoga: Origins": "yoga",
    "Yoga: Restore": "yoga",
    "Yoga: Yin & Calm": "yoga",
    # Wellness
    "Ritual": "wellness",
    "Breathwork: Deep Calm (Evening)": "wellness",
    "Breathwork: Deep Calm": "wellness",
    "Breathwork: Dynamic Release": "wellness",
    "Sound Bath": "wellness",
    "Meditation Soundscape": "wellness",
    # Dance
    "Dancehall": "dance",
    "Heels": "dance",
    "Burlesque": "dance",
    "Hip Hop": "dance",
    "Fiesta": "dance",
    "Reggaeton": "dance",
    "Commercial Dance Choreography": "dance",
    # Run
    "One Run Darling Harbour": "run",
    "One Run": "run",
    "Sub60": "run",
    "DoubleDown": "run",
    "RacePace": "run",
    "Heartbreak": "run",
}

KNOWN_STUDIOS = {
    ("Surry Hills", "Battleground"): {
        "short": "Battleground (Elizabeth St)",
        "badge": "SH · Battleground",
        "address": "429 Elizabeth St, Surry Hills",
        "walkFromBunker": "~3 min walk from The Bunker",
    },
    ("Surry Hills", "Reformer (16 Cooper St)"): {
        "short": "Reformer (16 Cooper St)",
        "badge": "SH · Cooper St",
        "address": "16 Cooper St, Surry Hills",
        "walkFromBunker": "~4 min walk from The Bunker",
    },
    ("Surry Hills", "Reformer 1 (Urban Oasis)"): {
        "short": "Reformer 1 (Urban Oasis)",
        "badge": "SH · Urban Oasis",
        "address": "Urban Oasis, Holt St, Surry Hills",
        "walkFromBunker": "~3 min walk from The Bunker",
    },
    ("Surry Hills", "Reformer 2 (Main Gym)"): {
        "short": "Reformer 2 (Main Gym)",
        "badge": "SH · Main Gym",
        "address": "429 Elizabeth St, Surry Hills",
        "walkFromBunker": "~3 min walk from The Bunker",
    },
    ("Surry Hills", "Space (Urban Oasis)"): {
        "short": "Space (Urban Oasis)",
        "badge": "SH · Urban Oasis",
        "address": "Urban Oasis, Holt St, Surry Hills",
        "walkFromBunker": "~3 min walk from The Bunker",
    },
    ("Surry Hills", "Off-site"): {
        "short": "Off-site (Outdoor)",
        "badge": "SH · Off-site",
        "address": "Surry Hills Outdoor Meetup",
        "walkFromBunker": "Surry Hills area",
    },
    ("Haymarket", "Force"): {
        "short": "Force Studio",
        "badge": "HM · Force",
        "address": "Level 1, 815 George St, Haymarket",
        "walkFromBunker": "~12 min walk / 1 light-rail stop from Surry Hills",
    },
    ("Haymarket", "Pulse"): {
        "short": "Pulse Studio",
        "badge": "HM · Pulse",
        "address": "Level 1, 815 George St, Haymarket",
        "walkFromBunker": "~12 min walk / 1 light-rail stop from Surry Hills",
    },
    ("Haymarket", "Surge"): {
        "short": "Surge Cycle Studio",
        "badge": "HM · Surge (Spin)",
        "address": "Level 1, 815 George St, Haymarket",
        "walkFromBunker": "~12 min walk / 1 light-rail stop from Surry Hills",
    },
    ("Haymarket", "Reformer"): {
        "short": "Reformer Studio",
        "badge": "HM · Reformer",
        "address": "Level 1, 815 George St, Haymarket",
        "walkFromBunker": "~12 min walk / 1 light-rail stop from Surry Hills",
    },
    ("Haymarket", "Motion"): {
        "short": "Motion Studio",
        "badge": "HM · Motion",
        "address": "Level 1, 815 George St, Haymarket",
        "walkFromBunker": "~12 min walk / 1 light-rail stop from Surry Hills",
    },
    ("Haymarket", "Off-Site"): {
        "short": "Off-Site (Outdoor)",
        "badge": "HM · Off-Site",
        "address": "Haymarket / Darling Harbour Meetup",
        "walkFromBunker": "Outdoor meetup point",
    },
}


def clean_text(text: str) -> str:
    if not text:
        return ""
    text = text.replace("\u2028", " ").replace("\u2029", " ")
    return re.sub(r"\s+", " ", text).strip()


def normalize_class_name(raw: str) -> str:
    name = clean_text(raw)
    if name.endswith(".") and name[:-1] in EXACT_CATEGORY:
        return name[:-1]
    if name == "The Zone.":
        return "The Zone"
    return name


def classify(name: str, series: str) -> str:
    if name in EXACT_CATEGORY:
        return EXACT_CATEGORY[name]
    low = f"{name} {series}".lower()
    if "spin" in low or "cycle" in low or "ride" in low:
        return "spin"
    if "reformer" in low:
        return "reformer"
    if "yoga" in low:
        return "yoga"
    if "dance" in low or "heels" in low or "hip hop" in low or "burlesque" in low:
        return "dance"
    if "one run" in low or "run" in low:
        return "run"
    if "breath" in low or "sound" in low or "meditat" in low or "harmony" in low or "ritual" in low:
        return "wellness"
    if "pilates" in low or "mat" in low or "barre" in low or "sculpt" in low:
        return "mat_pilates"
    if "force" in low or "build" in low or "strength" in low:
        return "strength"
    return "hiit"


def studio_info(location: str, studio: str) -> dict:
    key = (location, studio)
    if key in KNOWN_STUDIOS:
        return {"location": location, "studio": studio, **KNOWN_STUDIOS[key]}
    loc_code = "SH" if location == "Surry Hills" else ("HM" if location == "Haymarket" else "BK")
    default_addr = (
        "429 Elizabeth St, Surry Hills"
        if location == "Surry Hills"
        else ("Level 1, 815 George St, Haymarket" if location == "Haymarket" else "69–81 Foveaux St, Surry Hills")
    )
    return {
        "location": location,
        "studio": studio,
        "short": studio,
        "badge": f"{loc_code} · {studio}",
        "address": default_addr,
        "walkFromBunker": "~3–4 min walk from The Bunker" if location == "Surry Hills" else "Haymarket",
    }


def fetch_sessions(center_id: int, from_date: str, to_date: str) -> list:
    body = json.dumps({
        "center_id": center_id,
        "from_date": from_date,
        "to_date": to_date,
    }).encode("utf-8")
    req = urllib.request.Request(
        API_URL,
        data=body,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "one-playground-timetable-sync/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    return payload.get("sessions", [])


def compute_date_window(today_sydney: date):
    # On Sat/Sun, start from upcoming Monday so all 4 weeks are full upcoming weeks.
    if today_sydney.weekday() >= 5:
        start_monday = today_sydney + timedelta(days=(7 - today_sydney.weekday()))
    else:
        start_monday = today_sydney - timedelta(days=today_sydney.weekday())
    end_exclusive = start_monday + timedelta(days=7 * WEEKS_TO_FETCH)
    return start_monday, end_exclusive


def main():
    now_sydney = datetime.now(SYDNEY_TZ)
    start_monday, end_exclusive = compute_date_window(now_sydney.date())
    from_str = start_monday.isoformat()
    to_str = end_exclusive.isoformat()

    weeks = []
    for w in range(WEEKS_TO_FETCH):
        ws = start_monday + timedelta(days=7 * w)
        we = ws + timedelta(days=6)
        weeks.append({
            "index": w,
            "start": ws.isoformat(),
            "end": we.isoformat(),
            "label": f"{ws.strftime('%-d %b')} – {we.strftime('%-d %b %Y')}",
            "shortLabel": f"{ws.strftime('%-d %b')}–{we.strftime('%-d %b')}",
        })

    print(f"Fetching {WEEKS_TO_FETCH} weeks: {from_str} -> {to_str} (exclusive)")

    all_raw = []
    counts_by_center = {}
    for cid, cname in CENTERS:
        sessions = fetch_sessions(cid, from_str, to_str)
        active = [s for s in sessions if (s.get("booking_state") or "ACTIVE") == "ACTIVE"]
        counts_by_center[cname] = len(active)
        print(f"  {cname} ({cid}): {len(active)} active sessions")
        for s in active:
            all_raw.append((cname, s))

    if len(all_raw) == 0:
        print("ERROR: API returned 0 sessions across all centers; aborting update.", file=sys.stderr)
        sys.exit(1)

    cat_map = {c["id"]: c for c in CATEGORIES}
    studios_seen = {}
    class_meta = {}
    instructors_set = set()
    normalized = []

    for location, s in all_raw:
        start_dt = datetime.strptime(s["booking_start_datetime"], "%Y-%m-%d %H:%M:%S")
        stop_dt = datetime.strptime(s["booking_stop_datetime"], "%Y-%m-%d %H:%M:%S")
        dur_mins = int((stop_dt - start_dt).total_seconds() // 60)
        if dur_mins <= 0 or dur_mins > 240:
            dur_mins = 45

        day_str = start_dt.date().isoformat()
        day_idx = start_dt.weekday()
        week_idx = (start_dt.date() - start_monday).days // 7
        if not (0 <= week_idx < WEEKS_TO_FETCH):
            continue

        studio_name = clean_text(s.get("resource_name") or "Main Studio")
        s_key = (location, studio_name)
        if s_key not in studios_seen:
            studios_seen[s_key] = studio_info(location, studio_name)

        name = normalize_class_name(s.get("activity_name") or s.get("booking_name") or "Class")
        series = clean_text(s.get("activity_group_name") or "General")
        desc = clean_text(s.get("booking_description") or "")
        cat_id = classify(name, series)
        instructor = clean_text(s.get("instructors") or "TBA")
        instructors_set.add(instructor)

        if name not in class_meta:
            class_meta[name] = {
                "cat": cat_id,
                "series": series,
                "desc": desc,
            }
        elif len(desc) > len(class_meta[name]["desc"]):
            class_meta[name]["desc"] = desc

        rem = s.get("remaining_spots")
        cap = s.get("class_capacity")
        if rem is not None and rem <= 0:
            spots = "Full"
        elif rem is not None and cap:
            spots = f"{rem}/{cap} left"
        elif rem is not None:
            spots = f"{rem} left"
        else:
            spots = ""

        start_mins = start_dt.hour * 60 + start_dt.minute
        normalized.append({
            "weekIdx": week_idx,
            "weekStart": weeks[week_idx]["start"],
            "dayIdx": day_idx,
            "day": DAY_ORDER[day_idx],
            "dayFull": DAY_FULL[DAY_ORDER[day_idx]],
            "date": day_str,
            "startTime": start_dt.strftime("%H:%M"),
            "startMinutes": start_mins,
            "durationMins": dur_mins,
            "endTime": stop_dt.strftime("%H:%M"),
            "endMinutes": start_mins + dur_mins,
            "location": location,
            "studio": studio_name,
            "name": name,
            "category": cat_id,
            "series": series,
            "instructor": instructor,
            "spots": spots,
            "remainingSpots": rem,
            "capacity": cap,
            "bookingId": s.get("booking_id", ""),
        })

    normalized.sort(
        key=lambda c: (c["weekIdx"], c["dayIdx"], c["startMinutes"], c["location"], c["studio"], c["name"])
    )

    # Sort studios: Surry Hills first, then Haymarket, then Bunker
    loc_rank = {"Surry Hills": 0, "Haymarket": 1, "Bunker": 2}
    studios_list = sorted(
        studios_seen.values(),
        key=lambda st: (loc_rank.get(st["location"], 9), st["studio"]),
    )
    studio_idx_map = {(st["location"], st["studio"]): i for i, st in enumerate(studios_list)}

    class_names = sorted(class_meta.keys())
    class_idx_map = {n: i for i, n in enumerate(class_names)}

    instructors = sorted(instructors_set)
    inst_idx_map = {n: i for i, n in enumerate(instructors)}

    # Keep only categories that have at least 1 class OR are core
    used_cats = {class_meta[n]["cat"] for n in class_names}
    categories_out = [c for c in CATEGORIES if c["id"] in used_cats]

    # Compact slot tuple: [weekIdx, dayIdx, startMinutes, durationMins, studioIdx, classIdx, instIdx, spots]
    slots = [
        [
            c["weekIdx"],
            c["dayIdx"],
            c["startMinutes"],
            c["durationMins"],
            studio_idx_map[(c["location"], c["studio"])],
            class_idx_map[c["name"]],
            inst_idx_map[c["instructor"]],
            c["spots"],
        ]
        for c in normalized
    ]

    metadata = {
        "sourceUrl": "https://oneplayground.com.au/classes/timetable/",
        "apiUrl": API_URL,
        "weeksCount": WEEKS_TO_FETCH,
        "rangeStart": weeks[0]["start"],
        "rangeEnd": weeks[-1]["end"],
        "syncedAt": now_sydney.strftime("%Y-%m-%d %H:%M %Z"),
        "syncedAtIso": now_sydney.isoformat(),
        "locationsChecked": [cname for _, cname in CENTERS],
        "countsByLocation": counts_by_center,
        "totalClasses": len(normalized),
        "notes": {
            "Bunker": "The Bunker (69–81 Foveaux St, Surry Hills) currently lists 0 scheduled group classes on One Playground's timetable. Nearby Surry Hills studios are ~3–4 mins walk away and included under Surry Hills.",
        },
    }

    compact = {
        "meta": metadata,
        "weeks": weeks,
        "categories": categories_out,
        "studios": studios_list,
        "classNames": class_names,
        "classMeta": [class_meta[n] for n in class_names],
        "instructors": instructors,
        "slots": slots,
    }

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(TIMETABLE_FILE, "w", encoding="utf-8") as f:
        json.dump(
            {"metadata": metadata, "weeks": weeks, "categories": categories_out, "studios": studios_list, "classes": normalized},
            f,
            indent=2,
            ensure_ascii=False,
        )

    compact_json = json.dumps(compact, separators=(",", ":"), ensure_ascii=False)
    with open(COMPACT_FILE, "w", encoding="utf-8") as f:
        f.write(compact_json)

    # Inject RAW_DATA into index.html
    html = INDEX_FILE.read_text(encoding="utf-8")
    pattern = r"const RAW_DATA = \{.*?\};(?=\s*\n)"
    replacement = f"const RAW_DATA = {compact_json};"
    new_html, n_subs = re.subn(pattern, lambda _: replacement, html, count=1, flags=re.DOTALL)
    if n_subs != 1:
        print(f"ERROR: Expected 1 RAW_DATA replacement in index.html, got {n_subs}", file=sys.stderr)
        sys.exit(1)
    INDEX_FILE.write_text(new_html, encoding="utf-8")

    print(f"\nSynced {len(normalized)} sessions across {WEEKS_TO_FETCH} weeks ({len(compact_json):,} bytes compact payload)")
    for w in weeks:
        wc = sum(1 for c in normalized if c["weekIdx"] == w["index"])
        print(f"  Week {w['index'] + 1} ({w['label']}): {wc} sessions")
    print("By category:")
    cat_counts = Counter(c["category"] for c in normalized)
    for cat in categories_out:
        print(f"  {cat['emoji']} {cat['label']:12s}: {cat_counts[cat['id']]:4d}")


if __name__ == "__main__":
    main()
