# Making a batch

For several episodes of one channel. The aim is to keep the computer busy with one heavy job at a time and to find problems on the first episode, not the tenth.

## Order

1. **Scripts and facts** for the whole batch. Compare them together with `narration.py`.
2. **One voiced sample.** Record one episode, let the owner hear it, and record `voice-sample` for the channel. `voice.py record` refuses a second episode until then.
3. **One finished episode**, start to end. Fix its weakest part and note the real time, disk space and cost.
4. **Shared parts next.** If several episodes use the same model or scene, build it once, agree its units and origin, and copy it into each episode. A later change to the shared copy then cannot move a shot that is already right.
5. **Overlap the rest.** While one episode renders, record and check the next voice, and write facts for the one after. Only rendering waits in line.
6. **Finish each episode completely** before cleaning its scratch files. Clean only with the owner's `cleanup` yes.

## Rendering in turn

```sh
python3 "$T/batch.py" render EPISODE_DIR --need-gb 6 --wait 240 -- COMMAND ARGS...
python3 "$T/batch.py" status "$DATA"
```

It waits for its turn, checks the disk, writes and removes the `BUSY` file, keeps a Mac awake and saves a log in `scratch/logs/`. If the tool is stopped, its render stops too. Exit code 75 means not now: it is another job's turn or there is too little space. `--keep-gb` is the space that must stay free, 10 by default. `--respect FILE` also waits while another program's lock file exists and never touches that file.

A `BUSY` file marked `left by a program that ended` is safe to remove once you have checked that it came from this tool. Leave any other alone.

## When a coding service runs out

Codex and Claude have separate usage limits. For long jobs run from the command line, let one take over from the other:

```sh
python3 "$T/batch.py" work EPISODE_DIR --first "codex exec ... 'BRIEF'" --then "claude -p ... 'BRIEF'"
```

The second command starts only when the first stopped at a usage limit. An ordinary failure is returned so you can read the log, and is not repeated on the other service. Exit code 75 means both are out: try again later.

- Write the brief as a file in the episode and tell both to read it, check what is already done and continue from there.
- Say in the brief that they may write only in that episode, must not upload, spend or start another render, and must not read keys.
- Give each command the narrowest permissions that let it do the job. Never use a mode that skips every permission check.
- In an ordinary Claude session no command is needed. If Astra or Codex is out of usage, do the job yourself and say which check was not done by Astra.

Several sessions can work on different episodes at once. Approvals do not travel between them, so each session reads `gate` before acting instead of asking the owner twice.
