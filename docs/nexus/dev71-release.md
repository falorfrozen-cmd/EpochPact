# 0.1.2-dev.71: release texts

dev.71 = dev.70 + five player requests from the Nexus comments (21-29 November) + support for the 29 November game update
(Steam build 26470811; the game still reports 1.5.4, and the dev.70 desktop app refused it).

Files (C:\Users\falor\EpochPactLab\builds):

| File | Where | SHA-256 |
|---|---|---|
| `release-dev71-desktop\share\EpochPact-0.1.2-dev.71.zip` (39,707,795 bytes) | GitHub only | `2cbe41ddd949f0e012f71fc5f3c7e8a064df26ad6a4c05fa8e038d101e843f8c` |
| `release-dev71-package\EpochPact-0.1.2-dev.71-InGame.zip` (4,676,707 bytes) | GitHub and Nexus | `6dd27a676a36471f6ce73888a8c6a60e38992e306e18e7d4155cdaa5b8b5a0dc` |

Both ZIPs carry the same `version.dll` (`290cd9dc…`, 10,987,008 bytes).
Built from worktree fix70, branch dev71. Tests: Python 408, JavaScript 247, native tests 29 (+ the in-game dictionary test through Python); translations 1969 × 3;
desktop package verify and connection checks; Windows Defender (signatures 1.463.520.0) no threats.
Pre-release review: Gemini 4 Neon High (Antigravity CLI) read the whole change; its confirmed findings were fixed
(input length limits for twelve affixes and sixteen tier changes, desktop tier/value choices kept from an earlier item,
the tier confirmation listing value changes, "seven" texts, numeric duplicate affix IDs, the CoF backend call, a harness check).
Clone tests (EpFeatureTest, test build of the same code before the review fixes): 33/34; the one miss was the pickup timing after a
restart, not a feature (it passed in the round before).
VirusTotal: not done.

## GitHub release

Tag `v0.1.2-dev.71`, title: EpochPact 0.1.2-dev.71 — Affix values, twelve affixes, CoF charges

```markdown
## Which download?

- **EpochPact-0.1.2-dev.71.zip — Desktop app.** Open `EpochPact.exe`; it installs the mod for you. Choose this one if you use MelonLoader. **Install update** in the app installs this file.
- **EpochPact-0.1.2-dev.71-InGame.zip — Manual install, no EXE.** Copy `version.dll` into your Last Epoch folder (next to `Last Epoch.exe`, over the old one), play offline and press **F6**. Do not use it with MelonLoader.

Both contain the same `version.dll`, so both have the in-game window.

## Changes

- **Affix values.** Crafting → *Change affix tiers and values*: besides the tier, choose where each affix rolls in its tier's range, from 0% (lowest) to 100% (highest). Sealed affixes keep theirs. A recovery backup is made first.
- **Up to twelve affixes.** Custom Items and Spawn Items take up to twelve affixes (six when you add extra effects). A twelve-affix item kept all of them after a restart.
- **Every Woven Echo station.** *Woven Echo station uses* (General) now applies to every echo crafting station with limited uses, including the altar that shatters set items.
- **Bags on full pages.** With extra inventory pages on, a bag you pick up goes to the next page when the current one is full, instead of staying on the ground.
- **Circle of Fortune: charges per prophecy.** New *Charges spent per prophecy* (Circle of Fortune page): 0 keeps the game's own (1 to 6), a number spends up to that many, 100 spends them all. The prophecy gives its reward once for each charge spent.
- **29 November game update.** The game was updated on Steam but still reports 1.5.4; the 0.1.2-dev.70 desktop app refused it. This version supports it.

Last Epoch 1.5.4 (Steam, 29 November update), offline only. Windows Defender: no threats.
Questions and reports: [Discord](https://discord.gg/q6aexZZSAf).
```

## Nexus (mod 44): update of the main file, InGame ZIP only

Nexus still had 0.1.2-dev.69, so the changelog also carries 0.1.2-dev.70.

- Version: 0.1.2-dev.71
- File description:
  New in 0.1.2-dev.71: affix values, up to 12 affixes, all Woven Echo stations, bags to the next page, CoF charges per prophecy, 29 Nov game update. Install: copy version.dll next to Last Epoch.exe, play offline, press F6.
- Changelog:
  - Crafting: change affix values (0-100% of the tier's range) as well as tiers (F6 > Crafting > Change affix tiers and values).
  - Custom Items and Spawn Items: up to twelve affixes (six with extra effects).
  - Woven Echo station uses: every echo crafting station, the altar that shatters set items too (F6 > General).
  - Bags go to the next inventory page when the page is full.
  - Circle of Fortune: charges spent per prophecy, 0 the game's own, 100 all (F6 > Circle of Fortune).
  - Works with the 29 November game update.
  - Skill points (0.1.2-dev.70): bonus points from the skill point multiplier are no longer taken back after a game restart.
- Description (`description-dev71.bbcode`).

## Discord announcement (the owner posts it)

```
**EpochPact 0.1.2-dev.71 is out** — five of your requests from the Nexus comments, and the 29 November game update.

> • **Affix values:** Crafting → Change affix tiers and values. Pick the tier *and* where the affix rolls in its range (0–100%).
> • **Up to 12 affixes:** Custom Items and Spawn Items now take up to twelve affixes.
> • **Every Woven Echo station:** "Woven Echo station uses" now works on all echo stations, the set-shattering altar too.
> • **Bags:** a bag you pick up goes to your next inventory page when the page is full.
> • **Circle of Fortune:** choose how many charges a prophecy spends (0 = game default, 100 = all). One reward per charge.
> • **Game update:** works with the 29 November Steam update (the game still says 1.5.4). The dev.70 desktop app refused it, so please update.
> • Also from dev.70: bonus skill points are no longer taken back after a restart.

Download: GitHub https://github.com/falorfrozen-cmd/EpochPact/releases/latest · Nexus https://www.nexusmods.com/lastepoch/mods/44
Manual install: copy version.dll next to Last Epoch.exe, play offline, press F6. Desktop app users: **Install update** in the app.
```
