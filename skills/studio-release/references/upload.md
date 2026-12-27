# Uploading an approved cut

Use only when the owner approved this exact cut with `--upload studio`, or a running [full-auto approval](../../faceless-studio/references/full-auto.md) covers it. Do one destination at a time.

## Prepare

- If the upload page or your browser tool has a size limit, make a smaller copy. Many browser tools take about 10 MB at once. The master is not changed:

```sh
python3 "$T/publish.py" copy EPISODE_DIR --max-mb 9.8 [--codec hevc]
```

  Open a few frames of the copy next to the master. `T` is the shared scripts folder.
- Check how far ahead the platform schedules. Facebook's page took 20 minutes to 29 days when last used, in December 2026. The tool refuses a time outside that window and says when it opens.

## Before

1. Use the owner's signed-in browser or a connector they provide. If neither is available, hand the package to the owner. Never ask for or type a password, passkey or code. If the platform asks for one, stop and let the owner do it.
2. Read the channel ID on the page and compare it with the approved account. A similar name is not enough. If it differs, stop.
3. Search drafts, scheduled and published posts for the same video, title or time. If one exists, do not upload. Tell the owner.
4. Run the check. It fails if the cut, metadata, style, account or time changed, or if an upload was already started:

```sh
S upload CHANNEL DAY PLATFORM ACCOUNT_ID
```

## Upload

5. Mute the page or the tab first, because previews start playing with sound. Do not change the computer's volume. Upload the `upload_copy` path the command returned, or `master` if there is none, and wait for 100%. Enter the title, caption, cover, audience, visibility and disclosures exactly as approved in `release.json`.
6. Set the date and time, and check the time zone the platform shows. Leave out paid promotion, cross-posting and any setting the package does not name.
   Click an empty part of the page after typing the caption. Some pages lose the text while the field still has the cursor.
7. If the platform forces a change, such as a shorter title, stop before saving and ask.
8. Wait for the platform's copyright check to finish. Then read the account, date, time and caption back from the page, save the caption you read to a text file, and run:

```sh
S confirm CHANNEL DAY PLATFORM ACCOUNT_ID --time "2027-01-15T19:00" --caption-file FILE --copyright clear
```

   Press Schedule only if it passes. Use `none-shown` when the platform has no such check. Stop on a claim and tell the owner.

## After

9. Open the post in the platform's library or scheduled list. Check the account, title, time, visibility and any restriction or claim. Then record it:

```sh
S record CHANNEL DAY PLATFORM scheduled "post ID and saved time"
S record CHANNEL DAY PLATFORM live https://...     # after it is public
```

10. After a timeout or an error, never upload again straight away. Look in drafts, scheduled and published first. If the post is there, record it. If it is not there, run `S record CHANNEL DAY PLATFORM not-found "where you looked"`, which allows one new attempt.
11. If one destination works and another does not, record each separately and continue only with the unfinished one.

A "failed" label can sit next to a post that is live. Trust the public page, not the label.

Tell the owner what is scheduled, live, held or unresolved, with links.
