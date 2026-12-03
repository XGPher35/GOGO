# Library lane: handoff (created 2026-12-02)
Read first: /mnt/d/$JJFAD/Docs/ROADMAP.md (step 4), Docs/MAP.md (the Footage/clips row + Disk section), Docs/_map/map_ROOT_LIBRARY_CATALOG.md (sizes, duplicates, cleanup candidates).

## Job
Storage + assets: clips, images, manga panels, GIFs, sounds. Free disk space, and make one clear footage home.

## Facts (2026-12-02)
- Disk /mnt/d: 22 GB free of 147 (86%). The radar aborts below 15 GB.
- ~3.7 GB exact duplicates: 394 groups in library/clips (each SBR ep1 clip stored 2–3×).
- ~2 GB node_modules in old remotion_* projects (re-installable); proxies 244 MB (regenerable); catalog caches ~150 MB; backups tar 114 MB.
- 56 loose files in the $JJFAD root (47 images, 5 wavs, 4 videos ~500 MB). Two videos may duplicate library/sources/youtube. Use the existing `WORK/storage/intake.py R [--apply]`.
- ⚠ `.aws` folder in the $JJFAD root: creator to check (possible cloud keys). Don't open it.
- Clip/footage stores overlap: storage/, clipbank/, pipeline/05_clips/, short_pilot/, video_research/, editing_lab/, claude_pipeline_rebuild/footage + manga. Live: library/ + clipbank/ + rebuild footage index.

## Rules
- Every move/delete is approved by the creator first (list + sizes), and logged in /mnt/d/$JJFAD/Docs/CHANGELOG.md.
- Prefer hard-link/dedupe or a move to a cold folder over deleting. Never touch the creator's renders/uploads.
- Scripts first (tier 0); Haiku for checks. Everything stays local.

## Status
- [ ] dedupe plan for library/clips (which copy is referenced? check clipbank + plans)
- [ ] root intake (dry run first)
- [ ] node_modules cleanup in retired remotion_* projects
- [ ] one footage home + footage index fixes (F0146/F0176/F0191 wrong labels)
