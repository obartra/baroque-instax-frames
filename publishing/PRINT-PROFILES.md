# Print profiles

Use the [matching editable projects](v0.4.0-rc.2/README.md) for each design. Display renders use gold frames and white mats; the saved projects use gray through the front base/mat, one change to black for the ornament, and a black back. Remap the colors to your loaded spools.

| Printer / nozzle | Supplied setup | Before printing |
| --- | --- | --- |
| Bambu Lab P2S / 0.4 mm | Editable front and matching back projects | Open as projects, select your PLA and slice |
| P1S, P1P, X1 Carbon, A1, A1 mini / 0.4 mm | Separate process-only Front 0.08 mm / Back 0.20 mm presets | Select the official machine/nozzle and filament profiles, import the process settings and slice |

Fronts use a 0.20 mm first layer and 0.08 mm detail layers; backs use 0.20 mm layers. Saved P2S values are PLA, 220°C nozzle and 55°C textured PEI plate. Supports, prime tower, raft and brim are off. Finish the mat at layer 3, Z = 0.36 mm, then change before layer 4, Z = 0.44 mm. Confirm the boundary in your sliced preview.

Four front projects contain embedded P2S slices (Acanthus, Landscape, Segmental and Cushion); the other four are editable-only. Re-slice all projects for the actual printer and material. Do not send P2S Gcode to another machine.

For another Bambu printer, import the [process presets](v0.4.0-rc.2/printer-presets/README.txt), retain all normal/negative parts and their orientations, and use the selected printer's own machine and filament profiles. These process-only files do not replace startup/end Gcode, temperatures or cooling. Check printable area, all layers, sockets, loading channel and color changes after slicing. Without AMS, configure and verify the manual filament change. The other-printer presets are adaptation starting points; no model-specific slices or physical test results are supplied for those machines.

[Printing and assembly](../docs/PRINTING.md) · [Collection catalog](../docs/CURRENT-CATALOG.md) · [Exact project settings](v0.4.0-rc.2/PRESET-AND-PAIR-AUDIT.json)

To export the separate process-preset pack:

```sh
python3 publishing/v0.4.0-rc.2/export_release.py --preset-pack --output /absolute/disposable-output
```
