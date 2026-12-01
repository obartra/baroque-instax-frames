# Coordinated release checklist

Digital design completion, physical acceptance and public release are different
states. Current v0.4.0-rc.1 distribution is explicitly experimental; see the
[publication record](../publishing/STATUS.md). Physical qualification remains pending. This checklist authorizes no upload, deployment or print.

1. **Close qualification honestly.** Check the exact current formal manifests
   for prototype/publication eligibility. Keep conditional native start/bridge
   risks visible. Obtain the required authorized physical comparisons and user
   acceptance for each design before claiming its physical quality validated.
   Historical claims remain modern period-inspired designs unless stronger
   object-specific evidence supports a reproduction claim.
2. **Freeze one version manifest.** Bind each design's full source, installed
   front/back configuration, editable and sliced files, dimensions, crop,
   estimates, material change and review scope. Identify the matching new back;
   do not promise old-back compatibility without exact evidence. Preserve old
   releases as separately labelled versions.
3. **Make portable downloads.** Package actual embedded files, not absolute local
   symlinks. Verify all model resources, units, poses, colors and native Gcode.
   If front and back are separate projects, say so; do not describe them as the
   old two-plate projects. Verify any STL export against its intended current
   assembly. Stream/compress within the storage lease instead of copying every
   large working artifact. Create checksums and re-open the finished downloads.
4. **Update all consumer documentation together.** Regenerate the README, catalog,
   printing/assembly/upgrade guides, compatibility table, changelog, listing
   descriptions, actual-mesh previews and estimates from the frozen version.
   Check changed color heights and print profiles; remove superseded claims
   rather than merely adding a new version label. Keep development logs separate.
5. **Replace the animation accurately.** Render the selected exact current front
   and matching back, with its actual photo seat, sheet thickness and insertion
   direction/path. Do not recolor the old model or animate film through solid
   geometry. Check poster and start/end agreement, occlusion, scale and motion.
   Test desktop/mobile playback, reduced motion and offscreen loading. A video
   demonstrates the model; it does not replace physical fit evidence.
6. **Build and inspect GitHub Pages locally.** Generate the home/design pages
   from the new consumer README/catalog, replace hardcoded old-release links,
   and verify all internal links, model downloads, images/video, sizes/crop,
   mobile views and accessibility. Run the required repository checks. Cleanup
   deletions and local absolute-path references must not be blindly committed.
7. **Publish only the approved release.** After the applicable gates and current
   authorization, publish the GitHub version/assets/checksums and deploy Pages.
   Update Printables and MakerWorld raw files, descriptions, gallery and app
   profiles consistently; do not leave a legacy profile presented as the new
   design. Platform-specific archive naming must preserve the approved model
   bytes. Site edits and notification actions have distinct authorization scopes.
8. **Verify public results.** Check the actual release tag/commit, remote asset
   digests, live pages, video, download targets and both public listings. Record
   uploaded, submitted/awaiting verification, and publicly available separately.
   A successful upload is not proof of publication. Preserve a small publication
   record, then retire only reproducible release-build scratch.

The release is complete only when this version is consistent across its public
files, pages, demonstrations and listings. A digital handoff or a new local
changelog entry does not establish that result.
