# Contributing

Thanks for looking. Small, focused pull requests are easiest to review.

- Run `python tests/run_all.py` (and `python tests/smoke_offline.py` if you touch stages 05 to 07) before opening a PR. Both need no API keys.
- Never commit API keys, `.env` files, personal data or media you do not have the right to redistribute (music, fonts, images). Channel configs in `config/` must stay fictional examples.
- Stages 02 to 04 call paid APIs. If you change them, say in the PR how you tested the change and what it cost.
- Keep new dependencies to a minimum; the core needs only `anthropic`, `requests` and `tzdata`.
- Bug reports: include the stage, the exact command, and the error text with any keys removed.
