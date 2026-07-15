#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6.0"]
# ///
"""Generate a manual-upload manifest for theoria's built lesson videos.

For uploading by hand (YouTube Studio) rather than via the API. Reads the built
videos under ``build/<course>/<module>/videos/<Scene>.mp4`` and the course/module
manifests under ``courses/``. Writes ONE pair of files PER COURSE, into that
course's own build folder, in pedagogical order:

  * build/<course>/youtube_manifest.md   -- a checklist: the file to drag in, the
                              title and description to paste, one row per video.
  * build/<course>/youtube_uploads.json  -- the slug -> youtube_id mapping to fill
                              in as you go. Re-running MERGES: any youtube_id you
                              already typed is preserved; new videos are added.

Courses are discovered from the build folder: every ``build/<name>/`` that has a
matching ``courses/<name>/course.yaml`` gets its own files (so a newly built
course is picked up automatically). ``adhoc`` and the like are skipped.

    Video slug:  <course>/<module-slug>/<Scene>
    Playlist:    one per course (title from course.yaml)

Usage:
  uv run scripts/video_manifest.py                 # every built course
  uv run scripts/video_manifest.py --courses harmony-1   # just one
  uv run scripts/video_manifest.py --print         # also echo each checklist
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml


def _pretty(slug_or_camel: str) -> str:
    """A readable label from a kebab id ('four-part-setting') or a scene name
    ('FourPartSetting')."""
    if "-" in slug_or_camel or slug_or_camel.islower():
        words = slug_or_camel.replace("-", " ").split()
    else:  # CamelCase
        out, cur = [], ""
        for ch in slug_or_camel:
            if ch.isupper() and cur:
                out.append(cur)
                cur = ch
            else:
                cur += ch
        if cur:
            out.append(cur)
        words = [w.lower() for w in out]
    return " ".join(words).strip().capitalize() if words else slug_or_camel


def _lesson_title(content_path: Path, fallback: str) -> str:
    """First markdown heading of the lesson prose, else a prettified fallback."""
    if content_path.is_file():
        for line in content_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("#"):
                return line.lstrip("#").strip()
    return _pretty(fallback)


def discover(courses_dir: Path, build_dir: Path, courses: list[str]) -> list[dict]:
    """Ordered upload items: course.yaml module order, then module.yaml lesson
    order, then any leftover built scenes not tied to a lesson."""
    items: list[dict] = []
    for course in courses:
        course_yaml = courses_dir / course / "course.yaml"
        if not course_yaml.is_file():
            print(f"! skipping {course}: no {course_yaml}", file=sys.stderr)
            continue
        cmeta = yaml.safe_load(course_yaml.read_text(encoding="utf-8"))
        course_title = cmeta.get("title", course)
        book_work = (cmeta.get("book") or {}).get("work", "")

        for mentry in cmeta.get("modules", []):
            mslug = mentry["slug"]
            module_dir = courses_dir / course / "modules" / mslug
            videos_dir = build_dir / course / mslug / "videos"
            if not videos_dir.is_dir():
                continue
            module_num = mslug.split("-", 1)[0]
            mmeta = {}
            myaml = module_dir / "module.yaml"
            if myaml.is_file():
                mmeta = yaml.safe_load(myaml.read_text(encoding="utf-8")) or {}
            module_title = mmeta.get("title", mentry.get("title", mslug))

            seen: set[str] = set()

            def add(scene: str, lesson_title: str) -> None:
                mp4 = videos_dir / f"{scene}.mp4"
                if not mp4.is_file() or "_temp" in scene:
                    return
                seen.add(scene)
                desc = (
                    f"{course_title}\n"
                    f"Module {module_num}: {module_title}\n\n"
                    f"Part of {course_title}, a course of the theoria "
                    f"music-theory project.\n"
                )
                if book_work:
                    desc += f"Source: {book_work}\n"
                items.append(
                    {
                        "course": course,
                        "course_title": course_title,
                        "book_work": book_work,
                        "module": mslug,
                        "module_num": module_num,
                        "module_title": module_title,
                        "scene": scene,
                        "slug": f"{course}/{mslug}/{scene}",
                        "path": str(mp4),
                        "title": f"M{module_num} — {lesson_title}"[:100],
                        "description": desc,
                    }
                )

            for lesson in mmeta.get("lessons", []):
                scene = lesson.get("scene")
                if not scene:
                    continue
                cpath = module_dir / lesson.get("content", "")
                add(scene, _lesson_title(cpath, lesson.get("id", scene)))

            for mp4 in sorted(videos_dir.glob("*.mp4")):
                if mp4.stem not in seen:
                    add(mp4.stem, _pretty(mp4.stem))
    return items


def render_markdown(items: list[dict]) -> str:
    lines = [
        "# theoria — YouTube manual-upload checklist",
        "",
        "Upload each video by hand in YouTube Studio, in the order below, and add",
        "it to its course playlist. Paste the **Title** and **Description** shown.",
        "After each upload, put the 11-character video id into `youtube_uploads.json`",
        "(the `youtube_id` field for that slug — it's in the video's URL after `?v=`).",
        "",
    ]
    course = module = None
    for it in items:
        if it["course"] != course:
            course = it["course"]
            module = None
            lines += [
                f"## Playlist: {it['course_title']}",
                "",
                f"_Create a playlist named exactly_ **{it['course_title']}**"
                + (f" _— source: {it['book_work']}_" if it["book_work"] else ""),
                "",
            ]
        if it["module"] != module:
            module = it["module"]
            lines += [
                "",
                f"### M{it['module_num']} — {it['module_title']}",
                "",
                "<details><summary>Description to paste (same for this module)</summary>",
                "",
                "```",
                it["description"].rstrip(),
                "```",
                "",
                "</details>",
                "",
            ]
        lines += [
            f"- [ ] **{it['title']}**",
            f"  - file: `{it['path']}`",
            f"  - slug: `{it['slug']}`",
        ]
    lines.append("")
    return "\n".join(lines)


def merge_mapping(items: list[dict], existing: dict) -> dict:
    """Fresh mapping from discovery, preserving any youtube_id already filled in."""
    old_videos = existing.get("videos", {})
    old_playlists = existing.get("playlists", {})
    playlists: dict = {}
    videos: dict = {}
    for it in items:
        c = it["course"]
        if c not in playlists:
            pl = old_playlists.get(c, {})
            pid = pl.get("id", "")
            playlists[c] = {
                "id": pid,
                "title": it["course_title"],
                "url": f"https://www.youtube.com/playlist?list={pid}" if pid else "",
            }
        prev = old_videos.get(it["slug"], {})
        yid = prev.get("youtube_id", "")
        videos[it["slug"]] = {
            "youtube_id": yid,
            "title": it["title"],
            "course": c,
            "module": it["module"],
            "scene": it["scene"],
            "path": it["path"],
            "url": f"https://youtu.be/{yid}" if yid else "",
        }
    return {"playlists": playlists, "videos": videos}


def main() -> int:
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("--build-dir", type=Path, default=Path("build"))
    p.add_argument("--courses-dir", type=Path, default=Path("courses"))
    p.add_argument("--courses", nargs="+", help="limit to these courses (default: all built)")
    p.add_argument("--print", action="store_true", help="echo each checklist too")
    args = p.parse_args()

    if args.courses:
        courses = args.courses
    elif args.build_dir.is_dir():
        courses = sorted(
            d.name
            for d in args.build_dir.iterdir()
            if d.is_dir() and (args.courses_dir / d.name / "course.yaml").is_file()
        )
    else:
        courses = []
    if not courses:
        print(f"No built courses found under {args.build_dir}. Did you run `theoria build`?")
        return 1

    total = 0
    for course in courses:
        items = discover(args.courses_dir, args.build_dir, [course])
        if not items:
            print(f"! {course}: no built videos, skipping")
            continue
        out_dir = args.build_dir / course
        manifest_path = out_dir / "youtube_manifest.md"
        mapping_path = out_dir / "youtube_uploads.json"

        existing = json.loads(mapping_path.read_text()) if mapping_path.is_file() else {}
        mapping = merge_mapping(items, existing)
        mapping_path.write_text(
            json.dumps(mapping, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        md = render_markdown(items)
        manifest_path.write_text(md, encoding="utf-8")

        filled = sum(1 for v in mapping["videos"].values() if v["youtube_id"])
        print(f"{course}: {len(items)} videos -> {manifest_path} + {mapping_path} "
              f"({filled}/{len(items)} ids filled in)")
        total += len(items)
        if args.print:
            print("\n" + md)
    print(f"\n{total} videos across {len(courses)} course(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
