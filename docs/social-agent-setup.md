# Social Agent Setup

This setup creates one Copilot profile for each publishing platform:

- Instagram: `.github/agents/instagram-content.agent.md`
- TikTok: `.github/agents/tiktok-content.agent.md`
- YouTube: `.github/agents/youtube-content.agent.md`

## Fixed configuration

- Topic: football, primarily FC Barcelona and Lionel Messi
- Cadence: once daily
- Publishing mode: fully automatic
- Timezone: `Asia/Riyadh`

## Required platform setup

### Instagram

Create a Meta Developer app and configure Instagram professional account access.
Register OAuth redirect URLs and publish permissions, then store the encrypted or
server-side credentials outside this repository.

### TikTok

Create a TikTok Developer app and enable direct-post or content-posting access for the
account. Complete app review if required, register OAuth, and store credentials outside
this repository.

### YouTube

Create a Google Cloud project, enable YouTube Data API v3, configure OAuth consent,
create OAuth credentials for the channel owner, and store refresh tokens outside this
repository.

## Recommended secret storage

Use GitHub Actions repository or environment secrets for secret values. Never commit:

- OAuth client secrets
- Access or refresh tokens
- Cookies or session values
- Private keys or account passwords

The publishing implementation must validate credentials before generation and publishing,
verify every API response, and stop on authentication or unknown publish status.

## Before enabling fully automatic publishing

1. Confirm that each account is a business or creator account eligible for API publishing.
2. Complete platform app review and OAuth authorization.
3. Add only required publishing scopes.
4. Test publishing in each platform's sandbox or with a controlled test post.
5. Confirm API quotas and media requirements.
6. Protect the automation branch and signing or deployment secrets.
