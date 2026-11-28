# Poetry Reels: the playbook

Shelton (@k.arm_ainc) sends poems to the Telegram bot @tele_note_bot. A Zapier workflow ("Telegram poems to Drive inbox") saves every message as `msg-<id>.json` in the Google Drive folder **Poem Inbox** (`1OhkS2KJSxMlTyh2-U2Rt_oEKXaXVS4pJ`), and saves voice notes there as `msg-<id>-attachment.oga`. Photos can't pass through Telegram, so he shares them into Poem Inbox from the Google Drive app. An hourly Claude run turns them into Reels with `poetry/render_poem.py` and posts them to Instagram through Metricool.

## Reading the inbox

- List the files in Poem Inbox and skip every file ID already in `poetry/processed.txt`. Read each `msg-*.json` with Google Drive `download_file_content`, which saves it to disk; read that file.
- **A poem message** has `text`, or `caption` on a document. Its parts:
  - **Look:** the first line, if it is one word among `typewriter`/`type`, `book`, `night`. Default `type`.
  - **Title:** the next line that starts with `#`.
  - **Poem:** the rest. Telegram sends line breaks as `\n`.
- **`#music` messages** are Shelton's taste in songs, not poems. Append the text to `poetry/music_prefs.md` and add the file to processed.txt.
- **Voice note:** a message with a `voice` field, plus its `msg-<id>-attachment.oga`. Pair it with the nearest poem message within 10 minutes. Treat a voice note on its own, with no poem nearby, as unclaimed: leave it for the next run, and after 24 hours add it to processed.txt.
- **Background video:** any video file in Poem Inbox (`video/*`). Treat it like a photo, and prefer it over a photo when both are near the same poem. Pass it with `--photo`; the renderer crops it to 9:16, mutes it and loops it.
- **Photo:** any image file in Poem Inbox (`image/*`, not `msg-` named). Pair it with the poem created closest to it within 30 minutes; otherwise use it for the next poem that arrives, then add it to processed.txt.
- **Fresh poems:** if a poem is under 10 minutes old and no photo, video or voice note has arrived after it yet, still process it this run. Shelton doesn't want to wait an extra hour. Only skip it if a photo or video arrived in the last 2 minutes and might still be uploading.
- Download attachments with `download_file_content` (it saves to disk) and copy them to a work folder.

## Rendering

`python3 poetry/render_poem.py --poem poem.txt --look <look> --out poetry/out/YYYY-MM-DD/<slug>.mp4 [--photo bg.jpg] [--voice voice.oga]`

- `poem.txt` is `# Title` (if any), then the poem lines.
- No `--music` for now. Shelton's taste (see `poetry/music_prefs.md`) is mainstream indie: Frank Ocean, Harry Styles, Ben Howard. Those songs can only be added in the Instagram app, from its music library. Baking them into the video gets the Reel muted.
- Check one frame (`ffmpeg -ss 3 -i out.mp4 -frames:v 1 f.png`, then Read) for overflow. Commit and push the mp4. Check that its raw.githubusercontent.com URL returns 200.

## Posting (Metricool, brand blogId `8413648`, network instagram, type REEL)

- **Caption:** the title on its own line, then the first line of the poem followed by "…", then a blank line, then "Words by @k.arm_ainc", then a blank line, then 6 hashtags: `#poetry #poem #poetsofinstagram #writersofinstagram #poetrycommunity #spilledink`.
- **With a voice note:** `autoPublish: true`, published 15 minutes from now. His own voice is the audio. `isAiGenerated: false`.
- **Without a voice note:** `autoPublish: false`, set **5 minutes from now**, so the Metricool push reaches his phone as soon as the Reel is ready. Shelton wants poems ready to post straight away, not held for a set time. He opens it, adds a song in Instagram and posts. Pick one song from Instagram's library that fits the poem's mood, using his taste in `poetry/music_prefs.md`, and name it in the Telegram reply with a backup.

## After posting

- Add every handled Drive file (ID, name, short note) to `poetry/processed.txt`, then commit and push it. The Drive connector can't rename or move files Zapier created, so this list is the record of what's done.
- Reply on Telegram with Zapier Telegram `send_message`, chat_id `1713740912`, one short message per poem:
  - With voice: "Posted '<title>' (<look>) with your voice note. It goes live in ~15 min."
  - Without voice: "'<title>' (<look>) is ready. Your Metricool reminder arrives in about 5 minutes. Add the song '<song> – <artist>' (or any ↗ trending song) and post."
- If nothing is in the inbox, do nothing: no message, no commit.

## Rules

- Never change a word of the poem. Keep his spelling and line breaks exactly.
- Never post a message that isn't a poem (a greeting, a test, a question). Reply on Telegram asking whether it should be posted, add it to processed.txt, and move on.
