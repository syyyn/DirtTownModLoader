# Water probe run 5 (Dec 30, ~22:07 to 22:14), staging5 d92831bb5c11
Host: Windows. Guest: Linux/Proton. Both on the loader build that allows water edits in a session on every game (no
probe build, no `water_probe.txt`). Scripts: `run5/`. Site `flat_test`. The guest joined, then the host spawned the test machine; both stayed about
6 minutes. Both players stood still about 2 m apart, near (65, 72), the whole run. Logs: both games'
`mods\modloader.log`, the host's game log. The raw logs stay with the testers (they hold local paths and Steam IDs).
The figures come from `python run5\compare5.py HOST_LOG GUEST_LOG`.

Question: in runs 3, 4 and a check run the host's water reached the guest each time 1 to 40 s after the guest wrote
water itself. Does a guest's own water write make its game take the host's water?

## Plan
Only the host made real edits, 0.30 m over a 6 m circle: H1 (24, 24) at 10 s, H2 (104, 104) at 130 s, H3 (104, 24) at
250 s. The guest made a "nudge" 60 s after each: 1 mm on one cell at N (64.125, 124.125), 0.000063 m3, at 70, 190 and
310 s.

## Results
- **No host edit reached the guest.** H1, H2 and H3 stayed dry on the guest to its last reading (t=373), 363, 243 and
  123 s after the edits, and 303, 183 and 63 s after the nudges. No sudden change in any guest reading.
- Every write ran: the three host edits took 33.825 m3 each, the three nudges 0.000063 m3 each. Both games logged
  `terrain.add_water in a session: changes this game's water only ...` once.
- The host's autosave at tick 18000 came during the run (host t about 240); nothing arrived with it.

## What this says
- A 1 mm write on one cell does not make a guest take the host's water. The idea is not supported in this form.
- In the runs where the host's water did arrive, the guest's own edits were large (0.30 m over a 6 m circle, about 1800
  cells each) and the arriving water was near the players (A) or, once, 37 m away (D in the check run). Whether the
  size of the guest's write, the place, or something else sets it off is still open.
