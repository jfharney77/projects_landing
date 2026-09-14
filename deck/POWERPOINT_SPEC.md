# PowerPoint Spec — Projects Landing

A spec for a slide deck that explains the Projects Landing project.

## Goal & audience
~8 slides / ~6 min. A short tour of the dashboard that catalogs the `fable5` workspace.

## Build notes
16:9; **python-pptx** or hand-author. `slides2video` can narrate it. Source: `../README.md`. Build with `python deck/build_deck.py` (writes `deck/projects_landing_deck.pptx`).

## Slide outline
1. **Title** — "Projects Landing — a live index of the fable5 workspace."
2. **The problem** — A workspace with ~20 project folders is hard to survey at a glance.
3. **What it is** — A full-stack app that lists the top-level project directories in `fable5`,
   summarizes each, and shows whether each has its own git repo.
4. **Architecture** — FastAPI backend scans `/home/john/fable5` top-level folders and generates
   per-project metadata; React + Vite frontend renders project cards.
5. **What a card shows** — name, summary, git-repo status (and room for more metadata).
6. **Workflow** — run backend + frontend (`scripts/`), open the UI, browse cards.
7. **Demo** — the card grid over the real workspace.
8. **Closing / roadmap** — richer per-project metadata; link `README.md`.

## Assets to capture
A screenshot of the card grid, one expanded card, and a tiny diagram (filesystem scan → API → cards).
