# Prompt for the reviewing Claude

Analyze the app, editing style and pipeline in this repository. Research/review only: do not change production code, generate voices, render, download assets, publish or send anything. Do not repeat old audit conclusions as fresh verification.

Start with README.md, Docs/MAP.md, Docs/ROADMAP.md and Docs/STRUCTURE.md. The live build is WORK/claude_pipeline_rebuild_2026-11-30/ (call it W below).

1. Read W/PIPELINE_new_video.md, W/SCRIPT_RULEBOOK.md, W/moves/DESIGN.md, W/moves/library.json and W/renderer/README.md. Trace the actual implementation through tools/new_video.sh, tools/transcribe.py, tools/trim_and_mix.py, renderer/tools/moves.py, renderer/tools/compile_simple.py, renderer/tools/render.mjs and renderer/src/. Distinguish actual enforced behavior from instructions and optional recipes.
2. Review W/tools/board.py, W/board.json, Docs/BOARD.html and Docs/MODULES.html as the current local board app. Treat WORK/upload_hub/page.html as the legacy upload-copy template.
3. Compare the three text-only examples in W/plans/: diavolo_punishment, bucciarati_dfstyle and tezuka_soft_hands. Trace script/word timing -> brief -> compiled plan. No media is included: flag what needs visual/listening evidence instead of guessing how a final render looks or sounds.
4. Read W/review/HIT_PATTERN_2026-12-03.md, W/review/SCRIPT_STUDY_2026-12-03.md, W/review/editing_audit_2026-12-02/EDITING_COMPARISON.md and W/review/pipeline_audit_2026-12-02/PIPELINE_AUDIT_ROADMAP.md. Consult specialist reports only where needed. Test existing recommendations against current source; identify fixes that are already implemented.
5. Inspect the relevant WORK/clipbank, WORK/storage, WORK/pipeline/02_ideas, WORK/pipeline/07_analytics and WORK/radar modules to assess interfaces, duplicated work, cache/state behavior, search reliability, automation and portability. Actual catalog/source/index content is omitted.

Return a concise assessment covering: system map; what works; ranked problems with file/line evidence; contradictions between current code, docs and historical reports; editing recommendations for readable hooks/faces, phone placement, card hold times, literal visuals and sound synchronization; simplest phased improvement plan; and the smallest additional evidence needed. Separate observed code defects, historical observations, hypotheses and proposed changes. Prioritize clearer and more engaging Shorts, reliable reuse and less manual work. Avoid proposing a rewrite without a concrete reason.
