#!/usr/bin/env python3
"""Compile a brief + recipe library into a deterministic plan.json for the FermiPlan renderer.

Usage:
  /home/arjit/.venvs/jjfad/bin/python tools/compile_plan.py <brief.json> [--recipes recipes/<family>.json] [--out plan.json]

Inputs are read-only. Output contains no timestamps, so identical inputs give a byte-identical
plan. Every input file's sha256 is recorded under provenance.inputs. The compile FAILS (exit 1)
if an editorial rule from the recipe cannot be satisfied.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image

SCHEMA_VERSION = "fermi-plan/1"
HERE = Path(__file__).resolve()
RENDERER = HERE.parents[1]


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


class Fail(Exception):
    pass


def norm_word(w: str) -> str:
    return re.sub(r"[^A-Za-z0-9']", "", w.replace("’", "'")).lower()


def caption_text(w: str) -> str:
    return re.sub(r"[^A-Za-z0-9']", "", w.replace("’", "'")).upper()


# ---------------------------------------------------------------- media probing
_media_cache: dict[str, dict] = {}


def probe(public: Path, src: str) -> dict:
    if src in _media_cache:
        return _media_cache[src]
    p = public / src
    if not p.exists():
        raise Fail(f"asset missing: {p}")
    if p.suffix.lower() in (".mp4", ".mov", ".webm", ".mkv"):
        out = subprocess.check_output(
            ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
             "stream=width,height:format=duration", "-of", "json", str(p)], text=True)
        j = json.loads(out)
        info = {"kind": "video", "w": j["streams"][0]["width"], "h": j["streams"][0]["height"],
                "dur": round(float(j["format"]["duration"]), 4)}
    else:
        with Image.open(p) as im:
            info = {"kind": "image", "w": im.size[0], "h": im.size[1], "dur": None}
    info["sha256"] = sha256(p)
    _media_cache[src] = info
    return info


# ---------------------------------------------------------------- compile
def compile_plan(brief_path: Path, recipe_path: Path) -> dict:
    brief = load(brief_path)
    R = load(recipe_path)
    G = R["global"]
    KQ = Path(brief["kqProject"])
    public = Path(brief["publicDir"])
    inp = {k: KQ / v for k, v in brief["inputs"].items()}
    words = load(inp["words"])
    edit = load(inp["edit"])
    kqbeats = load(inp["beats"])
    style = load(inp["style"])
    fps, W, H, speed = brief["fps"], brief["width"], brief["height"], brief["speed"]
    if (edit["fps"], edit["width"], edit["height"]) != (fps, W, H):
        raise Fail("brief fps/size differ from edit.json")
    source_frames = edit["durationInFrames"]
    output_frames = math.ceil(source_frames / speed - 1e-9)
    layers_by_id = {L["id"]: L for L in edit["layers"]}
    overlays_by_id = {o["id"]: o for o in edit["overlays"]}
    checks: dict = {}

    # ---- thumbnail
    th = layers_by_id[brief["thumbnail"]["layerRef"].split(":", 1)[1]]
    thumbnail = {"src": th["src"], "fromFrame": th["from"], "toFrame": th["to"]}

    # ---- captions from word timings (source clock)
    intro_beats = kqbeats["intro_beats"]
    intro_red = {norm_word(w) for w in kqbeats["captions"]["intro_red"]}
    highlight = {norm_word(w) for w in kqbeats["captions"]["highlight"]}
    cap_words = []
    for i, w in enumerate(words):
        frm = round(w["s"] * fps)
        to = round(words[i + 1]["s"] * fps) if i + 1 < len(words) else thumbnail["fromFrame"]
        intro = w["beat"] < intro_beats
        n = norm_word(w["word"])
        if intro:
            color = "red" if n in intro_red else "yellow"
            loaded = n in intro_red
        else:
            color = "yellow" if n in highlight else "white"
            loaded = n in highlight
        cap_words.append({"i": i, "text": caption_text(w["word"]), "from": frm, "to": to,
                          "style": "intro" if intro else "body", "color": color, "pop": loaded})
    # regression check against KQ's own caption track
    ref = [(c["text"], c["from"], c["to"], c["style"], c["color"]) for c in edit["captions"]]
    got = [(c["text"], c["from"], c["to"], c["style"], c["color"]) for c in cap_words]
    checks["captions_match_kq_edit_json"] = ref == got
    if ref != got:
        diff = [(a, b) for a, b in zip(ref, got) if a != b][:5]
        raise Fail(f"captions differ from edit.json: {diff}")
    cs = json.loads(json.dumps(style["captionStyle"]))
    cs["body"]["highlight"] = brief["captionBodyHighlight"]
    captions = {"source": brief["inputs"]["words"], "style": cs,
                "pop": {"scale": G["captionPop"]["scale"], "decay": G["captionPop"]["decay"]},
                "fonts": brief["fonts"], "words": cap_words}

    # ---- beat boundaries from words
    bdefs = brief["beats"]
    bounds = []
    for k, b in enumerate(bdefs):
        wi = b["startWord"]
        if norm_word(words[wi]["word"]) != norm_word(b["startText"]):
            raise Fail(f"{b['id']}: word {wi} is {words[wi]['word']!r}, brief says {b['startText']!r}")
        frm = cap_words[wi]["from"]
        nxt = bdefs[k + 1]["startWord"] if k + 1 < len(bdefs) else len(words)
        to = cap_words[nxt]["from"] if k + 1 < len(bdefs) else thumbnail["fromFrame"]
        bounds.append((wi, nxt - 1, frm, to))

    # ---- SFX peaks (source clock). Cues lacking peakFrame: frame + per-stem peak offset,
    # where the offset is learned from cues that carry both fields (prepare_revision.py placed
    # those so the stem's sample peak lands on peakFrame).
    sfx = edit["audio"]["sfx"]
    offsets: dict[str, list[float]] = {}
    for c in sfx:
        if "peakFrame" in c:
            offsets.setdefault(c["name"], []).append(c["peakFrame"] - c["frame"])
    stem_offset = {k: sum(v) / len(v) for k, v in offsets.items()}
    peaks = []
    for idx, c in enumerate(sfx):
        if "peakFrame" in c:
            pk, src = c["peakFrame"], "edit.json peakFrame"
        else:
            if c["name"] not in stem_offset:
                raise Fail(f"no peak offset known for {c['name']}")
            pk = round(c["frame"] + stem_offset[c["name"]])
            src = f"derived: frame {c['frame']} + stem peak offset {stem_offset[c['name']]:.3f}"
        cls = "pop" if c["name"].startswith("pop") else "woosh"
        peaks.append({"index": idx, "name": c["name"], "cls": cls, "peakFrame": pk, "peakSource": src,
                      "event": c.get("event", "")})
    checks["sfx_stem_peak_offsets_frames"] = {k: round(v, 4) for k, v in stem_offset.items()}

    # ---- raw layers per beat (asset choice from KQ; effects come later from the recipe)
    def asset_for(src, clip_in=0.0, rate=1.0):
        info = probe(public, src)
        d = brief["assetDefaults"][info["kind"]]
        return {"id": Path(src).stem, "src": src, "kind": info["kind"], "mediaW": info["w"], "mediaH": info["h"],
                "clipIn": float(clip_in) if info["kind"] == "video" else 0.0,
                "rate": float(rate) if info["kind"] == "video" else 1.0,
                "durationS": info["dur"], "credit": d["credit"], "illustrative": d["illustrative"]}

    beats = []
    for b, (w0, w1, bfrom, bto) in zip(bdefs, bounds):
        role = b["role"]
        if role not in R["roles"]:
            raise Fail(f"{b['id']}: unknown role {role}")
        hook = cap_words[w0]["style"] == "intro"
        heroes = []
        for j, h in enumerate(b.get("heroes", [])):
            if "ref" in h:
                L = layers_by_id[h["ref"]]
                hh = {"id": f"{b['id']}.hero{j}", "from": L["from"], "to": L["to"],
                      "asset": asset_for(L["src"]), "kqRef": h["ref"]}
            else:
                hh = {"id": f"{b['id']}.hero{j}", "from": bfrom, "to": bto,
                      "asset": asset_for(h["src"]), "kqRef": "KQOpening.tsx"}
            # cue word: the word that names / cues the insert; it never starts before this word
            if "cueWord" in h:
                ci = h["cueWord"]
                if "cueText" in h and norm_word(words[ci]["word"]) != norm_word(h["cueText"]):
                    raise Fail(f"{hh['id']}: cue word {ci} is {words[ci]['word']!r}, brief says {h['cueText']!r}")
            else:
                ci = max(i for i, c in enumerate(cap_words) if c["from"] <= hh["from"])
            hh["cueWord"] = ci
            hh["cueFrame"] = cap_words[ci]["from"]
            heroes.append(hh)
        base = b["base"]
        if "ref" in base:
            L = layers_by_id[base["ref"]]
            if (L["from"], L["to"]) != (bfrom, bto):
                raise Fail(f"{b['id']}: edit layer {base['ref']} {L['from']}-{L['to']} != beat {bfrom}-{bto}")
            base_layer = {"id": f"{b['id']}.base", "track": "base", "from": bfrom, "to": bto,
                          "asset": asset_for(L["src"], L.get("startFrom", 0), L.get("rate", 1)), "kqRef": base["ref"]}
        elif "backdropOf" in base:
            hi = int(base["backdropOf"].replace("hero", ""))
            base_layer = {"id": f"{b['id']}.backdrop", "track": "backdrop", "from": bfrom, "to": bto,
                          "asset": dict(heroes[hi]["asset"]), "kqRef": "KQOpening.tsx (blurred copy)"}
        else:
            base_layer = {"id": f"{b['id']}.base", "track": "base", "from": bfrom, "to": bto,
                          "asset": asset_for(base["src"], base.get("clipIn", 0), base.get("rate", 1)),
                          "kqRef": "KQOpening.tsx"}
        beats.append({"def": b, "id": b["id"], "role": role, "hook": hook, "w0": w0, "w1": w1,
                      "from": bfrom, "to": bto, "base": base_layer, "heroes": heroes})

    # ---- strips
    strips = []
    for B in beats:
        b = B["def"]
        if "sourceStrip" in b:
            o = overlays_by_id[b["sourceStrip"]]
            txt_words = {norm_word(t) for t in o["text"].split()}
            strips.append({"id": o["id"], "kind": "source", "beatId": B["id"], "from": o["from"], "to": o["to"],
                           "heading": o.get("heading", ""), "text": o["text"], "credit": o.get("credit", ""),
                           "highlightWords": sorted(txt_words & highlight),
                           "x": o["x"], "y": o["y"], "width": round(o["mediaW"] * o["scale"]),
                           "enterFrames": o.get("enterFrames", G["strip"]["enterFrames"]),
                           "exitFrames": (o["fadeOut"][1] - o["fadeOut"][0]) if o.get("fadeOut") else G["strip"]["exitFrames"]})
        if "quoteStrip" in b:
            q = b["quoteStrip"]
            card = kqbeats["beats"][q["cardFromKqBeat"]]["card"]
            L = layers_by_id[q["timingRef"]]
            hl = [t for t in card["highlight"].split()]
            if norm_word(" ".join(hl)) not in norm_word(card["quote"]):
                raise Fail(f"{B['id']}: highlight phrase not in quote")
            strips.append({"id": f"{B['id']}.quote", "kind": "quote", "beatId": B["id"], "from": L["from"], "to": L["to"],
                           "heading": "", "text": card["quote"], "credit": card["source"], "highlightWords": hl,
                           "x": G["strip"]["quoteX"], "y": G["strip"]["quoteY"], "width": G["strip"]["quoteWidth"],
                           "enterFrames": G["strip"]["quoteEnterFrames"], "exitFrames": G["strip"]["quoteExitFrames"]})
    strips.sort(key=lambda s: (s["from"], s["id"]))

    # ---- hero inserts: minimum readable hold on the OUTPUT clock
    min_hold = math.ceil(G["heroMinHoldS"] * fps * speed - 1e-9)
    max_ext = math.floor(G["heroMaxExtendS"] * fps * speed + 1e-9)
    all_heroes = sorted([h for B in beats for h in B["heroes"]], key=lambda h: (h["from"], h["id"]))
    hold_report, hold_short = [], []
    for h in all_heroes:
        orig = (h["from"], h["to"])
        note = []
        need = min_hold - (h["to"] - h["from"])
        if need > 0:
            limit = min(h["to"] + max_ext, thumbnail["fromFrame"])
            for o in all_heroes:
                if o is h:
                    continue
                if o["from"] >= orig[1]:
                    limit = min(limit, o["from"])
                elif o["to"] > orig[1]:
                    limit = orig[1]
            for st in strips:
                co_present = st["from"] < orig[1] and st["to"] > orig[0]
                if st["kind"] == "quote" and not co_present and st["to"] > orig[1]:
                    limit = min(limit, max(orig[1], st["from"]))
            new_to = max(orig[1], min(orig[1] + need, limit))
            if new_to > orig[1]:
                note.append(f"end +{new_to - orig[1]}f")
            h["to"] = new_to
            need = min_hold - (h["to"] - h["from"])
        if need > 0:
            lo = h["cueFrame"]
            for o in all_heroes:
                if o is not h and o["to"] <= orig[0]:
                    lo = max(lo, o["to"])
            new_from = max(lo, h["from"] - need)
            if new_from < h["from"]:
                note.append(f"start -{h['from'] - new_from}f (cue word {h['cueWord']} @{h['cueFrame']})")
            h["from"] = new_from
            need = min_hold - (h["to"] - h["from"])
        held = round((h["to"] - h["from"]) / fps / speed, 3)
        rec = {"layer": h["id"], "asset": h["asset"]["src"], "src": f"{orig[0]}-{orig[1]} -> {h['from']}-{h['to']}",
               "output_s": held, "changes": note or ["none"]}
        hold_report.append(rec)
        if need > 0:
            hold_short.append(rec)
    checks["hero_min_hold_src_frames"] = min_hold
    checks["hero_hold"] = hold_report
    checks["hero_hold_short"] = hold_short

    # ---- entrances (variation rules), in time order across tracks
    base_cuts = {B["from"]: B for B in beats}
    entries = []
    for B in beats:
        if B["base"]["track"] == "base":
            entries.append((B["from"], 0, "base", B, B["base"]))
        else:
            entries.append((B["from"], 0, "backdrop", B, B["base"]))
        for h in B["heroes"]:
            entries.append((h["from"], 1, "hero", B, h))
    entries.sort(key=lambda e: (e[0], e[1]))
    last_any = None
    last_track = {"base": None, "hero": None}
    push_count = 0
    base_used: dict[str, int] = {}
    flash_budget = max(1, math.floor(G["maxFlashFracOfCuts"] * len(beats)))
    sequence = []
    for frm, _, track, B, L in entries:
        roleR = R["roles"][B["role"]]
        near_woosh = [p for p in peaks if p["cls"] == "woosh" and abs(p["peakFrame"] - frm) <= G["wooshCutWindowFrames"]]
        if track == "backdrop":
            L["entrance"] = {"type": "cut", "frames": 0, "direction": None,
                             "sfxPeak": near_woosh[0]["peakFrame"] if near_woosh else None}
            continue
        prefs = roleR["clipEntrances"] if track == "base" else roleR["imageEntrances"]
        if frm == 0 and not sequence:
            prefs = [G["frame0Entrance"]]  # subject fully visible on frame 0
        allowed = [t for t in prefs if t != last_any and t != last_track[track]
                   and not (track == "base" and t == "cut" and near_woosh)]
        if not allowed:
            raise Fail(f"{L['id']}: no entrance in {prefs} satisfies variation rules (prev {last_any}/{last_track[track]})")
        if track == "base":
            chosen = min(allowed, key=lambda t: (base_used.get(t, 0), prefs.index(t)))
            base_used[chosen] = base_used.get(chosen, 0) + 1
        else:
            chosen = allowed[0]
        direction = None
        if chosen in ("push", "whip-pan"):
            direction = roleR.get("pushDirection") or G["pushDirections"][push_count % len(G["pushDirections"])]
            if not roleR.get("pushDirection"):
                push_count += 1
        sync = None
        if track == "base" and near_woosh:
            sync = near_woosh[0]["peakFrame"]
        if track == "hero":
            # a pop whose peak falls between the insert's start and its landing (+window) is its sync point
            near_pop = [p for p in peaks if p["cls"] == "pop"
                        and 0 <= p["peakFrame"] - frm <= R["entranceFrames"][chosen] + G["popEntranceWindowFrames"]]
            if near_pop:
                sync = near_pop[0]["peakFrame"]
        L["entrance"] = {"type": chosen, "frames": R["entranceFrames"][chosen], "direction": direction, "sfxPeak": sync}
        last_any = chosen
        last_track[track] = chosen
        sequence.append({"layer": L["id"], "track": track, "frame": frm, "type": chosen})
    distinct = sorted({s["type"] for s in sequence})
    checks["entrance_sequence"] = [f"{s['frame']}:{s['layer']}:{s['type']}" for s in sequence]
    checks["entrance_distinct_types"] = distinct
    if len(distinct) < G["minDistinctEntrances"]:
        raise Fail(f"only {len(distinct)} distinct entrances")
    for a, b2 in zip(sequence, sequence[1:]):
        if a["type"] == b2["type"]:
            raise Fail(f"consecutive identical entrances {a} {b2}")

    # ---- exits
    next_base_entrance = {}
    for k, B in enumerate(beats):
        nb = beats[k + 1]["base"]["entrance"] if k + 1 < len(beats) else {"type": "cut", "frames": 0, "direction": None}
        next_base_entrance[B["to"]] = nb

    def paired_exit(at):
        e = next_base_entrance.get(at, {"type": "cut", "frames": 0, "direction": None})
        t = e["type"] if e["type"] in ("push", "whip-pan", "zoom-blur") else "cut"
        return {"type": t, "frames": R["exitFrames"][t], "start": at, "direction": e["direction"] if t in ("push", "whip-pan") else None}

    for B in beats:
        B["base"]["exit"] = paired_exit(B["to"])
        for h in B["heroes"]:
            if h["to"] in next_base_entrance:
                h["exit"] = paired_exit(h["to"])
            else:
                t = R["roles"][B["role"]]["imageExit"]
                fr = R["exitFrames"][t]
                h["exit"] = {"type": t, "frames": fr, "start": h["to"] - fr if t != "cut" else h["to"], "direction": None}

    # ---- layout, motion, treatments
    def strips_over(a, b):
        return [s for s in strips if s["from"] < b and s["to"] > a]

    pan_i = 0
    last_motion = None

    def add_treatment(layer, tr, prio):
        """Insert a blur/dim window; never two overlapping on one layer (higher prio wins, lower is split)."""
        tr = dict(tr, _prio=prio)
        pieces = [tr]
        kept = []
        for ex in layer["bg"]:
            if ex["from"] < tr["to"] and ex["to"] > tr["from"] and ex["_prio"] < prio:
                for a_, b_ in ((ex["from"], tr["from"]), (tr["to"], ex["to"])):
                    if b_ > a_:
                        kept.append(dict(ex, **{"from": a_, "to": b_}))
            else:
                kept.append(ex)
        for ex in kept:
            if ex["_prio"] >= prio:
                nxt = []
                for pc in pieces:
                    if pc["from"] < ex["to"] and pc["to"] > ex["from"]:
                        for a_, b_ in ((pc["from"], ex["from"]), (ex["to"], pc["to"])):
                            if b_ > a_:
                                nxt.append(dict(pc, **{"from": a_, "to": b_}))
                    else:
                        nxt.append(pc)
                pieces = nxt
        layer["bg"] = sorted(kept + [p_ for p_ in pieces if p_["to"] > p_["from"]], key=lambda t: t["from"])

    for B in beats:
        roleR = R["roles"][B["role"]]
        L = B["base"]
        a = L["asset"]
        if L["track"] == "backdrop":
            bd = G["backdrop"]
            L["layout"] = {"fit": "cover", "heroWidthFrac": 1.0, "anchorX": 0.5, "anchorY": 0.5, "crop": None, "rotate": 0, "shadow": False}
            L["motion"] = {"scaleFrom": bd["scaleFrom"], "scaleTo": bd["scaleTo"], "panX": 0, "panY": 0, "ease": "linear"}
            L["bg"] = [{"from": L["from"], "to": L["to"] + L["exit"]["frames"], "blur": bd["blur"], "dim": bd["dim"], "ramp": 0,
                        "reason": "backdrop: blurred darkened enlarged copy", "_prio": 3}]
            L["z"] = 0
        else:
            mtype = next((t for t in roleR["clipMotions"] if t != last_motion), roleR["clipMotions"][0])
            last_motion = mtype
            mdef = G["clipMotions"][mtype]
            pan = 0
            if mdef["panX"]:
                pan = mdef["panX"] * (1 if pan_i % 2 == 0 else -1)
                pan_i += 1
            L["layout"] = {"fit": "cover", "heroWidthFrac": 1.0, "anchorX": 0.5, "anchorY": 0.5, "crop": None, "rotate": 0, "shadow": False}
            # Per-asset framing override (shared capability): brief.assetFraming[src] = {crop, anchorX, anchorY, reason}.
            # Keeps burnt-in titles/watermarks or a bad centre crop out of frame without touching the media.
            fr = brief.get("assetFraming", {}).get(a["src"])
            if fr:
                L["layout"].update({k: fr[k] for k in ("crop", "anchorX", "anchorY") if k in fr})
                L["framingReason"] = fr.get("reason", "")
            L["motion"] = {"scaleFrom": mdef["scaleFrom"], "scaleTo": mdef["scaleTo"], "panX": pan, "panY": 0, "ease": "linear"}
            L["motionType"] = mtype
            L["bg"] = []
            L["z"] = 1
        for j, h in enumerate(B["heroes"]):
            ha = h["asset"]
            if ha["kind"] == "video":
                raise Fail(f"{h['id']}: video heroes not supported; moving clips must be cover")
            frac = G["hookHeroWidthFrac"] if B["hook"] else roleR.get("imageWidthFrac", G["heroWidthFrac"])
            if frac < G["heroMinWidthFrac"]:
                raise Fail(f"{h['id']}: hero width {frac} < {G['heroMinWidthFrac']}")
            width = frac * W
            s = width / ha["mediaW"]
            crop = None
            over = strips_over(h["from"], h["to"])
            max_h = (G["hookHeroMaxHeightFrac"] if B["hook"] else G["heroMaxHeightFrac"]) * H
            if over:
                max_h = min(max_h, min(st["y"] for st in over) - G["heroStripGapPx"] - G["heroTopMarginPx"])
            disp_h = ha["mediaH"] * s
            if disp_h > max_h and not B["hook"]:
                ch = max_h / s
                y0 = round(max(0, (ha["mediaH"] - ch) * G["heroCropFocusY"]))
                crop = [0, y0, ha["mediaW"], round(y0 + ch)]
                disp_h = (crop[3] - crop[1]) * s
            cy_default = (G["hookHeroAnchorY"] if B["hook"] else G["heroDefaultAnchorY"]) * H
            cy = max(G["heroTopMarginPx"] + disp_h / 2, cy_default)
            if over:
                cy = min(cy, min(st["y"] for st in over) - G["heroStripGapPx"] - disp_h / 2)
                cy = max(cy, disp_h / 2 * 0.6)
            zoom = roleR["hookImageZoom"] if B["hook"] else roleR["imageZoom"]
            h["layout"] = {"fit": "hero", "heroWidthFrac": frac, "anchorX": 0.5, "anchorY": round(cy / H, 4), "crop": crop,
                           "rotate": 0 if B["hook"] else roleR["imageRotate"], "shadow": True}
            h["motion"] = {"scaleFrom": 1.0, "scaleTo": round(1 + zoom, 4), "panX": 0, "panY": 0,
                           "ease": "linear"}
            h["bg"] = []
            h["z"] = 10 + j
            h["track"] = "hero"
            # base is softened while the hero is up
    # base clips are softened while a hero insert is up (every base it overlaps, inside that base's own hold)
    hb = G["heroBackdrop"]
    for h in all_heroes:
        for B2 in beats:
            L2 = B2["base"]
            if L2["track"] != "base":
                continue
            a_, b_ = max(h["from"], L2["from"]), min(h["to"], L2["to"])
            if b_ > a_:
                add_treatment(L2, {"from": a_, "to": b_, "blur": hb["blur"], "dim": hb["dim"], "ramp": hb["ramp"],
                                   "reason": f"hero {h['id']} on screen"}, 1)
    # quote focus: only the base of the quote's own beat, from the strip start, <= maxS, ending at that beat's cut
    qf = G["quoteFocus"]
    max_focus = round(qf["maxS"] * fps * speed)
    focus_report = []
    for st in strips:
        if st["kind"] != "quote":
            continue
        B2 = next(x for x in beats if x["id"] == st["beatId"])
        L2 = B2["base"]
        a_, b_ = max(L2["from"], st["from"]), min(st["from"] + max_focus, B2["to"], st["to"])
        if b_ - a_ >= 2 * qf["ramp"]:
            add_treatment(L2, {"from": a_, "to": b_, "blur": qf["blur"], "dim": qf["dim"], "ramp": qf["ramp"],
                               "reason": f"quote focus for {st['id']}"}, 2)
        focus_report.append({"strip": st["id"], "layer": L2["id"], "src": f"{a_}-{b_}", "output_s": round((b_ - a_) / fps / speed, 3),
                             "strip_output_s": round((st["to"] - st["from"]) / fps / speed, 3)})
    checks["quote_focus"] = focus_report
    for B2 in beats:
        for L2 in [B2["base"]] + B2["heroes"]:
            tl = sorted(L2["bg"], key=lambda t: t["from"])
            for t1, t2 in zip(tl, tl[1:]):
                if t2["from"] < t1["to"]:
                    raise Fail(f"{L2['id']}: overlapping treatments {t1} {t2}")
            for t in L2["bg"]:
                t.pop("_prio", None)
    checks["treatments_never_stack"] = True

    # ---- accents on baked SFX peaks
    accents = []
    carriers = []
    flashes = 0
    hero_sync = {h["entrance"]["sfxPeak"]: h["id"] for B in beats for h in B["heroes"] if h["entrance"]["sfxPeak"] is not None}
    base_sync = {B["base"]["entrance"]["sfxPeak"]: B["base"]["id"] for B in beats if B["base"]["entrance"]["sfxPeak"] is not None}
    seen_frames = set()
    per_beat = {}
    for p in peaks:
        pk = p["peakFrame"]
        B = next((x for x in beats if x["from"] <= pk < x["to"]), None)
        if B is None:
            B = min(beats, key=lambda x: abs(x["from"] - pk))
        kind = R["roles"][B["role"]]["accent"].get(p["cls"])
        if kind == "flash" and flashes >= flash_budget:
            kind = None
        if kind and pk in seen_frames:
            carriers.append({"sfx": p["index"], "peak": pk, "carrier": "merged with accent at same frame"})
            continue
        if kind:
            spec = dict(R["accents"][kind])
            real_kind = spec.get("kind", kind)
            n = per_beat.get(B["id"], 0)
            inten = spec["intensity"] * (R["accents"]["repeatInBeatIntensity"] if n else 1)
            per_beat[B["id"]] = n + 1
            accents.append({"id": f"acc{len(accents):02d}", "frame": pk, "kind": real_kind, "frames": spec["frames"],
                            "intensity": round(inten, 4), "color": spec["color"], "scaleBump": spec["scaleBump"],
                            "sfx": {"index": p["index"], "name": p["name"], "peakFrame": pk, "peakSource": p["peakSource"], "event": p["event"]}})
            seen_frames.add(pk)
            if real_kind == "flash":
                flashes += 1
            carriers.append({"sfx": p["index"], "peak": pk, "carrier": f"accent {accents[-1]['id']} ({real_kind})"})
        else:
            c = hero_sync.get(pk) or base_sync.get(pk)
            carriers.append({"sfx": p["index"], "peak": pk, "carrier": f"entrance of {c}" if c else
                             ("merged with accent at same frame" if pk in seen_frames else "none (no visual event)")})
    checks["sfx_carriers"] = carriers
    checks["flash_count"] = flashes
    checks["flash_budget"] = flash_budget
    checks["base_cuts"] = len(beats)

    # ---- assemble beats, validate editorial rules
    out_beats = []
    zoom_report = []
    for B in beats:
        layers = []
        for L in [B["base"]] + B["heroes"]:
            a = L["asset"]
            if a["kind"] == "video":
                end = max(L["to"], L["exit"]["start"] + L["exit"]["frames"])
                need = a["clipIn"] + (end - L["from"]) / fps * a["rate"]
                if need > a["durationS"] + 1e-6:
                    raise Fail(f"{L['id']}: clip too short ({need:.2f}s needed, {a['durationS']}s)")
            if L["layout"]["fit"] == "card" and a["kind"] == "image":
                raise Fail(f"{L['id']}: image cards are refused; use hero or cover")
            if L["layout"]["fit"] == "cover" and L["track"] != "backdrop" and a["kind"] == "video":
                pass
            z = abs(L["motion"]["scaleTo"] / L["motion"]["scaleFrom"] - 1)
            minz = G["hookMinZoom"] if (B["hook"] and L["track"] == "hero") else G["minZoom"]
            if z + 1e-9 < minz:
                raise Fail(f"{L['id']}: zoom {z:.3f} < {minz}")
            zoom_report.append(f"{L['id']}: {L['motion']['scaleFrom']}->{L['motion']['scaleTo']} (+{z*100:.0f}%)")
            layers.append({"id": L["id"], "z": L["z"], "track": L["track"], "from": L["from"], "to": L["to"],
                           "asset": a, "layout": L["layout"], "entrance": L["entrance"], "motion": L["motion"],
                           "exit": L["exit"], "bg": L["bg"]})
        text = " ".join(w["word"] for w in words[B["w0"]:B["w1"] + 1])
        out_beats.append({"id": B["id"], "role": B["role"], "wordStart": B["w0"], "wordEnd": B["w1"], "text": text,
                          "from": B["from"], "to": B["to"], "hook": B["hook"], "layers": layers})
    checks["zoom"] = zoom_report
    hero_fracs = [L["layout"]["heroWidthFrac"] for b in out_beats for L in b["layers"] if L["track"] == "hero"]
    checks["hero_min_width_frac"] = min(hero_fracs) if hero_fracs else None
    checks["moving_clips_cover"] = all(L["layout"]["fit"] == "cover" for b in out_beats for L in b["layers"] if L["asset"]["kind"] == "video")
    quote_ok = all(any(t["reason"].startswith(f"quote focus for {s['id']}") for b in out_beats for L in b["layers"] for t in L["bg"])
                   for s in strips if s["kind"] == "quote")
    checks["quote_strips_have_focus"] = quote_ok
    if not quote_ok:
        raise Fail("a quote strip has no blur+dim focus")
    # source strips identical to KQ overlays
    for s in strips:
        if s["kind"] == "source":
            o = overlays_by_id[s["id"]]
            assert (o["heading"], o["text"], o["credit"], o["from"], o["to"]) == (s["heading"], s["text"], s["credit"], s["from"], s["to"])
    checks["source_strips_match_kq_overlays"] = [s["id"] for s in strips if s["kind"] == "source"]
    final = [c["text"] for c in cap_words[-4:]]
    checks["final_words"] = final
    checks["final_words_before_thumbnail"] = all(c["to"] <= thumbnail["fromFrame"] for c in cap_words)
    if final != ["JOJO", "SO", "SPECIAL", "SO"]:
        raise Fail(f"final words {final}")
    last_out = output_frames - 1
    checks["last_output_frame_source_frame"] = round(last_out * speed, 4)
    checks["thumbnail_visible_output_frames"] = [f for f in range(output_frames)
                                                 if thumbnail["fromFrame"] <= f * speed < thumbnail["toFrame"]]
    if not checks["thumbnail_visible_output_frames"]:
        raise Fail("thumbnail never visible at this speed")
    if "thumbnailExport" in inp:
        checks["thumbnail_matches_kq_export"] = sha256(public / thumbnail["src"]) == sha256(inp["thumbnailExport"])

    # ---- provenance
    files = [brief_path, recipe_path] + [inp[k] for k in sorted(inp)] + sorted({public / s for s in _media_cache})
    files += [public / f["src"] for f in brief["fonts"]] + [public / thumbnail["src"]]
    seen = set()
    prov = []
    for f in files:
        f = Path(f)
        if str(f) in seen:
            continue
        seen.add(str(f))
        prov.append({"path": str(f), "sha256": sha256(f)})

    return {
        "schemaVersion": SCHEMA_VERSION,
        "slug": brief["slug"],
        "styleFamily": brief["styleFamily"],
        "fps": fps, "width": W, "height": H,
        "sourceFrames": source_frames,
        "speed": speed,
        "outputFrames": output_frames,
        "publicDir": brief["publicDir"],
        "audio": brief["audio"],
        "wordTimings": {"src": str(inp["words"]), "count": len(words), "clock": "seconds at 1.0x -> source frames round(s*fps)"},
        "thumbnail": thumbnail,
        "beats": out_beats,
        "captions": captions,
        "strips": strips,
        "accents": accents,
        "creditLines": [{"from": c["from"], "to": c["to"], "text": c["text"]} for c in brief["creditLines"]],
        "provenance": {"compiler": str(HERE.relative_to(RENDERER.parent)), "recipe": str(recipe_path), "brief": str(brief_path), "inputs": prov},
        "checks": checks,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("brief", type=Path)
    ap.add_argument("--recipes", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    brief_path = a.brief.resolve()
    family = load(brief_path)["styleFamily"]
    recipe = (a.recipes or RENDERER / "recipes" / f"{family}.json").resolve()
    out = (a.out or brief_path.parent / "plan.json").resolve()
    try:
        plan = compile_plan(brief_path, recipe)
    except Fail as e:
        print(f"COMPILE FAILED: {e}", file=sys.stderr)
        sys.exit(1)
    out.write_text(json.dumps(plan, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {out}  beats={len(plan['beats'])} layers={sum(len(b['layers']) for b in plan['beats'])} "
          f"strips={len(plan['strips'])} accents={len(plan['accents'])} outputFrames={plan['outputFrames']} sha256={sha256(out)}")


if __name__ == "__main__":
    main()
