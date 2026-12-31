# Water probe run 6 (Dec 30, ~22:25 to 22:33), staging5 d92831bb5c11
Host: Windows. Guest: Linux/Proton. Both on the loader build that allows water edits in a session on every game.
Scripts: `run6/`. Site
`flat_test`. The guest joined, then the host spawned the test machine. Both players stood near (64, 70) until the
guest walked off at about t=380. Logs: both games' `mods\modloader.log`, the host's game log. The raw logs stay with
the testers. The figures come from `python run6\compare6.py HOST_LOG GUEST_LOG`.

Question: run 5's guest writes (1 mm on one cell) drained away within a second, and no host water followed them. In
the runs where the host's water did reach the guest, the guest had made a large edit that lasted. Does a lasting guest
edit make its game take the host's water, and does the size matter?

## Plan
Host edits, 0.30 m over a 6 m circle: H1 (24, 24) at 10 s, H2 (104, 24) at 130 s, H3 (64, 24) at 250 s. Guest writes,
60 s after each and far from everything: G1 (104, 104) 0.30 m over 6 m (1804 cells) at 70 s, G2 (24, 104) 0.05 m over
1.5 m (112 cells) at 190 s, G3 (64.125, 104.125) 0.30 m on one cell at 310 s.

## Results
- **No host edit reached the guest.** H1, H2 and H3 stayed dry on the guest to its last reading (t=395).
- **Every guest write was gone within a second.** G1 read 0.3000 m in the frame of the write and 0.0000 one second
  later; G2 0.0500 then 0.0000; G3 0.3000 then 0.0046, then 0. The host never had water at any G spot. The writes
  themselves went through: 33.825, 0.350 and 0.01875 m3.
- The host's autosave at tick 18000 came during the run; nothing arrived with it.

## What this says, with the earlier runs
- **Water a guest adds where the host has none does not last on the guest's game**: gone within 1 s here (three of
  three), within 11 s in run 4. Water a guest adds where the host has water too does last (runs 3 and check), even
  when it makes the guest's water deeper than the host's (the check run's doubled D).
- **Water the host adds alone does not reach a guest who is in the session**, here or in runs 4 and 5 (eight edits).
  It did twice: in run 3 (A, about 50 s after the edit) and in the check run (A and D, 1 to 2 s after the guest's own
  first edits). In both, the guest's own edits had landed on water the host also had (B, C), and A lay a few metres
  from both players. What makes the difference is still not found.
- So the idea that a lasting guest edit makes the guest take the host's water is not supported: here three lasting
  edits brought nothing (they did not last a second, but G1 was as large as the check run's B and C).
- One reading that fits all runs, *not shown*: in a session a guest's game keeps water only where the host's game says
  there is water, clearing the rest, and the host tells it only now and then. The host-only `water` message
  (kind `0x14`, 0x20-byte entries, `DT_Scanner docs/multiplayer.md`) is the likely carrier. Reading its sender and
  the guest's handler in the game's code would test this faster than more runs.
