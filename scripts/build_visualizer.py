#!/usr/bin/env python3
"""Build and validate the One Playground (Surry Hills, Haymarket & The Bunker)
weekly timetable dataset for Mon Jan 11 - Sun Jan 17, 2027.
"""

import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

SANDBOX_OUTPUTS = Path(
    "/home/antigravity/.gemini/jetski/brain/58ccdb7d5d24c0d453448bcc5508029e/browser_sandbox/outputs"
)
PROJECT_DIR = Path("/home/antigravity/one-playground-timetable")
DATA_FILE = PROJECT_DIR / "data" / "timetable.json"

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

CATEGORIES = {
    "spin": {
        "id": "spin",
        "label": "Spin",
        "fullLabel": "Spin / Indoor Cycle",
        "emoji": "🚴",
        "color": "#f97316",
        "trainingGroup": "Cardio",
    },
    "strength": {
        "id": "strength",
        "label": "Strength",
        "fullLabel": "Strength & Lifting",
        "emoji": "🏋️",
        "color": "#ef4444",
        "trainingGroup": "Strength",
    },
    "hiit": {
        "id": "hiit",
        "label": "HIIT",
        "fullLabel": "HIIT & Conditioning",
        "emoji": "⚡",
        "color": "#eab308",
        "trainingGroup": "Cardio & Strength",
    },
    "reformer": {
        "id": "reformer",
        "label": "Reformer",
        "fullLabel": "Reformer Pilates",
        "emoji": "🤸",
        "color": "#a855f7",
        "trainingGroup": "Pilates & Mobility",
    },
    "mat_pilates": {
        "id": "mat_pilates",
        "label": "Mat Pilates",
        "fullLabel": "Mat Pilates & Sculpt",
        "emoji": "🪷",
        "color": "#ec4899",
        "trainingGroup": "Pilates & Mobility",
    },
    "yoga": {
        "id": "yoga",
        "label": "Yoga",
        "fullLabel": "Yoga",
        "emoji": "🧘",
        "color": "#10b981",
        "trainingGroup": "Mind & Mobility",
    },
    "wellness": {
        "id": "wellness",
        "label": "Wellness",
        "fullLabel": "Wellness, Breath & Sound",
        "emoji": "🌬️",
        "color": "#06b6d4",
        "trainingGroup": "Recovery",
    },
    "dance": {
        "id": "dance",
        "label": "Dance",
        "fullLabel": "Dance",
        "emoji": "💃",
        "color": "#3b82f6",
        "trainingGroup": "Cardio",
    },
}

CLASS_TO_CATEGORY = {
    # Spin / Indoor Cycle
    "Beatbox": "spin",
    "Squad": "spin",
    "The Zone": "spin",
    # Strength (Force & Build)
    "Lower Force": "strength",
    "Upper Force": "strength",
    "Total Force": "strength",
    "Lower Build": "strength",
    "Upper Build": "strength",
    "Total Build": "strength",
    # HIIT & Conditioning
    "Athletica": "hiit",
    "Hour of Power": "hiit",
    "OUTSIDE THE BOX": "hiit",
    "Pulse": "hiit",
    # Reformer Pilates
    "Reformer: Signature": "reformer",
    "Reformer: Sculpt": "reformer",
    "Reformer: Strong": "reformer",
    "Reformer: Athletic": "reformer",
    "Reformer: Jump Board (Lower Body)": "reformer",
    # Mat Pilates & Sculpt
    "Mat Pilates": "mat_pilates",
    "Hot Mat": "mat_pilates",
    "Power Pilates": "mat_pilates",
    "BodySculpt": "mat_pilates",
    "BodyBurn": "mat_pilates",
    # Yoga
    "Hot Yoga": "yoga",
    "Yoga: Empower": "yoga",
    "Yoga: Flowstate": "yoga",
    "Yoga: Origins": "yoga",
    "Yoga: Restore": "yoga",
    "Yoga: Yin & Calm": "yoga",
    # Wellness & Recovery
    "Ritual": "wellness",
    "Breathwork: Deep Calm (Evening)": "wellness",
    "Sound Bath": "wellness",
    # Dance
    "Dancehall": "dance",
    "Heels": "dance",
    "Commercial Dance Choreography": "dance",
}

STUDIO_META = {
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
}


def load_sandbox_json(filename: str):
    with open(SANDBOX_OUTPUTS / filename, "r", encoding="utf-8") as f:
        return json.load(f)["value"]


def clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def parse_start_time(raw: str):
    """Parse One Playground time format like '5.45AM', '6AM', '12PM', '12.15PM'."""
    s = raw.strip().upper().replace(":", ".")
    m = re.match(r"^(\d{1,2})(?:\.(\d{2}))?(AM|PM)$", s)
    if not m:
        raise ValueError(f"Unparseable start time: {raw!r}")
    hour = int(m.group(1))
    minute = int(m.group(2) or 0)
    meridiem = m.group(3)
    if meridiem == "AM":
        hour24 = 0 if hour == 12 else hour
    else:
        hour24 = 12 if hour == 12 else hour + 12
    total_mins = hour24 * 60 + minute
    return hour24, minute, total_mins


def format_24h(total_mins: int) -> str:
    return f"{total_mins // 60:02d}:{total_mins % 60:02d}"


def format_12h(total_mins: int) -> str:
    h24 = total_mins // 60
    m = total_mins % 60
    ampm = "AM" if h24 < 12 else "PM"
    h12 = h24 % 12
    if h12 == 0:
        h12 = 12
    return f"{h12}:{m:02d} {ampm}"


def parse_duration(raw: str) -> int:
    m = re.search(r"(\d+)", raw or "")
    if not m:
        raise ValueError(f"Unparseable duration: {raw!r}")
    return int(m.group(1))


def extract_expanded_desc(raw_blob: str, class_name: str) -> str:
    """Extract clean description text from expanded timetable row text."""
    lines = [ln.strip() for ln in (raw_blob or "").splitlines() if ln.strip()]
    # Find the repeated class name header after 'Book' or 'Full'
    start_idx = 0
    for i, ln in enumerate(lines):
        if ln in ("Book", "Full"):
            start_idx = i + 1
            break
    body = lines[start_idx:]
    if body and body[0].lower() == class_name.lower():
        body = body[1:]
    # Trim trailing whitespace / duplicates
    return clean_text(" ".join(body))


def build_descriptions():
    """Assemble clean descriptions for every timetable class from extracted files."""
    d58 = load_sandbox_json("step_58.json")
    d60 = load_sandbox_json("step_60.json")
    d62 = load_sandbox_json("step_62.json")
    d64 = load_sandbox_json("step_64.json")
    d68 = load_sandbox_json("step_68.json")
    d70 = load_sandbox_json("step_70.json")

    catalog = {}
    for blob in (d60, d62, d64):
        for k, v in blob.items():
            if isinstance(v, dict) and v.get("desc"):
                catalog[k] = clean_text(v["desc"])

    # Direct mapping for all 34 normalized class names
    desc = {
        "Athletica": catalog["Athletica"],
        "Beatbox": catalog["Beatbox"],
        "BodyBurn": catalog["BodyBurn"],
        "BodySculpt": clean_text(d58.get("metaDesc", "")),
        "Breathwork: Deep Calm (Evening)": extract_expanded_desc(
            d70["breathwork"], "Breathwork: Deep Calm (Evening)"
        ),
        "Commercial Dance Choreography": extract_expanded_desc(
            d70["commercialDance"], "Commercial Dance Choreography"
        ),
        "Dancehall": catalog["Dancehall"],
        "Heels": catalog["Heels"],
        "Hot Mat": extract_expanded_desc(d68["Hot Mat"], "Hot Mat"),
        "Hot Yoga": extract_expanded_desc(d68["Hot Yoga"], "Hot Yoga"),
        "Hour of Power": catalog["Hour Of Power"],
        "Lower Build": catalog["Lower Build"],
        "Lower Force": catalog["Lower Force"],
        "Mat Pilates": extract_expanded_desc(d68["Mat Pilates"], "Mat Pilates"),
        "OUTSIDE THE BOX": extract_expanded_desc(
            d68["OUTSIDE THE BOX"], "OUTSIDE THE BOX"
        ),
        "Power Pilates": catalog["Power Pilates"],
        "Pulse": catalog["Pulse"],
        "Reformer: Athletic": extract_expanded_desc(
            d68["Reformer: Athletic"], "Reformer: Athletic"
        ),
        "Reformer: Jump Board (Lower Body)": catalog["Jump Board"],
        "Reformer: Sculpt": catalog["Sculpt"],
        "Reformer: Signature": catalog["Signature"],
        "Reformer: Strong": catalog["Strong"],
        "Ritual": catalog["Ritual"],
        "Sound Bath": catalog["Sound Bath"],
        "Squad": catalog["Squad"],
        "The Zone": catalog["The Zone"],
        "Total Build": catalog["Total Build"],
        "Total Force": catalog["Total Force"],
        "Upper Build": catalog["Upper Build"],
        "Upper Force": catalog["Upper Force"],
        "Yoga: Empower": catalog["Yoga:Empower"],
        "Yoga: Flowstate": catalog["Yoga:Flowstate"],
        "Yoga: Origins": catalog["Yoga:Origins"],
        "Yoga: Restore": extract_expanded_desc(d68["Yoga: Restore"], "Yoga: Restore"),
        "Yoga: Yin & Calm": extract_expanded_desc(
            d68["Yoga: Yin & Calm"], "Yoga: Yin & Calm"
        ),
    }

    # Reformer: Strong had a key collision with Strength 'Strong' in d62 vs d64:
    # d64 is the Reformer one, which overwrote d62 cleanly, verify it mentions Reformer!
    if "Reformer" not in desc["Reformer: Strong"]:
        desc["Reformer: Strong"] = clean_text(d64["Strong"]["desc"])

    return desc


def build_series_lookup():
    s42 = load_sandbox_json("step_42.json")
    s46 = load_sandbox_json("step_46.json")
    s50 = load_sandbox_json("step_50.json")
    s52 = load_sandbox_json("step_52.json")["surryRemainingSeries"]

    lookup = {}
    for series, names in {**s42, **s46}.items():
        for name in names:
            norm_name = "The Zone" if name == "The Zone." else name
            lookup[("Haymarket", norm_name)] = series
    lookup[("Haymarket", "Upper Force")] = "S&C Series"

    for series, names in {**s50, **s52}.items():
        for name in names:
            lookup[("Surry Hills", name)] = series

    return lookup


def build_dataset():
    raw_rows = []
    for fn in ("step_32.json", "step_34.json", "step_36.json"):
        for r in load_sandbox_json(fn)["out"]:
            if "spans" in r:
                s = r["spans"]
                raw_rows.append(
                    {
                        "location": r["location"],
                        "date": r["date"],
                        "day": r["day"],
                        "ampm": r["ampm"],
                        "startTime": s[0],
                        "duration": s[1],
                        "name": s[2],
                        "instructor": s[3],
                        "studio": s[4],
                        "spots": s[6] if len(s) > 6 else "",
                    }
                )
            else:
                raw_rows.append(r)

    descriptions = build_descriptions()
    series_lookup = build_series_lookup()

    classes = []
    seen_ids = set()

    for idx, r in enumerate(raw_rows):
        location = clean_text(r["location"])
        raw_name = clean_text(r["name"])
        name = "The Zone" if raw_name == "The Zone." else raw_name
        studio = clean_text(r["studio"])
        instructor = clean_text(r["instructor"])
        day = clean_text(r["day"])
        date = clean_text(r["date"])
        ampm = clean_text(r["ampm"]).upper()
        spots = clean_text(r.get("spots", ""))

        _, _, start_mins = parse_start_time(r["startTime"])
        duration_mins = parse_duration(r["duration"])
        end_mins = start_mins + duration_mins

        cat_id = CLASS_TO_CATEGORY[name]
        cat = CATEGORIES[cat_id]
        series = series_lookup[(location, name)]
        studio_info = STUDIO_META[(location, studio)]

        slug = re.sub(r"[^a-z0-9]+", "-", f"{location}-{day}-{format_24h(start_mins)}-{studio}-{name}".lower()).strip("-")
        if slug in seen_ids:
            slug = f"{slug}-{idx}"
        seen_ids.add(slug)

        classes.append(
            {
                "id": slug,
                "location": location,
                "studio": studio,
                "studioShort": studio_info["short"],
                "studioBadge": studio_info["badge"],
                "address": studio_info["address"],
                "walkFromBunker": studio_info["walkFromBunker"],
                "day": day,
                "dayFull": DAY_FULL[day],
                "dayIndex": DAY_ORDER.index(day),
                "date": date,
                "ampm": ampm,
                "startTime": format_24h(start_mins),
                "startLabel": format_12h(start_mins),
                "startMinutes": start_mins,
                "durationMins": duration_mins,
                "endTime": format_24h(end_mins),
                "endLabel": format_12h(end_mins),
                "endMinutes": end_mins,
                "name": name,
                "category": cat_id,
                "categoryLabel": cat["label"],
                "categoryFullLabel": cat["fullLabel"],
                "emoji": cat["emoji"],
                "trainingGroup": cat["trainingGroup"],
                "series": series,
                "instructor": instructor,
                "spots": spots,
                "description": descriptions[name],
            }
        )

    # Sort deterministically by dayIndex, startMinutes, location, studio, name
    classes.sort(
        key=lambda c: (
            c["dayIndex"],
            c["startMinutes"],
            c["location"],
            c["studio"],
            c["name"],
        )
    )

    dataset = {
        "metadata": {
            "sourceUrl": "https://oneplayground.com.au/classes/timetable/",
            "catalogUrl": "https://oneplayground.com.au/classes/",
            "weekStart": "2027-01-11",
            "weekEnd": "2027-01-17",
            "weekLabel": "Mon 11 Jan – Sun 17 Jan 2027 (Regular Weekly Timetable)",
            "extractedAt": "2026-12-27T07:12:00Z",
            "locationsChecked": ["Surry Hills", "Haymarket", "Bunker"],
            "totalClasses": len(classes),
            "notes": {
                "Bunker": "The Bunker (69–81 Foveaux St, Surry Hills) currently lists 0 scheduled group classes on One Playground's timetable. Nearby Surry Hills studios (Battleground on Elizabeth St, Urban Oasis on Holt St, and 16 Cooper St) are all 3–4 mins walk away and included under Surry Hills.",
                "Sunday": "Verified across four Sundays (Dec 27, Jan 10, Jan 17, Jan 24): One Playground currently lists 0 group classes on Sundays at Surry Hills and Haymarket.",
            },
        },
        "categories": list(CATEGORIES.values()),
        "studios": [
            {
                "location": loc,
                "studio": st,
                **meta,
            }
            for (loc, st), meta in STUDIO_META.items()
        ],
        "classes": classes,
    }

    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(dataset, f, indent=2, ensure_ascii=False)

    return dataset


def validate_dataset(dataset: dict) -> bool:
    classes = dataset["classes"]
    errors = []

    if len(classes) != 342:
        errors.append(f"Expected 342 classes, got {len(classes)}")

    seen_keys = set()
    for c in classes:
        key = (c["location"], c["studio"], c["date"], c["startTime"], c["name"], c["instructor"])
        if key in seen_keys:
            errors.append(f"Duplicate class entry: {key}")
        seen_keys.add(key)

        if not (300 <= c["startMinutes"] <= 1320):
            errors.append(f"Start time out of bounds: {c['id']} ({c['startTime']})")
        if not (15 <= c["durationMins"] <= 120):
            errors.append(f"Duration out of bounds: {c['id']} ({c['durationMins']})")
        if c["ampm"] == "AM" and c["startMinutes"] >= 720:
            errors.append(f"AM mismatch: {c['id']} ({c['startTime']})")
        if c["ampm"] == "PM" and c["startMinutes"] < 720:
            errors.append(f"PM mismatch: {c['id']} ({c['startTime']})")
        for field in ("name", "category", "emoji", "series", "studio", "instructor", "description"):
            if not c.get(field):
                errors.append(f"Missing {field} on {c['id']}")

    # Check Mon-Sat AM & PM coverage for Surry Hills & Haymarket
    by_loc_day_ampm = Counter((c["location"], c["day"], c["ampm"]) for c in classes)
    for loc in ("Surry Hills", "Haymarket"):
        for day in ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat"):
            for ampm in ("AM", "PM"):
                if by_loc_day_ampm[(loc, day, ampm)] == 0:
                    errors.append(f"Zero classes for {loc} {day} {ampm}")

    print("=== VALIDATION SUMMARY ===")
    print(f"Total classes: {len(classes)}")
    print("By location:", dict(Counter(c["location"] for c in classes)))
    print("By category:")
    for cat in dataset["categories"]:
        cnt = sum(1 for c in classes if c["category"] == cat["id"])
        names = sorted(set(c["name"] for c in classes if c["category"] == cat["id"]))
        print(f"  {cat['emoji']} {cat['label']:12s}: {cnt:3d} sessions | {', '.join(names)}")
    print("By day:")
    for day in DAY_ORDER:
        sh = sum(1 for c in classes if c["day"] == day and c["location"] == "Surry Hills")
        hm = sum(1 for c in classes if c["day"] == day and c["location"] == "Haymarket")
        print(f"  {day}: Total {sh + hm:2d} (Surry Hills: {sh:2d}, Haymarket: {hm:2d})")

    if errors:
        print("\nVALIDATION ERRORS:")
        for e in errors:
            print("  -", e)
        return False
    print("\nALL VALIDATION CHECKS PASSED!")
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--validate", action="store_true", help="Validate generated JSON dataset")
    args = parser.parse_args()

    dataset = build_dataset()
    print(f"Wrote {DATA_FILE} ({len(dataset['classes'])} classes)")
    if args.validate:
        ok = validate_dataset(dataset)
        sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
