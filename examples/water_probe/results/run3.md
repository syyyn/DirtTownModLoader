# Water probe run 3 (Dec 30, ~20:29 to 20:38), staging5 d92831bb5c11
Host: Windows. Guest: Linux/Proton (its game folder shared to the host over SMB). Both: probe loader `3E1C69B91B9AB376`,
`water_probe.txt` present. Scripts v3 (copies here). Site `flat_test`, flat at 2.0 m, 128 x 128 m.
Machine `delivered_stats_test_weight` put down at (63.7, 63.7) at host tick 15541. The guest joined before the spawn and
left after about 214 s (host 222 s). Scripts: `run3/`. Logs: both games' `mods\modloader.log`, the host's game log. The raw logs stay with the testers (they hold local paths and Steam IDs).
The figures come from `python run3\compare.py HOST_LOG GUEST_LOG`.

## Results
- No errors, refusals, stopped scripts or crashes. Every planned edit ran on the planned game at the planned time.
- **A (host only, 0.30 m over 6 m at 5 s): reached the guest about 50 s later, in one step.** The guest read 0.0000 at A
  and at its own spot (6.4 m from A) up to t=54, then 0.0294 and 0.0298 at t=55: the host's values at that moment
  (host A 0.0293). From then on the guest's A stayed within 0.0007 m of the host's. B, C and D did not jump at that
  moment (they held the guest's own water), so the update covered the area around A only. Runs 1 and 2 watched for
  42 s and 48 s, which is shorter than this delay.
- **B (every game adds at 15 s): in step.** Within 0.0009 m for 199 readings, 0.0004 m after 90 s.
- **C (every game adds at 15 s, removes 0.30 m at 30 s): in step.** The host's remove took 5.472 m3, the guest's 5.463 m3.
  Within 0.0024 m (worst at t=60, while neighbouring water flowed back in), 0.0006 m after 150 s.
- **D (host adds at 15 s, guest at 20 s): converged.** 0.09 m apart right after the guest's edit, within 0.0012 m from
  t=55 and 0.0003 m after 90 s.
- The site is flat, so the four puddles ran together: by about 90 s every spot read about the same depth on both games
  (0.0074 m at 222 s, 136 m3 spread over the site). The spots were independent only for the first 30 to 40 s.

## What triggered the A update (not settled)
- No line in either loader log at t=54 to 55. The host's game log has no session line then either.
- The host's game autosaved at tick 18000, about 41 s after the put-down (`overlay: ... collects 90 block(s); 90
  block(s) carried the changed bit; the records carry 121.19 m3 of water`). That is about 14 s before the guest's jump
  on the scripts' clocks. The loader log has no timestamps, so the two clocks cannot be lined up better than that.
- Candidates: the save marks changed blocks and the next send carries them; or the host resends a block's water at a
  slow fixed interval. A run that makes the host's edit right after an autosave tells them apart: a ~50 s delay again
  means an interval, a delay to the next autosave (5 min) means the save.

## The tester's screenshots
Water was seen on both games in different places at first. That fits the logs: for about 50 s the guest had water at
B, C and D (its own edits) but none at A, where the machine stood, while the host had all four. After the update and
the spreading, both showed one lake over the flat site.

## Reading the guest's log
Over the mapped drive `S:` this PC read a stale 2.5 KB copy of the guest's log while the directory listed 71.8 KB (the
rest read as zeros). `cmd /c copy` of the UNC path read the whole file; `uncached.py` reads it live.
