# connector-skills

Connector skills for external services, callable by Claude Code agents.

## Skills

- **google-drive** — list / search / read / download / modify your Google Drive
  via a self-contained Python CLI over the official Drive API.

## Setup

See `skills/google-drive/references/setup-oauth.md` for one-time OAuth setup.

Credentials and tokens are stored in `~/.connector-skills/` and never committed.
