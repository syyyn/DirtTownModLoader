# Game script API

Covers the game's own machine scripting, from build 27700264 (`d92831bb5c11`). The loader's extra tables (`loader`, `world`, `terrain`, `store`) are in [LUAU.md](./LUAU.md).

The game's full reference is its mod SDK guide in the DT_Scanner repo:
[github.com/syyyn/DT_Scanner/modsdk/README.md](https://github.com/syyyn/DT_Scanner/blob/main/modsdk/README.md)

The descriptions below are short summaries. Use the guide for exact limits and error cases.

## Where a script runs

An item names its scripts in `[scripts]`. Each key is optional, and each names a `.luau` file beside the item. Each
script runs in its own Luau state. Scripts do not share variables.

| Key | Entry function | Runs on | When | Use it for |
|---|---|---|---|---|
| `step` | `step(dt)` | The one game that simulates the machine. In single player that is yours. In a session, it is the game of the player driving. | Each tick, before the rams and physics. | Machine behavior: asking rams, valves, set axes, a grade servo. |
| `render` | `render(dt)` | Every game that has the machine. | Each tick, after physics. | Sound and parts drawn outside the cab. |
| `cab` | `cab(dt, fresh)` | Only a game whose eye is in this machine's cab. | Each tick, right after `render`. | Parts seen only from the seat (`[model] inside`). |

`dt` is the tick length in seconds. `fresh` is true on the cab script's first tick after the eye was elsewhere.

An attachment has a `step` script and no `cab` script. While its carrier's bracket pins it, the attachment's step runs on
the game that simulates the carrier. Once let go, it runs on the game that simulates the attachment.

## The `start` function

Each script may define `start(how)`. It runs once, after the file's top level and before the first tick. `how` says why
the state begins on this game:

| `how` | Meaning |
|---|---|
| `"site"` | Built from a site row. A new game or a scenario. |
| `"new"` | Built in play, by an order or a delivery. |
| `"stood"` | Stood again after it started: a respawn, a recovery or a call. |
| `"load"` | A save was loaded. The machine stands as saved. |
| `"taken"` | This game took the machine over from another player. |
| `"view"` | A render script on a game that only shows the machine, and every cab script. |

A script's variables are neither saved nor sent. A save load, a player joining, or a take-over runs the file again from
the top.

## Libraries and limits

- Available: Luau's base library, `coroutine`, `table`, `string`, `math`, `utf8`, `bit32`, `buffer`, `vector`.
- Removed: `table.move`, `getfenv`, `setfenv`, `gcinfo`.
- Absent: `os`, `io`, `debug`, `require`. The globals and libraries are frozen.
- `print` writes `mod <id>: print: <text>` to the game's log. A line is at most 200 bytes, and at most ten lines a second.
- `math.random` gives the same numbers on every game and every run.
- `typeof` returns a handle's kind: `Body`, `Ram`, `Belt`, `Intake`, `Jaw`, `Shaker`, `Value`, `Axis`, `Grade`, `Part`,
  `Hands` or `Voice`.

### Budgets

| | `step` | `render` or `cab` | Top level and `start()` together |
|---|---:|---:|---:|
| Interrupts per call | 10,000 | 2,000 | 100,000 |
| CPU time per call | 20 ms | 20 ms | 200 ms |

Also: a script's ticks may use at most 150 ms of CPU time in any one second. Each script has at most 4 MB of memory.

A script that errors, or runs past a limit, stops for good on that game. The game writes one line to the log:
`mod <id>: script <file> stopped, the machine goes on without it: <reason>`. The machine keeps running without that
script. A stopped step script leaves each ram on its row's `ask`. A stopped render script stops the klonk and loop voices.
The engine voice then plays its own load. A stopped cab script turns no parts. A stopped script starts again when the machine is built again, or when another player takes it over.

## Handles

Make a handle once, usually at the top of the file, by name:

```lua
local lift = machine.ram("lift_ram")
local hull = machine.body("hull")
```

A name that names nothing stops the script where the handle is made. A second call with the same name returns the same
handle. Handle types: `Body`, `Ram`, `Belt`, `Intake`, `Jaw`, `Shaker`, `Value`, `Axis`, `Grade`, `Part`, `Hands`, `Voice`.

## Calls

"any" means top level, `start()`, `step`, `render` and `cab`. Other names mean only inside that entry function.
Calling a function out of its place is an error that stops the script.

### `machine` (55 calls)

| Call | Runs in | Summary |
|---|---|---|
| `machine.lever(name)` | step | A control's value: axis -1 to 1, hold 0 to 1, toggle 1 or 0, select share. |
| `machine.pressed(name)` | step | True on the one tick after a press control goes down. |
| `machine.worked(name)` | any | True once, in the script's next call, after a panel control was worked. |
| `machine.release(name)` | step | Lets a toggle latch go. |
| `machine.latch(name)` | step, start | Latches a panel toggle on, without counting as a player's work. |
| `machine.toast(text)` | step | Shows the driver one line, at most 64 bytes, at most once a second. |
| `machine.running()` | any | Whether the engine runs. |
| `machine.engine()` | any | `"off"`, `"cranking"` or `"running"`. |
| `machine.rpm()` | any | Engine revs, 0 with no engine. |
| `machine.stalled()` | step | Engine stalled by flood water, with someone seated. |
| `machine.occupied()` | step | Someone sits in the seat. |
| `machine.load()` | any | 0 to 1: the larger of pump load and drive load. |
| `machine.pump_load()` | any | 0 to 1: what the rams draw on the pump. |
| `machine.drive_load()` | any | 0 to 1: what the drive asks of the engine. |
| `machine.throttle()` | any | -1 to 1. |
| `machine.braking()` | any | Whether the brake is on. |
| `machine.brake_share()` | step | 0 to 1: how much of the brake is on. |
| `machine.speed()` | any | Speed of the first body, m/s. |
| `machine.forward_speed()` | any | Speed along the body's forward, m/s. Negative when backing. |
| `machine.track_speed()` | any | Left and right belt speeds, m/s. Error on a machine without tracks. |
| `machine.top_speed()` | any | The drive's top speed, m/s. |
| `machine.start_range()` | any | Share of top speed that the select's start position gives. |
| `machine.cut_force()` | any | Newtons the ground pushes back on cutting bodies and pinned attachments. |
| `machine.towing()` | any | Whether its hitch has a trailer coupled. |
| `machine.coupled()` | any | Whether a pin holds its own tow eye. |
| `machine.pin_load()` | any | kg that a coupled trailer's eye leaves on the hitch pin. |
| `machine.rate(kg, at)` | step | Rates the springs of its two axle lines as if `kg` more stood at point `at`. |
| `machine.chains()` | step | Tow chain or winch line ends hooked on it: position, recovery point, pull, direction. |
| `machine.chain_pull([n])` | step | Newtons pulling recovery point `n`, or the most on any point. |
| `machine.contacts()` | step | Contact points solved last tick, strongest first. At most 256 are listed. |
| `machine.impacts()` | any | What hit the machine since the script's last call. |
| `machine.wet()` | any | 0 to 1: how much the tracks splash through standing water. |
| `machine.is_copy()` | any | True on a game that only watches the machine. |
| `machine.stream_held()` | any | True on a watching game when the stream held the last sample. |
| `machine.time()` | any | Seconds since the script started on this game. |
| `machine.joint(name)` | any | Joint position. Also reads an articulation axis as `"<articulation>.<axis>"`. |
| `machine.joint_speed(name)` | any | Joint speed over the last tick. |
| `machine.joint_range(name)` | any | The joint's two stops. |
| `machine.joint_load(name)` | any | 0 to 1: share of the ram's relief used over the last tick. |
| `machine.joint_ask(name)` | any | -1 to 1: what the ram's valve asks this tick. |
| `machine.axis(name)` | any | A gimbal's set axis, as an `Axis` handle. |
| `machine.ram(name)` | any | A `Ram` handle. |
| `machine.value(name)` | any | A `Value` handle. |
| `machine.signal(name)` | step | The number a named signal holds, such as `"front_left.load"`. |
| `machine.belt(name)` | any | A `Belt` handle. |
| `machine.intake(name)` | any | An `Intake` handle. |
| `machine.shaker(name)` | any | A `Shaker` handle. |
| `machine.jaw(name)` | any | A `Jaw` handle. |
| `machine.grade(name)` | any | A `Grade` handle. |
| `machine.body(name)` | any | A `Body` handle. |
| `machine.part(name)` | any | A `Part` handle. |
| `machine.hands()` | cab | A `Hands` handle on the game that simulates the machine. Nil elsewhere. |
| `machine.stick(name)` | any | Which stick axis the player's bindings put a control on. |
| `machine.roller(name)` | any | Which hand's thumb roller the player's joystick bindings put a control on. |
| `machine.voice(name)` | any | A `Voice` handle for an engine voice, klonk or loop voice. |

### `Body` (17 calls)

| Call | Runs in | Summary |
|---|---|---|
| `Body:position()` | any | Origin, metres from the site origin. |
| `Body:up()`, `Body:forward()`, `Body:right()` | any | The body's axes as unit vectors. |
| `Body:velocity()`, `Body:spin()` | any | Linear and angular velocity. |
| `Body:height([at])` | any | Height over the ground, at the origin or at a point in the body's frame. |
| `Body:mass()` | any | Mass from the file, kg. |
| `Body:com()` | any | Centre of mass, metres from the site origin. |
| `Body:water([at])` | any | Metres of standing water, and whether the point is under the surface. |
| `Body:ground()` | any | Name of the material on the ground under the origin, such as `"snow"`. |
| `Body:touching()` | step | Material the cutting edge presses this tick. Nil for a body that does not cut. |
| `Body:contacts()` | step | `machine.contacts()` for this body alone. |
| `Body:asleep()` | step | Whether the physics has put the body to sleep. |
| `Body:bears(at, across, along)` | step | Whether the underside of a box bears on the ground or a solid. |
| `Body:carry(share)` | step | 0 to 1: how much of the shapes' `carries` velocity is carried by loose material. |
| `Body:nudge(offset [, turn])` | render | Small offset and turn for the body. See the section on build 27700264. |

### `Ram` (6 calls)

| Call | Runs in | Summary |
|---|---|---|
| `Ram:ask(share [, gain])` | step | Asks the ram this tick, in place of its row's `ask`. `share` is -1 to 1. |
| `Ram:float()` | step | Puts the ram's valve in its float position this tick. |
| `Ram:command()` | step | The stroke and rate the rams will drive the ram to this tick. Call it after the step's `Ram:ask`. An ask made after it is an error. |
| `Ram:stroke()` | any | The stroke the ram was last driven to. |
| `Ram:rate()` | any | Full rate. |
| `Ram:range()` | any | The joint's two stops. |

### `Axis`, `Grade`, `Belt`, `Intake`, `Shaker`, `Jaw`, `Value`

| Call | Runs in | Summary |
|---|---|---|
| `Axis:set(value, rate)` | step | Sets a gimbal's target, in degrees and degrees a second. |
| `Grade:engaged()` | step | Whether the grade hold is on and the engine runs. |
| `Grade:locked()` | step | Whether its tilt is locked to the held cross grade. |
| `Grade:error()` | step | Metres the edge's middle must rise to reach the held surface. |
| `Grade:cross_error()` | step | Metres the edge's +x end stands off the held cross grade. |
| `Grade:let_go()` | step | Releases the hold at once. |
| `Belt:run(share)` | step | Runs the belt at `share` (0 to 1) of its speed. Held until set again. |
| `Intake:run(share)` | step | Share (0 to 1) of its rate it may take. Held until set again. |
| `Shaker:run(share, boost)` | step | Shake share (0 to 1) and kick boost (0 to 4, default 1). |
| `Shaker:rocks()` | any | Rocks lying in the shaker's box at its last tick. |
| `Jaw:run(share)` | step | Share (0 to 1) the jaw works at. |
| `Jaw:chewing()` | any | Whether the jaw holds a rock it chews. |
| `Jaw:took()` | step | Whether the jaw took a rock whole at its last tick. |
| `Jaw:broke()` | step | Whether the jaw broke a rock at its last tick. |
| `Value:set(x)` | step, start | Sets the value, clamped to -1000 to 1000. Held until set again. |
| `Value:get()` | any | The value as it stands. |

### `Part` (6 calls)

| Call | Runs in | Summary |
|---|---|---|
| `Part:turn(a [, b])` | render or cab | Turns the part `a` degrees about its `<part>_axis`. `b` turns it about `<part>_axis2`. |
| `Part:spin(a, axis)` | render or cab | Turns the part `a` degrees about a vector in its parent's frame. |
| `Part:slide(by)` | render or cab | Moves the part by a vector in metres, each axis within 10 m. |
| `Part:show(visible)` | render or cab | Draws the part or hides it. |
| `Part:roll(share)` | cab | Rolls a driver's hand roller, -1 to 1. |
| `Part:press(share)` | render | Sets how far a driver's hand thumb presses the press key on the part, 0 to 1. |

### `Hands` (4 calls)

| Call | Runs in | Summary |
|---|---|---|
| `Hands:lever(name)` | cab | The control's value as the step read it this tick. |
| `Hands:travel()` | cab | The two track levers this tick, left then right. |
| `Hands:brake()` | cab | 0 to 1: the brake as this tick left it. |
| `Hands:range()` | cab | The seat's speed range position and how many positions there are. |

### `Voice` (5 calls)

| Call | Runs in | Summary |
|---|---|---|
| `Voice:load(share)` | render | The engine voice's heard load, 0 to 1. |
| `Voice:hit(hard)` | render | Plays a klonk hit, 0 to 1. |
| `Voice:land(hard)` | render | Plays a landing klonk, 0 to 1. |
| `Voice:wiggle(hard)` | render | Plays a pinned klonk's wiggle, 0 to 1. |
| `Voice:play(share)` | render | A loop voice's level, 0 to 1. |

## Calls added in build 27700264

| Call | Where | Summary | Status |
|---|---|---|---|
| `Body:nudge(offset [, turn])` | render | Stores a small offset and turn for the body. | Handler read. Not tested in game. |
| `Part:show(visible)` | render or cab | Shows or hides a part. | Handler read. Not tested in game. |
| `Part:press(share)` | render | Sets the thumb press share for a driver's hand. | Handler read. Not tested in game. |

The guide does not document these three calls. The "Runs in" column comes from the scanner's reading of their handlers.

These are nil on earlier builds. Guard them before use, inside `render`:

```lua
local hull = machine.body("hull")

function render(dt)
    if hull.nudge then
        hull:nudge(vector.create(0, 0.01, 0))
    end
end
```

## Open

- Check the three build-27700264 calls in game before describing what they do.
