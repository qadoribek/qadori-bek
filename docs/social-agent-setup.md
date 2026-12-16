# Social Agent Setup

This setup has one Copilot profile for each publishing platform and a scheduled GitHub
Actions publisher:

- Instagram: `.github/agents/instagram-content.agent.md`
- TikTok: `.github/agents/tiktok-content.agent.md`
- YouTube: `.github/agents/youtube-content.agent.md`
- Publisher: `.github/workflows/daily-social-publishing.yml`

## Fixed configuration

- Topic: football, primarily FC Barcelona and Lionel Messi
- Cadence: once daily, scheduled for 7:00 PM `Asia/Riyadh` (`16:00 UTC`)
- Publishing mode: fully automatic
- Timezone: `Asia/Riyadh` (Saudi Arabia has no daylight-saving changes)
- Media: generated text-led image/video; no player likenesses, club logos, or copyrighted footage

## Required platform setup

### Instagram

Create a Meta Developer app and connect an Instagram professional account linked to a
Facebook Page. Complete OAuth authorization with the Instagram publishing permission
required by your Graph API version, then obtain the Instagram professional account ID
and a valid access token.

### TikTok

Create a TikTok Developer app, enable the Content Posting API and direct posting, then
authorize the account with the video publishing/upload scopes. Complete TikTok's app
audit before expecting public posts; unaudited apps may be restricted to private posts.
The workflow refreshes its access token from the configured refresh token.

### YouTube

Create a Google Cloud project, enable YouTube Data API v3, configure OAuth consent,
authorize the channel owner with the YouTube upload scope, and retain the OAuth refresh
token.

## Configure GitHub

Merge the workflow to the repository's default branch (`main`); scheduled workflows do
not run from an unmerged feature branch. In repository **Settings → Secrets and variables
→ Actions**, create these repository secrets:

| Secret | Value |
| --- | --- |
| `OPENAI_API_KEY` | OpenAI API key for generating the daily copy |
| `CLOUDINARY_CLOUD_NAME` | Cloudinary cloud name |
| `CLOUDINARY_API_KEY` | Cloudinary API key |
| `CLOUDINARY_API_SECRET` | Cloudinary API secret |
| `INSTAGRAM_USER_ID` | Instagram professional account ID |
| `INSTAGRAM_ACCESS_TOKEN` | Instagram publishing access token |
| `TIKTOK_CLIENT_KEY` | TikTok app client key |
| `TIKTOK_CLIENT_SECRET` | TikTok app client secret |
| `TIKTOK_REFRESH_TOKEN` | TikTok account OAuth refresh token |
| `YOUTUBE_CLIENT_ID` | Google OAuth client ID |
| `YOUTUBE_CLIENT_SECRET` | Google OAuth client secret |
| `YOUTUBE_REFRESH_TOKEN` | YouTube channel OAuth refresh token |

Also add the non-secret Actions repository variable `META_GRAPH_API_VERSION` with a
currently supported Meta Graph API version (for example, `vXX.0` replaced with the
version available to your app). The run validates required settings before generating
content. A manual run is available under **Actions → Daily social publishing → Run
workflow** after configuration.

The first scheduled run after merging is at 7 PM Riyadh time. GitHub may delay scheduled
workflow starts during periods of high load, and app reviews or account authorization
can take longer than a day; therefore the schedule alone cannot guarantee publication by
a specific deadline.

## Recommended secret storage

Use GitHub Actions repository or environment secrets for secret values. Never commit:

- OAuth client secrets
- Access or refresh tokens
- Cookies or session values
- Private keys or account passwords

The publisher validates required settings before generation, verifies platform API
responses, and stops on authentication errors or unknown publish status. It does not
automatically retry uncertain publication requests, to avoid duplicate posts.
Instagram access tokens and TikTok refresh tokens may expire or rotate; monitor failed
workflow runs and refresh the corresponding Actions secret when the platform requires
it. The workflow does not modify repository secrets.

## Before enabling fully automatic publishing

1. Confirm that each account is a business or creator account eligible for API publishing.
2. Complete platform app review and OAuth authorization.
3. Add only required publishing scopes.
4. Test publishing in each platform's sandbox or with a controlled test post.
5. Confirm API quotas and media requirements.
6. Protect the automation branch and signing or deployment secrets.
