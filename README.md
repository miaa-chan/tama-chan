<div align="center">

```
                ~ feed me?
    /\_/\
   ( o.o )
    > ^ <
```

# Tama-chan

**A tiny terminal Tamagotchi.**
She gets hungry, she gets sleepy, and she notices when you're gone. :3

![License](https://img.shields.io/badge/license-Apache%202.0-ff69b4?style=for-the-badge)
![Python](https://img.shields.io/badge/python-3-ffb6c1?style=for-the-badge&logo=python&logoColor=white)


[Install](#-installation) | [Usage](#-usage) | [Achievements](#-achievements) | [Uninstall](#-uninstall) | [Roadmap](ROADMAP.md)

</div>

---

## ✿ Installation

**1. Get her.** Download the repository as a `.zip`, or clone it:

```sh
git clone https://github.com/miaa-chan/tama-chan.git
```

**2. Go to the `src` folder.** The installer, [`setup`](src/setup), lives there:

```sh
cd tama-chan/src
```

**3. Run the installer:**

```sh
./setup install
```

That's it! She's home now. (=^.^=)

> [!TIP]
> Seeing `Permission denied`?
> Run it through `sh` instead: `sh setup install`.

> [!WARNING]
> **Do NOT run it with sudo!** The installer asks for your password itself, only for
> the one step that needs it (the launcher in `/bin`).
> If the whole thing runs as root, `$HOME` becomes `/root` and her files end up
> somewhere you can't read. (The script will refuse, don't worry. :3)

**Requirements:** Python 3 (obviously) and any POSIX shell (or bash --posix). No GNU `make`, no `bashisms`,
no drama. :3

<details>
<summary><b>✧ Install options (click me!)</b></summary>

<br>

Set these as environment variables before the command if you want:

| Option | What it does | Default |
| --- | --- | --- |
| `BINDIR=/some/path` | Where the `tama` command goes | `/usr/local/bin` |
| `DESTDIR=/some/path` | Install into a staging folder | *(none)* |
| `NO_COLOR=1` | Plain black and white output | *(colors on)* |

**No root? No problem!** Put the launcher somewhere of your own, and the installer
won't ask for a password at all:

```sh
BINDIR=~/.local/bin ./setup install
```

Just make sure that folder is on your `PATH`. The installer will warn you if it isn't.

You can also run just one half of the install:

```sh
./setup install-data   # only her program files (never needs root)
./setup install-bin    # only the `tama` command
./setup help           # the full list of commands
```

</details>

<details>
<summary><b>✧ Something went wrong?</b></summary>

<br>

- **`tama: command not found`**: your `BINDIR` isn't on your `PATH`. Add it, or run the launcher by its full path.
- **`needs root, but I can't find sudo or doas`**: run as root, or pick a folder of your own with `BINDIR=~/.local/bin`.
- **`Can't find main.py next to setup`**: you're not in the `src` folder, or some files are missing from your download.

</details>

---

## ♡ Usage

After installing, just run:

```sh
tama
```

Take care of her, check on her, and enjoy! :3

| Command | What happens |
| --- | --- |
| `tama status` | See how she's doing. |
| `tama feed` | Snacks! |
| `tama pet` | Headpats |
| `tama play` | Playtime |
| `tama poke` | Boop |
| `tama hug` | Cuddles |
| `tama sleep` | Naptime |
| `tama fortune` | Ask for your fortune |
| `tama achievements` | Check your progress (some are secret...) |
| `tama trick` | Trick or treat |
| `tama version` | Tama-chan's current version you have |
| `tama update` | Update Tama-chan |

> [!NOTE]
> Sleeping takes about an hour, and nothing changes while she naps.
> A tired Tama-chan won't play, and doesn't appreciate pokes or hugs. Let her rest! (-_-)zzz

---

## ★ Achievements

Tama-chan keeps track of how you treat her! Unlock achievements by caring for her
(and sometimes by being a little naughty), and earn candy for most of them.
Check your progress with `tama achievements`. Some are secret... :3

Only actions that actually did something count, so spamming `tama feed` on a full
tummy won't get you anywhere. Visits count too, but only if they're at least
10 minutes apart.

---

## ☁ Uninstall

Leaving so soon? Okay... (._.)

```sh
./setup uninstall
```

Removes her but **keeps her save files** (`state.json` and `achievements.json`),
so she'll still be here if you ever come back. <3

```sh
./setup purge
```

Removes **everything, including her.** The installer will ask you to type `yes` first
(add `--yes` to skip the question). She will be gone forever. :(

---

## ✦ Roadmap

You can view the roadmap [here](ROADMAP.md).

## ✦ License

Tama-chan is licensed under Apache 2.0,
see [LICENSE](LICENSE) for the full text.

<div align="center">

<sub>Made with love and too much terminal time (=^.^=)</sub>

</div>
