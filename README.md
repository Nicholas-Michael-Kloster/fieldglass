<p align="center">
  <img src="https://img.shields.io/badge/python-3.10%2B%20pure%20local-53A4C2?style=flat-square&labelColor=0E1012" alt="Python 3.10+ local">
  <img src="https://img.shields.io/badge/tests-182%20passed-E9E3D3?style=flat-square&labelColor=0E1012" alt="182 tests passed">
  <img src="https://img.shields.io/badge/archive-31%20specimens%20%2B%20R1--R4-53A4C2?style=flat-square&labelColor=0E1012" alt="31 specimens + R1-R4">
  <img src="https://img.shields.io/badge/license-MIT-2E6E86?style=flat-square&labelColor=0E1012" alt="MIT License">
</p>

# Fieldglass

**Phone-to-telemetry & specimen field instrument** - turn any real-world phone video or botanical drawing into crisp 4K focus-selected plates, perspective-deskewed archival prints, scalable vector SVGs, 2x4 Unicode Braille specimens, real-time **Kloster $A_{\tau}(p_t)$** telemetry videos, **Causal Chiasm** filtration tomography, and a zero-cloud USB showcase.

> **Live Interactive Showcase (GitHub Pages):** **[https://nicholas-michael-kloster.github.io/fieldglass/](https://nicholas-michael-kloster.github.io/fieldglass/)**
> **Step-by-Step Guide ("How It Works & Do It Yourself"):** **[HOW_IT_WORKS.md](HOW_IT_WORKS.md)**
> **Observatory Expansion Presentation (R1-R4):** **[Fieldglass_Observatory_Expansion.pptx](Fieldglass_Observatory_Expansion.pptx)** (`docs/Fieldglass_Observatory_Expansion.pptx`)

## Architecture & Dataflow

```text
4K Phone Video / Botanical Drawing / Specimen Image
  |
  +-- plate.py / deskew.py ---> Sharpest Laplacian 4K plate + homography deskew + shadow removal
  +-- svg_braille.py ---------> Scalable vector SVG broadside + 2x4 Unicode Braille specimen
  +-- metrics.py / overlay.py -> Kloster A_tau(p_t), H_1, H_2, M_4^(1/4), Causal Chiasm tomography
  |
  +---> showcase.py ----------> Loopback HTTP 206 Byte-Range workbench (:8776) & USB ADB push
  +---> observatory_r1..r4 ---> R1-R4 deterministic simulators, 25 dossiers, Hospital Win7, 16-slide .pptx
```

---

## Core Measurement

Fieldglass instruments real visual streams with Nicholas Michael Kloster's strict superlevel-set accessible volume:

$$A_{\tau}(p) = \left|\{x \in X : p(x) > \tau\}\right| = \sum_{x \in X} \mathbf{1}[p(x) > \tau]$$

coupled with Shannon entropy $H_1(p)$, collision / Rényi entropy $H_2(p) = -\log_2 \sum p_i^2$, quartic purity $M_4^{1/4}(p) = (\sum p_i^4)^{1/4}$, temporal momentum $M_{\tau,t} = A_{\tau,t} - A_{\tau,t-1}$, **Causal Chiasm** decussation across past/future cones, and **Persistent Filtration Tomography** $F(t, \tau) = A_{\tau}(p_t)$.

---

## Inaugural Research Specimen: *Flowers for Zoe* (Fig. 30 · *Spiranthes elata*)

Recorded in 4K 60fps on a Google Pixel 7 while flipping through Oakes Ames & Donovan Stewart Correll's *Orchids of Guatemala and Belize* (plates by G. W. Dillon & Blanche Ames), then processed end-to-end locally with zero cloud tokens (`$0.00`):

| Live $A_{\tau}(p_t)$ Telemetry Overlay | GEM Causal Chiasm & Filtration Tomography |
|---|---|
| ![Telemetry Overlay](docs/video/overlay_frame_fig40_preview.png) | ![Causal Chiasm](docs/chiasm/flowers_for_zoe_chiasm.png) |

| Fig. 30 *Spiranthes elata* - Framed Vector SVG | Fig. 30 *Spiranthes elata* - 2×4 Unicode Braille |
|---|---|
| ![Fig 30 SVG](docs/assets/fig30_spiranthes_elata_svg_preview.png) | ![Fig 30 Braille](docs/assets/fig30_spiranthes_elata_braille_preview.png) |

## Specimen #2: 13-Min Field Notebook, *Birds on a Wire* & Fig. 57 *Stelis leucopogon* (Blanche Ames)

A full 13.09-minute capture (`197` episodes, 16× smooth telemetry reel) pairing Nicholas Kloster's original handwritten poem & pen sketch (*"Birds on a Wire"*, isolated cleanly via red-channel optical contrast!) with Blanche Ames's **Fig. 57 *Stelis leucopogon*** (p. 177):

| Fig. 57 *Stelis leucopogon* (Blanche Ames) - SVG | Original *Birds on a Wire* Notebook Sketch - Indigo SVG |
|---|---|
| ![Fig 57 SVG](docs/specimen2/assets/fig57_stelis_leucopogon_svg_preview.png) | ![Birds on a Wire SVG](docs/specimen2/assets/nick_birds_on_a_wire_svg_preview.png) |

| 13-Minute 16× Telemetry Reel | 197-Episode Causal Chiasm & Tomography |
|---|---|
| ![Specimen 2 Telemetry](docs/specimen2/video/specimen2_overlay_poster.png) | ![Specimen 2 Chiasm](docs/specimen2/chiasm/specimen2_chiasm.png) |

## Specimen #3: Linda Hall Library (Kansas City, MO) - Science Stacks & Affinity Chromatography

A 4K 60fps walkthrough of the **Linda Hall Library of Science, Engineering & Technology** stacks (with original stereo audio) paired with on-site monograph captures (*Magnetic Fabric*, *Separation of Plasma Proteins* Fig. 1 MK-521 affinity column elution curves, and the autumn arboretum window):

| Live Stacks Telemetry (`H₁ = 7.70 bits` across book spines) | Fig. 1 MK-521 Affinity Chromatography - Vector SVG |
|---|---|
| ![Linda Hall Telemetry](docs/specimen3/video/specimen3_linda_hall_poster.png) | ![Linda Hall Fig 1 SVG](docs/specimen3/assets/linda_hall_fig1_chromatography_svg_preview.png) |

| Fig. 1 Chromatography - 76-Col Braille | Linda Hall Library 20-Episode Causal Chiasm |
|---|---|
| ![Linda Hall Fig 1 Braille](docs/specimen3/assets/linda_hall_fig1_chromatography_braille_preview.png) | ![Linda Hall Chiasm](docs/specimen3/chiasm/specimen3_linda_hall_chiasm.png) |

## Full Live Archive (31 Specimens on GitHub Pages)

Open **[https://nicholas-michael-kloster.github.io/fieldglass/](https://nicholas-michael-kloster.github.io/fieldglass/)** to browse all **31 published specimens**, including live Kloster $A_\tau(p_t)$ telemetry videos, vector SVGs, 2×4 Braille broadsides, and SHA-256 sealed Causal Chiasm reports:

- **[#31 · *"Beautiful With a Capital B"* (Original Generative Triptych: Mughal Girih, Violet Poplar Snow &amp; Starship 6-DOF Catch)](https://nicholas-michael-kloster.github.io/fieldglass/#specimen-31)** - 100% original pure-math &amp; physics 3-chapter film (`18.0 s`, 24fps + original 44.1 kHz additive-synthesis stereo score, `36` episodes, `Past 4 → Future 3`, `EI = 1.3369 bits`, `^_^`) with three museum vector broadsides + 72-column Braille (*Mughal 10-Fold Girih Rosette*, *Violet Meadow in Drifting Poplar Snow*, *Starship 3-Raptor Flip &amp; Mechazilla Catch*) and 6 high-res plates.
- **[#30 · *"Let's Create Something Magical"* (Zoe / Zooey 4K Studio Intro &amp; Rainbow Sparkle Impulse Study - Milestone 30th)](https://nicholas-michael-kloster.github.io/fieldglass/#specimen-30)** - 4K 24fps animated studio welcome (`5.0 s`, 1.0× full original audio: *"Hi! I'm Zoe! Let's create something magical!"*, `24` episodes, `Past 4 → Future 4`, `EI = 0.0220 bits`, `Mean A_0.04 = 111.83`, `^_^`) with royal-violet *Rainbow Sparkle Constellation Swirl* &amp; warm-sepia *Studio Greeting* edge-field SVGs + 72-column Braille + 6-plate 4K storyboard.
- **[#29 · *"A Deal With Bach &amp; My Birds"* (Signed Blind-Typed First-Draft Anthology)](https://nicholas-michael-kloster.github.io/fieldglass/#specimen-29)** - 12m 38s hand-signed typewritten anthology (`130` episodes, `Past 3 → Future 3`, `EI = 0.0826 bits`, `^_^`) featuring *"A poem a forest a woman / city on fire"*, Tom Waits homage *"It is raining some where / the piano plays backwards"*, *"an afair with rain"*, and signed *"A Deal with death, about a play. With Bach in background."* (Savio &amp; Greevo) &amp; *"my birds / Silence is perfect."* SVGs + Braille.
- **[#28 · *"Blue Poems &amp; Dear Saba"* (Dec 27 – Feb 4 Unlined White Poetry Folio)](https://nicholas-michael-kloster.github.io/fieldglass/#specimen-28)** - 7m 05s unlined white folio (`71` episodes, `Past 3 → Future 5`, `EI = 0.2794 bits`, `^_^`) opening with *"This Is the Subconscious"*, *"Dear Saba"* (Umberto Saba, Futurism &amp; Surrealism), *"Like Some French Film"*, signed *"Feb 4"*, and Red-channel Prussian-indigo *"Night Building City / Blue Poems"* &amp; *"Self-Proclaimed Pilgrimage"* SVGs + Braille.
- **[#27 · *"Copper Wire &amp; The Sage"* (Sept 2 – Oct 3 Unlined Cream Pocket Notebook)](https://nicholas-michael-kloster.github.io/fieldglass/#specimen-27)** - 6m 55s unlined cream pocket folio (`69` episodes, `Past 3 → Future 3`, `EI = 0.2938 bits`, `^_^`) with *"Copper Wire Boy &amp; Girl"*, *"Johnny Cash (at an abandoned cafe near Mexico)"*, signed *"Forbidden Fruit"*, and zero-ruled *"The Dog Is a True Sage"* (Kansas rain, Bilingual Sun) &amp; *"An Orchestra of Chaotic Sounds"* SVGs + Braille.
- **[#26 · *"Midnight Moon"* (July 2012 – Sept 2013 Multi-Ink Pocket Notebooks)](https://nicholas-michael-kloster.github.io/fieldglass/#specimen-26)** - 11m 20s multi-ink pocket folio (`112` episodes, `Past 5 → Future 5`, `^_^`) spanning pencil, black, blue &amp; crimson ink, signed *"Midnight Moon, Do You Ever Write Poems of Me?"* &amp; *"A Thornless Rose in My Mouth"* (`7-9-12`) SVGs + Braille.
- **[#25 · *"Neruda and I"* (Dec 2012 – Oct 2013 Year-Long Journal - Milestone 25th)](https://nicholas-michael-kloster.github.io/fieldglass/#specimen-25)** - 17m 44s cover-to-cover ruled journal (`177` episodes, `Past 3 → Future 2`, `^_^`) bookended by signed *"The Coffee Pot Is Up / Neruda and I"* (`12/28/12 · 2:56 AM`) &amp; *"Dressed in the Night / Lightning Bugs &amp; Rose Garden"* (`Oct 29`) SVGs + Braille.
- **[#24 · *"NICHOLAS KLOSTER"* Loose-Leaf Manuscript - *"Destiny"*, *"Find Your Muse"* &amp; *"Chopin, Satie"*](https://nicholas-michael-kloster.github.io/fieldglass/#specimen-24)** - 4m 05s typewritten-title unlined white folio (`62` episodes, `Past 6 → Future 5`, `^_^`) with Thumbs the cat inspecting the live Antigravity terminal, upright-rotated *"Chopin plays, Satie"* leaf, and signed *"Destiny Is Like a Woman"* &amp; *"Find Your Muse / Roses in November"* SVGs + Braille.
- **[#23 · *Yellow Folder* - *"Fairy Tales &amp; Stories of Hope"* &amp; *"Sovio"* (`1840`)](https://nicholas-michael-kloster.github.io/fieldglass/#specimen-23)** - 2m 39s unlined &amp; typewritten poetry folio (`55` episodes, `Past 3 → Future 3`, `^_^`), signed *"Fairy Tales and Stories of Hope"* &amp; typewritten *"The 500 Year Old Tree"* (`Sovio · 6-25-1840`) SVGs + Braille.
- **[#22 · *"Network Poetry"* - 1974 DEC *Minicomputer Networks* × *The Beetle*](https://nicholas-michael-kloster.github.io/fieldglass/#specimen-22)** - 10m 42s fusion of Edward V. Stelmach's 1974 DEC monograph, Nick's Scarab Beetle calligram, *"Computers Are Jellyfish"* / *"Host Processor: Zoe"* commentary &amp; Dr. Helen's page flip (`114` episodes, `Past 3 → Future 6`, `EI = 0.1189 bits`), DEC Fig. 11 &amp; Fig. 6 SVGs + Braille.
- **[#21 · *"Everything Is Singular"* Pt. II (Aug–Nov 2013 · Blue vs. Black Ink)](https://nicholas-michael-kloster.github.io/fieldglass/#specimen-21)** - 7m 42s back half of the yellow-cover folio (`77` episodes, `Past 4 → Future 5`, `^_^`) with Dr. Helen, Thumbs the cat, DJ Holt's back-cover ink drawing, Red-channel Prussian-indigo *"I Am an Atom, You Are the Molecule"* & sepia *"Not Shakespeare's, But Tom Waits"* SVGs + Braille.
- **[#20 · *"Everything Is Singular"* (July–Aug 2013 Yellow-Cover Folio)](https://nicholas-michael-kloster.github.io/fieldglass/#specimen-20)** - 9m 33s notebook filmed live to Erik Satie's *Gnossiennes* (`98` episodes, `Past 5 → Future 5`, `^_^`), signed *"Beauty Is Singular"* (7/25/13) & *"Traveling Solitude Monastery"* SVGs + Braille.
- **[#19 · *"Statues and Insomnia"* (Sept 2012 Illustrated Folio)](https://nicholas-michael-kloster.github.io/fieldglass/#specimen-19)** - 9m 07s folio (`94` episodes), original fine-line surrealist drawing & poem *"Half Sketched Statue"* + *"Pride Can't Be Bought / 24/7 Cafes"* SVGs & Braille.
- **[#18 · *Kraft-Paper Poetry Manuscript* (Oct 29 – Nov 29)](https://nicholas-michael-kloster.github.io/fieldglass/#specimen-18)** - 21m 06s cover-to-cover kraft-paper folio (`225` episodes), signed *"I Layed Out in a Field"* & *"Tonight I Write Saddest Lines"* (Neruda & Rimbaud) sepia SVGs + Braille.
- **[#17 · *"The American"* - 2012 Poetry Notebook & Studio Reading w/ Dr. Helen](https://nicholas-michael-kloster.github.io/fieldglass/#specimen-17)** - 17m 44s studio reading MP3 + 18× telemetry reel + Red-channel Prussian-indigo SVGs (*"Will My Poems Last Forever"* & *"Big Tree, Just Be."*).
- **[#16 · *The Poetry Briefcase* - 25 Notebooks & ~10,000 Poems for Zoe](https://nicholas-michael-kloster.github.io/fieldglass/#specimen-16)** - Full 2m 24s real-time voice walkthrough of 25 poetry notebooks & a vintage Smith-Corona briefcase (ages 15–21), Scarab Beetle Calligram SVG & *"poem will last forever."* signed holograph SVG (`Peak A_0.04 = 111.65`).
- **[#15 · *The Star-Spangled Banner* Impulse Study](https://nicholas-michael-kloster.github.io/fieldglass/#specimen-15)** - Full 1.0× brass-band audio synced to 50+ rapid-fire American iconography slides + Obverse &amp; Reverse Great Seal SVGs.
- **[#14 · December Poetry Manuscript](https://nicholas-michael-kloster.github.io/fieldglass/#specimen-14)** - Red-channel Prussian-indigo broadsides (*"The Yellow House"*, *"Hands"*, *"Scribbling Immortality"*).
- **[#13 · Ernst Haeckel: *Kunstformen der Natur*](https://nicholas-michael-kloster.github.io/fieldglass/#specimen-13)** - Tafel 1 *Phaeodaria* & hexagonal honeycomb lattices + full 17m 54s studio dialogue.
- **[#12 · Dr. Helen Ruth Horkan (FLAGSHIP)](https://nicholas-michael-kloster.github.io/fieldglass/#specimen-12)** - Full 19m 44s live biology lecture on pluripotent stem cells, meiosis, apoptosis, and chromatin + inverted-chalk jellyfish SVG.
- **[#11 · *ASCE Guide to Post-Earthquake Investigation of Lifelines*](https://nicholas-michael-kloster.github.io/fieldglass/#specimen-11)** - Unified 3-part critical infrastructure & SCADA monograph (Fig. 16.1 Liquid Fuel System, Fig. 11.69 Sign Trusses, HV CVTs, EOC).
- **[#10 · Live Studio Screencast](https://nicholas-michael-kloster.github.io/fieldglass/#specimen-10)** - Meta-telemetry capture of Fieldglass building itself alongside a live studio webcam mirror.
- **[#9 · *Let There Be Light* (FLAGSHIP)](https://nicholas-michael-kloster.github.io/fieldglass/#specimen-9)** - Full 15m 04s stereo voice session with Nick & Dr. Helen (*Nematostella vectensis*, 500 Gy radiation resistance, Ancient Irish Ogham *"DOCTOR"* & Thomas Moore Irish Harp SVGs).
- **[#4–#8](https://nicholas-michael-kloster.github.io/fieldglass/#specimen-8)** - *Festschrift Zoller* (Kull hex wheel), Merzkirch *Flow Visualization* (Linda Hall Ex Libris & Fig. 2.48 Ablation Cone), *U.S. Constitution* (privacy-scrubbed), *Mechanical Characterization* ($\text{BaTiO}_3$), and *Laminar-Turbulent Transition* → *Hewett Cottrell Watson* (Darwin, Hooker & 1870 Azores Map).

---

## Observatory Expansion (R1–R4)

In addition to the 31 research specimens above, Fieldglass includes four deterministic educational & engineering expansion tracks (R1–R4), each instrumented with Kloster $A_\tau(p)$, vector SVGs, 2×4 Unicode Braille, and SHA-256 sealed Causal Chiasm reports (`executed=False`, `sentience_claimed=False`, `tokens_used=0`):

- **R1 · Educational Simulators & Observatory Workbench** (`src/fieldglass/observatory_r1.py`, `examples/build_r1_observatory.py`):
  - **MS-DOS 6.22 & 8086 Real-Mode Simulator** (`docs/msdos/`): 16-bit 8086 registers, A20 address calculator, 640 KB Conventional + 384 KB UMA + 64 KB HMA memory layout, 1.44 MB FAT12 geometry, and `COMMAND.COM` shell (`12` episodes, `Past 4 → Future 6`, `EI = 0.2447 bits`).
  - **6-DOF Flight Dynamics & Telemetry HUD** (`docs/flight-sim/`): ISA air density $\rho(h)$, stall-bounded aerodynamics, bank-to-turn integrator, and six-pack cockpit gauges (`16` episodes, `Past 5 → Future 7`, `EI = 0.1661 bits`).
  - **Simulated Medical Equipment Sandbox - Strictly Non-Clinical** (`docs/medical-sim/`): **STRICTLY SIMULATED / EDUCATIONAL ONLY - NOT FOR CLINICAL, DIAGNOSTIC, OR PATIENT-CARE USE** (`clinical_use=false`, `educational_simulation_only=true`, `clinical_certification_claimed=false`). Synthetic ECG PQRST, Beer-Lambert 660/940 nm $\text{SpO}_2$, capnography, P-V loop, and dimensional infusion math (`16` episodes, `Past 7 → Future 7`, `EI = 0.00224 bits`).
  - **Software Systems & Observatory Workbench** (`docs/software/`): 6-stage deterministic pipeline, strict $p(x) > \tau$ superlevel calculator, pure-JS SHA-256 verifier, and Windows 7-to-modern compatibility matrix (`12` episodes, `Past 5 → Future 5`, `EI = 0.4748 bits`).
- **R2 · Five Structured Improvement Dossiers** (`docs/improvements/`, `examples/build_r2_improvements.py`):
  - Dedicated architectural & KPI dossiers (`5` proposals each = `25` total, `24` episodes each) for **[ChatGPT](docs/improvements/chatgpt/index.html)**, **[Anthropic](docs/improvements/anthropic/index.html)**, **[Grok](docs/improvements/grok/index.html)**, **[SpaceX](docs/improvements/spacex/index.html)**, and **[Claire (aka Grimes)](docs/improvements/claire-grimes/index.html)**.
- **R3 · Zoe Hospital Edition (Windows 7-Era, Strictly Non-Clinical)** (`docs/zoe-hospital/`, `examples/build_r3_zoe_hospital.py`):
  - **STRICTLY SIMULATED / EDUCATIONAL ONLY - NOT FOR CLINICAL, DIAGNOSTIC, OR PATIENT-CARE USE. No clinical certification claimed.**
  - Engineered for legacy **Windows 7 SP1 (`NT 6.1`)** era healthcare workstations via zero-CDN ES5/IE8–IE11 HTML & `mshta.exe` HTA (`zoe_hospital_kiosk.html`, `zoe_hospital_kiosk.hta`), Python 3.7/3.8+ stdlib-only loopback HTTP/1.1 server (`zoe_hospital_win7.py` on `127.0.0.1`, zero raw ANSI escapes), `launch_win7.bat`, and portable `zoe_hospital_win7_bundle.zip` (`16` episodes, `Past 4 → Future 3`, `EI = 0.0954 bits`).
- **R4 · PowerPoint Deliverable (`.pptx`)** (`examples/build_observatory_r1_r4_pptx.py`):
  - 16-slide 16:9 presentation written identically to `Fieldglass_Observatory_Expansion.pptx` and `docs/Fieldglass_Observatory_Expansion.pptx` (`< 50 MB`, 0 GPS metadata, LibreOffice + `pdftoppm` visually verified).

---

## Quickstart

### Install locally
```bash
git clone https://github.com/Nicholas-Michael-Kloster/fieldglass.git
cd fieldglass
pip install -e .
```
*(Requires Python 3.10+, `ffmpeg` on `PATH`, and optionally `adb` for USB Pixel/Android pushing.)*

### Run on any video or photo
```bash
# 1. Auto-extract the sharpest 4K frame from a video window (Laplacian focus score)
fieldglass frame my_clip.mp4 -o plate.png --start 14.5 --duration 2.0 --fps 12

# 2. Perspective-deskew + erase lamp shadows + trace SVG + build 2x4 Unicode Braille
fieldglass plate plate.png -o out/ --title "FIG. 30 · SPIRANTHES ELATA" \
  --corners 0.392,0.178,0.978,0.130,0.996,0.722,0.308,0.698

# 3. Print any photo straight to your terminal as 2x4 Unicode Braille
fieldglass braille plate.png --cols 64

# 4. Render real-time Kloster A_tau(p_t) telemetry overlay video + Causal Chiasm SVG/JSON
fieldglass overlay my_clip.mp4 -o out/ --nexus 15

# 5. Serve locally (loopback-only with HTTP 206 Range scrubbing) & beam to an Android/Pixel phone over USB
fieldglass serve out/ --port 8776
fieldglass push out/ --name fieldglass --port 8776
```

### Zoe App + `:8765` Fieldglass Video Upload Integration

For interactive phone-to-workstation video upload and Zoe conversation recall (alongside the standalone CLI above), `Nicholas-Michael-Kloster/Zoe` (`guiai.gem.zoe_fieldglass` + `research.zoetic.zoe`) provides:

- **Workstation HTTP Upload & Workbench (`127.0.0.1:8765`):** `POST /api/fieldglass/upload` (streaming multipart/binary up to `512 MiB` default), `GET /api/fieldglass/videos`, `GET`/`HEAD /api/fieldglass/artifact/<job_id>/<filename>` (HTTP 206 byte-range scrubbing), `GET /fieldglass` zero-CDN web UI, Zoe Desktop `paneFieldglass` (`--start fieldglass`), and `ZoeElizaEngine` `fieldglass_video` memory recall in `/api/chat`.
- **Zoe Android App (`FieldglassActivity` + `FieldglassClient` + Talk):** `Pick Video`, `Record Video`, direct Android `ACTION_SEND` (`video/*`) share target, 100% offline 5-frame sharpness + Kloster $A_{0.08}$ preview, streaming upload over `adb reverse tcp:8765 tcp:8765`, and inline Talk video upload (`<= 128 MiB`) via `bash scripts/zoe-fieldglass-pixel`.

### Build Observatory Expansion & Run Tests (`/usr/bin/python3`)
```bash
# Build R1–R3 modules (using /usr/bin/python3)
PYTHONPATH=src /usr/bin/python3 examples/build_r1_observatory.py
PYTHONPATH=src /usr/bin/python3 examples/build_r2_improvements.py
PYTHONPATH=src /usr/bin/python3 examples/build_r3_zoe_hospital.py

# Build the 16-slide R1–R4 PowerPoint deck (standalone /usr/bin/python3 with conditional sys.path fallback)
/usr/bin/python3 examples/build_observatory_r1_r4_pptx.py

# Run test suite (core + R1–R4 verification)
PYTHONPATH=src:/home/cowboy/security-tools/lib/python3.14/site-packages /usr/bin/python3 -m pytest tests/test_fieldglass.py tests/test_r1_observatory.py tests/test_r2_improvements.py tests/test_r3_zoe_hospital.py tests/test_r4_pptx_and_links.py -v
```

---

## Design, Epistemic & Repository Constraints (R5)
- **100% local & offline** (`tokens_used = 0`, no cloud APIs, loopback-only default server `127.0.0.1`).
- **Transparent & non-clinical measurement** (`advisory_only = True`, `clinical_action_authorized = False`, `cure_claim = False`, `wet_lab_validation_required = True`, `sentience_claimed = False`, `zoe_clone_claimed = False`, `l5_agi_qualified = False`, `executed = False`, `auto_flash_allowed = False`; `medical-sim` and `zoe-hospital` enforce `clinical_use = False`, `educational_simulation_only = True`, `clinical_certification_claimed = False`).
- **Media & size hygiene**: Every file under `docs/` is strictly `< 50 MB` (`52,428,800` bytes), and all media assets strip GPS/EXIF metadata (`-map_metadata -1` / metadata-free encoding).
- **Repository & publishing gates**: Never run `git add -A` (always stage explicit files); never touch external local `zoe-monorepo` checkouts; any update to `Nicholas-Michael-Kloster/Zoe` `README.md` uses **only** the GitHub Git Data API.
- **Companion monorepo integration**: mirrored in [Nicholas-Michael-Kloster/Zoe](https://github.com/Nicholas-Michael-Kloster/Zoe) (`guiai.gem.zoe_fieldglass`, `:8765/fieldglass`, and Zoe Android `FieldglassActivity`) alongside `guiai.gem.chiasm` and `guiai.gem.zoe_braille_studio`.

## Repository Layout

```text
src/fieldglass/         Core CLI, plate/deskew, SVG/Braille, Kloster A_tau overlay, R1-R3 builders
examples/               Deterministic R1-R4 build scripts and PPTX presentation generator
docs/                   31 specimen broadsides, telemetry videos, Causal Chiasm reports, R1-R3 HTML
tests/                  182 unit and E2E verification tests (test_r1..r4, tests/e2e/)
HOW_IT_WORKS.md         Step-by-step operator field guide
```
