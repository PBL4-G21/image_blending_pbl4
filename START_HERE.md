# START HERE – PBL4 G2 two-projector blending

**The task in one sentence:** make two overlapping projectors look like one seamless screen. The strip where they overlap is lit twice, so it's too bright; each projector gets a mask that fades its image out across that strip, so together they add up to normal brightness.

**Our screen:** 2 projectors, 1280 × 800 each, lenses 0.85 m apart, each image 1.20 m wide → they overlap by **0.35 m = 373 pixels**.

---

## 1. Folder map

```
pbl4_blending/
├── START_HERE.md          ← you are here
├── README.md              ← all commands and details
├── config.json            ← room numbers (overlap 373 px, gamma 2.2)
├── main.py                ← the program (BlendingApp)
├── blending/              ← the classes (see class diagram)
├── tests/                 ← 13 automatic tests
├── images/
│   └── source/
│       └── panorama_lake.jpg      ← the demo picture (whole screen, 2187 × 800)
├── ready_to_show/         ← ALREADY MADE, ready for class
│   ├── left/              ← copy to / open on the LEFT laptop
│   │   ├── left_0_pattern.png     ruler for checking the overlap
│   │   ├── left_1_original.png    left half, NOT blended (shows the problem)
│   │   └── left_2_blended.png     left half, blended (the solution)
│   ├── right/             ← copy to / open on the RIGHT laptop
│   │   ├── right_0_pattern.png
│   │   ├── right_1_original.png
│   │   └── right_2_blended.png
│   ├── masks/             ← the two fade masks (for slides / report)
│   └── preview/           ← simulated whole screen: before and after
├── media/
│   └── sample_video.mp4   ← extra: video test
└── Doxyfile               ← Doxygen settings (Docs team)
```

The numbers 0 → 1 → 2 are the order to show them in class.

---

## 2. Before class (each MacBook, once, ~10 min)

```bash
cd pbl4_blending
pip3 install opencv-python numpy pytest
python3 -m pytest -q tests          # must say: 13 passed
```

If the tests fail, tell Member 1 before class.

---

## 3. In class with the 2 projectors

**Who:** Member 3 runs the LEFT laptop, Member 4 runs the RIGHT laptop, Member 1 watches the screen and decides. Someone takes **photos of the screen at every step** (needed for the report and slides).

Connect each projector to its MacBook as an **extended display** (System Settings → Displays → not mirrored). `--offset-x 1440` means "open the window on the projector, to the right of a 1440-pixel-wide laptop screen". Change it to your laptop's screen width if needed.

| Step | LEFT laptop (Member 3) | RIGHT laptop (Member 4) | What to look for on the screen | Photo? |
| --- | --- | --- | --- | --- |
| **0. Align** | `python3 main.py show --side left --what pattern --offset-x 1440` | `python3 main.py show --side right --what pattern --offset-x 1440` | Red ruler (left) and blue ruler (right) overlap. Move the projectors until both images are at the **same height**, then read where the blue image starts on the red ruler: should be about **370**. | ✔ |
| **1. Problem** | `python3 main.py show --side left --what original --offset-x 1440` | `python3 main.py show --side right --what original --offset-x 1440` | The picture fits together, but there's a **bright vertical band** in the middle. | ✔ before |
| **2. Solution** | `python3 main.py show --side left --what blended --offset-x 1440` | `python3 main.py show --side right --what blended --offset-x 1440` | The band should be **gone**: one seamless picture. | ✔ after |

Press **any key** to close a picture before the next step.

**No time to type commands?** Just open the PNG files from `ready_to_show/left/` or `ready_to_show/right/` in Preview and go full screen on the projector (View → Enter Full Screen). The `main.py show` command is better because it has no window borders.

---

## 4. If step 2 isn't perfect

| What you see | Cause | Fix |
| --- | --- | --- |
| Still a **brighter** band | Real overlap is bigger than 373 px, or gamma too low | Tune (below) |
| A **darker** band | Real overlap is smaller than 373 px | Tune (below) |
| Picture **doubled / ghosting** in the middle | Projectors not aligned (height or angle) | Re-do step 0, move the projectors |
| Band **only at top or bottom** | One projector is tilted | Level the projectors |

**Tune live** (both laptops, same values):
```bash
python3 main.py tune --side left --image images/source/panorama_lake.jpg --offset-x 1440
```
Move **overlap px** until the band disappears, then **gamma x10** (try 18–24). Press **S** to save. Write the two numbers down, type the same numbers into `config.json` on the other laptop, then rebuild:
```bash
python3 main.py prepare --image images/source/panorama_lake.jpg
```
This overwrites `ready_to_show/` with the new images. Repeat steps 1–2.

Write the final overlap and gamma in **Management → 03_Wiki → room_measurements.md**.

---

## 5. Who does what with this code

| Member | Role | Your task with this package |
| --- | --- | --- |
| 1 | Technical Lead / PL | Run the tests; lead the class session (section 3); decide if the result is good |
| 2 | UML Designer | Use `pbl4_UML_pack.zip` to draw the class, activity and deployment diagrams |
| 3 | Testing & Experiments | LEFT laptop in class; photos; measure the projector → screen distance |
| 4 | Blending & Alignment | RIGHT laptop in class; put this folder on GitHub; tuning if needed |
| 5 | Docs Lead / Doxygen | `doxygen Doxyfile` → `docs/html/index.html`; use `ready_to_show/preview` and `masks` in slides |
| 6 | Code Commenter | Check every class and method has a clear `@brief`; improve wording |
| 7 | Overview & Setup Writer | Turn sections 2–4 of this file into the setup and results chapters |
| 8–10 | PM team | Log the class session in Management (History, Weekly Review, photos) |

---

## 6. Extra (only after steps 0–2 work)

- **Video:** `python3 main.py play --side left --video media/sample_video.mp4 --offset-x 1440 --start-at 14:30:00` (same time on the right laptop). Watch the white bar cross the middle without a visible seam.
- **Geometry mode:** `python3 main.py prepare --image images/source/panorama_lake.jpg --geometry` computes the overlap with ray tracing instead of the measured value (good for explaining the maths).
