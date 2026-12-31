# Check run of the session build (Dec 30, ~21:55 to 21:59), staging5 d92831bb5c11
Host: Windows. Guest: Linux/Proton. Both on the loader build that allows water edits in a session on every game (no
probe build, no `water_probe.txt`). Scripts: `run3/`. Site `flat_test`. The guest stood about 5 m from A the whole run.
Logs: both games' `mods\modloader.log`. The raw logs stay with the testers. The figures come from
`python run3\compare.py HOST_LOG GUEST_LOG`.

## Results
- The build works in a session on both games: every edit ran on the planned game and returned its volume (33.938 m3 an
  add; the removes 5.467 m3 on the host and 5.523 m3 on the guest), and each game logged
  `terrain.add_water in a session: changes this game's water only ...` and the same for `remove_water` once.
- **The host's water reached the guest 1 to 2 s after the guest's own first edits** (B and C at 15 s): A (host only,
  5 s) read 0.0568 m on the guest at 16 s, the host's value then (0.0566). D (the host's edit at 15 s) read 0.1268 m on
  the guest at 17 s, before the guest's own D edit at 20 s.
- **The guest's D edit then doubled the water there.** From then on the guest held more water than the host: 10 mm more
  at D at 60 s, and after the water had spread over the flat site 7.3 mm against 5.8 mm everywhere at 237 s, about 25%
  more. The two never converged in the 4 minutes.

## What this says
An edit made on every game stays in step only if the host's water does not reach a guest first. When the host's copy
arrives before the guest's own edit, the guest applies the edit twice. In run 3 nothing arrived before the guest's
edits, which is why it matched to the millimetre.
