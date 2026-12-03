# Tama-chan's logic file.
# Every command (except "version" and "update") are defined here. They then get defined in main.py.

import datetime
import random
import time
import art
from state import MAX_CANDY, MAX_GIFTS

SLEEP_DURATION = 60 * 60

# how fast Tama-chan's needs drift while she's awake and unattended
HUNGER_RATE_PER_MIN = 1 / 10               # +1 hunger every 10 minutes awake
ENERGY_RATE_PER_MIN = 1 / 15               # -1 energy every 15 minutes awake
NEGLECT_HAPPINESS_RATE_PER_MIN = 1 / 20   # happiness decreases if she's left starving
NEGLECT_HUNGER_LEVEL = 80

SLEEPY_BELOW = 70            # she only agrees to sleep under this energy
LOW_ENERGY_THRESHOLD = 30    # too tired to play
TIRED_THRESHOLD = 20         # too tired to be poked or hugged

# chances. They get rolled every time they're used: dice rolled at import time
# would be rolled ONCE per run, and the TUI keeps running for a whole session.
CANDY_CHANCE = 1 / 2         # a feed uses up a candy (if she has any)
NIGHTMARE_CHANCE = 1 / 6     # she has a nightmare when she goes to sleep
GIFT_CHANCE = 1 / 4          # playing, poking or hugging her can leave a gift

# command responses
FEED_MESSAGES = [
    "Tama-chan happily eats. :3",
    "Nom nom nom~ Tama-chan is satisfied.",
    "Tama-chan devours the snack in record time!",
]

PET_MESSAGES = [
    "Tama-chan seems happy. :3",
    "Tama-chan nuzzles into your hand~",
    "Tama-chan purrs contentedly.",
]

PLAY_MESSAGES = [
    "Tama-chan had fun playing! >:3",
    "Tama-chan pounces around gleefully~",
    "Tama-chan chases her tail in circles, giggling.",
]

POKE_MESSAGES = [
    "You poked Tama-chan. She seems amused.",
    "You poked Tama-chan. She pokes you back. :3",
    "You poked Tama-chan. She wiggles happily. <3",
]

HUG_MESSAGES = [
    "Tama-chan enjoyed the hug. <3",
    "Tama-chan happily cuddles back. :3",
    "Tama-chan feels loved. :3",
    "Tama-chan snuggles into the hug. >w<",
]

# shown when affection (play / poke / hug) leaves a gift behind
GIFT_FOUND_MESSAGES = [
    "You slide a wrapped gift toward Tama-chan. <3",
    "A little gift appeared under the tree! Tama-chan pretends she knows nothing. >.>",
    "A mysterious gift. Tama-chan looks excited. :3",
    "You drag a gift out from behind the couch. It's for Tama-chan! :3",
]

# what an opened gift can hold. Each one: a few messages + optional effects.
# candy / happiness / hunger are added to her stats (hunger below 0 = less hungry)
GIFT_REWARDS = [
    {"messages": ["You opened the gift. Candy! Tama-chan gets a whole handful of it. :3",
                  "The gift is full of candy canes! Tama-chan's eyes sparkle. :3"],
     "candy": 3},
    {"messages": ["Inside the gift is a tiny scarf. Tama-chan wears it proudly. >:3",
                  "Inside the gift is a squeaky toy. Tama-chan squeaks it nonstop."],
     "happiness": 10},
    {"messages": ["The gift holds a freshly baked cookie. Nom nom nom~"],
     "hunger": -15},
    {"messages": ["The gift is just an empty box. Tama-chan is delighted by it anyway. :3"],
     "happiness": 5},
    {"messages": ["Inside the gift is a Christmas ornament. Tama-chan hides it... for later. >.>"],
     "happiness": 5, "candy": 1},
]

CANDY_MESSAGES = [
    "Tama-chan happily eats her obtained candy. :3",
    "Nom nom nom~ Tama-chan is satisfied with the candy.",
    "Tama-chan devours the candy in record time!",
]

# maximum and minimum values
def _clamp(value, low=0, high=100):
    return max(low, min(high, value))


def _parse_time(value):
    try:
        return datetime.datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def minutes_since_last_seen(data, now=None):
    now = now or datetime.datetime.now()
    last_seen = _parse_time(data.get("last_seen"))
    if last_seen is None:
        return 0

    return max(0, (now - last_seen).total_seconds() / 60)


def tick(data, now=None):
    """Bring Tama-chan's needs up to date. Call once per run.

    - While she's asleep nothing decays, and she wakes up once SLEEP_DURATION has passed.
    - Only time she was actually AWAKE counts as decay, including the stretch after she woke up on her own.
    - Stats stay as unrounded floats so frequent check-ins can't swallow the fractions; round only when displaying."""
    now = now or datetime.datetime.now()
    awake_from = _parse_time(data.get("last_tick")) or now

    if data.get("sleeping", False):
        wake_at = datetime.datetime.fromtimestamp(data["sleep_started"] + SLEEP_DURATION)

        if now < wake_at:
            data["last_tick"] = now.isoformat()
            return

        data["sleeping"] = False
        data["sleep_started"] = None
        data["nightmare"] = False
        data["energy"] = 100
        awake_from = max(awake_from, wake_at)

    minutes = max(0, (now - awake_from).total_seconds() / 60)

    if minutes > 0:
        old_hunger = data["hunger"]
        data["hunger"] = _clamp(data["hunger"] + minutes * HUNGER_RATE_PER_MIN)
        data["energy"] = _clamp(data["energy"] - minutes * ENERGY_RATE_PER_MIN)

        # only the minutes spent AT/ABOVE the neglect level hurt her happiness
        # (not the whole stretch just because she ended up there)
        if old_hunger >= NEGLECT_HUNGER_LEVEL:
            starving = minutes
        else:
            starving = minutes - (NEGLECT_HUNGER_LEVEL - old_hunger) / HUNGER_RATE_PER_MIN
        starving = max(0, min(minutes, starving))

        if starving > 0:
            data["happiness"] = _clamp(
                data["happiness"] - starving * NEGLECT_HAPPINESS_RATE_PER_MIN
            )

    data["last_tick"] = now.isoformat()


def _sleeping_reply(data):
    # If she's asleep, show her sleeping and return a message; otherwise None.
    if data.get("sleeping", False):
        print(art.sleepy)
        return "Shh... Tama-chan is sleeping. zzz..."
    return None


def _maybe_gift(data):
    # affection can leave a gift behind. Returns extra text for the reply ("" = no gift).
    if data["gifts"] >= MAX_GIFTS or random.random() >= GIFT_CHANCE:
        return ""
    data["gifts"] += 1
    return "\n" + random.choice(GIFT_FOUND_MESSAGES) + " (+1 gift)"


# feed
def feed(data):
    asleep = _sleeping_reply(data)
    if asleep:
        return asleep

    if data["hunger"] < 1:
        print(art.shy)
        return "Tama-chan isn't hungry yet."

    if data["candy"] > 0 and random.random() < CANDY_CHANCE:
        data["hunger"] = _clamp(data["hunger"] - 10)
        data["candy"] = (data["candy"] - 1)
        print(art.happy)
        return random.choice(CANDY_MESSAGES)

    else:
        data["hunger"] = _clamp(data["hunger"] - 10)
        print(art.happy)
        return random.choice(FEED_MESSAGES)


# pet
def pet(data):
    asleep = _sleeping_reply(data)
    if asleep:
        return asleep

    data["happiness"] = _clamp(data["happiness"] + 5)
    print(art.loved)
    return random.choice(PET_MESSAGES)


# play
def play(data):
    asleep = _sleeping_reply(data)
    if asleep:
        return asleep

    if data["energy"] <= LOW_ENERGY_THRESHOLD:
        print(art.sleepy)
        return "Tama-chan is too tired to play right now... maybe let her sleep? :("

    data["happiness"] = _clamp(data["happiness"] + 10)
    data["energy"] = _clamp(data["energy"] - 10)
    data["hunger"] = _clamp(data["hunger"] + 10)
    print(art.excited)
    return random.choice(PLAY_MESSAGES) + _maybe_gift(data)


# sleep
def sleep(data):
    if data.get("sleeping", False):
        print(art.sleepy)
        return "Tama-chan is already asleep. zzz..."

    if data["energy"] >= SLEEPY_BELOW:
        print(art.shy)
        return "Tama-chan isn't sleepy yet."

    data["sleeping"] = True
    data["sleep_started"] = time.time()
    data["nightmare"] = random.random() < NIGHTMARE_CHANCE

    if data["nightmare"]:
        print(art.shy)
        return "Tama-chan went to sleep... but she's having a nightmare. Wake her up >.<"

    print(art.sleepy)
    return "Tama-chan went to sleep. zzz..."

# wake
def wake(data):
    if not data.get("sleeping", False):
        print(art.confused)
        return "Tama-chan is already awake..."

    # a nightmare is always worth waking her up for, however tired she is
    if data["nightmare"]:
        data["sleeping"] = False
        data["sleep_started"] = None
        data["nightmare"] = False
        print(art.loved)
        return "You woke Tama-chan from a nightmare, she appreciated it :3"

    if data["energy"] <= TIRED_THRESHOLD:
        print(art.annoyed)
        return "Tama-chan is too tired to wake up right now, please let her sleep >.<"

    data["sleeping"] = False
    data["sleep_started"] = None
    print(art.surprised)
    return "Tama-chan has been woken up."

# poke
def poke(data):
    asleep = _sleeping_reply(data)
    if asleep:
        return asleep

    if data["energy"] <= TIRED_THRESHOLD:
        print(art.annoyed)
        data["happiness"] = _clamp(data["happiness"] - 2)
        return "You poked Tama-chan. She looks annoyed. She's too tired for this right now."

    print(art.happy)
    data["happiness"] = _clamp(data["happiness"] + 5)
    return random.choice(POKE_MESSAGES) + _maybe_gift(data)


# hug
def hug(data):
    asleep = _sleeping_reply(data)
    if asleep:
        return asleep

    if data["energy"] <= TIRED_THRESHOLD:
        print(art.annoyed)
        data["happiness"] = _clamp(data["happiness"] - 2)
        return "Tama-chan doesn't want any hugs. She's sleepy."

    print(art.loved)
    data["happiness"] = _clamp(data["happiness"] + 5)
    return random.choice(HUG_MESSAGES) + _maybe_gift(data)

# gifts (open one)
def gifts(data):
    asleep = _sleeping_reply(data)
    if asleep:
        return asleep

    if data["gifts"] < 1:
        print(art.confused)
        return "You have no gifts to open... maybe play, poke or hug Tama-chan?"

    data["gifts"] -= 1
    reward = random.choice(GIFT_REWARDS)

    data["happiness"] = _clamp(data["happiness"] + reward.get("happiness", 0))
    data["hunger"] = _clamp(data["hunger"] + reward.get("hunger", 0))
    data["candy"] = max(0, min(MAX_CANDY, data["candy"] + reward.get("candy", 0)))

    message = random.choice(reward["messages"])
    if reward.get("candy"):
        message += f" (+{reward['candy']} candy)"

    print(art.excited)
    return message
