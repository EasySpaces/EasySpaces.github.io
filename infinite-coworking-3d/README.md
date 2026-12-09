# Infinite Coworking, Seattle — 11th Floor 3D Visualization Model (v1)

**Visualization only. Not for construction.** Built from the supplied plan image
*"Infinite Coworking, Seattle, WA — Existing Conditions / Furnished Plan v1"* (redrawn from WD Partners
sheet A-101). Every size is measured off the drawing's graphic scale and is approximate (±1–2 ft).
Field verify everything.

## Files

| File | What it is |
|---|---|
| `InfiniteCoworking_11F_v1.blend` | Editable Blender file (Blender 5.3, Cycles) |
| `renders/00_Overhead_Ortho.png` | Furnished overhead view with the ceiling cut away |
| `renders/00_Overhead_Labeled.png` | Same view with room numbers |
| `renders/00_Walkthrough_Route.png` | Walkthrough route drawn on the overhead |
| `renders/01_…` to `renders/11_…` | Interior stills (entry, open desks, lounges, conference rooms, offices, pantry, mother's room) |
| `renders/walkthrough_preview.mp4` | Fast preview of the walkthrough camera (every 20th frame, about 10× speed) |
| `scripts/plan_data.py` | All plan geometry: rooms, doors, core, perimeter, lounge pieces, cameras, route |
| `scripts/build_model.py` | Builds the .blend from `plan_data.py` |
| `scripts/render.py`, `scripts/walkthrough_preview.py`, `scripts/annotate_overhead.py` | Render and overlay scripts |

To rebuild after editing `plan_data.py`: `pip install bpy` (Python 3.13), then
`python scripts/build_model.py`, `python scripts/render.py [percent] [samples] [camera filter…]`.

## How the .blend is organised

- **Architecture**: `Floors`, `Walls_Interior`, `Glazing_Interior`, `Doors`, `Perimeter` (curtain wall and solid walls), `Core`, `Columns`, `Ceiling`, `Room_Markers`. Each room has an empty named `Room_<number>_<name>` with custom properties for its number, name and approximate size.
- **Furniture**: one sub-collection per room or zone (for example `Furniture/11J`). Furniture pieces are linked duplicates of shared meshes, so editing one desk or chair mesh updates every copy.
- **Lighting**: `Fixtures` (visible fixture meshes), `Ceiling_Lights`, `Task_Lights`, `Dimmable_Conference`, `Dimmable_Lounge`, `Daylight`. Lights of each type share one light datablock, so one edit changes every fixture of that type.
- **Dimmers**: the scene custom properties `dim_conference` (0.85) and `dim_lounge` (0.70) drive the conference and lounge light energy through simple drivers. Change them in Scene Properties › Custom Properties.
- **Materials**: one swatch sphere per material (not rendered). The palette is warm-white and soft-neutral paint, charcoal core accents, oak, and muted-teal upholstery.
- **Cameras**: `Stills` (11 interiors plus an orthographic overhead) and `Walkthrough` (`Walkthrough_Path` plus `CAM_Walkthrough` on a Follow Path constraint). The walkthrough is 195 m at about 1.1 m/s: 4,260 frames at 24 fps, about 3 minutes.

Scale: Blender metres, real-world size. Origin: the southwest extreme of the floor plate. North is +Y.

## Items flagged before building

1. **Lounge furniture** follows *"Lounge Furniture Plan v1"* (11/27/2026), the highlighted pieces and numbered key. That sheet was mapped onto the v1 plan's pixel grid using the column grid (scale 0.967), and every piece is listed in `LOUNGE` / `SIDE_TABLES` in `plan_data.py`:
   - **11A** (6): two armchairs on the west wall with a small square table between them, a long low table, and side tables in the NE and SE corners.
   - **11J** (8): a two-module sofa on the west wall, a long low table, two armchairs on the east wall with a small square table between them, and round side tables in the NW and SW corners.
   - **11-616** (11): two armchairs, a sofa facing west, and a 2-m sofa plus single-seat end module facing north (west group). An armchair, coffee table and sofa (centre-north group). A sofa, coffee table and angled armchair (south-east group). The key says this assignment is estimated. The square block at the centre is not highlighted and is left out.
   - **11-806** (3): lounge chair against the south wall, side table, ottoman.
   - **Side tables** (4): 11-114 NW corner, 11B NE, 11F NE, 11H NW. These rooms have no lounge seating.
   - Piece types and upholstery colours are my choice. The key identifies pieces, not products. 11A and 11J doors are sliding doors on the south wall, following the arrows on the lounge sheet.
2. **No dimension strings on the sheet.** Every size comes from the graphic scale (0'–32' bar = 229 px, so 7.16 px/ft), cross-checked against the 30'-0" column bays.
3. **Unreadable labels.** The room "BLRC" by the women's WC is illegible and is kept as drawn. About 10 rooms have no number; they are named `E-U1…E-U4`, `SW-A`, `SW-B`, `S-C…S-F`. The number **11-124 appears twice** on the plan; the west-wing copy is named `11-124W`.

## Assumptions (not confirmed by the plan)

**Architecture**
- Finished ceiling at 9'-0" in every area, with 2×2 acoustic ceiling tile. Slab-to-slab height and any ceiling-height changes are unknown.
- Door openings are 3'-0" × 7'-0". The IT room and both elevator lobby openings are 6'-0" pairs. Door positions and swings were read from the plan where visible and otherwise placed at the corridor end of each room.
- Doors to offices and meeting rooms are shown open. Doors to back-of-house rooms, restrooms and the mother's room are shown closed. The lobby's double doors are left open as clear openings (assumed hold-open).
- Interior partitions are 4¾" painted drywall. Office and meeting-room **corridor fronts** are full-height glazing in black frames with a grey privacy band. The plan doesn't distinguish glazed fronts from solid ones.
- Perimeter: floor-to-ceiling glazing with bronze mullions at 5'-0". The south wall (gridline G) and the short return walls are modelled solid, following the heavy poche on the plan.
- The core (elevator shafts and base-building walls) is solid. Six elevator doors face the elevator lobby. Shafts that don't face the lobby are modelled as solid core.
- Stairs are schematic: two flights per stair, cut off by the ceiling.
- Neighbouring buildings and street context are not modelled. The windows look out to a sky and horizon.

**Finishes**
- Carpet tile in offices (graphite), meeting rooms (warmer grey) and the mother's room.
- Oak-look LVT in the lounge (11-616), open desks (11-686), pantry, F&B, mail and print areas.
- Polished concrete in corridors. Large-format porcelain in the elevator lobby and restrooms. Sealed concrete in back-of-house rooms and stairs.
- Elevator-lobby walls clad in oak panelling between the elevator doors. Everything else is warm-white paint.
- Teal is limited to lounge upholstery, ottomans and bar-stool seats.

**Furniture** (the CAD blocks are treated as placeholders, not product specifications)
- Workstations are 4'-7" × 2'-4" with monitor, task lamp and felt screen. Offices are filled with back-to-back pairs or a single row against the wall opposite the door, keeping about 3' clear inside each door. Desk counts therefore approximate the plan rather than copy it seat for seat.
- Offices about 5 ft wide (11-146 to 11-164 column, 11-148, 11-150) get one compact 3'-7" desk each.
- 11-118 has two benching zones following the plan's long table runs (west and east).
- 11-686 has ten touchdown carrels along the north band, facing the windows, plus the four-desk cluster drawn at its east end. The long north band on the plan is ambiguous; it could also be read as banquette seating.
- 11-886 Pantry: an island at bar height with five stools, and a back counter with two refrigerators, a coffee machine and a sink.
- Meeting rooms: round table with four chairs in the small rooms, a rectangular table in 11G / 11C / 11-110, and a wall-mounted display in each meeting room. Conference seat counts follow the table length, not the plan's chair blocks.
- 11A and 11J are lounge-style meeting rooms. Each has a display on the core wall.
- Mother's room: glider, ottoman and side table only. No sink or fridge is shown; one is not drawn on the plan.
- Restroom fixture counts are approximate: Men's WC has 2 lavatories, 2 urinals and 2 water closets. Women's WC has 2 lavatories and 4 water closets. Restrooms 11-752 and 11-742 each have 2 water closets and 1 lavatory.
- Back of house: 3 racks in IT, electrical panels, an air-handling unit in Mech, shelving in Storage and closets, bins in Trash, a mop sink in the janitor's closet, and copiers in both printer rooms.
- A locker bank fills the unlabeled cabinet run along the east corridor (11-149 to 11-151 column).
- Nine planters are added in the lounge, open workspace and lobby edges, kept off circulation.

**Lighting**
- 2×2 LED troffers on about an 8'-6" grid in offices and support rooms. Linear slots on an 8' grid in corridors. Downlights in the lobby, restrooms and small rooms.
- Linear task pendants over desk runs in rooms with four or more desks. Each workstation also carries a small LED task lamp.
- Conference rooms have a dimmable linear pendant and dimmable downlights. The lounge and pantry have dimmable dome pendants and downlights.
- Daylight is a Seattle afternoon sun (azimuth about 215°, elevation about 35°) plus a physical sky.
- Colour temperature is about 3500 K. Output was set by eye in the renders, not by photometric calculation.

## Known limitations

- This is a massing-level interior model: simple furniture meshes, procedural materials, no image textures.
- Walls follow room rectangles traced from the image, so corners and thicknesses are approximate. Curved walls are faceted.
- The walkthrough preview is low resolution and sped up. Render the full path from `CAM_Walkthrough` for a final animation.
