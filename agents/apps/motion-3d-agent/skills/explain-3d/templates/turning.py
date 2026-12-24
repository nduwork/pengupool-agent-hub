"""TEMPLATE turning: things that spin or go round each other in the light of the Sun: day and night, moon phases, orbits, seasons, an eclipse of the Moon.

Change only the lines between a CHANGE line and its END line, and facts.json."""
import templates as T

# CHANGE STEPS: one per spoken line: (caption, name or names to show, or None). Names: a body, a place, or the two of HALVES
STEPS = [("Why does the Moon change its shape?", ["Earth", "Moon"]), ("New Moon: its night side faces us", "Moon"), ("First quarter: we see half of the lit side", "Moon"),
         ("Full Moon: we see all of the lit side", "Moon")]
# END

# CHANGE BODIES: (name, look, radius, what it goes round or None, distance to that). Look: "sun", "earth", "moon" or a colour
# One "sun". Radii and distances in any units; draw them larger or nearer than life and say so in facts.json
BODIES = [("Sun", "sun", 0.5), ("Earth", "earth", 0.6), ("Moon", "moon", 0.3, "Earth", 1.4)]
# LEAN: how far a globe's axis leans, in degrees, such as {"Earth": 23.4}; this also draws the axis. PLACES: (name, body, latitude, longitude, "house" or "pin")
LEAN, PLACES = {}, []
# HALVES: None, or (body, "Day", "Night"). SEEN: None, or (moon, planet): the moon as people there see it. ECLIPSE True: the Earth shades the Moon (not for an eclipse of the Sun)
HALVES, SEEN, ECLIPSE = None, ("Moon", "Earth"), False
# END

# CHANGE EVENTS: {step: (who, what the picture shows)}. It gets there early in that step and stays until the step ends
# A place: sunrise, morning, noon, midnight, night, or afternoon and sunset. A moon: new, first quarter, full, last quarter
# A leaning globe on its way round the Sun: spring, summer, autumn, winter. All: turn, once round
EVENTS = {2: ("Moon", "new"), 3: ("Moon", "first quarter"), 4: ("Moon", "full")}
# END


def build(mute=False):
    return T.turning(__file__, BODIES, STEPS, EVENTS, places=PLACES, lean=LEAN, halves=HALVES, seen=SEEN, eclipse=ECLIPSE, mute=mute)
