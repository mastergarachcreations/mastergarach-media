# YouTube auto-poster: one-time setup

What this does: GitHub checks `youtube/queue.json` every day at 9:00 AM India time. It uploads **one** video, and only if that entry says `"approved": true` and its `post_on` date is today or earlier. After the upload it removes the video file from the repo and notes the post in `youtube/posted.json`.

Nothing is posted until you approve it. By default every upload is **private**.

## Part 1. Google (about 10 minutes, once)

1. Open https://console.cloud.google.com and sign in with the Google account that owns the channel. Create a project called `mastergarach-uploader`.
2. Menu > APIs & Services > Library. Search **YouTube Data API v3** and click **Enable**.
3. Menu > APIs & Services > **OAuth consent screen** (also called Google Auth Platform).
   - User type: **External**. App name: `Mastergarach uploader`. Add your email as support and developer contact.
   - Scopes: add `https://www.googleapis.com/auth/youtube.upload`.
   - Audience / test users: add your own Google email.
   - Then click **Publish app** (status must read "In production"). If you skip this, Google ends the sign-in after 7 days and uploads stop. The "unverified app" warning that appears later when you sign in is normal for your own app.
4. Menu > APIs & Services > **Credentials** > Create credentials > **OAuth client ID** > Application type **Desktop app**. Copy the **Client ID** and **Client secret**.

## Part 2. Get your refresh token (2 minutes, on your computer)

1. Download `get_refresh_token.py` from this repo folder.
2. In a terminal: `python3 get_refresh_token.py YOUR_CLIENT_ID YOUR_CLIENT_SECRET`
3. A Google page opens. Choose the account, then choose the channel **Mastergarach Creations** if it asks for a channel. Click Advanced > Continue if you see "Google hasn't verified this app", then Allow.
4. The terminal prints `YT_REFRESH_TOKEN = ...`. Keep it private. Do not paste it into any chat.

## Part 3. Add three secrets in GitHub

Repo > Settings > Secrets and variables > Actions > New repository secret. Add these names exactly:

| Name | Value |
|---|---|
| `YT_CLIENT_ID` | the Client ID |
| `YT_CLIENT_SECRET` | the Client secret |
| `YT_REFRESH_TOKEN` | the token from Part 2 |

## Part 4. Test it

1. Repo > Actions > **Post approved Short to YouTube** > Run workflow, tick **dry run**. It only checks the queue.
2. For the first real test, approve one entry with `"privacy": "private"`. Look at it in YouTube Studio.

## Public posts

The tool can upload as public (`"privacy": "public"` in the queue entry). Posting public through the API does not harm your account. Two things to know:

- Google may keep videos from a brand-new API project **private** until you pass its "API compliance audit" (a free form at https://support.google.com/youtube/contact/yt_api_form). If your test upload cannot be made public, that is the reason. Until then, open YouTube Studio and switch the video to Public by hand (10 seconds).
- Channel health depends on the content, not on how it was uploaded. Keep each Short different, with its own title and description.

## The queue file

`youtube/queue.json` is a list. Each entry:

```json
{
  "id": "2026-12-19-gods-1",
  "file": "queue/2026-12-19-gods-1.mp4",
  "title": "...", "description": "...", "tags": ["..."],
  "post_on": "2026-12-19",
  "privacy": "private",
  "approved": false
}
```

Set `approved` to `true` when you are happy. Use `publish_at` (for example `"2026-12-19T19:00:00+05:30"`) to have YouTube publish a private video at a set time.
