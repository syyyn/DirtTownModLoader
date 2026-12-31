# Water probe run 4 (Dec 30, ~21:28 to 21:39), staging5 d92831bb5c11
Host: Windows. Guest: Linux/Proton. Both: probe loader `3E1C69B91B9AB376`, `water_probe.txt` present. Scripts v4
. Site `flat_test` (flat, 128 x 128 m). The guest joined, then the host spawned the test machine, put
down at (66.3, 75.5) at host tick 53369. The guest stayed about 616 s, the host 700 s.
Scripts: `water_probe.luau` and `water_probe_render.luau` in this folder. Logs: both games' `mods\modloader.log`, the host's game log. The raw logs stay with the testers (they hold local paths and Steam IDs). The figures come from `python compare4.py HOST_LOG GUEST_LOG HOST_GAME_LOG`.

Question: what makes a host-only water edit reach a guest? Run 3 saw one arrive about 50 s after the edit, 14 s after
an autosave. Each edit is 0.30 m over a 6 m circle, made by the render script, far from the machine and the players.

## Results
- **P1 (host adds at (24, 24), tick 66600, 90 s before the autosave at 72000): never reached the guest.** The guest read
  0.0000 there in all 616 readings. The host's P1 was 0.0166 m at the autosave and drained to 0 by about tick 79000.
- **P2 (host adds at (104, 104), tick 72600, 10 s after that autosave): never reached the guest.** Dry on the guest
  throughout. The host's P2 drained to 0 by about tick 85000, before the next autosave at 90000.
- **G (guest adds at (24, 104), 20 s after its script started): the host never had it, and the guest lost it 11 s
  later.** The guest's G read 0.3000 at the edit, drained normally to 0.0594 at t=30, then read 0.0000 at t=31 and
  after: replaced in one step by the host's water there (none).
- M (64, 64) and Q (104, 24), read only: dry on both games throughout.
- No errors, refusals or stopped scripts. Two autosaves (72000, 90000) passed with the guest in the session.

## What this says, with run 3
- Neither the autosave nor a fixed delay sends a host's water to a guest: P1 and P2 sat for over 2 and 3 minutes
  with the guest in the session and never arrived.
- The host's game does send water to a guest, sometimes: run 3's A arrived in one step, and here the host's (empty)
  water replaced the guest's G. In run 3, A was where the machine stood and both players were within 7 m of it (the host's
  walker waded in it). P1 and P2 were 50 to 60 m from the machine. So the send may depend on what is near a block, or
  on a ground change in it (a walker's footprints); this run did not log the players' positions, so that is not shown.
- A guest's own water edit does not last: the host's game replaces it. In run 3 the guest's B, C and D lasted because
  the host had made the same edits, so a replacement changed nothing.

## For the loader
- A host-only `add_water` in a session (the rule for the other world changes) leaves guests without the water, maybe
  for good.
- An edit made on every game stays in step (run 3: within 2.4 mm, removes included, and a 5 s late edit converged),
  and survives the host's replacements, since the host holds the same water. That needs the loader and the mod on
  every game; a player without the loader sees the water only where the host's game sends it.
