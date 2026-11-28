# Daily sports Reels: the playbook

Every morning a scheduled Claude task follows this file. It researches overnight results and news, writes 3 Reels for each sports page, renders them with `engine/render.py`, uploads them here, schedules 2 per page in Buffer, sends the best one per page to Shelton as a 9 am reminder with a trending sound to add, and reports.

## Pages

| Page | Sport | Buffer channel ID | Audience clock |
|---|---|---|---|
| @nbyayyy | NBA | `6b0a41748541f09ecbcc76e9` | US Eastern |
| @nfl.mail | NFL | `6b0a41338541f09ecbcc7598` | US Eastern |
| @footy.stan | Football (Premier League first, then Champions League, La Liga, Serie A, AFCON/World Cup when on) | `6b0a40f18541f09ecbcc7402` | UK |

Buffer organization: `6b0a40606e45d57afbbfba35` ("My organization"), timezone Africa/Harare. The free plan allows 10 scheduled posts per channel at a time, so never queue more than 2 days ahead.

The poetry page (@k.arm_ainc, on Metricool) is not part of this pipeline. Shelton posts it himself with Poem Press.

## Posting slots (Harare time, CAT)

| Page | Slot 1 | Slot 2 | Slot 3 | Extra slots on big days |
|---|---|---|---|---|
| NBA | 16:00 (9 am ET) | 20:00 (1 pm ET) | 01:30 next day (6:30 pm ET, before tip-off) | 23:00 (4 pm ET) |
| NFL | 16:00 | 20:00 | 01:30 next day | 23:00; on Sundays also 18:30 (11:30 am ET, pre-kickoff) |
| Football | 10:00 (8 am UK) | 15:00 (1 pm UK) | 21:30 (7:30 pm UK) | 18:00 (4 pm UK) |

Default is 3 posts per page per day (2 automatic, 1 reminder). On a day a sport is "on fire" (buzzer-beater, 50-point game, upset, record, blockbuster trade or transfer, sacking, rivalry game) it can get up to 2 extra automatic posts, in the extra slots. Never more than 5 per page per day.

Before writing, list each channel's scheduled posts in Buffer. If a slot already has a post, skip that slot, and don't repeat a story that is already scheduled.

## The 3 daily posts per page

1. **Result recap** (score card). The most talked-about game from the last 24 hours: upset, comeback, close finish, blowout, or a big market team.
2. **Star or reaction post.** A hook about the night's standout player or the losing side's fans. Use the score banner if it's from a game, otherwise the `STAT OF THE NIGHT` tag.
3. **News or preview** (tag `BREAKING`, `REPORT`, `INJURY` or `TONIGHT`). The top story of the day, or tonight's biggest game with a question for the comments.

Extra posts on big days repeat types 1 or 3 for the next-biggest story.

NFL on non-game days (Tue, Wed, Fri, Sat): skip the recap. Use stats from the last game week, injury and roster news, power-ranking takes, and previews of the next game.

## Writing rules

Posts use the **hook card** (the renderer's default style). It shows a scoreboard banner at the top (or a tag such as `BREAKING` when there's no game), one big relatable hook, one grounding fact, and a punch. This keeps the structure of pages that do well, like daily.nfl.centre and shamelessballers, but without their reaction clips, so every joke has to land as text.

- **The joke has to work as text alone.** There's no reaction video, so never write "[Team] fans after…", "[Player] when…" or "POV:" captions. Those only work with a clip underneath. Use formats that are funny when read:
  - **List** (uses the `list` field, 3 items, each 2–5 words): "Things that lasted longer than the Knicks' lead:" / "A red light" / "A free throw" / "Your phone at 1%"
  - **Nobody / Team:** hook "Nobody:" with one list item, e.g. "The Bears: finding a new way to lose in the 4th"
  - **Ranking or tier** (`list`): "Worst collapses this season, ranked:"
  - **Debate question** that makes people comment: "Who's actually stopping OKC this year?" with 3 options in `list`
  - **Comparison:** "Giannis rebounds tonight: 23. Knicks starters combined: 14."
  - **Exaggerated headline:** "BREAKING: Knicks file missing person report for their defense"
  
  The hook is 4 to 14 words. Never a plain stat list, and never just the score.
- **Fact:** one short sentence that makes the joke land (the stat or news behind it). Under about 70 characters.
- **Punch:** under 20 characters. The reaction: "NOT AGAIN", "WE'RE SO BACK", "NOT AT MSG".
- **Score fields:** `left`/`right` = [abbreviation, points], winner usually first; add `left_record`/`right_record` (e.g. "9-1") when known.
- **Angles:** on big nights, do 2 or 3 different jokes on the biggest game (the loser, the winner, the star player) in different formats, instead of 3 unrelated stories. The other slot goes to news or a preview.
- **Caption:** 2 to 3 sentences of real context, then one question that invites a comment, then 4 to 6 hashtags (sport, both teams, the player, one meme tag).
- **Accent colour:** the primary colour of the team the joke is about. If that colour is very dark (navy, dark purple), use the team's lighter secondary colour.
- **Tone:** banter about play and results, all teams and no favourites. Never attack anyone for anything outside the game: no jokes about race, religion, family, health beyond a reported injury, or private life. No slurs.
- The older stat-list card is still there (`"style": "stats"`) for record-breaking stat nights only.

## Fact rules (non-negotiable)

- Scores and box-score stats come only from the `fetch_sports_data` tool (`scores`, then `game_stats` for the game id). Copy numbers exactly.
- News comes only from today's WebSearch results, confirmed by at least one major outlet (ESPN, The Athletic, NBA.com, NFL.com, BBC Sport, Sky Sports, Reuters, AP, the club or league). Unconfirmed reports are labelled `REPORT` and the caption names the outlet ("per ESPN").
- Never invent quotes, numbers, trades or injuries. If something can't be confirmed, drop the story and pick another.
- Check that a game is actually final (`status: closed` or `complete`) before writing a recap.

## Visual rules

- Only use `engine/render.py` output: text, numbers, team colours and the page handle.
- No logos, player photos, broadcast footage, music or meme clips. That keeps copyright matching from muting or hiding posts.

## Files and links

- Specs and videos go in `YYYY-MM-DD/` named `<page>-<slug>.json` and `<page>-<slug>.mp4` (e.g. `2026-11-29/nba-lal-sas.mp4`).
- Render: `python3 engine/render.py YYYY-MM-DD/nba-lal-sas.json YYYY-MM-DD/nba-lal-sas.mp4`
- Public video URL: `https://raw.githubusercontent.com/Shelton03/reels/main/YYYY-MM-DD/<file>.mp4`
- Commit and push before creating Buffer posts, then check the URL returns HTTP 200.

## Publishing

Each page gets **3 posts a day**: 2 automatic and silent, 1 "best post" sent to Shelton as a reminder so he can add a trending sound in the Instagram app. Shelton approved this on 28 Nov 2026.

1. **Pick the best post** for each page: the one most likely to spread (the biggest game or story, the funniest joke).
2. **Research a trending sound for it.** WebSearch this week's trending Instagram Reels audio lists (Later, Buffer, Hootsuite, Instagram's @creators). Pick one sound that fits the joke; ideally the sound is part of the joke (a dramatic sound on a collapse, a celebration song on a win). Give the exact search text to type in Instagram's audio search, plus a backup: "or any sound with the ↗ trending arrow".
3. **Schedule the 2 others automatically and silently**: `mode: customScheduled`, `dueAt` = their slots in +02:00, `schedulingType: automatic`, Instagram `type: reel`, `shouldShareToFeed: true`. Slots that have passed or are under 30 minutes away move to the next free slot or are dropped.
4. **Send the best post as a Buffer reminder at 09:00 Harare that day** (`schedulingType: notification`, `mode: customScheduled`, `dueAt` 09:00+02:00, or 30 minutes from now if 09:00 has passed). Shelton opens it in Instagram, adds the sound, and uses Instagram's scheduler to post it at its prime slot: football 15:00, NBA and NFL 16:00 Harare.
5. **Quality gate** before anything is scheduled: every fact checked against the fact rules, every cover PNG checked for overflow, nothing repeated from posts already scheduled. Drop a post that fails rather than post something wrong.
6. **Report:** one short message with each page's 3 posts (time and hook). For the 3 best posts, give the sound to use and the time to schedule them in Instagram. Add the GitHub folder link.

## Weekly review (Mondays)

Pull `get_aggregated_post_metrics` per channel for the last 7 days (and per-post views from Instagram insights if available). Note which post types and slots got the most views and shares, and tell Shelton in two or three lines what to change: more of what works, fewer of what doesn't.
