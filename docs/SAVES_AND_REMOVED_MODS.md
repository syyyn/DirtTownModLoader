# Saves and removed mods

Sources: the game's mod SDK guide, sections "Installing a mod" and "Saves", and the DT Scanner's research on save formats and mod behavior.

## Removing or switching off a mod

- A save that holds a mod's machine still loads after you remove the mod. The machine is left out of the game. The game tells you so once, and the save keeps the machine's record.
- When the mod is back, the machine returns where it was saved.
- The switch on a loaded mod's row on the Mods page works the same way. While the mod is off, its machines leave the station, and the saves keep their machines for when it is back on.

## What a save keeps for a machine

A save keeps the following for each machine of a mod:

- Where the machine's first body stands.
- Every joint axis's position, and each articulation's two turns.
- Each bogie's two beams, an oscillating axle's roll, and a road drive's front wheel steer.
- Each `[[value]]`, each moving `[[frame]]`'s place, and the panels' latched toggles.
- The engine, the seat's revs and speed, the parking brake, the tailgate, and what is on its hitch.

A machine saved steered, tipped and loaded comes back that way. Every other player's game receives the same state.

## When a changed mod comes back at rest

If a mod's machine changed any of the following after the save, the machine stands where it was saved, with every joint at its rest position:

- The number of bodies, or the joints' names, kinds or bodies.
- Articulations, bogies, an oscillating axle, a road drive, belts, values or frames.
- Whether it has a seat, tracks, a hitch, a tailgate, a bracket, a coupler or a tow eye.

## Site rows and attachments

A site row or an attachment that names an item no loaded mod provides is dropped. The game writes a log line that has this form: `mod: <name> left out, no loaded mod has the item '<item>'`. 

A save keeps each machine by its item ID and its mod ID. If the machine's mod no longer provides that item, the game leaves the machine out and keeps its record for the next save.

## For mod authors

The conditions above follow from what the save keeps. To avoid machines that come back at rest:

- Keep body and joint names the same between versions.
- Keep the number of bodies the same, and keep the seat, hitch, tailgate, bracket, coupler and tow eye the same.
- Keep the articulations, bogies, belts, values and frames the same when a save may hold the machine.

## For players

Removing a mod does not break a save. Machines of that mod are left out until the mod returns.

## What the loader does

Nothing here. The loader's source has no code that reads or writes save files.

## See also

- [ITEM_ROWS.md](./ITEM_ROWS.md) – Tables in machine files (values, frames, hinges, etc.)
- Game SDK guide: [github.com/syyyn/DT_Scanner/modsdk/README.md](https://github.com/syyyn/DT_Scanner/blob/main/modsdk/README.md)
