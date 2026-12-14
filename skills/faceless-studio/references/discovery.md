# Discovery interview

Goal: learn enough to research niches that fit this owner. Ask one question per message. Offer two to four short options plus "something else" when options help. Skip anything already in `profile.json`. Accept "not sure" and leave that field `null`.

Start by creating the channel with a working slug the owner picks. It can be a placeholder such as `channel-1`; the public name comes in Stage 5.

```sh
S --root "$DATA" init SLUG
```

## Questions, in this order

1. **Goal.** What should this channel do for you in a year? Income, an audience for something else, learning, a creative outlet. → `goals`
2. **Interests.** Which subjects could you stay curious about for 100 videos? Which do you know from work or life? → notes in `research/interview.md`
3. **No niche yet?** If they have none, say so plainly and ask permission to propose niches from market evidence in Stage 2. Do not suggest one now.
4. **Audience.** Who do you picture watching? Age, place, language, what they already watch. → `audience`, `language`, `geography`
5. **Format.** Vertical Shorts, landscape long-form, or both? → `format`
6. **Time.** How many hours a week can you give, and for which parts: ideas, review, recording, nothing but approvals? → `capacity`
7. **Budget.** What can you spend per month? Zero is a fine answer. → `budget`
8. **Resources.** What do you already have: this computer, recordings, footage you own, software, subscriptions, a voice you are willing to use? → `resources`
9. **Monetization.** Ads, affiliates, sponsors, a product, a client funnel, or none for now? → `monetization`
10. **Limits.** Topics, styles or claims you will not touch. → `avoid`
11. **Involvement.** Which decisions do you want to make yourself, and which may the studio make for you? Record each delegated kind with `decide SLUG KIND delegate`.

## Close the stage

Write `research/interview.md` in the channel folder with each question, the owner's answer in their own words and the date. Update `profile.json` with only what they said. Read the summary back, then record:

```sh
S --root "$DATA" decide SLUG discovery approve --question "Is this summary of your goals and limits right?" \
  --option "Yes" --evidence "chat DATE" --file research/interview.md
```

Then move to `studio-research`.
