# Fix the rim light in this shot
Reply with JSON only: {"edits":[{"old":"exact text that occurs exactly once in the file","new":"replacement"}]}. Change only this.

base.set_look now returns lights['rim'] as a SUN lamp (energy about 1, already aimed from behind and above). It has no size, and its energy is in sun units. Remove every line of this shot that changes the rim light (size, energy, location, rotation, colour) and any variable that is unused afterwards. Leave everything else exactly as it is.
