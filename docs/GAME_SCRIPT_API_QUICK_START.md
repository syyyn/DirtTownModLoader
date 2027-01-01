# Game Script API: Core Reference

For modders new to scripting, this is the essential subset. For the complete API, see [GAME_SCRIPT_API.md](./GAME_SCRIPT_API.md).

The game's authoritative reference is its mod SDK guide:
[github.com/syyyn/DT_Scanner/modsdk/README.md](https://github.com/syyyn/DT_Scanner/blob/main/modsdk/README.md)

This guide summarizes the core calls and constraints for practical modding. Exact limits and error cases are in the SDK.

---

## Quick start: where scripts run

An item's `[scripts]` names its Luau files. Each runs in its own isolated state.

| Script | Entry | Where | When | Use it for |
|---|---|---|---|---|
| `step` | `step(dt)` | The game simulating the machine | Each tick, before physics | Machine behavior—ask rams, set axes, read sensors |
| `render` | `render(dt)` | Every game watching the machine | Each tick, after physics | Sound and non-cab visuals |
| `cab` | `cab(dt, fresh)` | The game in the cab | Each tick, after render | Parts seen only from the seat |

`dt` is tick duration in seconds. `fresh` is true on the first tick after the eye moved into this cab.

Each script gets its own 4 MB of memory and CPU budgets:
- `step`: 10,000 interrupts / 20 ms per tick, 150 ms per second
- `render` or `cab`: 2,000 interrupts / 20 ms per tick, 150 ms per second
- Top level + `start()`: 100,000 interrupts / 200 ms per tick

If a script exceeds limits, it stops for good on that game. The machine keeps running without it.

---

## The start function

Define `start(how)` to initialize your script once, after the file loads and before the first tick.

```lua
function start(how)
    print("Started: " .. how)
end
```

`how` tells you why the state began:
- `"site"` – Built from a site row (new game or scenario)
- `"new"` – Built in play (order or delivery)
- `"stood"` – Respawned, recovered, or called back
- `"load"` – Save was loaded
- `"taken"` – Another player took over the machine
- `"view"` – Render script on a viewing-only game, or a cab script

**Important:** Script variables are **not saved**. On load, respawn, or takeover, the file runs again from the top. Use `start(how)` to detect state transitions.

---

## Making handles

Use these at the top of your file to get references to parts of the machine:

```lua
local lift_ram = machine.ram("lift_ram")
local hull = machine.body("hull")
local engine_voice = machine.voice("engine")
```

If a name doesn't exist, the script stops immediately. A second call with the same name returns the same handle. Handles are: `Body`, `Ram`, `Belt`, `Intake`, `Jaw`, `Shaker`, `Value`, `Axis`, `Grade`, `Part`, `Hands`, `Voice`.

---

## Core machine calls (40 most-used)

### Reading controls and state

```lua
local lever_value = machine.lever("control_name")  -- Axis: -1 to 1. Hold: 0 to 1. Toggle: 1 or 0. Select: share.
local is_pressed = machine.pressed("name")         -- True once, on tick after press down.
local was_worked = machine.worked("name")          -- True once, in next call after panel work.

local is_running = machine.running()               -- Engine on or off.
local engine_state = machine.engine()              -- "off", "cranking", or "running".
local rpms = machine.rpm()                         -- Engine revs. 0 if no engine.
local occupied = machine.occupied()                -- Someone seated.
```

### Setting controls

```lua
machine.latch("toggle_name")                       -- Latch a toggle on without counting as player work.
machine.release("toggle_name")                     -- Release a toggle latch.
machine.toast("One line max 64 bytes")             -- Show driver a message once per second.
```

### Drive and power

```lua
local load = machine.load()                        -- 0 to 1: max of pump and drive load.
local pump_load = machine.pump_load()              -- 0 to 1: what rams draw.
local drive_load = machine.drive_load()            -- 0 to 1: what drivetrain asks.
local throttle = machine.throttle()                -- -1 to 1.
local is_braking = machine.braking()               -- Brake on/off.
local speed = machine.speed()                      -- m/s of first body.
local fwd_speed = machine.forward_speed()          -- m/s along body's forward axis. Negative when backing.
```

### Towing and coupling

```lua
local is_towing = machine.towing()                 -- Hitch has trailer.
local is_coupled = machine.coupled()               -- Pin holds tow eye.
local pin_kg = machine.pin_load()                  -- kg trailer eye leaves on hitch pin.
local chains_info = machine.chains()               -- Hooked chains: position, recovery point, pull, direction.
```

### Ground and contact

```lua
local ground_material = machine.body("hull"):ground()  -- Material name: "snow", etc.
local height = machine.body("hull"):height()          -- m above ground at origin.
local water_depth, is_submerged = machine.body("hull"):water()  -- Standing water depth and submerged flag.
local contacts = machine.contacts()                -- Contacts this tick, strongest first. Max 256 listed.
local impacts = machine.impacts()                  -- What hit since last call.
```

### Joints and rams

```lua
local joint_pos = machine.joint("joint_name")      -- Joint position in degrees or metres.
local joint_speed = machine.joint_speed("name")    -- Change per tick.
local joint_range = machine.joint_range("name")    -- Two stops: [min, max].
local load_share = machine.joint_load("name")      -- 0 to 1: relief used last tick.
local ram_ask = machine.joint_ask("name")          -- -1 to 1: what ram asks this tick.
```

### Hydraulic asks

```lua
local my_ram = machine.ram("lift_ram")
my_ram:ask(0.5)                                    -- Ask this tick: -1 to 1 stroke share.
my_ram:float()                                     -- Put ram in float (no ask).
```

### Reading other machines

```lua
local is_copy = machine.is_copy()                  -- True if this game only watches the machine.
local stream_held = machine.stream_held()          -- True if stream held last sample on viewing game.
local elapsed = machine.time()                     -- Seconds since script started on this game.
```

---

## Body calls (reading the machine's motion)

```lua
local pos = hull:position()                        -- Origin in metres from site origin.
local up, fwd, right = hull:up(), hull:forward(), hull:right()  -- Axes as unit vectors.
local vel = hull:velocity()                        -- Linear velocity.
local spin = hull:spin()                           -- Angular velocity.
local touching = hull:touching()                   -- Material the cutting edge presses. Nil if not cutting.
```

---

## Handle types and common patterns

### `Ram` – Hydraulic cylinders

```lua
local lift_ram = machine.ram("lift_ram")

function step(dt)
    -- Ask the ram to move: -1 fully retracted, 0 neutral, 1 fully extended
    lift_ram:ask(machine.lever("lift_lever"))
end
```

`Ram:stroke()` and `Ram:rate()` read current state.

### `Belt`, `Intake`, `Shaker`, `Jaw` – Attachments

```lua
local cutter_belt = machine.belt("cutter")
local loader_intake = machine.intake("loader")
local jaw = machine.jaw("crusher")

function step(dt)
    cutter_belt:run(machine.lever("speed"))       -- 0 to 1 speed share.
    loader_intake:run(machine.lever("loader"))    -- 0 to 1 rate share.
    jaw:run(0.5)                                   -- Run jaw at 50%.
end
```

Read state with `:rocks()`, `:chewing()`, `:took()`, `:broke()`.

### `Axis` – Gimbals (articulation)

```lua
local bucket_tilt = machine.axis("bucket")

function step(dt)
    local target_degrees = machine.lever("tilt") * 45  -- -45 to +45 degrees
    bucket_tilt:set(target_degrees, 30)           -- Target, rate in deg/sec.
end
```

### `Grade` – Blade grade hold

```lua
local grade = machine.grade("blade_grade")

function step(dt)
    if machine.pressed("engage_grade") then
        grade:let_go()
    end
    
    local error = grade:error()                    -- How much edge must rise to reach held surface.
    if error > 0.1 then
        machine.toast("Grade holding " .. math.floor(error * 100) .. " cm high")
    end
end
```

### `Part` – Animated parts (render or cab only)

```lua
local door = machine.part("door")

function render(dt)
    door:turn(30)                                  -- Rotate 30 degrees about part's axis.
    door:show(true)                                -- Show (true) or hide (false).
end
```

### `Voice` – Sound playback

```lua
local engine_voice = machine.voice("engine")
local horn_voice = machine.voice("horn")

function render(dt)
    engine_voice:load(machine.load())              -- Engine load affects engine sound pitch.
    if machine.pressed("horn") then
        horn_voice:hit(1)                          -- Play hit sound at full strength.
    end
end
```

### `Value` – Named persistent numbers

```lua
local fuel_level = machine.value("fuel")

function step(dt)
    fuel_level:set(math.max(0, fuel_level:get() - 1))  -- Consume 1 unit per tick.
end
```

### `Hands` – Driver input (cab only)

```lua
function cab(dt, fresh)
    local left_lever, right_lever = machine.hands():travel()  -- Left and right track levers.
    local brake_share = machine.hands():brake()    -- Brake pedal: 0 to 1.
end
```

---

## Common patterns

### Boost pump logic

```lua
local pump = machine.ram("pump")
local accumulator = machine.value("accumulator")

function step(dt)
    local load = machine.load()
    
    -- Pump at full if load is high, at half if accumulator is low.
    if load > 0.7 then
        pump:ask(1)
    elseif accumulator:get() < 100 then
        pump:ask(0.5)
    else
        pump:ask(0)
    end
end
```

### Mode switching with latch

```lua
local mode_value = machine.value("mode")  -- 0 = idle, 1 = dig, 2 = spread

function step(dt)
    if machine.pressed("mode_button") then
        local next_mode = (mode_value:get() + 1) % 3
        mode_value:set(next_mode)
        machine.latch("mode_button")  -- Don't count as player input.
    end
end
```

### Reading ground and adapting

```lua
local bucket = machine.body("bucket")

function step(dt)
    local material = bucket:ground()
    
    if material == "snow" then
        bucket_lift:ask(0.8)  -- Lift high for snow.
    elseif material == "mud" then
        bucket_lift:ask(0.6)  -- Lower for mud.
    end
end
```

### Physics sleep state

```lua
function step(dt)
    local hull = machine.body("hull")
    if not hull:asleep() then
        -- Machine is moving or in contact.
        if machine.load() > 0 then
            -- Actively working. Keep engine running.
        end
    end
end
```

---

## Things to know

- **Libraries available:** `base`, `coroutine`, `table`, `string`, `math`, `utf8`, `bit32`, `buffer`, `vector`.
- **Libraries absent:** `os`, `io`, `debug`, `require`. They are frozen and cannot be extended.
- **Random numbers:** `math.random()` gives identical sequences on every game. Use for reproducible behavior.
- **Print:** `print(text)` writes to the game log. Max 200 bytes per line, 10 lines per second.
- **Stopped scripts:** If a script errors or exceeds CPU limits, it stops and the machine keeps working. The game logs why.

---

## Next steps

- Read the **full [GAME_SCRIPT_API.md](./GAME_SCRIPT_API.md)** for all 109 calls and handle types.
- Check the **mod SDK guide** ([github.com/syyyn/DT_Scanner/modsdk/README.md](https://github.com/syyyn/DT_Scanner/blob/main/modsdk/README.md)) for exact limits, edge cases, and physics details.
- Look at **shipped mod examples** in the SDK to see real patterns in use.
