# Channel setup guide outline

Write this for the owner as numbered steps they carry out themselves. Verify each step against the platform's current help pages on the day you write it, and put that date at the top. Do not open the account pages yourself, and never ask for or handle a password, code or recovery phrase.

```markdown
# Setting up CHANNEL NAME

Checked against the platform's help pages on DATE. If a screen looks different, stop and tell me.

## Before you start
- [ ] Decide which sign-in account will own the channel. A dedicated account or brand account keeps it separate from personal use.
- [ ] Turn on two-step verification for that account.
- [ ] Have the files ready: `brand/vN/avatar.png`, `brand/vN/banner.png`.

## Create the channel (you do this)
1. Sign in and create the channel with the name: **NAME**
2. Handle, in order of preference: `@first`, `@second`, `@third`. Tell me which one the platform accepted.

## Branding
3. Upload the avatar and banner. Check the banner preview on the mobile tab.
4. Paste the description:
   > DESCRIPTION
5. Add links: LINKS
6. Add a contact email only if you want one public.

## Defaults
7. Upload defaults: category, language, default description footer with credits line.
8. Audience setting ("made for kids" or not): CHOICE, because REASON.
9. Altered or synthetic content disclosure: when it applies to this channel's videos.
10. Comments: CHOICE.

## Monetization (later)
11. Current eligibility thresholds, read on DATE: ...
12. What to prepare now so it is ready later.

## Tell me when done
- The channel URL and the channel ID (public, starts with ...). I will record these.
- Anything that did not match this guide.
```

## Rules for writing it

- Every value comes from the approved brand kit and strategy. If something is undecided, ask before writing it into the guide.
- Handles are proposals until the platform accepts one. Never state that a handle is available.
- Quote policy facts with the date you read them. Keep words like "currently" where rules change often.
- For a second platform, write a separate section. Do not assume the same handle or settings.
- After the owner confirms, save only public identifiers in `profile.json` under `platforms`, for example `{"youtube": "UC..."}`.
