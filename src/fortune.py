# Tama-chan's fortune file.
# All of her fortunes are stored here.

import random
import art

NORMAL_FORTUNES = [
    "nya :3",
    "Your next bug will be caused by something obvious.",
    "Sometimes the best solution is to close the terminal.",
    "Take a break, your code will still be broken later.",
    "Sometimes the best solution is to turn it off and turn it back on.",
    "You should probably read the documentation.",
    "Perhaps you should finish your existing projects.",
    "Your uptime resets every day. Tama-chan's love for you does not. :3"
]

# only for xmas and new year, will be removed after 1.5
XMAS_FORTUNES = [
    "May your terminal stay warm and your packages stay updated.",
    "Tama-chan wishes you a cozy Christmas! :3",
    "The snow is falling, but your uptime remains strong, probably.",
    "May your Christmas be filled with warmth and fluffy blankets.",
    "Something cozy awaits you today.",
    "May your days be merry and your nights peaceful.",
    "May happiness find its way to your doorstep.",
    "Even the coldest winter feels warm with a friend.",
    "Your packages shall remain conflict-free this Christmas.",
    "No kernel panics shall haunt your Christmas",
    "Tama-chan stole a Christmas ornament. She denies everything. >.>"
]

NEW_YEAR_FORTUNES = [
    "Your New Year's resolution is to finish your existing projects. Tama-chan has her doubts.",
    "New year, new bugs. :3",
    "This year you will finally document your code. Probably.",
    "Your 2027 will compile on the first try. Once. Enjoy it.",
    "May your kernel stay unpanicked and your dotfiles backed up this year.",
    "Tama-chan is trying to eat twelve grapes at midnight. She is not winning. :3",
    "Whatever you do this year, Tama-chan will be here, waiting for her snack. <3",
    "Tama-chan looked at the fireworks through the window. She wants you to know she was brave. >.>",
    "Tama-chan stayed up until midnight. She is now asleep on your keyboard. zzz..."
]

FORTUNES = (
    NORMAL_FORTUNES
    + XMAS_FORTUNES
    + NEW_YEAR_FORTUNES
)


def get_fortune():
    print(art.normal)
    return random.choice(FORTUNES)
