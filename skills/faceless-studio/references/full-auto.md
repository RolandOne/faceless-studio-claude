# Full-auto mode

The studio runs one channel by itself until an end date: topics, research, scripts, production, checks and scheduling. It is off for every channel until the owner turns it on for that channel, in words. It is the one exception to asking for a yes per upload.

## Turn it on

1. Read the terms back in one message and ask: the channel, the platforms and accounts, the last day, the most posts, the lowest score that may go out, the spending limit, and what stays off limits (below). "Do whatever you want" is not an answer to these. Ask for the missing ones.
2. After the owner says yes:

```sh
S auto CHANNEL grant --until DAY --max-posts N --min-score 8 --platform NAME [--platform NAME] \
  --question "What you asked" --evidence "chat DATE"
```

One approval lasts at most 31 days and covers one channel. Record the creative choices the owner handed over with `decide CHANNEL KIND delegate`, and any money with `decide CHANNEL spend approve --limit N`. Neither is included in the grant.

3. Run `S auto CHANNEL check` and fix every problem. Then look at the things it cannot see: each platform is signed in to the right account, the plan's usage limits leave room for the work, and the computer stays awake.
4. Offer one daily reminder that ends on the last day. Set it only if the owner agrees and this host has reminders. Without one, tell the owner the work happens only when they open a session.

## Always stop for

- a password, code, CAPTCHA, terms screen or account setting
- any cost above the recorded limit
- deleting, replacing or changing a post that is scheduled or public
- comments, messages, ads and monetisation
- a copyright, policy or age notice
- anything outside the named channel, platforms and dates

Stop only the part that is blocked. Write it in the log, tell the owner once, and carry on with the rest.

## Each day

1. `S auto CHANNEL status`. Work through `due`: confirm yesterday's post is public, record its link, record the 24-hour and 7-day numbers.
2. Take the next open slot. Make the video through `studio-produce`, with every normal check, and score it with two fresh reviewers ([scoring](../../studio-quality/references/scoring.md)).
3. Stage it, then `S approve CHANNEL DAY FINGERPRINT "daily run DATE" --upload auto`. The tool refuses unless the approval is running, the day, platforms and accounts are inside it, posts are left, the quality review of this exact cut is a full pass, rights are clear and the lower score reaches the minimum.
4. **If it refuses, leave the slot empty.** A gap is better than a weak video. Never lower the score, swap reviewers or mark an item passed to fill a slot.
5. Upload with the [upload steps](../../studio-release/references/upload.md), including `confirm`. The next automatic approval waits until the last upload was confirmed.
6. Add a dated line to `analytics/auto-log.md`: what went out, the numbers, what is next, what needs the owner.

Sound needs a listener. Without the owner, that is a fresh transcript for `narration` and Astra for `audio-mix`, if the owner allows it. If neither is available the review cannot pass and nothing goes out.

## End

The approval ends by itself at the end of the last day. Uploads stop at once, including cuts approved earlier but not yet uploaded. Posts already scheduled on the platform stay there, so list them. `S auto CHANNEL stop --evidence WHERE` ends it early.

Then give the owner one summary: what was posted, which slots stayed empty and why, the numbers at matched ages with sample sizes, money spent and one recommendation. Wait for a new approval.
