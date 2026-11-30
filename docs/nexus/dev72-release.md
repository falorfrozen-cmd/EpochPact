# 0.1.2-dev.72: release texts

dev.72 = dev.71 + a fix for a player's report (Nexus, 30 November): Custom Items with maximum roll quality gave some Unique
lines their worst value, because every Unique roll was set to its highest byte. For some lines the game counts the value at
the minimum roll as the best (Advent of the Erased: 35% less damage over time taken while you have haste at the minimum roll,
15% at the maximum). Maximum quality now uses the game's own rule (ItemData.MaxRollIsBest / MaxRollIsBestForUniqueRollID, the
one best-rolled Uniques already used), for Unique templates and for mixed modifier recipe lines. The 29 November build has 59
such lines; on some of them the smaller amount is the best (Death Rattle, Nihilis, Sunwreath), so a "larger is better" guess
would have been wrong. Items made earlier keep their values; new mixed recipes use the key prefix "best:".

Files (C:\Users\falor\EpochPactLab\builds):

| File | Where | SHA-256 |
|---|---|---|
| `release-dev72-desktop\share\EpochPact-0.1.2-dev.72.zip` (39,715,728 bytes) | GitHub only | `abd346fafd0b3930887765ced580281c56a0963920fa44dc0d201843a90de898` |
| `release-dev72-package\EpochPact-0.1.2-dev.72-InGame.zip` (4,679,406 bytes) | GitHub and Nexus | `4e02d1f337c305c1aeace5ee929962a5de1c56722e35fdd858caf8dc81fbf5d3` |

Both ZIPs carry the same `version.dll` (`1c76cb1c…`, 10,993,152 bytes).
Built from worktree fix70, branch dev71. Tests: Python 408, JavaScript 247, native tests 29; translations 1970 × 3;
desktop package verify and connection checks; Windows Defender (signatures 1.463.538.0) no threats.
Clone tests (EpFeatureTest, test build of the fix, two sessions): Advent of the Erased roll 3 = 0 (35%), Hand of Judgement roll 1 = 0
(-12 mana cost), Gift of the Eidolon roll 2 = 0 (20%), other rolls 255, midpoint 128; recipe line at maximum quality -0.35 against
-0.25 at midpoint. ALL PASS; saves restored and verified, Steam Cloud clean.
Pre-release review: Gemini 4 Neon High. VirusTotal: not done.

## GitHub release

Tag `v0.1.2-dev.72`, title: EpochPact 0.1.2-dev.72 — Best Unique rolls in Custom Items

```markdown
## Which download?

- **EpochPact-0.1.2-dev.72.zip — Desktop app.** Open `EpochPact.exe`; it installs the mod for you. Choose this one if you use MelonLoader. **Install update** in the app installs this file.
- **EpochPact-0.1.2-dev.72-InGame.zip — Manual install, no EXE.** Copy `version.dll` into your Last Epoch folder (next to `Last Epoch.exe`, over the old one), play offline and press **F6**. Do not use it with MelonLoader.

Both contain the same `version.dll`, so both have the in-game window.

## Changes

- **Custom Items: maximum roll quality is the best value on every Unique line.** Some Unique lines have their best value at the low end of the range, and maximum quality gave them their worst value (Advent of the Erased: 15% instead of 35% less damage over time taken while you have haste; Hand of Judgement: -8 instead of -12 mana cost; Gift of the Eidolon: 15% instead of 20%). Maximum quality now follows the game's own rule for which end is best, on Unique templates and on extra effects. Items made before keep their values; make them again to get the best ones.

Last Epoch 1.5.4 (Steam, 29 November update), offline only. Windows Defender: no threats.
Questions and reports: [Discord](https://discord.gg/q6aexZZSAf).
```

## Nexus (mod 44): update of the main file, InGame ZIP only

- Version: 0.1.2-dev.72
- File description:
  New in 0.1.2-dev.72: Custom Items maximum roll quality gives every Unique line its best value (e.g. Advent of the Erased 35%). Install: copy version.dll next to Last Epoch.exe, play offline, press F6.
- Changelog:
  - Custom Items: maximum roll quality now gives every Unique line its best value, also where the game's best is the low end of the range (Advent of the Erased, Hand of Judgement, Gift of the Eidolon and more).
- Description: only the version line changes (edit the live text in place; it starts with the owner's Patreon line).

## Discord announcement (the owner posts it)

```
**EpochPact 0.1.2-dev.72** — a fix from your report.

> • **Custom Items, maximum roll quality:** every Unique line now gets its best value. Some lines are best at the low end of their range, and they got their worst value before (Advent of the Erased: 15% instead of 35% less damage over time taken; Hand of Judgement: -8 instead of -12 mana cost; Gift of the Eidolon: 15% instead of 20%). Items made before keep their values; make them again to get the best ones.

Download: GitHub https://github.com/falorfrozen-cmd/EpochPact/releases/latest · Nexus https://www.nexusmods.com/lastepoch/mods/44
```
