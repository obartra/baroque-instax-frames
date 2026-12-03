# Current RC2 presentation — December 3, 2026

The user authorized replacement of the frame meshes, matching back views, files and factual setup instructions while retaining the original website presentation. RC2 is deployed from `8cc9542`; the temporary restoration checkout pin has been removed. The original CSS, JavaScript, template, fonts/layout and 16-second animation motion remain. The current eight actual fronts, repaired backs and photo registration now supply the gallery, illustrations and video. See [publication evidence](../publishing/v0.4.0-rc.2/PUBLICATION.json) and [media verification](../publishing/v0.4.0-rc.2/SITE-UPDATE-VERIFICATION.json). Physical acceptance remains pending.

The following describes the earlier rollback, not current deployment instructions.

# Approved presentation restoration — historical record

The Pages workflow is pinned to the approved `bd8148c5339f51104ff485f3a4b6d2ace341af5f` tree. This builds its original README copy, gold frames, white mats, photography, and smooth 16-second photo insertion animation. It publishes that approved presentation independently of unfinished collection renewal work. No renewed model is imported by this restoration.

Deploy the workflow-only restoration commit on `main`, then dispatch **Publish GitHub Pages**. Its build checks out the pinned tree and runs that tree's original catalog verification and Pages builder. Confirm the deployed eight-frame overview, design pages and photo-removal/insertion sequence before marking restoration complete. No deployment has been performed by this preparation.

The current working catalog is withdrawn. Its builder now rejects that status before writing `dist`; removal of the restoration pin requires a separately qualified release. Historical source/download links in the approved site retain their original destinations. Do not delete or replace their remote targets as part of restoration.

## Future sculpture-only replacement

`presentation-replacement.json` binds exact front resources and each original matching back. Only Segmental is presently bound as a digital candidate; it is explicitly unpublished. The other seven require individual exact bindings. Gold sculpture/rail and white mat are explicit normal-part materials, independent of manufacturing colors or height thresholds. All original negative volumes affect every displayed normal, and no positive component is pruned.

`source/render_original_presentation_replacement_v1.py` reuses the unchanged original camera, rasterizer, photo texture, film dimensions/seat, 480 poses, easing and crop functions. A common display translation preserves the exact installed front/back relationship. It writes only to an isolated output folder outside the repository and cannot overwrite the public media. Animation frames stream directly to the original encoder settings rather than creating a large PNG sequence. The existing gallery renderer requires its original Matplotlib runtime; no dependency installation is included here.

Check/preview commands (use the existing numerical runtime):

```text
python source/render_original_presentation_replacement_v1.py --manifest website/presentation-replacement.json --output /Volumes/FrameFactoryQualificationRAM/presentation-check --mode check
python source/render_original_presentation_replacement_v1.py --manifest website/presentation-replacement.json --output /Volumes/FrameFactoryQualificationRAM/presentation-poster --mode poster
```

These are preparation tools, not publication authorization. Every future replacement still needs actual whole-object camera coverage, original-back loading, current appearance/geometry qualification, and a reviewed media comparison before public asset replacement.
