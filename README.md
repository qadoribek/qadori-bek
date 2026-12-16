# qadori-bek

Copilot social-media agents for Instagram, TikTok, and YouTube.

The repository contains platform-specific agent profiles in `.github/agents/`, a daily
publishing workflow in `.github/workflows/daily-social-publishing.yml`, and setup
instructions in `docs/social-agent-setup.md`.

## Content policy

- Primary topics: football, FC Barcelona, and Lionel Messi.
- Generate original, factually accurate posts; do not invent match results, quotes,
  transfers, or career milestones.
- Clearly separate commentary and predictions from established facts.
- Do not imply an official, sponsored, or personal relationship with players,
  clubs, brands, or organizations unless that relationship is documented.
- Use licensed media or content approved for redistribution.

## Publishing configuration

- Cadence: one post per day.
- Timezone: Asia/Riyadh (Saudi Arabia Standard Time).
- Posting mode: fully automatic after API credentials and platform approvals are configured.
- Platforms: Instagram, TikTok, YouTube.

The workflow is scheduled for 7:00 PM in Saudi Arabia (`16:00 UTC`). It runs from the
default branch and will stop before generating or publishing unless all required secrets
and platform access are configured.
