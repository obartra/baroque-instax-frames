Floral Instax Frames v0.4.0-rc.2 — process adapters

Ten small process-only JSON presets: Front 0.08 mm and Back 0.20 mm for P1S, P1P, X1 Carbon, A1 and A1 mini, all 0.4 mm nozzles. These inherit the named official Bambu Studio process profiles. P1S deliberately inherits the X1C process family, as the official P1S machine profile does. Select the actual printer before applying an adapter.

Use File > Import > Import Configs in Bambu Studio to import the selected JSON preset. Open the matching editable front or back project, select your exact official printer/nozzle profile, then the imported process, and select the PLA profile appropriate for that machine and spool. Retain all model parts, negative volumes and plate orientation. Do not scale the hardware.

These adapters set layer height and disable supports, tower, raft and brim. They do not replace official machine startup/end Gcode, temperatures, cooling or filament behavior. Use the machine's official PLA profile and actual plate. Do not send P2S embedded toolpaths to another printer.

Front colors: gray through completion of the base/mat then black. Preserve the supplied model's material assignments and recorded single transition; confirm it in Preview after re-slicing. Back: one black PLA. Without AMS, insert the corresponding manual filament change and inspect the sliced result; the adapter does not automate manual swaps.

These are configuration starting points derived from locally installed official profiles, not model-specific sliced or physically tested jobs for these printers. Arrange each plate inside the selected machine's printable area, re-slice and inspect layers, sockets, photo channel, temperatures and filament changes before printing. P2S exact project settings remain supplied in the design archives. PRESET-MATRIX.json records source references and SHA256 identities.
