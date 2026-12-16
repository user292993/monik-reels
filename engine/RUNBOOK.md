# Runbook: one video per brand every 8 hours

## CORE CONFIDENCE IS STOPPED (owner request 2026-12-16: "Stop all uploads on TikTok except for Arina Serzante")
This overrides every Core Confidence instruction below. Do not write, render, post or read statistics for Core Confidence, and do not mention it in the report. Nothing is ever uploaded to TikTok, Arina included (see the next section). Runs cover Arina Serzante (step 7) and YouTube (step 8) only. The Core sections stay as reference in case the owner asks to start it again.

## ARINA SERZANTE: MAKE THE VIDEO, NEVER UPLOAD IT (owner request 2026-12-17: "Don't Upload Arina Serzante yourself anymore, tell me the upload is ready and send me the ready file")
This overrides every Arina posting instruction below. Never post, schedule, queue or draft an Arina video through Buffer, Metricool, vidIQ, Windsor or anything else. Render it, send the owner the mp4 with the caption to paste, and the owner uploads it. See "Hand over" in step 7.

## MONIK ACADEMY IS PAUSED (owner request 2026-12-15: "Skip monik academy completely from now on")
This overrides every MONIK instruction below and in the scheduled task's text. Do not write, render, post, retry (including monik-020) or read statistics for MONIK ACADEMY, on TikTok or Instagram, and do not mention it in the report. The MONIK sections stay only as reference in case the owner asks to start it again. Runs cover Arina Serzante and YouTube only.

Each run makes and posts **one new video for MONIK ACADEMY** and **one for Core Confidence**, after checking how earlier videos performed. Work in this order and keep it efficient: no extra renders, no full-video reviews.

## THE GOAL (owner, 2026-12-14): keep people watching as long as possible
Every decision serves one number: **people staying until the end of the video** (completion), measured as average watch time and % of the video watched. Views follow from it. Before rendering, check the spec against "Retention rules" (15-20 s, contrast in second 0-1, something new every 1.5-2 s, open loop until the payoff, payoff by second 8-10, a loop-back ending). In learnings.md, judge every video first by % watched (avg watch time / length), then views, then comments/shares. MONIK TikTok watch time: Windsor.ai `tiktok_organic`, account `_000XcockGsHnd1aXPMSm3I13hIS4cveuS1i` (Metricool returns no TikTok watch time), same fields as Core.

**Change proposals need the owner's OK (owner request 2026-12-14).** When the stats or a video analysis suggest a change to an account's format, style, length, hooks, structure or rules to make more people watch to the end: do NOT apply it yourself. Add it to `engine/proposals.md` (date, account, what to change, why, with the numbers behind it, status `waiting`) and include it in the final SendUserMessage as a short question the owner can answer yes or no. Apply only proposals marked `approved` in proposals.md (when the owner approves in a session, that session marks it `approved`, writes the rule into this runbook and pushes; `rejected` ones are never proposed again). Normal choices inside the existing rules (topic, hook wording, which look/structure from the rotation) don't need approval.

## 0. Setup (fresh session)

1. Attach the repo with push access (add_repo user292993/monik-reels, access "push"), clone it to `/home/claude/monik-reels`.
2. `bash /home/claude/monik-reels/engine/setup.sh`

## 1. Check statistics and learn (5 minutes max)

- Read `engine/history.json` and `engine/learnings.md`.
- MONIK ACADEMY (TikTok @monikacademy, Instagram monik_academy_): Metricool brand `8690898`. Use Metricool analytics tools (getAnalyticsAvailableMetrics, then getAnalyticsDataByMetrics) for per-post views/plays, average watch time, likes, comments, shares, saves for posts of the last 14 days.
- Core Confidence (TikTok coreconfidence_official): Windsor.ai social media connector, connector `tiktok_organic`, account `_000cqBZDUB0K6ulnlrnWMeFTKQAI8ooU4Ov`. Call get_fields first, then get_data for video-level views, likes, comments, shares, average watch time, last 14 days. (Buffer analytics needs a paid plan; don't use it.)
- Match posts to `history.json` entries by date and caption.
- Add 1–3 lines to the top of `learnings.md`: which hooks/formats/topics/lengths beat the average and which lost, and what you'll do next. Judge only posts older than 24 hours. Don't over-react to one post; look for patterns across several.
- Use the learnings: repeat winning formats with new topics, drop losing ones, and still keep about 1 in 4 videos as an experiment with a new format or hook style.

## 2. Write the two specs

Create `engine/specs/<brand>-NNN.json` (next number from history). Format: see `specs/monik-001.json` and `specs/core-001.json`.

Scene types:
- `title`: `lines` (1–2 short lines, ALL CAPS), `colors` (white/green/gold/red), optional `icon` (car, yacht, burger, laptop, alarm, trophy, insole, phone, person), optional `label` (top heading).
- `chat`: `chat_title`, `messages` [[sender, text], ...]; sender "me" = the hero (right side).
- `split`: `left`/`right` = [small heading, big text, optional subtext, optional icon], e.g. THEN vs NOW.
- `counter`: `top`, `from`, `to`, `prefix`, `suffix`, `bottom`.
- `list`: `label`, `items` (start an item with "x " to mark it red/wrong).
- `orders`: `label`, `product`, `count` (new-order notifications, marked "Illustration").
- `height`: `label`, `cm` (before/after height comparison; Core Confidence only).
- `ask`: an engagement question card ("COMMENT BELOW" + speech bubble). `lines` (the question, ALL CAPS, 1–2 short lines), `say`.
- `cta`: MONIK: `keyword` "E-COMMERCE" (comment box). Core: `"mode": "bio"`, `lines` ["HEIGHT BOOSTER", "LINK IN BIO"], `icon` "insole".
- Every scene needs `say` (the voiceover). Optional: `say_tts` (pronunciation variant), `hl` / `hl_red` (caption words to colour), `drop: true` on the turning-point scene (music drop), `pause`.
- Voice (owner request 2026-12-10, replaces the deep voice): a normal male voice, a bit faster: `"voice": "am_michael", "speed": 1.25, "pitch": 1.0` on every MONIK and Core spec (also in neon videos; ignore older `"speed": 1.18`).
- Sentences: end every sentence with . ? or ! inside `say`. (MONIK: voiced per scene in one pass, see "MONIK voiceover: fluent, natural sentences".) For Core and YouTube the engine voices each sentence on its own with a short breath between, so "Only 1 in 7 men is 6 feet tall. Are you? Comment your height." is read as three sentences. Never write a run-on like "1 in 7 men is 6 feet tall are you comment your height". Aim for 15–20 seconds, 5–7 scenes (updated 2026-12-14). The first scene is the hook: it must be understandable in 1 second, both spoken and on screen.

### Storytelling, easy language and the hook (both brands, every video; the owner's top priority)
The owner wants videos that are easy to understand and told like a good storyteller, with a strong hook. Check every spec against this before rendering.

**Easy language**
- Use words a 12-year-old knows. No jargon (no "ROAS", "conversion", "CTR", "funnel", "optimise"). If a technical idea is needed, say it plainly: "she changed the photos", not "she optimised the creatives".
- Short sentences: at most about 12 words, one idea per sentence, one idea per scene.
- Write it the way you'd tell a friend: "So she tried again." Avoid stiff phrases like "furthermore" or "it is important to".
- Top text (owner request 2026-12-10): the on-screen `lines` are KEYWORDS only, never full sentences: 1–3 words per line, max 2 lines (e.g. ["RED-HOT METAL", "ICE WATER?"], ["ZERO SALES"], ["+5 CM"]). The subtitles at the bottom already carry the full sentence.
- Self-check: read every `say` line out loud in your head. If a sentence needs reading twice, rewrite it.

**Storytelling**
- One hero (give them a simple first name, e.g. Lena, Tom, Sara, Max), one clear want, one problem, one turning point, one payoff. Tell it in order. Leave out any side plots.
- Use concrete, visual details a viewer can picture: "11 pm, in his car, after his shift", not "after work one day".
- Keep viewers watching with small cliffhangers between scenes: "But then…", "That's when she noticed something.", "He almost quit. Almost."
- The payoff must answer the question the hook raised, near the end, before the `ask` scene.
- MONIK: the story stays clearly fictional ("Imagine…", "This is Lena. She's made up, but maybe you know her."). Caption still ends "(Fictional story. Results vary.)". The turning point is always learning and effort.
- Core Confidence: tell a short, relatable everyday scene about a guy (a group photo, a first date, a wedding, a job interview), then the product as the simple fix. Use a true fact inside the story where it fits. Never present the hero as a real customer, never call it a review, and make no claims beyond "+3, +5 or +7 cm while you wear them".

**The hook (scene 1)**
- In under 2 seconds it must raise a question the viewer wants answered. Start in the middle of the action or with the surprising ending, not with background.
- Hook patterns that work: conflict already happening ("His friends laughed when he quit his job."), surprising result first ("She sold more after she deleted half her page."), an awkward moment ("In every group photo, Tom stands on his toes."), a direct challenge ("You'll pick wrong. Watch.").
- Bad hooks: background setup ("Two years ago, there was a guy…"), plain statistics with no person or tension, anything that needs the next scene to make sense.
- Spoken hook and on-screen text say the same thing. Max 10 spoken words.

Example (MONIK, tone only, don't reuse): "His friends laughed when he quit the burger shop." → "This is Tom. He's made up. But you might know him." → "His first store? Zero sales in a month." → "So every night he learned one thing. How to pick a product. How to write a page people trust." → "But then, one morning, his phone buzzed." → ask: "Would you have laughed at Tom?" → cta.

Example (Core, tone only): "In every group photo, Max stands on his toes." → "He's 5'7. His friends are all taller." → "At his brother's wedding, he didn't want that again." → "So he put Height Booster insoles in his shoes. Plus 5 centimetres. Nobody could see them." → "In the photo, he just stood there. Relaxed." → ask: "Do you stand on your toes in photos?" → cta.

### Viral structure: triple hook + open and close loops (owner request 2026-12-10, MONIK and Core, every video; overrides older hook advice where they clash)
From the owner's reference video ("метод тройного хука": a hook that is physically impossible to scroll past):
1. **Context, instantly.** Within the first half of the first sentence the viewer must know what the video is about. Say it, show it (the neon visual), write it on screen (`lines`) and put it in the caption/title at the same time: all four say the same thing. Never start with a setup that only makes sense later.
2. **Interest (the bait).** Right after the context, give a reason to keep listening in ONE of three ways: a proof or a number that backs what you're about to say ("Only 1 in 7 men is 6 feet."), a specific pain or desire ("You stand on your toes in every photo."), or something unexpected/shocking.
3. **The twist (the strike).** Like fishing: the hook goes one way, then you pull the other way. Just as the viewer leans in, say something that turns the direction around ("Your genes decide your height. But not how tall you stand in the photo.", "The scary thing saved you. The safe thing did nothing."). Context → interest → twist all happen in the first 2–3 sentences.
- Self-check: read your first one or two sentences on their own. Is the topic clear immediately? Is there a reason to keep listening? Is there a turn? If not, rewrite before rendering.

**Open and close loops** (keep them watching to the end):
- Every few seconds, open a question the viewer wants answered ("But that's not the crazy part.", "Remember that number. You'll need it.", "Why? I'll show you in a second.") and close it later in the video. Open the next loop BEFORE you close the current one, so there is always one question hanging.
- The hook's loop is closed only near the end (the payoff), just before the `ask`. Never leave a loop unanswered inside the video: viewers feel tricked.
- The `ask` opens a final loop in the comments (a question they answer with their own number or opinion). For multi-part ideas, end with "Follow for part 2" and actually make part 2 in a later run (log `part` in history.json).

**Height reference (owner's example of a good height video, Core):** an interactive calculation the viewer does with you: "Your dad is 5'6". Your mum, 5'1". How tall are you? Comment what you get." → the formula on screen, step by step ((dad + mum) / 2 + 6.5 cm for boys, ±8 cm) → the result as a "target height" → "Come on: your dad's height, your mum's, and yours in the comments. Follow for part 2." Why it works: the viewer participates (does the math for his own family), every step opens a small loop, and the comment ask is easy and personal. For Core use it honestly: the mid-parental formula is a real estimate with a wide range; never say the insoles change natural height. The twist fits naturally: "Your genes gave you a number. Your shoes can add 3, 5 or 7 cm to it." Neon scenes: `ring` / `words` for the numbers, `tall` for the product moment.

### Emotion (owner request 2026-12-10, every video, all three accounts)
Every video must make the viewer feel something strong: anger, sadness, frustration, embarrassment, then relief or pride. Pick ONE main emotion per video before writing, and write it in history.json (`emotion` field) so the learnings can compare which emotion performs best.
- Show the feeling with a concrete moment, don't name it: "His dad looked at the flop and said nothing." hits harder than "he was sad".
- Anger: being laughed at, a boss who doesn't care, "get a real job", wasted years in the wheel, being told no.
- Sadness: the friend who gave up, the empty notification screen at 2 am, the photo he cropped himself out of, missing out.
- Embarrassment (great for Core): heels on a first date, standing on toes in photos, being the shortest in the group chat pic.
- Then the turn: relief, pride, "they're not laughing now". The ending feeling should be hope, so viewers comment.
- Music, pauses (`pause` 0.4–0.6 before the turning point), red words for the painful line and a slower sentence at the low point help the emotion land.
- Keep it honest: fictional stories stay clearly fictional (MONIK), no fake facts, no health claims (Core), no invented facts about Arina.

### TikTok slang tone (owner request 2026-12-09, both brands)
- Talk like a friend on TikTok: "bro", "you and bro", "no cap", "lowkey", "POV", "it's giving", "real ones know". Use 1–3 slang words per video, never so many it gets hard to follow. Easy-language rules still apply.
- MONIK: use the school vs. building contrast: "Everyone's in class. You and bro are building a store.", "School won't teach you how to sell online.", "University teaches theory. We learn to sell." Cartoon labels can be "YOU" / "BRO".
- Core Confidence: same friendly slang ("bro, stop standing on your toes", "no cap, nobody could tell"), but about height and confidence, not e-commerce.
- MONIK (owner decision 2026-12-09, after being told about the platform and ad-law risk): the lines "Everyone will be in school, but we will be rich" and "University doesn't bring as much as e-commerce" may be used word for word. Say them as the hero's or bro's words inside the fictional story, and keep the caption ending "(Fictional story. Results vary.)". Still no specific money amounts, no guarantees, no timelines.

### Engagement questions (both brands, every video)
- Every video gets exactly one `ask` scene, usually right before the `cta` (or right after the hook as an experiment), plus the same question in the caption.
- Make it a genuine, easy, personal question people want to answer: e.g. Core Confidence: "Comment your height and age", "What height would you want to be?", "Shorter or taller than your dad?"; MONIK: "Would you have laughed at him?", "What would you sell first?", "Day 1 or day 100 of your store?".
- Rotate questions and log which one was used in history.json (`ask` field) so the learnings can compare comment counts.
- Avoid the bait Instagram and TikTok demote: no "like if…", "tag 3 friends", "comment YES", "share or bad luck", no vote-by-reaction.

### MONIK voiceover: fluent, natural sentences (owner request 2026-12-14 night: "he is saying weird and unclear stuff sometimes. Make the voiceover fluent and normal with correct sentences and emphasis"; overrides older MONIK voice/slang/sentence rules where they clash)
The engine now voices each MONIK scene in ONE pass (natural intonation across sentences) at speed 1.15, and `_fluent_text()` cleans what the voice misreads. Write every MONIK `say` so it sounds like a normal person telling a friend a story:
- Correct, complete sentences with a subject and a verb, usually 6-14 words. No chains of fragments ("Me and bro. Day 1. Zero orders." / "Then, one night." / "Fast and hot."): join them with and / but / so ("Day one of escaping the matrix, and we have zero orders."). At most one deliberate one-word reaction per video.
- Emphasis: put the word that matters at the END of the sentence, where English stresses it naturally ("...and nobody bought."). Real questions end with "?" so the voice rises. Use commas only where a speaker would really pause; never add commas to force pronunciation.
- No shorthand the voice mangles: never "POV" (read as "pahv"), "#", "&", "%", "$", "no cap", "lowkey", "it's giving". "bro" is fine (theme). Numbers and times as words in `say`: "day one", "two in the morning", "a thousand". No ALL CAPS words in `say`.
- CTA: `say` "Learn e-commerce with MONIK Academy. Comment e-commerce for more information." with NO `say_tts` (the engine fixes the pronunciation; the old comma version sounded choppy).
- Length still 15-20 s target: fewer ideas, not shorter sentences. About 45-55 spoken words including the CTA, 6 scenes.
- Self-check before rendering: read all `say` lines in a row as one paragraph. If any sentence sounds like a robot, a headline or a text message, rewrite it as spoken English.
- Example (monik-019 rewritten): "Day one of escaping the matrix, and we have zero orders." / "Bro texts me at two in the morning: still nothing." / "A thousand people looked, and nobody bought. Can you guess why?" / "Our photos were blurry, so we learned to take real ones. And one night, our first order came in." / "Did you guess it? Tell me what you would fix first." / CTA.

### MONIK ACADEMY theme: "me and bro escaping the matrix" (owner request 2026-12-14; the frame for EVERY MONIK video)
- Every MONIK video is an episode of one running story: YOU (me) and BRO trying to escape the matrix. The matrix = the loop everyone is stuck in (alarm, school or the 9-5, scrolling, same day again). The way out = learning to sell online, one skill at a time. Recurring characters + episodes make people stay and come back: number them ("Day 1", "Day 12", "Part 3") and log `episode` in history.json; end some with "Follow for day N" and really make day N later.
- Visual: the new neon `matrix` set (falling wall of routine words: 9-5, ALARM, BOSS, BILLS, SCROLL, REPEAT...; YOU in red, BRO in white; at `turn` a glowing gap opens; `"escape": true` walks them out). Use it for the hook (with `"instant": true`) or the turning point, mixed with `versus` (YOUR DAY vs BRO'S DAY, THE MATRIX vs YOUR STORE), `ring`/`counter` (orders, days), `spot`, `path`.
- Hook examples (e-commerce from the first second, 15-20 s total): "Me and bro, day 1 of escaping the matrix. Zero orders." / "The matrix wants you scrolling. Bro's building a store." / "Same alarm. Same bus. Same day. Me and bro are out." / "Day 30 of escaping the matrix. Bro wanted to quit."
- Story beats stay the course message: they get stuck, someone laughs, bro almost quits, they keep learning (product, photos, page, ads), first order lands. Clearly fictional, no money amounts, no "rich", no guarantees.
- Moderation: "escaping the matrix" is fine in the voice, on screen and in the caption text, but never as a hashtag (#escapethematrix is tied to banned get-rich content) and no "red pill / blue pill", no references to real influencers. Hashtags stay #ecommerce #onlinestore #sidehustle #shopify.
- Physics/curiosity hooks are dropped for MONIK while this theme runs (replaces the "1 in 4" test).

### Retention rules from the vidIQ outlier analysis (owner approved 2026-12-14; MONIK + Core; override older length/hook rules where they clash)
Analysed: @autods "DROPSHIPPING vs AI DROPSHIPPING" (73K views, 30x its median; dark background, stick figures, a split screen: almost our neon style), @factopia_official "why being short is an advantage" (12M, 4,389x), @itsjaydendo height insoles skit (1.2M, 188x), @heightheory height animation (1.1M). What they all do and we didn't:
1. **Length 15-20 s** (MONIK and Core). 5-7 scenes, about 35-50 spoken words in total. Completion rate decides reach; at 31-38 s most viewers left before half.
2. **The picture answers the hook in second 0-1.** Start on a contrast you can SEE: the new neon `versus` set (split screen, left = hard way in red, right = better way, glow burst at `turn`; `tags` puts stat cards over the figures, e.g. ["5'7", "5'10"] red vs green; `rise` lifts the right figure on gold insoles). Use `"instant": true` on the hook scene so the top text is there from frame 1. Never promise a visual the engine can't show (no explosions, water, lightning, glass).
3. **Something new every 1.5-2 s:** a short scene, a number, a counter, a zoom. No scene longer than ~3 s.
4. **Payoff by second 8-10** (the transformation / the answer), then the comment trigger and CTA. Music drop (`drop: true`) exactly at the payoff.
5. **Numbered milestones** for lists ("01", "02", "03" in `lines`): viewers wait for the last one; the best one goes last.
6. **Self-check / participation hooks** work best for height: "Stand next to a door frame right now." / "Your height minus 176." (no body-sign or growth claims: Core never says anything makes you grow).
7. **Rewatch:** end on a line that loops back to the first frame, or a number that flashes by in 0.5 s.
**MONIK topic (owner approved 2026-12-14):** hooks are about selling online from the first second ("What happens if 1,000 people see your store and nobody buys?", "Same product. One store sells, one doesn't. Why?", "Your store vs a store that sells."). Physics/curiosity hooks are now at most 1 in 4 MONIK videos (a test). Hashtags fixed, always the same 4: #ecommerce #onlinestore #sidehustle #shopify (+ nothing else), so TikTok learns the audience.
**Core:** keep the personal-number format (best performer) but at 15-20 s, opening on `versus` or `ring`; hashtags #height #heightbooster #confidence + 1 country tag.

### Variety + comment triggers (owner request 2026-12-14; overrides "ONE STYLE FOR ALL" and "Engagement questions" where they clash)
**Variety, but always quality.** Every video looked the same (neon, same voice, same structure), and TikTok/Instagram give repeated templates less reach. Rotate the LOOK, the STRUCTURE and the CTA position, and log each in history.json (`look`, `structure`) so learnings can compare them:
- Looks (rotate, never the same look 2 videos in a row on one account): (1) `neon` (current); (2) `cartoon` (the retired cartoon metaphor scenes, see below, still in the engine); (3) `phone`: a story told on a phone screen with `chat` scenes + `counter` + `split` (THEN/NOW), with one `neon` `words` scene for the twist. Max 2 looks per video.
- Structures (rotate): curiosity question -> answer -> twist; countdown "3 things..." (best one last, opens a loop); myth vs truth ("Everyone says X. Wrong."); POV moment ("POV: ..."); guess-the-number (viewer guesses, answer at the end).
- Quality rules never change: 1080x1920 from the engine, venc_args(), no moving grain/noise, keyword-only top text, subtitles on, still-check the hook frame. If a look renders badly (text overflow, unreadable), fix the spec, don't post it.
**Comment triggers (owner: "bait people to comment").** Use triggers that work WITHOUT the bait TikTok/Instagram demote (never "comment YES", "like if", "tag 3 friends", "share or bad luck"). Use 1 per video, rotate, log `trigger` in history.json:
- Guess before the reveal: "Guess the number before I say it." (the answer comes at the end; people comment guesses early).
- Pick a side with real stakes: "Job or store? There's no right answer. Pick one."
- Hot take, honest: "Unpopular opinion: ..." then "Agree or not?" (a real opinion, never a fake fact; MONIK no income claims, Core no health claims).
- Unfinished list: "I left out number 4. The best one. Guess it."
- Personal number: "Your height minus 176. Comment your gap." (Core's best format so far).
- Reply bait for the next video: "Best comment gets its own video." Only if the next runs really make one; log it.
- Put the same question as the first line of the caption. Keep "Comment your height and age." (Core) and "Please rate my paintings 1-10." (Arina) openers.

### (Partly replaced 2026-12-14 by "Variety + comment triggers") ONE STYLE FOR ALL (owner request 2026-12-10): neon on black
Every MONIK ACADEMY and Core Confidence video uses the neon style only (scene type `neon`, see "energetic neon style" below), plus the `cta` scene, which turns black-and-red automatically in neon videos. Don't use `title`, `list`, `chat`, `height` or `cartoon` scenes anymore. Arina keeps her real clips.
- MONIK: white + red neon. Sound: alternate `"music": "energetic"` and `"music": "risk"`; log it in history.json (`music` field).
- Core Confidence: same neon look, with the `tall` set for the product moment (hero rises on glowing gold insoles, "+N CM") and the `cta` with `"mode": "bio"`. Sound: the owner's background sound (no `music` field).
- The cartoon section below is retired; keep it only as reference for story ideas (the wheel, the door "ENTRY AT OWN RISK", the climb, the friend who quits all work as neon `spot`/`path`/`crowd` scenes).

### (Retired) MONIK ACADEMY video style: cartoon metaphor story
The owner wants MONIK videos in the style of a reference TikTok: stick figures in suits (labelled YOU and BRO) stuck in hamster wheels (the 9-to-5), walking out through an "ENTRY AT OWN RISK" door into the rain, choosing a staircase, getting knocked down by word-boulders (DOUBT, SETBACK, HATERS, GIVE UP), the friend giving up, and YOU arriving bruised at the top (sunny city, cheering crowd). Full working example: `specs/example-cartoon-monik.json`; copy its structure and write a new story each time.

Scene type `cartoon` with `set`:
- `wheels`: the rat race. Params: `hero`, `friend` (labels, e.g. "YOU", "BRO"; `friend: ""` for one hero), `screen` (small text under the ticking clock). Good hook scene; add `lines` (1–2 ALL CAPS lines shown at the top).
- `door`: walking to a glowing door that opens to light. `sign` (e.g. "ENTRY AT OWN RISK").
- `outside`: the two step out into the rain and look at each other.
- `choice`: staircases with signs. `signs` (2–3 items, use "\n" for 2 lines), `pick` (index of the road chosen, it glows).
- `climb`: side view, climbing in the rain. `rocks` (2–3 words on boulders), `cues` (one spoken word per rock, from this scene's `say`: the rock hits on that word), optional `friend` + `quit_cue` (spoken word when the friend turns back). Give it a longer `say` and `pause` 0.5–0.8.
- `top`: sunny city, cheering crowd, confetti; hero arrives bruised. `banner` (e.g. "YOUR OWN STORE"; never money or income).
- Every cartoon scene can take `lines` (big text at the top), `hl`/`hl_red`, `drop`. End with the usual `ask` and `cta` scenes.
- Vary it run to run: different labels (YOU/BRO, YOU/YOUR COUSIN, SHE/HER SISTER), rocks (NO SALES, "GET A REAL JOB", FIRST FLOP, FEAR), signs, banners, and which scenes you use (e.g. skip `outside`, or start on `climb` with a bold hook). The turning point stays learning and effort (e.g. a sign "LEARN TO SELL ONLINE").
- Check two frames instead of one: the hook frame and one `climb` frame (`still` at a time inside the climb).
- The clock screens show times, never salaries or money.

### MONIK ACADEMY: energetic "neon" style (owner reference, 2026-12-09)
Black background, spotlight, glowing white stick figures, red neon accents (Core: gold accent on the insoles), big words that pop in as they're spoken, a camera punch on every cut. Full example: `specs/sample-neon-monik.json`. Spec-level: `"music": "energetic"` (uses `music/energetic.mp3`, the owner's energetic sound) and `"speed": 1.18`.
- Scene type `neon` with `set`: `words` (only the spoken words, big, appearing one by one), `spot` (spotlight + figure; `prop` desk/door/couch/calendar/start/none, `pose` stand/slump/walk), `ring` (glowing ring; `center` text or `count` [from, to]), `crowd` (grid of figures, `lit` share turns red, `note`), `days` (hourglasses + calendar counting `from`→`to`, `label`), `path` (figure walks to a star, `goal`, `note`), `burst` (noise lines fade, one arrow out, `arrow` label).
- Every neon scene takes `lines` (KEYWORDS only: 1–3 words per line, max 2 lines, ALL CAPS; use spoken key words so they pop in on time; a `words` scene may also go without `lines`) and `red` (words in red neon). Subtitles (owner request 2026-12-10) now run at the bottom of every neon scene too, on a dark backing, so keep `say` sentences short.
- Short, punchy sentences, 5–7 scenes, 15–20 s (updated 2026-12-14). Slang and "you and bro" fit this style well.
- Ending: the ask (a neon `spot` scene), then the `cta`: "Learn e-commerce with MONIK Academy. Comment e-commerce for more information." (no `say_tts`; see "MONIK voiceover").
- Check three frames: hook (t=0.3), one middle scene, and the ask.

### MONIK format test (owner request, 2026-12-09): find which style performs best
Since 2026-12-10 everything is neon, so only rotate styles 2 and 3 (style 1 is retired). Log the style in history.json (`style` field):
1. (retired) `cartoon`: the cartoon metaphor story ("ENTRY AT OWN RISK" door, climb). Sound: alternate between `music/background.mp3` (no `music` field) and the owner's "risk" sound `"music": "risk"` (music/risk.mp3); log it in history.json (`music` field).
2. `neon-story`: energetic neon story with you and bro (school vs. building, flops, keeps learning, own store).
3. `neon-motivation`: energetic neon direct talk to the viewer, like the reference ("What actually hurts is knowing exactly what to do and still doing the opposite."), with figures, rings and calendars as the visuals, ending on e-commerce.
For Core, rotate `neon-story` (an awkward moment, then the fix) and `neon-fact` (a true surprising fact, then the fix) the same way. Until each style has 3 posts, pick the style with the fewest posts. After that, compare views, average watch time, comments and shares per style in learnings.md, and make the leading style 2 of every 3 MONIK videos, still rotating the others.

### MONIK ACADEMY hooks: curiosity first (owner request 2026-12-10; since 2026-12-14 only 1 in 4 MONIK videos, see "Retention rules")
Start MONIK videos with a "what happens if…" curiosity question, then slowly drift to risk, and from risk to e-commerce. The owner's hook list (use them, and write new ones in the same spirit):
- What happens if you shoot a bullet into a curved pipe pointing straight at you? / What happens if you hit a pressurized tank with a hammer? / What happens when red-hot metal touches ice-cold water? / Can ordinary glass actually stop a bullet? / What happens if you drop molten metal into water? / What happens if a giant balloon suddenly explodes next to you? / What happens when metal gets caught in an industrial shredder? / What happens if lightning strikes a car while you're inside?
- Mind-blowing physics: What happens if you drop a coin from the tallest building in the world? / Can water actually cut through solid metal? / What happens when you drop a basketball onto a trampoline from extreme heights? / Why can a bullet ricochet in a completely unexpected direction? / What happens when two extremely powerful magnets collide? / Can a single sheet of paper hold the weight of a human? / What happens when a wheel spins faster than it was designed to?
- Extreme situations: What happens if glass breaks underwater? / Could you survive inside a car that's rolling over? / What happens if you step onto thin ice above a strong current? / Why is standing next to a tensioned cable so dangerous? / What happens when you get too close to a gas explosion? / What happens if you touch a wire that looks completely harmless? / Could an elevator actually fall if one of its cables snaps?
Structure (now 15–20 s): 1) the question as the hook (spoken + on screen). 2) Answer it in 2–3 short, TRUE sentences; check the answer with a web search before writing, and never say anything a viewer could get hurt copying (frame dangerous ones as "never try this"). The answer must be given, or viewers feel tricked. 3) The drift: what the answer teaches about risk ("The danger isn't where you look. It's what you don't see coming." / "Most people never take the risk at all."). 4) Bridge to e-commerce: the risk of starting your own online store vs. the bigger risk of never trying; learning first makes the risk smaller. 5) `ask`, then `cta` ("Comment e-commerce for more information"). Use neon scenes (`ring`, `burst`, `spot`, `path`, `words`) as visuals. Don't reuse a hook used in the last 10 posts; log it in history.json.

### MONIK ACADEMY rules
- Story formats the owner wants: underdog stories (laughed at / doubted, fails at first, keeps learning, finally succeeds and e.g. arrives at the reunion in a dream car), and "then vs now" stories (two years ago working at a fast-food job, today waking up to orders / on a yacht).
- Always clearly fictional: a "he/she/POV/imagine" story, never presented as a real student, real customer or the owner's own result. Caption ends with "(Fictional story. Results vary.)".
- No income figures (amounts), no guarantees, no timelines promising results. Exception: the two owner-approved slang lines in "TikTok slang tone". The turning point is always learning and effort (product research, hooks, product pages, ads), which is what the course teaches.
- No real brand names (say "dream car", not a brand). No real people.
- Ending always: "Comment e-commerce for more information." (no `say_tts`; see "MONIK voiceover") Do not mention the website or price.
- Mix in other formats too when learnings suggest it (e.g. a surprising marketing-psychology fact).

### Core Confidence: a real story, not a before/after (owner request 2026-12-10)
"Max was 5'5, got insoles, now he's tall" has no sense and nobody watches it. Every Core video needs a small story with stakes:
- A concrete situation that matters to him (his sister's wedding photos, a first date with someone he really likes, a job interview, a reunion with the guy who bullied him, meeting her parents).
- A problem with a consequence he's afraid of (he'll be the shortest in the photo again, she'll see him in flat shoes, the ex will be there).
- One moment of tension or a twist (the cousin says "stand in front", she says "you seem different today", the bully looks up at him for the first time).
- The fix comes in as part of the story, not as an ad: the insoles are what he changed, in one or two sentences.
- A payoff that answers the hook and a feeling at the end (relief, pride, a small win). Then the `ask`, then the `cta`.
- The viewer must be able to retell it in one sentence ("Leo was always in the back of every photo, until his sister's wedding"). If you can't, rewrite.

### Core Confidence rules
- Hook with an interesting, TRUE fact or relatable moment (height, posture, confidence, first impressions, style tricks). If unsure a fact is true, don't use it; check with a quick web search when needed.
- Then present the Height Booster insoles: hidden inside the shoes, +3, +5 or +7 cm while worn. Never say they make you grow or change your natural height. No medical or health claims.
- Never mention the price or the website. Ending always: "Height Booster. Link in bio." (cta mode "bio").

## 3. Make the videos

```
cd /home/claude/monik-reels/engine
python3 engine.py make specs/<name>.json     # ~1-2 min each
python3 engine.py still specs/<name>.json 0 /tmp/<name>_0.png   # check the hook frame only
```
Look at the hook frame (Read the png). Fix the spec only if text overflows or is unreadable. Don't re-render otherwise.

Background music: `engine/music/background.mp3` is the owner's chosen sound (updated 2026-12-09) for MONIK and Core Confidence; the engine loops it quietly under the voice. Don't remove or replace it. Arina never uses it (she has `arina/sound.mp3`).

## 4. Publish the files

Videos go on the `media` branch, which only ever holds the current run's files (keeps the repo small):
```
cd /home/claude && rm -rf media && mkdir media && cd media && git init -q && git checkout -q -b media
cp /home/claude/monik-reels/engine/out/<monik>.mp4 /home/claude/monik-reels/engine/out/<core>.mp4 .
git add . && git -c user.name=Claude -c user.email=noreply@anthropic.com commit -qm "media"
git push -f https://github.com/user292993/monik-reels media:media
```
Public link: `https://raw.githubusercontent.com/user292993/monik-reels/media/<file>.mp4` (check with `curl -sI`, expect 200).

## 5. Post

- MONIK ACADEMY: Metricool createScheduledPost, blogId `8690898`, date = now + 3 minutes (Europe/Berlin), providers tiktok + instagram, media [link], autoPublish true. `tiktokData`: privacyOption PUBLIC_TO_EVERYONE, commercialContentOwnBrand false, commercialContentThirdParty false, isAigc true, title (required, short). `instagramData`: type REEL, showReelOnFeed true, isAiGenerated true.
- **MONIK Instagram: only 1 reel per day (owner request 2026-12-15; overrides every "TikTok + Instagram" mention, also in the scheduled task's prompt).** TikTok still gets every MONIK video. Before posting, check in Metricool (getScheduledPosts, today 00:00-23:59 Europe/Berlin) whether a MONIK post already has provider instagram with status PUBLISHED or PENDING today. If yes: providers tiktok only, leave out `instagramData`. If no (the day's first run, or the earlier Instagram try ended in ERROR): tiktok + instagram. About 3 minutes after the posting time check the status of each network, and log in history.json `where` only the networks that really went live.
- Core Confidence: Buffer upload_asset (organization `6b186cd31b3f709fe6783e79`, the link), then create_post channel `6b1871715ead0a865d60511b`, schedulingType automatic, mode shareNow, assets [{video:{id}}], metadata tiktok {isAiGenerated: true, isBrandOrganic: false, isBrandedContent: false, title}.
- Captions: one-line hook + CTA + 4–5 relevant hashtags.
- MONIK ACADEMY caption (owner request 2026-12-14: a caption that can't get the post held back; replaces the "Comment E-COMMERCE for more information" caption ending): `<hook as one plain sentence or question> <one genuine question for the viewer> Fictional story. Results vary. #ecommerce #onlinestore #sidehustle #shopify`. The spoken CTA in the video stays as it is.
  - Never in MONIK captions or TikTok titles: comment/DM-for-something lines ("comment X for…", "DM me", "link in bio" for the course), money or income words and signs ("money", "rich", "income", "profit", "$", "€", "passive income", "make money online", "get rich", "quit your job", "financial freedom"), guarantees ("guaranteed", "100%", "easy money", "fast"), "free", "giveaway", emoji spam, ALL CAPS sentences, more than 4 hashtags, money/MLM hashtags (#money #richlife #passiveincome #makemoneyonline #dropshipping).
  - Example: "Same product, two stores. Only one sells. Why? Which one would you buy from? Fictional story. Results vary. #ecommerce #onlinestore #sidehustle #shopify"
  - TikTok title: the hook only, max 6 words, no keyword or money words.
- Caption openers (owner request 2026-12-11, always, word for word, before anything else in the caption):
  - Core Confidence: start with "Comment your height and age." then the hook, the question, "Height Booster. Link in bio." and the hashtags. Put the same opener in the spec's `caption`.
  - Arina Serzante: start with "Please rate my paintings 1-10." then the hook, the question and the hashtags.
- Labels (owner request 2026-12-14, replaces the 2026-12-10 rule): mark every MONIK ACADEMY, Core Confidence and YouTube video as AI-generated: Metricool tiktokData isAigc true and instagramData isAiGenerated true; Buffer metadata tiktok isAiGenerated true. YouTube: Windsor upload_video has no AI field, so add the line "Made with AI (voice and animation)." to the end of the description; the owner ticks "altered or synthetic content" in YouTube Studio himself if wanted. Never mark posts as an ad / promotional / branded content (commercialContent* false, isBrandOrganic/isBrandedContent false). Arina Serzante: her clips are real footage of her own hand-made paintings, so she stays isAiGenerated false unless the owner explicitly says otherwise.
- Quality (owner request 2026-12-10, updated 2026-12-11 after "still bad quality"): every encode goes through `venc_args()` in `lib.py`; never write your own ffmpeg video settings. It converts RGB to YUV with the BT.709 matrix and tags the file BT.709 / TV range (untagged files let Metricool, Buffer, TikTok and Instagram guess the colours), uses accurate rounding and aq-mode 3 against banding in the dark neon glows, H.264 High@4.1, a fixed 2 s GOP, CRF 17 (Arina 16, tune film) capped at 10 Mbps (TikTok and Instagram re-encode everything; more bitrate doesn't survive and only makes uploads huge). Audio AAC 192k 48 kHz.
- No film grain (owner complaint 2026-12-14, "still not so good quality"): `finish()` in lib.py used to add animated grain to every frame. Moving noise eats the bitrate when TikTok/Instagram/YouTube re-encode, so text and glows came out blocky and soft. It is now a tiny static dither. Never add moving grain, noise or flicker back.
- Quality check before publishing (step 3, one ffprobe per file): `ffprobe -v error -select_streams v:0 -show_entries stream=width,height,color_space,color_range,bit_rate -of compact=p=0 out/<name>.mp4` must show 1080x1920, bt709, tv, and a bitrate around 6-11 Mbps. If not, fix the encoder, don't post.
- Arina's clips (replaced by the owner 2026-12-14): `arina/clips/painting-06.mp4` to `painting-11.mp4`, her own phone recordings, 720x1280 at ~3.5 Mbps (iPhone, rotated; ffmpeg turns them upright). Sharper than the old 480x848 clips; full 1080x1920 originals would still be better. Never use an AI upscaler on her clips: her videos say "No AI. No filter". painting-06 is her hand-painted copy of Vermeer's "Girl with a Pearl Earring": with that clip, never imply it is her own composition or an original Vermeer (fine: "I repainted a famous masterpiece by hand. No AI."); if unsure whether another painting is a study of a famous work, use hooks about painting by hand, not about inventing it.

## 6. Record and report

- If a `posts/` folder still exists on `main`, delete it (old one-off uploads).
- Append both posts to `engine/history.json` (name, brand, posted time, where, post ids, format, hook, cta, length), commit specs + history + learnings to `main` and push.
- Send the user one short message: the two hooks, where they were posted, and the newest learning.
- If a step fails (render, upload, post), retry once; then skip that brand for this run and report the error. Never post the same video twice.

## 7. Arina Serzante (painting reveals, TikTok): made here, uploaded by the owner
A third account. No voiceover, no AI story: her own clips with a hook caption, emoji and her sound.
- When: the 06:40 and 14:40 runs make one video each; the 22:40 run skips Arina. Also skip if the newest "arina" entry in `history.json` was made (`posted` field) less than 7.5 hours ago.
- Look (owner example 2026-12-10, match it 1:1; replaces the older look): TikTok's classic text, white TikTok Sans with a thin dark outline and soft shadow, no white boxes, centred near the top (first line at ~12% of the height). Under the hook: "wait for it..." and a small 3-2-1 in the same style, with NO animation (each number just appears for one second, ending as she starts turning the canvas). When the painting faces the camera, the hook is replaced at the same spot by the question (e.g. "Be honest: did you think this was AI?") and "Link for paintings and prints in bio ✨" appears low on the screen (~80% height, centred), until the end. Emoji: iPhone (Apple) emoji only, from `models/emoji` (setup.sh); one emoji at the end of the hook is fine, none floating or bursting.
- Open and close loops: the hook opens a loop (a tension or question: AI vs. real, real art being ignored), the reveal closes it, and the question after the reveal opens a new loop in the comments.
- Words must make sense (owner feedback 2026-12-10: "A real human painted this" / "Do you think I deserve it?" made no sense). The hook is one clear thought a stranger understands instantly, about AI vs. real hand-painted art, and carries ONE emotion: anger at AI copying/replacing artists, or sadness/sympathy for a real painter being ignored. The question after the reveal must answer or continue the hook directly (hook "If you think AI can replace painters, watch this" -> question "Still think AI can replace this?"). Never use vague lines like "Do you think I deserve it?" (deserve what?) or "a real human painted this" with no tension. Self-check: read hook + question together; if a stranger would ask "what does that mean?", rewrite.
- Hooks must make viewers feel something, e.g. anger that AI is replacing real artists and sympathy for her: "AI is taking over real talent... please stay for 10 seconds". Keep them honest: the paintings are really hers, painted by hand; never invent facts (how long it took, view counts, events). Add new ones to `arina/hooks.json` as {"hook", "question"} pairs in the same tone.
- Pick: `cd engine && python3 arina.py pick` → JSON with name, clip, hook, question, music_offset (every clip once before repeats, hook not used in the last 4 posts).
- Make: `python3 arina.py make ../arina/clips/<clip> "<hook>" out/<name>.mp4 <music_offset> "<question>"` (~20 s). Check one frame before and one after the reveal (`ffmpeg -ss` on the output).
- **Hand over (owner request 2026-12-17; no uploading):**
  1. SendUserFile with `out/<name>.mp4` (display "attach").
  2. SendUserMessage: "Arina video ready to upload", the ready-to-paste caption in a code block, a short title, the suggested time, and the reminder to leave TikTok's AI-generated switch off (real footage). In an unattended run also send a PushNotification saying the Arina video is ready to upload.
  - Suggested time: the next Western-European prime slot: 08:00, 13:00 or 19:30 Europe/Berlin.
  - Target audience (owner request 2026-12-11): UK, Germany, Belgium, Netherlands, France and the rest of Western Europe, not Ukraine. Hook, question and caption in English only.
  - Caption: "Please rate my paintings 1-10." + the hook + the question + "#art #painting #oilpainting #artist #realart #noai" + 2 region hashtags, rotating: #ukartist #londonart #artuk #germanartist #kunst #belgiumart #dutchart #europeanart.
  - Don't push her videos to the `media` branch; it isn't needed any more.
- Record in `history.json`: name, brand "arina", posted (= the time it was made and sent), status "sent_to_owner", where [], clip, hook, question, music_offset, slot (suggested), region_hashtags, length_s. It is not known whether the owner really uploaded it, so never report it as posted.
- New clips: put more of her videos in `arina/clips/` (same format: back of the canvas, then she turns it); hooks live in `arina/hooks.json`.
- Rules: no prices, no claims that it's a famous artist's original. The bio line is burned in by the script; don't add other text.

## 8. YouTube scary true-crime channel (Shorts) (owner request 2026-12-15; replaces the facts channel completely)
**Owner's decision of 2026-12-15: this section replaces the "YouTube facts" description (facts from the last 30 days) that may still be in the scheduled task's text.** Short, very dynamic, scary stories about REAL, notorious killers. Separate from MONIK/Core: no course, no product.
- Account: Windsor.ai social media connector, connector `youtube`, account `202350` (Immenstadt channel). Never upload to the old account 191442.
- **How often:** Windsor's free plan allows 1 upload per day (resets 09:00 Berlin), so only the 14:40 run makes AND uploads one video a day; the 06:40 and 22:40 runs skip YouTube. If a history.json entry has `"status": "pending_upload"`, upload that one first instead of making a new one. Make more per day only if the owner says the paid plan is active.
- Stats (from the 4th video on this channel): get_fields then get_data on `youtube` for views, average view duration/percentage, likes, comments; add 1-2 lines to learnings.md (prefix "YT:").
- **Topic:** one real, convicted (or long dead and historically documented) serial killer or notorious murderer per video. Never repeat one; check `killer` in history.json. Use the strangest true angle, not a biography (e.g. he won a dating show; a killer who helped the police search; the neighbour everyone trusted).
- **Truth first:** WebSearch, then confirm every claim, number and date in at least 2 reputable sources (major news, History.com, Biography, court/police records; Wikipedia only as a third). No myths, no invented dialogue or details. If sources disagree, say "at least" or leave it out. Sources go in the description.
- **Always say and show** that it is a real story and the killer's full name within the first ~8 s ("This is a real story. His name was ...", set `words` "BASED ON A / REAL STORY", then `file` with the name).
- **Limits (YouTube age-restricts or removes otherwise, which kills a Short's reach):** no gore, wounds, bodies, sexual violence or torture detail; no how-to (methods, poisons, hiding evidence); no child victims as the story; never glorify the killer or show him as cool; don't name victims or survivors (say "one woman"); only people convicted or historically established, never suspects or people merely accused; no suicide detail. No real photos: silhouettes only. Fear comes from what is NOT shown.
- **Hook (first sentence, max 12 words):** the most disturbing true contradiction, e.g. "A serial killer went on a dating show. And he won." Person + danger + something that doesn't fit. Text on screen from frame 1.
- **Tension:** short sentences, present tense, one new detail at a time; open a question every ~8 s; the scene before the turn gets `pause` 0.4-0.6; the turn scene gets `"drop": true` (the sound cuts out, then the stinger hits). End on an unsettling true detail, then one question + "Follow for the next real story."
- **Length:** 35-48 s, about 100-115 spoken words, 9-11 scenes, **30-40 shots** (a new shot every 1-1.4 s, none over 2 s).
- **Spec:** copy `specs/yt-005.json` (brand `"horror"`, scenes of type `"horror"`, each with 2-4 `shots`). Each shot: `set`, `at` (the spoken word it starts on, spelled as in `say` incl. punctuation), optional `lines` (1-3 words, ALL CAPS), `red`, `fx`. Sets are listed at the top of `horror.py`; never use the same set twice in a row, at least 12 different sets per video. Each new video should also get 1-2 NEW sets drawn for its story (an `s_<name>(c, t, d, k, p)` function in horror.py), so the videos don't look alike.
- **Sound:** NO music (no `music` field; background/energetic/risk.mp3 are never used here). `horror_sfx.py` synthesizes everything: drone, accelerating heartbeat, and one effect per shot. Names for `fx`: stinger, sub, reverse, creak, whisper, static, thunder, slam, clank, scrape, ticks, typing, shutter, crowd, breath, heartbeat, flat. Max 2 loud hits (stinger) besides the drop.
- **Voice:** am_michael, automatically slower (1.08) and slightly deeper for brand "horror".
- No full-screen strobing or flashes faster than 3 per second.
- **Title** (max 90 chars, ends " #shorts"): the hook. **Description:** 2-3 sentences with the name, "Based on a real story. Silhouettes are illustrations, not real photos.", Sources, the question, hashtags #shorts #truecrime #serialkiller #scarystories #truestory, last line "Made with AI (voice and animation)."
- Render + check: `python3 engine.py make specs/yt-NNN.json` (~3.5 min), look at 4 frames (0.4 s, the name scene, the drop, the last scene); ffprobe must show 1080x1920, bt709.
- Host: branch `yt-media` (NOT `media`): new empty repo in /home/claude/ytmedia, branch yt-media, copy the mp4, commit, `git push -f https://github.com/user292993/monik-reels yt-media:yt-media`; link `https://raw.githubusercontent.com/user292993/monik-reels/yt-media/yt-NNN.mp4` (curl -sI must give 200).
- Upload: execute_action connector `youtube`, account `202350`, action `upload_video`, params {video_url, title, description, tags (5-8), made_for_kids false, privacy_status "public", category_id "24"}. Once only; never re-upload. If the daily limit is reached: don't retry, log `"status": "pending_upload"`.
- Record in history.json: name, brand "yt", posted, where, video_id, url, killer, hook, sources, length_s, shots, style "horror".
