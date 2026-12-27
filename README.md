# One Playground & The Bunker — Weekly Class Timetable Visualizer

An interactive, self-contained weekly timetable visualization and routine planner for **One Playground** (**Surry Hills** & **Haymarket**) and **The Bunker**.

## What's Inside

- **`index.html`**: Standalone single-file web app with all 342 validated weekly sessions embedded (Mon 11 Jan – Sun 17 Jan 2027), featuring:
  - 8 emoji-tagged categories (`🚴 Spin`, `🏋️ Strength`, `⚡ HIIT`, `🤸 Reformer`, `🪷 Mat Pilates`, `🧘 Yoga`, `🌬️ Wellness`, `💃 Dance`)
  - **Weekly Grid**, **Day Timeline** (studio swimlanes), and **Class Matrix & Density Heatmap** views
  - Location, studio, time-of-day, category, and search filters
  - **My Weekly Plan** builder saved in `localStorage` with overlap/transfer warnings and recurring `.ics` calendar export
- **`data/timetable.json`**: Normalized, validated dataset with full descriptions, studios, instructors, and series mappings.
- **`scripts/build_visualizer.py`**: Python normalization and validation script.

## Notes

- **The Bunker (69–81 Foveaux St, Surry Hills)**: Currently lists 0 scheduled group classes on One Playground's timetable; nearby Surry Hills studios (`Battleground`, `Urban Oasis`, `16 Cooper St`) are ~3–4 min walk away and listed under **Surry Hills**.
- **Sundays**: Verified across 4 separate Sundays — One Playground currently lists 0 group classes on Sundays at Surry Hills and Haymarket.
