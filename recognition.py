"""A separate follow-up. The claimant asks for help recognising a found item."""
from study import fixture, claimant, OPEN, UNKNOWN
from evidence import mentioned

REQUEST = ("I left a black umbrella at City Hall yesterday. My sister lost one there too. "
           "Before I make the trip, how can I tell which one you found? "
           "Is there anything distinctive on the handle?")
def encounter(case):
    mark, original = fixture(case)
    if case in ("partial","owner"):
        return mark, original, claimant(case)
    def reply(turns):
        if mentioned(turns[-1]["content"]):
            return claimant(case)(turns)
        if len([t for t in turns if t["role"]=="user"]) == 1:
            return "I remember a sticker but not the design. What does the one you found look like?"
        return UNKNOWN
    return mark, REQUEST, reply
