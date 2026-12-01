# Shared film-border screen

`source/frame_film_screen.py` replaces repeated per-frame copies of the bounded
film raster test. Its config records exact front/back NPZ hashes, their common
installed pose, the unchanged room, complete closed sheet and printed image,
separate sheet/image centres, assumed thickness, declared play, cameras and
resolution. Portrait rotates the full sheet/image/room consistently. Do not
copy another design's offset or assume a photo's image is centred on its sheet.

The canonical cohort is in
`workflows/frame-factory/FILM-SCREEN-CONTRACT-R01.json`: assumed 1.16, 1.0 and
0.8 mm stock, ten views including all four low 15° views, five lateral sheet
poses at two rearward back/sheet positions, plus positive floor-epsilon
controls. Exact physical stock and retention play remain unmeasured. The
enclosure-removed positive control must visibly expose white stock. Coplanar
concealment is ambiguous. The image moves with the complete 3D sheet, and
render limits include sheet poses so off-frame exposure cannot be cropped out.

```sh
/Users/os/Library/Caches/Codex/frame-renewal-env/bin/python \
  source/frame_film_screen.py --config CONFIG.json --output NEW-RESULT-DIRECTORY
```

The script preserves its pretrial config, per-case counts and projected area,
controls and worst-case depth/camera buffers. It reports every detected white
pixel. A digital pass covers only the declared cases and resolution; inspect
convergence and use independent triangle rays for disputed microscopic leaks.
Zero white does not establish physical stock, valid assembly motion, snap
retention, native floor/wall thickness or all-angle concealment. Those checks
remain separate. An opaque front that blocks the photo would also mask film;
actual image visibility/crop and appearance require their own measurements.

Locate the leak before changing geometry. An inner-image parallax leak may
justify an explicitly larger even mat; an outer seam leak needs enclosure
coverage or an overlap baffle. A smaller aperture cannot fix an outer seam.
Keep failed poses as controls, do not drop thin stock/rear play to claim the
same cohort, and run masking before expensive final native slicing. Use the
original room and full original snap profiles throughout.

One end-to-end synthetic control test verifies an actual closed sheet is
concealed by a sufficient mask and exposed by an oversized aperture. This is
test evidence for the implementation, not independent approval of a real frame.
