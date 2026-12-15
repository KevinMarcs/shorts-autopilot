# assets/

Nothing third-party is shipped in this repository.

- `fonts/` : put the font files used by `captions.font` here (see `fonts/README.md`).
- `<project_id>/music/` : royalty-free tracks for the background mix (stage 05). Optional; without tracks the video is narration only.
- `<project_id>/*.png|jpg` : optional fallback images used by stage 04 when an image request is blocked repeatedly.
- `music_manifest.json` : optional metadata per track filename (mood tags, `universal`, `trim_intro`, `intro_offset_sec`). The two entries in it are examples with invented filenames.

Only add files you have the right to use and redistribute. Check each track's license: many "free" libraries forbid re-uploading the track on its own or require attribution.
