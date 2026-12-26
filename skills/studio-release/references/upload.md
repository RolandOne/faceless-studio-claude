# Uploading an approved cut

Use only when the owner approved this exact cut with `--upload studio`. Do one destination at a time.

## Before

1. Use the owner's signed-in browser or a connector they provide. If neither is available, hand the package to the owner. Never ask for or type a password, passkey or code. If the platform asks for one, stop and let the owner do it.
2. Read the channel ID on the page and compare it with the approved account. A similar name is not enough. If it differs, stop.
3. Search drafts, scheduled and published posts for the same video, title or time. If one exists, do not upload. Tell the owner.
4. Run the check. It fails if the cut, metadata, style, account or time changed, or if an upload was already started:

```sh
S upload CHANNEL DAY PLATFORM ACCOUNT_ID
```

## Upload

5. Upload the `master` path the command returned. Enter the title, caption, cover, audience, visibility and disclosures exactly as approved in `release.json`.
6. Set the date and time, and check the time zone the platform shows. Leave out paid promotion, cross-posting and any setting the package does not name.
7. If the platform forces a change, such as a shorter title, stop before saving and ask.

## After

8. Open the post in the platform's library. Check the account, title, time, visibility and any restriction or claim. Then record it:

```sh
S record CHANNEL DAY PLATFORM scheduled "post ID and saved time"
S record CHANNEL DAY PLATFORM live https://...     # after it is public
```

9. After a timeout or an error, never upload again straight away. Look in drafts, scheduled and published first. If the post is there, record it. If it is not there, run `S record CHANNEL DAY PLATFORM not-found "where you looked"`, which allows one new attempt.
10. If one destination works and another does not, record each separately and continue only with the unfinished one.

Tell the owner what is scheduled, live, held or unresolved, with links.
