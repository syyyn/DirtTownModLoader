# Item rows: all machine tables

A machine's item file is a set of tables. Each table adds one part to the machine, such as an engine, a hitch or a sound, and rows pass values to each other by name. The full field lists are in the game's mod SDK guide, in the sections named below. This page only says what each table is, so a reader knows it exists.

The guide names 65 tables. The 36 listed here appear in DTML docs as `[name]` or `[[name]]`, but many were never named as a standalone reference.

## Tables

| Table | Section in the guide | What it is |
|---|---|---|
| `[[joint]]` | Joints | Joins a child body to its parent so it can move. Write each joint after the joint its parent hangs from. Every body but the first is the child of one joint. |
| `[[control]]` | Controls | A seat or panel control: an axis, hold, press or toggle. Each one appears in the player's bindings and takes one of 32 control channels. It needs a seat, a panel, hooks or pins to be worked. |
| `[[engine]]` | The engine | The machine's engine. One per machine. Cranks when a player takes the seat. With `run`, it cranks while the named signal is 0.5 or higher. Its revs drive the drive, the pump and the voices. |
| `[[pump]]` | The pump | The hydraulic pump on the engine. One per machine. Rams that name it draw on it. It asks nothing while the engine is off. |
| `[[steer]]` | Steers | The steering ram for a motored axis of an articulation. One per motored axis. It moves only while the engine runs. |
| `[[roll_spring]]` | Roll springs | A spring on an articulation's free axis that pushes a leaning body back upright. Its stiffness is `k`. It acts from the lean named by `from_deg`. |
| `[[filter]]` | The travel mix | Mixes one stick's throttle and steer into left and right track levers. It uses the player's stick dead band. |
| `[model]` | The model | The 3D model. Without one, the machine is drawn as its boxes. With one, bodies and gimbal axes that name a `part` are drawn by that part. |
| `[tune]` | Tuning figures | Named figures that scripts read as `tune.<name>`. Each has `value`, `min` and `max`. Scripts cannot write to it. Up to 64 entries. Press RELOAD on the Mods page after you edit a value. |
| `[[container]]` | The container | A hopper that holds a settled load. Material poured, dug or tipped into it stays in it and rides on the body. A scenario's `fill` can put material in at the start. |
| `[[grade_hold]]` | The grade hold | A hold that keeps a cutting edge on a surface so the edge can follow it. It uses the grade sticks and the seat's grade rows. A step script, or the row's `servo`, moves the rams to follow the hold, so a grade hold needs one of them. One per machine. |
| `[[hitch]]` | The hitch | A pin hitch that trailers couple to. One per machine, and it needs a seat. In a session, a player who is not the host asks the host to give them a trailer near the pin. |
| `[winch]` | The winch | A winch drum with a wire rope. A player on foot hooks the rope to a recovery point or ties it to a tree. The drum pulls in at `free_rate`, then at `rate`, and stalls at `rated`. |
| `[deck]` | The deck | A flat deck on one body that carries loose items. One per machine. |
| `[[driver]]` | The driver | The figure drawn in the seat while someone sits there. One per machine. Needs a seat and a `[model]`. |
| `[[key_fob]]` | What hangs in the cab | Something hung in the cab that swings with the machine's motion, such as a key fob or a belt. Up to 8 per machine. Needs a `[model]`. |
| `[[screen]]`, `[[light_bar]]` | The grade screen and light bars | A grade tablet in the cab, and light bars that show how far an edge is off grade. Both are laid on model parts. |
| `[[passenger_seat]]` | Passenger seats | A seat for another player beside the driver. A player on foot is offered the first free one once the driver's seat is taken. |
| `[[recovery]]` | Recovery points | Points that a tow chain or winch line hooks onto. 0 to 16 per machine. Scripts count them from 1, in file order. |
| `[[tailgate]]` | The tailgate | A chain tailgate on a container's tail. Its arms pivot on the body's sides. Its chains hang slack at first. |
| `[[engine_voice]]` | Voices | The engine sound, at the engine's revs and state. The load comes from `Voice:load` in `render`, or from the engine's own load. |
| `[[pump_voice]]` | Voices | The pump's whine, from its `ask`, and its relief valve's hiss, from its `stall`. |
| `[[track_voice]]` | Voices | Track hits, one per link travelled, and bed sounds that crossfade with belt speed. |
| `[[klonk]]` | Voices | A clank played on `Voice:hit` or `Voice:land`. With `pinned = true`, it is a bucket held by a `[bracket]`, played on `Voice:wiggle`. |
| `[[horn]]` | Voices | The horn sound. It plays while its hold control is held, and it plays whether or not the engine runs. |
| `[[bed_voice]]` | Voices | Sounds of a tipping bed: klonks at each stop, loops while it tips, and material sounds. |
| `[[jolt_voice]]` | Voices | Klonks from a truck's bodies while it moves, lands or hits something. |
| `[[drive_voice]]` | Voices | The driveline's whine and hiss, the air brake's hiss, the parking brake's latch, and ground recordings. |

## See also

- [GAME_SCRIPT_API.md](./GAME_SCRIPT_API.md) – All 109 game calls for scripts to read and control machines
- Game SDK guide for field lists and constraints: [github.com/syyyn/DT_Scanner/modsdk/README.md](https://github.com/syyyn/DT_Scanner/blob/main/modsdk/README.md)
