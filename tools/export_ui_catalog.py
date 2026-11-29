"""Export the existing offline mod's UI contract; refresh only reads game state."""
from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import importlib
import inspect
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    from . import le_session
except ImportError:
    import le_session

ROOT = Path(__file__).resolve().parents[1]
GROUPS = {
    "general": "Genel oyun ayarları", "stats": "C ekranı / karakter statları",
    "loot": "Loot ve toplama", "crafting": "Crafting",
    "campaign": "Kampanya ve waypoint", "monolith": "Monolith / endgame",
    "cof": "Circle of Fortune", "factions": "Faction / Weaver bilgileri",
    "session": "Bağlantı ve karakter", "recovery": "Yedek / geri alma",
    "atlas": "Unique Atlas", "stash": "Stash Assistant",
    "skills": "Skills & Trees", "equipment": "Equipment", "summons": "Summons",
    "display": "Display & Camera", "world": "World & Exploration", "inventory": "Inventory shortcuts",
}
READ_COMMANDS = (
    "sessionread", "playerread", "statraw", "stat", "sheetstats", "status",
    "densityread", "progressread", "monolithread", "cofread", "factionread",
    "lootread", "craftread", "mapread", "buildread", "qolread",
)
FLOAT_MAX = 3.4028234663852886e38


def parameter(name, kind, minimum=None, maximum=None, *, choices=None, source=None, default=None):
    result = {"name": name, "type": kind}
    if minimum is not None: result["minimum"] = minimum
    if maximum is not None: result["maximum"] = maximum
    if choices is not None: result["choices"] = choices
    if default is not None: result["default"] = default  # sent when the caller leaves the parameter out
    if source: result["optionsSource"] = source
    return result


def controls():
    items = []
    def add(id, group, label, widget, command, lifetime, description, *, params=(),
            default=None, reset=None, api=None, response="json", current=None, requires=(), doc=None):
        offline = [] if id in {"session_read", "status", "characters", "play_offline", "load_character", "report_read", "report_key", "report_now"} else ["offline"]
        items.append(dict(id=id, group=group, label=label, widget=widget,
            availability="implemented", commandTemplate=command, pythonApi=api,
            responseFormat=response, parameters=list(params), default=default,
            resetCommand=reset, lifetime=lifetime, description=description,
            currentSource=current, requirements=[*offline, *requires], documentation=doc))
    def mult(id, group, label, command, high, description, api=None, current=None, doc=None, lifetime="session", requires=()):
        add(id, group, label, "number", command + " {value}", lifetime, description,
            params=[parameter("value", "number", 1, high)], default=1,
            reset=command + " 1", response="json" if group in ("cof", "monolith") else "text",
            api=api, current=current, requires=requires, doc=doc)
    save_id = parameter("save_id", "digit_string", source="liveState.progressread.player.id")
    value = lambda low, high: parameter("value", "integer", low, high)
    add("build_read", "skills", "Build settings", "read", "buildread", "read_only",
        "Read current skill, passive and Weaver budgets and build settings.", doc="docs/build-controls.md")
    for kind,label,description in (
        ("skills","Refund all skill points","Refund all specialised skill tree allocations without losing skill levels or XP. Skill specialisations and gear levels are kept."),
        ("passives","Refund all passive points","Refund all passive allocations for free. Class, mastery choice and earned points are kept. Skills unlocked only by those allocations may be unequipped, as in a normal respec."),
        ("weaver","Refund all Weaver points","Refund all Weaver tree allocations without spending Memory Amber. Weaver rank and earned points are kept."),
    ):
        add("respec_"+kind,"skills",label,"button","treerespec {save_id} "+kind,"game_save",description,
            params=[save_id],doc="docs/build-controls.md")
    for key, group, label, low, high, default, integer, description in (
        ("skillxp", "skills", "Skill XP multiplier", 1, 100, 1, False, "Multiply positive specialised skill XP gains. Character level XP is unchanged by this control."),
        ("passivepoints", "skills", "Passive points multiplier", 1, 10, 1, False, "Multiply points earned from levels; quest points stay unchanged. Fractional totals are rounded down, so 1.5× grants three points across two eligible levels."),
        ("skillpoints", "skills", "Skill points multiplier", 1, 10, 1, False, "Multiply the skill's total point budget, including gear skill levels. Level 20 plus one gear level at 2× provides 42 points."),
        ("weaverpoints", "skills", "Weaver points multiplier", 1, 10, 1, False, "Multiply earned Weaver points from rank and Woven Echo progress."),
        ("weaverflat", "skills", "Extra Weaver points", 0, 500, 0, True, "Add a fixed number of Weaver points after applying the multiplier."),
        ("skillnodes", "skills", "Ignore skill node connections", 0, 1, 0, True, "Allow allocation without the preceding skill nodes. Point budgets and individual node caps still apply."),
        ("passivenodes", "skills", "Ignore passive connections and mastery gates", 0, 1, 0, True, "Allocate passive nodes without their preceding connections or mastery thresholds. Actual mastery totals, point budgets and node caps are kept."),
        ("weavernodes", "skills", "Ignore Weaver node connections", 0, 1, 0, True, "Allow allocation without preceding Weaver nodes. Point budgets and node caps still apply."),
        ("masteryskills", "skills", "Skills of your other masteries", 0, 1, 0, True, "The skills of your class's other masteries unlock as they do for your own mastery: with the points you put in their passive tree (for a Forge Guard, Paladin's Judgement at 30 and Symbols of Hope at 35 Paladin points). The skill each mastery gives when it is chosen (such as Holy Aura) stays with it. Switched off, those skills leave your skill bar."),
        ("offhand", "equipment", "Unrestricted offhand equipment", 0, 1, 0, True, "Allow weapons in the offhand and remove linked two-handed equipment conflicts. Normal level and class requirements still apply."),
        ("fullsets", "equipment", "Full set bonuses from one piece", 0, 1, 0, True, "Activate the missing bonuses of each equipped set. Removing its last piece removes the bonuses."),
        ("anylevel", "equipment", "Wear gear above your level", 0, 1, 0, True, "Equip items whose level requirement is above your character's level. Class, faction and the other requirements stay. Switched off, what you already wear stays on; new items need the level again."),
        ("primordials", "equipment", "Wear any number of primordial items", 0, 1, 0, True, "Wear more than one primordial item (Primordial Unique or Exalted) and get the bonuses of all of them. Switched off, the game's limit of one returns: while you wear more, their bonuses stop until you take the extra items off."),
        ("zoom", "display", "Camera distance", 1, 2, 1, False, "Move the overhead camera farther away. This changes distance, not field of view; 1× restores the normal distance."),
        ("cameraangle", "display", "Camera angle", 0, 85, 0, False, "Set the overhead camera pitch in degrees. Zero uses the game's normal angle. Your saved camera preferences are kept."),
        ("projectiles", "skills", "Projectile count multiplier", 1, 8, 1, False, "Multiply player-owned projectile volleys and moving projectile emissions that lack a native extra-projectile component. Each emission group is capped at 64. Beams, stationary areas, summons and enemy attacks are excluded."),
        ("projectileflat", "skills", "Extra projectiles", 0, 32, 0, True, "Add extra projectiles after the multiplier in each projectile emission group. Supports native volleys and retrofitted moving projectiles; does not duplicate beams or stationary areas."),
        ("summonduration", "summons", "Summon lifetime multiplier", 1, 10, 1, False, "Extend player-owned summon expiry timers and slow native health decay, including Wraith/Abomination paths. AI, attacks and combat damage remain normal. Permanent minions remain permanent."),
        ("minionextra", "summons", "Extra minions and companions per skill", 0, 20, 0, True, "Raise each summon skill's own limit by this many: skeletons, skeletal mages, wraiths, golems, zombies, other minions and companions, for example three Bears. Your companion limit rises with it. Cast the skill again to fill the new places. Totems, ballistas and forged weapons have their own settings."),
        ("totemextra", "summons", "Extra totems per skill", 0, 10, 0, True, "Raise each totem skill's own limit by this many (Thorn Totem, Storm Totem, Warcry Totem and other totems)."),
        ("ballistaextra", "summons", "Extra ballistas", 0, 10, 0, True, "Raise the Ballista limit by this many."),
        ("forgedextra", "summons", "Extra forged weapons", 0, 20, 0, True, "Raise the forged weapon limit by this many."),
        ("companionextra", "summons", "Extra companions", 0, 10, 0, True, "Raise your companion limit by this many, for more kinds at once. For more of the same companion use Extra minions and companions per skill."),
        ("immortalminions", "summons", "Immortal minions", 0, 1, 0, True, "Your minions, companions, totems and ballistas cannot be killed by damage (the game's own cannot-die state): lethal damage leaves them at 0 health. They still end when their duration runs out or when they are unsummoned. Switching it off gives a minion at 0 health 1 health back."),
        ("immortalplayer", "stats", "Cannot die", 0, 1, 0, True, "You take damage as usual, but lethal damage cannot kill you: your health stops at 1 and regenerates from there (the game's own cannot-die state, as for immortal minions). Offline play only."),
        ("minionsnap", "summons", "Minions without acceleration", 0, 1, 0, True, "Your minions, companions and other summons reach their full speed at once and stop at once, turning at once too, instead of speeding up and sliding to a stop. Fast minions then stay on their targets instead of running past them. The game's own values come back when it is off."),
        ("zerrickbody", "equipment", "Rogue look: Zerrick", 0, 1, 0, True, "This Rogue wears the body of Zerrick, the campaign's male rogue, and speaks with a man's voice: his own combat lines, and the Sentinel's for what he never says (no mana, cannot equip, bags full). In play and on the character screen; each Rogue keeps its own choice, and the creation screen shows the game's Rogue. Display only: your items, stats and saves do not change. Your weapons stay in his hands; armour looks do not show on him."),
        ("blessingoptions", "monolith", "Blessing choices", 0, 5, 0, True, "Choose Normal, 3, 4 or 5 options for newly generated Monolith boss rewards. This does not change existing rewards."),
        ("blessingrolls", "monolith", "Maximum blessing rolls", 0, 1, 0, True, "Use the upper roll limit on newly generated boss blessing options. Existing blessings are kept."),
    ):
        add("build_"+key, group, label, "toggle" if low==0 and high==1 else "number", "buildset "+key+" {value}", "session", description,
            params=[parameter("value", "integer" if integer else "number", low, high)], default=default,
            reset="buildset "+key+" "+str(default), current="liveState.buildread.settings."+key+".value", doc="docs/build-controls.md")
        if key=="blessingoptions":items[-1]["parameters"][0]["choices"]=[0,3,4,5]
        if key=="zerrickbody":items[-1]["lifetime"]="view"  # each Rogue keeps its own choice: profiles do not carry it
    add("qol_read", "world", "Convenience settings", "read", "qolread", "read_only", "Read the current world and display controls.")
    add("qol_arearadius","world","Interaction radius","number","qolarea radius {value}","session","How near a chest, shrine or portal must be before it is used: this many game units around it (3 is the earlier fixed distance). The height may differ by up to the same distance, at least 3, so objects on another floor stay out.",
        params=[parameter("value","number",1,30)],default=3,reset="qolarea radius 3",current="liveState.qolread.settings.arearadius.value",doc="docs/player-conveniences.md")
    add("qol_areashape","world","Interaction area shape","number","qolarea shape {value}","session","The area around each chest, shrine or portal: a circle, or a square.",
        params=[parameter("value","integer",0,1,choices=[0,1])],default=0,reset="qolarea shape 0",current="liveState.qolread.settings.areashape.value",doc="docs/player-conveniences.md")
    items[-1]["parameters"][0]["choiceLabels"]=["Circle","Square"]
    add("qol_areashow","world","Show interaction areas","toggle","qolarea show {value}","session","Draw the area around each chest, shrine and portal that will still be used, within 60 game units. An outline disappears once the object is used.",
        params=[parameter("value","integer",0,1)],default=0,reset="qolarea show 0",current="liveState.qolread.settings.areashow.value",doc="docs/player-conveniences.md")
    add("qol_areacolor","world","Interaction area colour","selector","qolarea color {color}","session","Colour of the drawn areas (six hexadecimal digits, for example 3FD0FF).",
        params=[parameter("color","single_token")],default="3FD0FF",reset="qolarea color 3FD0FF",doc="docs/player-conveniences.md")
    for key,group,label,description in (
        ("chests","world","Open nearby chests","Open eligible world chests within the interaction radius, through the normal interaction. Locked and used chests are skipped."),
        ("shrines","world","Activate nearby shrines","Activate eligible shrines within the interaction radius. Native conditions and the normal shrine buff are kept."),
        ("portals","world","Use the next nearby portal","Arm a single automatic portal interaction within the interaction radius. Waits 10 seconds after loading and turns off after use to prevent travel loops."),
        ("shadows","display","Disable shadows","Disable rendered shadows for this session. Your saved graphics settings are kept."),
        ("reflections","display","Disable reflections","Disable real-time reflection probes and screen-space reflection effects. Existing graphics preferences are restored when disabled."),
        ("bloom","display","Disable bloom","Disable bloom in active scene post-processing profiles, without changing saved graphics preferences."),
        ("motionblur","display","Disable motion blur","Disable motion blur in scene post-processing profiles."),
        ("occlusion","display","Disable ambient occlusion","Disable ambient occlusion in scene post-processing profiles."),
        ("fog","display","Disable volumetric fog","Disable the game's Hx volumetric camera effect for this session. Normal gameplay visibility and saved settings are kept."),
    ):
        add("qol_"+key,group,label,"toggle","qolset "+key+" {value}","session",description,
            params=[parameter("value","integer",0,1)],default=0,reset="qolset "+key+" 0",current="liveState.qolread.settings."+key+".value",doc="docs/player-conveniences.md")
    add("pickup_radius","loot","Auto pickup radius","number","pickupradius {value}","session",
        "Limits auto pickup to 1–60 game units around your character. At 0, every drop the game has loaded in the current area is collected. Auto pickup pauses while an item tooltip is shown.",
        params=[parameter("value","number",0,60)],default=0,reset="pickupradius 0",doc="docs/player-conveniences.md")
    add("pickup_radius_read","loot","Pickup radius status","read","pickupradius","read_only","Read the current pickup radius.",doc="docs/player-conveniences.md")
    add("pickup_interval","loot","Auto pickup interval","number","pickupinterval {value}","session",
        'How often auto pickup scans for drops: from 0.25 s (default) to 10 s. Longer intervals reduce system load. When the game reports a full inventory, equipment pickup pauses until you open and close your inventory; gold, potions, tomes, bones, materials and everything else continue to be collected.',
        params=[parameter("value","number",0.25,10)],default=0.25,reset="pickupinterval 0.25",doc="docs/player-conveniences.md")
    add("loot_log","loot","Recent pickups","read","lootlog","read_only",
        'Recent item and gold pickups, by you or Auto Pickup: name, rarity and the loot filter rule that matched (the same number the game shows with Item rule numbering). Reading it does not change the game.',doc="docs/player-conveniences.md")
    add("loot_log_clear","loot","Clear recent pickups","button","lootlogclear","view",
        'Clear the recent pickups list. Items and gold are unchanged.',doc="docs/player-conveniences.md")
    add("affix_info","loot","Affix shard details","read","affixinfo {id}","read_only",
        "What an affix shard's affix does: prefix or suffix, level, the item types it rolls on and the game's value text for each tier. Reading it does not change the game.",
        params=[parameter("id","integer",0,65535)],doc="docs/player-conveniences.md")
    add("pickup_now","loot","Pick up everything now","button","pickupnow","view",
        'Collect every drop the game has loaded right now, ignoring the radius. Your pickup rules, categories, loot filter and inventory space still apply. Runs across several frames.',doc="docs/player-conveniences.md")
    add("damage_session_read","summons","Damage session","read","damagesession","read_only",
        "Read the damage session: per ally type and your character, DPS over 10 s, 60 s, 10 min and 60 min, averages, totals and hits.",doc="docs/player-conveniences.md")
    add("damage_session","summons","Damage session control","selector","damagesession {action}","view",
        "Start, stop or reset the damage session. Damage is only recorded while it runs; stopped values stay until reset.",
        params=[parameter("action","enum",choices=["start","stop","reset"])],doc="docs/player-conveniences.md")
    add("damage_icon","summons","Damage window icon","read","damageicon {key}","read_only",
        "The game's own skill or class icon for one damage window source, as a small PNG. Reading it does not change the game.",
        params=[{**parameter("key","single_token"),"maximumLength":40}],doc="docs/player-conveniences.md")
    # Rage of Morditas (Season 5): the game's own encounter data, scaled in memory while offline play runs.
    add("rage_read","world","Rage of Morditas settings","read","rageread","read_only",
        "Read the Rage of Morditas values the game uses now and its own ones: encounter chance, hunt time, kills for Bloodrage charges and hunt buffs, Blood forging potential share.",doc="docs/player-conveniences.md")
    add("rage_spawn","world","Rage of Morditas chance","number","rageset spawn {value}","session",
        "Multiplies the chance of a Rage of Morditas Blood Crystal in a zone. In each zone that can have one (many campaign zones and normal Monolith echoes) the game rolls 30 % times the zone's own factor, about 0.9 to 3.3; from 4 every such zone gets one.",
        params=[parameter("value","number",1,5)],default=1,reset="rageset spawn 1",current="liveState.rageread.settings.spawn.value",doc="docs/player-conveniences.md")
    add("rage_hunttime","world","Rage of Morditas hunt time","number","rageset hunttime {value}","session",
        "Multiplies the hunt's starting time (the game's 20–25 s) and the time each kill adds (0.5 / 2 / 3 s for normal, magic and rare monsters, 10 s for a champion). The game itself gives a kill less time the longer the hunt already is.",
        params=[parameter("value","number",1,5)],default=1,reset="rageset hunttime 1",current="liveState.rageread.settings.hunttime.value",doc="docs/player-conveniences.md")
    add("rage_charges","world","Kills for Bloodrage charges","number","rageset charges {value}","session",
        "The share of hunt kills needed for each Bloodrage charge: the game's 20, 50, 90, 140 and 200 kills at 1; 0.5 halves them, 0.2 needs a fifth. There are still five charges.",
        params=[parameter("value","number",0.2,1)],default=1,reset="rageset charges 1",current="liveState.rageread.settings.charges.value",doc="docs/player-conveniences.md")
    add("rage_buffs","world","Kills for hunt buffs","number","rageset buffs {value}","session",
        "The share of hunt kills needed for each random hunt buff: the game's 20, 50, 90 and 140 kills at 1.",
        params=[parameter("value","number",0.2,1)],default=1,reset="rageset buffs 1",current="liveState.rageread.settings.buffs.value",doc="docs/player-conveniences.md")
    add("rage_blood","world","Blood forging potential share","number","rageset blood {value}","session",
        "Every Rage of Morditas reward item gets Ice or Blood forging potential; this is how many get Blood. The game's own share is 50 %. The Rituals of Ice and Blood still give their own type.",
        params=[parameter("value","integer",-1,100,choices=[-1,0,25,50,75,100])],default=-1,reset="rageset blood -1",current="liveState.rageread.settings.blood.value",doc="docs/player-conveniences.md")
    items[-1]["parameters"][0]["choiceLabels"]=["The game's own (50 %)","0 % (all Ice)","25 % Blood","50 % Blood","75 % Blood","100 % (all Blood)"]
    add("rage_lizards","world","Loot Lizard chance","number","rageset lizards {value}","session",
        "Multiplies how many Loot Lizards the game places in a zone; 0 places none. It applies from the next zone you enter.",
        params=[parameter("value","number",0,20)],default=1,reset="rageset lizards 1",current="liveState.rageread.settings.lizards.value",doc="docs/player-conveniences.md")
    add("rage_nemesis","world","Nemesis chance","number","rageset nemesis {value}","session",
        "Multiplies the chance of a Nemesis encounter in a zone; 0 places none. Your level must still reach the game's minimum. It applies from the next zone you enter.",
        params=[parameter("value","number",0,20)],default=1,reset="rageset nemesis 1",current="liveState.rageread.settings.nemesis.value",doc="docs/player-conveniences.md")
    # Ailments: the game's own Ailment data (stack cap, base duration), scaled in memory while offline play runs.
    add("ailment_read","world","Ailment settings","read","ailmentread","read_only",
        "Read every ailment's stack cap and base duration, the game's own and the ones used now. Reading it does not change the game.",doc="docs/player-conveniences.md")
    add("ailment_stacks","world","Ailment stack cap","number","ailmentset stacks {value}","session",
        "Multiplies the most stacks of every ailment you and your minions apply that has a hard cap: Time Rot's 12 becomes 24 at 2 and 360 at 30. Ailments without a cap stay without one. Enemies' ailments keep the game's values.",
        params=[parameter("value","number",1,30)],default=1,reset="ailmentset stacks 1",current="liveState.ailmentread.settings.stacks.value",doc="docs/player-conveniences.md")
    add("ailment_duration","world","Ailment duration","number","ailmentset duration {value}","session",
        "Multiplies the base duration of every ailment you and your minions apply, your buffs included: Time Rot's 3 seconds become 4.5 at 1.5 and 15 at 5. Your own increased duration still adds on top. Enemies' ailments keep the game's values.",
        params=[parameter("value","number",1,10)],default=1,reset="ailmentset duration 1",current="liveState.ailmentread.settings.duration.value",doc="docs/player-conveniences.md")
    add("death_recap_read","summons","Death recap","read","deathrecap","read_only",
        "The last deaths since the game started: the hits of the 10 seconds before each (attacker, skill or ailment, damage by type, health and ward after) and the buffs and debuffs shown at the death. Reading it does not change the game.",doc="docs/player-conveniences.md")
    add("death_recap","summons","Record deaths","toggle","deathrecap {value}","session",
        "Keep the hits your character takes so the death recap can show the 10 seconds before each death. On by default; the hits are only kept in memory until the game closes.",
        params=[parameter("value","integer",0,1)],default=1,reset="deathrecap 1",current="liveState.deathrecap.enabled",doc="docs/player-conveniences.md")
    add("death_recap_clear","summons","Clear the death recap","button","deathrecap clear","view",
        "Forget the recorded deaths. The game is unchanged.",doc="docs/player-conveniences.md")
    add("summons_read","summons","Live summoned allies","read","summonread","read_only",
        "Read each active player-owned summon: health, armour, uncapped resistances and global damage increase. These are actual live values; damage increase is not skill DPS.",doc="docs/player-conveniences.md")
    add("inventory_read","inventory","Live inventory","read","inventoryread","read_only",
        "Read the loaded character and inventory item count without changing items.",doc="docs/player-conveniences.md")
    for action,label,lifetime in (("stash","Toggle stash","view"),("vendor","Toggle vendor","view"),("stashall","Stash all inventory items","game_save")):
        add("inventory_"+action,"inventory",label,"button","inventoryaction {save_id} "+action,lifetime,
            "Use the game's normal inventory interface and transactions. Stash all creates a recovery backup and leaves items that cannot be moved in your inventory.",
            params=[save_id],doc="docs/player-conveniences.md")
    add("inventory_eternity","inventory","Open Eternity Cache","button","eternitycache {save_id}","view",
        "Open the game's own Eternity Cache wherever you are, without running the Temporal Sanctum: put in a Unique with Legendary Potential and an Exalted item, choose the affixes to keep (one choice per Legendary Potential; with 4 all go over) and Seal; the game makes the legendary. Works as a Tier 4 cache (Uniques of any level) and as often as you like. With a legendary waiting in the cache, it opens the cache to take it out.",
        params=[save_id],doc="docs/player-conveniences.md")
    add("inventory_sellall","inventory","Sell all inventory items","button","inventoryaction {save_id} sellall","game_save",
        "Sell every inventory item the vendor buys, with the game's own sale (as Ctrl+click on an item). The vendor opens first when it is not open. What Sell all keeps is chosen below; equipped items are never sold. Sold items are in the vendor's buyback list. Creates a recovery backup.",
        params=[save_id],doc="docs/player-conveniences.md")
    add("inventory_tools_read","inventory","Sorting and selling settings","read","invread","read_only",
        "Read the automatic sorting choices and what Sell all keeps.",doc="docs/player-conveniences.md")
    add("inventory_autosort","inventory","Sort the inventory automatically","toggle","invset autosort {value}","session",
        "Each time your inventory opens, the game's own Sort runs on it. Remembered by EpochPact.",
        params=[parameter("value","integer",0,1)],default=0,reset="invset autosort 0",doc="docs/player-conveniences.md")
    add("inventory_autosortall","inventory","Sort every stash tab automatically","toggle","invset autosortall {value}","session",
        "Each time a stash tab is shown, the game's own Sort runs on it. To sort only some tabs, leave this off and tick them in the list. Remembered by EpochPact.",
        params=[parameter("value","integer",0,1)],default=0,reset="invset autosortall 0",doc="docs/player-conveniences.md")
    add("inventory_sellkeep","inventory","Sell all keeps","number","invset sellkeep {value}","session",
        "Which items Sell all leaves in your inventory. Remembered by EpochPact.",
        params=[parameter("value","integer",0,2,choices=[0,1,2])],default=1,reset="invset sellkeep 1",doc="docs/player-conveniences.md")
    items[-1]["parameters"][0]["choiceLabels"]=['Sell everything', 'Keep Unique, Set and Legendary', 'Keep Unique, Set, Legendary and Exalted']
    add("inventory_pages","inventory","Inventory and idol pages","toggle","invset pages {value}","session",
        "Buttons 1 to 4 on the left of the items and 1 to 3 over the idols. Each page keeps its own items, or its own idols and altar. Only the inventory page shown counts; every idol page counts while Every idol page counts is on. When the inventory page shown is full, items you pick up go to the next page with room. Waiting pages are kept in a file for each character. An item on the cursor comes with you, so you can carry it to another page. Remembered by EpochPact.",
        params=[parameter("value","integer",0,1)],default=1,reset="invset pages 1",doc="docs/player-conveniences.md")
    add("inventory_idolslots","inventory","All idol slots open","toggle","invset idolslots {value}","session",
        "Every idol slot is open, locked and closed ones too, with any idol altar or with none. Idols that sit in an extra slot need this setting: turn it off or remove EpochPact only after you move them. Remembered by EpochPact.",
        params=[parameter("value","integer",0,1)],default=0,reset="invset idolslots 0",doc="docs/player-conveniences.md")
    add("inventory_idolsall","inventory","Every idol page counts","toggle","invset idolsall {value}","session",
        "The idols and altars on your other idol pages give their bonuses too, as if they were all equipped at once. Turn it off to have only the idol page shown count. Remembered by EpochPact.",
        params=[parameter("value","integer",0,1)],default=1,reset="invset idolsall 1",doc="docs/player-conveniences.md")
    add("inventory_pagesstash","inventory","Move waiting pages to the stash","button","itempages tostash","game_save",
        "Every item waiting on another page goes to your stash, for when you stop using the pages or remove EpochPact. Items that do not fit keep waiting. The page shown stays where it is.",
        doc="docs/player-conveniences.md")
    add("inventory_sorttab","inventory","Sort a stash tab automatically","selector","invsorttab {tab} {value}","session",
        "Sort this stash tab each time it is shown, with the game's own Sort. Remembered by EpochPact.",
        params=[parameter("tab","integer",0,999999),parameter("value","integer",0,1)],doc="docs/player-conveniences.md")
    add("stash_rules_read","inventory","Stash tabs from loot filter","read","stashrules {save_id}","read_only",
        "Read the active loot filter's rules, your stash folders and tabs, and which tab belongs to which rule.",
        params=[save_id],doc="docs/player-conveniences.md")
    add("stash_rules_create","inventory","Create tabs from loot filter","button","stashrulescreate {save_id} {hidden} {disabled}","game_save",
        "Create one stash tab per loot filter rule, free of gold, in a folder named after the filter. Each tab takes the rule's rarity, type, class, level, potential, faction, unique and corruption conditions as its stash priority. Creates a recovery backup.",
        params=[save_id,parameter("hidden","integer",0,1),parameter("disabled","integer",0,1)],doc="docs/player-conveniences.md")
    add("stash_rule_assign","inventory","Link a tab to a rule","selector","stashruleassign {save_id} {tab} {rule}","game_save",
        "Give an existing stash tab the conditions of one loot filter rule as its stash priority, or 0 to clear it. Creates a recovery backup.",
        params=[save_id,parameter("tab","integer",0,1000000),parameter("rule","integer",0,10000)],doc="docs/player-conveniences.md")
    add("stash_rules_sort","inventory","Sort inventory by filter rule","button","stashrulesort {save_id}","game_save",
        "Move inventory items into the tab linked to the loot filter rule they match, using the game's exact filter match (affix conditions included). Creates a recovery backup.",
        params=[save_id],doc="docs/player-conveniences.md")
    slot = parameter("slot", "integer", 0, 3, source="liveState.cofread.slots")
    reward = parameter("reward", "integer_or_none", 0, 65535, source="liveState.cofread.rewards[available=true].id")
    lens = parameter("lens", "integer_or_none", 0, 11, source="liveState.cofread.lenses[purchased=true].id")
    timeline = parameter("timeline", "integer", 1, 254, source="liveState.monolithread.timelines.id")
    difficulty = parameter("difficulty", "enum", choices=["normal", "empowered"], source="selected timeline.difficulties")
    difficulty["commandToIndex"] = {"normal": 0, "empowered": 1}
    difficulty["pythonTransform"] = 'empowered = (difficulty == "empowered")'
    add("atlas_read", "atlas", "Unique Atlas", "read", "atlasread", "read_only",
        "Read the game's Unique/Set catalog and the loaded stash, inventory and equipment. Wishlist stays local.",
        api="tools.collection_backend.atlas()", doc="docs/collection-navigator.md")
    add("stash_read", "stash", "Stash Assistant", "read", "stashread", "read_only",
        "Compare owned equipment and duplicate uniques. Protection is a local reminder; no items are changed.",
        api="tools.collection_backend.stash()", doc="docs/collection-navigator.md")
    add("echo_read", "monolith", "Monolith Navigator", "read", "echoread {save_id} {timeline} {difficulty}", "read_only",
        "Search rewards on an existing Echo web. This does not generate new Echoes.",
        params=[save_id, timeline, difficulty], api="tools.monolith_backend.echoes(save_id, timeline, empowered)", doc="docs/collection-navigator.md")
    add("echo_focus", "monolith", "Show Echo in game", "button", "echofocus {save_id} {timeline} {difficulty} {index}", "view",
        "Focus a visible Echo in the normal game map. Does not start or complete it.",
        params=[save_id, timeline, difficulty, parameter("index", "integer", 0, 2147483647)],
        api="tools.monolith_backend.focus_echo(save_id, timeline, empowered, index)", doc="docs/collection-navigator.md")
    stat_mode = parameter("mode", "enum", choices=["added", "increased", "more"])
    stat_value = parameter("value", "number", -FLOAT_MAX, FLOAT_MAX)
    stat_requires = ("loaded_actor",)
    for id, label, high, description in (
        ("xp", "Öldürme / mote XP çarpanı", 100, "GainExpFromEnemyOrMote kazancı; görev XP ödüllerini çarpmaz."),
        ("gold", "Yerden toplanan altın çarpanı", 100, "Normal altın pickup kazancına uygulanır."),
        ("bones", "Ancient Bones çarpanı", 100, "GroundItemManager.dropAncientBoneForPlayer miktarını çarpar (yuvarlar, en fazla Int32): yerdeki yığın büyük sayıyı gösterir, toplayınca o kadar gelir. Harcama ve mevcut kemikler değişmez."),
        ("amber", "Memory Amber kazanım çarpanı", 100, "The Woven üyesinin kazandığı Memory Amber'a (faction favor) uygulanır; o amber ile gelen itibar da artar."),
        ("drops", "Genel eşya drop adedi çarpanı", 25, "ItemDrop.itemMultiplier; CoF düşman hook'u ile ortak dispatcher."),
        ("density", "Monster density", 5, "Gelecekteki uygun normal paketlerin ortalama boyutu; mevcut paketler değişmez, boss/özel spawn hariç."),
        ("rarity", "Temel rarity yükseltme çarpanı", 10, "Her normal rarity roll'unu (x−1)/x ihtimalle bir kademe yükseltir; Exalted/T7 kontrolü ayrı."),
        ("lprolls", "Legendary Potential zar sayısı", 1000, "ItemData.RollLegendaryPotential en fazla bu kadar atılır ve en yüksek sonuç tutulur; oyunun kendi atışını aşmaz (MaxLegendaryPotential'a ulaşınca durur). Çağıranlar: RollLegendaryProperties (düşüşler, ödüller, cocoon'lar) ve oyunun diğer LP atışları. Weaver's Will Unique'leri (tür önce seçilir) ve mevcut eşyalar değişmez."),
        ("fpdrops", "Düşen eşyaların Forging Potential çarpanı", 10, "GenerateItems.rollForgingPotential sonucunu çarpar (yuvarlar), en fazla 63: oyunun gerçek sınırı (ItemData.SetForgingPotential 63'e keser, kayıt biçimi de daha fazlasını tutmaz; MaxForgingPotential sabiti 255 dese de). Yeni Normal/Magic/Rare/Exalted eşyalar: düşüşler, ödüller, Nemesis, Rage of Morditas, Spawn Items (GenerationContext Normal/Nemesis/RageOfMorditas); dükkân ve kumarbaz eşyaları (Shop/Gambler/SoulGambler) ve mevcut eşyalar değişmez."),
        ("weaverswill", "Weaver's Will çarpanı", 10, "ItemData.RollWeaversWill sonucunu çarpar (yuvarlar), oyunun üst sınırı 28'i aşmaz. Tek çağıran RollLegendaryProperties: düşüşler/ödüller (RollBaseItem), açılan cocoon'lar (RevealCocoonedUnique) ve diğer yeniden roll yolları. Mevcut eşyalar değişmez."),
        ("speed", "Hareket hızı çarpanı", 5, "Movespeed increased katkısı = x−1; movespeed alias/raw stat ile aynı full key'i paylaşır."),
        ("cooldown", "Cooldown / charge hız çarpanı", 10, "Normal charge tick hızını ve cooldown sorgusunu ölçekler."),
    ):
        mult(id, "general", label, id, high, description, current=f"currentValues.{id}",
             lifetime="actor" if id == "speed" else "session", doc="docs/monster-density.md" if id == "density" else "GEMINI.md")
        if id == "lprolls":
            items[-1]["parameters"][0]["type"] = "integer"
        if id == "weaverswill":
            add("weaversdrop", "general", "Weaver's Will Unique payı", "number", "weaversdrop {value}", "session", "Rastgele seçilen Unique'lerin yüzde kaçının Weaver's Will Unique olacağı; aynı eşya türü, seviye ve düşme kurallarına uyan bir Weaver's Will Unique varsa UniqueList.rollUnique önce onu ister. Oyunun kendi payı yaklaşık %4; 0 kapalı.",
                params=[parameter("value", "number", 0, 100)], default=0, reset="weaversdrop 0", response="text", current="currentValues.weaversdrop", doc="docs/player-conveniences.md")
            mult("weaversupgrades", "general", "Weaver's Will yükseltme hızı", "weaversupgrades", 10, "CharacterMutator.UpgradeRandomWeaversWillItem her çağrıda bu kadar çalışır (küsurat şans olarak). Oyun bu çağrıyı yakındaki bir öldürmenin zarı tutunca, en fazla 15 saniyede bir yapar; her yükseltme 1 Weaver's Will harcar.",
                 current="currentValues.weaversupgrades", doc="docs/player-conveniences.md")
            add("weaver_affixes", "general", "Weaver's Will affix'leri", "selector", "weaveraffixes {ids}", "session", "SpendWeaversWillToUpgrade sırasında T7 altındaki istenmeyen affix'ler geçici olarak T7 tutulur (istenen biri T7 altındaysa) ve GetEligibleAffixes listesi istenenlere süzülür (uyan biri varsa); gerçek tier'lar affix kimliğiyle geri yazılır ve eşya verisi yeniden oluşturulur. En fazla 64 ID; none kapalı.",
                params=[parameter("ids", "single_token", source="liveState.lootread.affixes.id")], default="none", reset="weaveraffixes none",
                response="json", doc="docs/player-conveniences.md")
            items[-1]["parameters"][0]["maximumLength"] = 383
            add("weaver_read", "general", "Weaver's Will ayarları", "read", "weaverread", "read_only", "weaverread: pay, hız, istenen affix'ler ve sayaçlar (salt okunur).",
                response="json", doc="docs/player-conveniences.md")
        if id == "speed":
            items[-1]["statBinding"] = dict(sp=9, tags=0, special=0, extra=0, mode="increased", valueTransform="x - 1", readCommand="statraw 9 0 0 0")
    for id, label, description in (
        ("idolprefixes", "İdol prefix sayısı", "GenerateItems.GenerateAffixes sonrası, dükkân ve kumarbaz dışındaki her benzersiz olmayan idol ve idol altarı (düşüşler, ödüller, Nemesis, Spawn Items) oyunun verdiğinden en fazla n−1 fazla prefix alır: idol 1–n, Rare altar 2–(n+1); ekler oyunun IsValidAffix, AffixWeighting ve RollTier kurallarıyla seçilir (Weaver idolde Weaver affix'leri de), eşya verisi yeniden oluşturulur. Heretical idoller değişmez; 1 oyunun kendisi."),
        ("idolsuffixes", "İdol suffix sayısı", "Aynısı suffix'ler için: her idol 1 ile bu sayı arasında, her Rare idol altarı 2 ile bu sayının bir fazlası arasında suffix alır; 1 oyunun kendisi."),
    ):
        mult(id, "general", label, id, 3, description, current=f"currentValues.{id}", doc="docs/player-conveniences.md")
        items[-1]["parameters"][0]["type"] = "integer"
    add("idolmax", "general", "İdollerde her zaman en fazla affix", "toggle", "idolmax {value}", "session",
        "Açıkken her yeni idol tam İdol prefix / suffix sayısı kadar affix alır (altar bir fazlası), 1 ile o sayı arasında değil.",
        params=[value(0, 1)], default=0, reset="idolmax 0", response="text", current="currentValues.idolmax", doc="docs/player-conveniences.md")
    mult("enchanteruses", "general", "Woven Echo istasyonlarının kullanım hakkı", "enchanteruses", 40,
         "Sınırlı kullanımlı her Woven Echo istasyonunun (ZoneRestrictedCraftingManager CraftingType 1-7: Woven Enchanter, set eşyaları parçalayan sunak, Glyph of Insight değişimi, echo takası, attribute değişimi, Unique reroll, LP rastgeleleştirme) maxUses değeri oyunun CalculateMaxUses sonucunun bu katı olur; karşılaşılan her istasyonda ve o an sahnede olanda geçerli (OnUsesChanged ile pencere güncellenir). Bedeller ve craft'ın kendisi oyununki; 1 oyunun kendisi.",
         current="currentValues.enchanteruses", doc="docs/player-conveniences.md")
    items[-1]["parameters"][0]["type"] = "integer"
    add("uniqueroll", "general", "Unique minimum roll", "number", "uniqueroll {value}", "session",
        "GenerateItems.RollBaseItem bir Unique, Set ya da Legendary yaptıktan sonra her roll (0-255) aralığın en iyi (100−n)%'sine taşınır, yeri korunur; hangi ucun iyi olduğunu oyunun MaxRollIsBestForUniqueRollID'si söyler (implicit'lerde yüksek). 100 her değer en iyi, 0 kapalı. Kumarbazlar (rollItemFor*Gambling), craft ile yeniden atılan değerler, benzer-eşya ödülleri ve mevcut eşyalar değişmez.",
        params=[parameter("value", "number", 0, 100)], default=0, reset="uniqueroll 0", response="text", current="currentValues.uniqueroll",
        doc="docs/player-conveniences.md")
    add("remotepickup", "loot", "Uzaktan toplama", "toggle", "remotepickup {value}", "session",
        "GroundItemLabel.ClickedItem: tıklanan eşya, yer kaydı karakterin ayağına ödünç taşınarak oyunun requestPickup'ıyla yerinde alınır; oyun almazsa (envanter dolu) kendi yürüyüşü devam eder.",
        params=[value(0, 1)], default=0, reset="remotepickup 0", response="text", current="currentValues.remotepickup", doc="docs/player-conveniences.md")
    add("stashpickup", "loot", "Toplarken sandık sekmesine", "toggle", "stashpickup {value}", "session",
        "Toplanan eşya bir sonraki karede, oyunun StashItemContainer.GetTabIndexForTryAddItem ile seçtiği sekmenin (ya da klasörünün) Tab Priority koşulları "
        "StashPriority.Match ile tutuyorsa o sekmeye taşınır; tutmuyorsa, sekme doluysa ya da sandık yüklenmediyse envanterde kalır.",
        params=[value(0, 1)], default=0, reset="stashpickup 0", response="text", current="currentValues.stashpickup", doc="docs/player-conveniences.md")
    add("autopickup", "loot", "Otomatik pickup", "toggle", "autopickup {value}", "session",
        "Normal pickup API'leri; eşya, altın, potion, tome ve bone. Tarama aralığı 0,25 saniye.",
        params=[value(0, 1)], default=0, reset="autopickup 0", response="text", current="currentValues.autopickup", doc="GEMINI.md")
    add("density_read", "general", "Density ölçümü", "read", "densityread", "read_only",
        "Paket/generator/planlanan-gözlenen spawn ve dışlama sayaçları.", response="text", doc="docs/monster-density.md")
    add("loot_read", "loot", "Akıllı toplama durumu / affix kataloğu", "read", "lootread", "read_only",
        "Seçimler ve sayaçlar; runtime affix ID/ad listesi. acceptedRequests envantere giriş garantisi değildir.", api="tools.loot_crafting_backend.loot_read()", doc="docs/loot-crafting.md")
    add("loot_mode", "loot", "Toplama modu", "selector", "lootmode {mode}", "session",
        "all: tüm eşyalar; filter: mevcut loot filtresi; quality: Unique LP veya seçilen T7; materials: shard/rune/glyph. autopickup ayrıca açılır.",
        params=[parameter("mode", "enum", choices=["all", "filter", "quality", "materials"])], default="all", reset="lootmode all",
        api="tools.loot_crafting_backend.loot_mode(mode)", current="liveState.lootread.mode", doc="docs/loot-crafting.md")
    add("loot_lp", "loot", "Unique minimum LP", "number", "lootlp {value}", "session",
        "Yalnız quality modu; LP eşiği, Weaver's Will eşiği (loot_ww) ve T7 koşulu OR olarak birleştirilir.", params=[value(0, 4)],
        default=2, reset="lootlp 2", api="tools.loot_crafting_backend.minimum_lp(value)", current="liveState.lootread.minimumLP", doc="docs/loot-crafting.md")
    add("loot_ww", "loot", "Minimum Weaver's Will", "number", "lootww {value}", "session",
        "Yalnız quality modu; Weaver's Will'i en az bu kadar olan Unique de toplanır (0 = kapalı). Weaver's Will'li Unique'in LP'si 0'dır; LP eşiği tek başına onu toplamaz. Üst sınır oyunun ItemData.MaxWeaversWill değeridir.", params=[value(0, 28)],
        default=0, reset="lootww 0", api="tools.loot_crafting_backend.minimum_ww(value)", current="liveState.lootread.minimumWW", doc="docs/loot-crafting.md")
    for id, cmd, label, field, api in (
        ("loot_t7", "loott7", "T7 eşya toplama", "t7", "t7"),
        ("loot_filter", "lootfilter", "Quality modunda loot filtresine uy", "respectFilter", "respect_filter"),
    ):
        add(id, "loot", label, "toggle", cmd+" {value}", "session", "Quality moduna aittir; filter modu filtreye her zaman uyar.",
            params=[value(0, 1)], default=1, reset=cmd+" 1", api=f"tools.loot_crafting_backend.{api}(value)", current=f"liveState.lootread.{field}", doc="docs/loot-crafting.md")
    add("loot_affixes", "loot", "Aranan T7 affix ID'leri", "selector", "lootaffixes {ids}", "session",
        "Virgülle ayrılmış en fazla 64 runtime affix ID; none herhangi bir T7 demektir. T7 açık olmalı.",
        params=[parameter("ids", "single_token", source="liveState.lootread.affixes.id")], default="none", reset="lootaffixes none",
        api="tools.loot_crafting_backend.affixes_csv(ids)", doc="docs/loot-crafting.md")
    items[-1]["parameters"][0]["maximumLength"] = 383
    add("loot_category", "loot", "Toplama kategorisi", "selector", "lootcategory {category} {value}", "session",
        "Crafting materyali, altın, potion, XP/Favor tome ve bone ayrı seçilir; kategori ayarı auto pickup'ı açmaz.",
        params=[parameter("category", "enum", choices=["materials", "gold", "potions", "xp", "favor", "bones", "amber"]), value(0, 1)], default=1,
        reset="lootcategory {category} 1", api="tools.loot_crafting_backend.category(category, value)", doc="docs/loot-crafting.md")
    add("loot_reset", "loot", "Toplama seçimlerini sıfırla", "button", "lootreset", "session",
        "Seçimler all/default olur; autopickup açık/kapalı durumu ayrıca kontrol edilir.", api="tools.loot_crafting_backend.reset_loot()", doc="docs/loot-crafting.md")
    add("craft_read", "crafting", "Crafting önizleme / durum", "read", "craftread", "read_only",
        "Normal forge eligibility, eşya/affix/FP, shard craft maliyet aralığı ve glyph ihtimalleri; kesin RNG sonucu vermez. Rune/Insight maliyet aralığı gösterilmez.",
        api="tools.loot_crafting_backend.craft_read()", doc="docs/loot-crafting.md")
    add("craft_materials_read", "crafting", "Crafting material stock", "read", "craftmaterialsread", "read_only",
        "Read current native affix shard, rune and glyph quantities. Legacy/obsolete materials and affixes without a shard are excluded.",
        api="tools.loot_crafting_backend.materials_read()", requires=("loaded_actor",), doc="docs/crafting-materials.md")
    add("craft_materials", "crafting", "Maximize crafting materials", "button", "craftmaterials {save_id} {value}", "game_save",
        "Raise each current crafting shard, rune and glyph to at least the chosen quantity. Existing higher quantities are kept. Creates a recovery backup; the normal offline stash save retains these quantities without the mod. Shared stash characters share this stock.",
        params=[save_id, parameter("value", "integer", 1, 1000000)], default=10000,
        api="tools.loot_crafting_backend.maximize_materials(save_id, value)", requires=("loaded_actor",), doc="docs/crafting-materials.md")
    add("craft_fp", "crafting", "FP maliyet katsayısı", "number", "craftfp {value}", "session",
        "0 ücretsiz, 1 normal; örnek 0.5 yarı maliyet, yukarı yuvarlanır. FP üretmez, native eligibility korunur.", params=[parameter("value", "number", 0, 1)],
        default=1, reset="craftfp 1", api="tools.loot_crafting_backend.fp_factor(value)", current="liveState.craftread.fpFactor", requires=("loaded_actor",), doc="docs/loot-crafting.md")
    add("craft_t7", "crafting", "Craft affixes up to T7", "toggle", "craftt7 {value}", "session",
        "Upgrade existing unsealed T5 and T6 affixes one tier at a time with their shards. Stops at T7. T6/T7 upgrades use plain shards or Basic Glyph of Hope; other glyphs retain normal limits. Material, FP and level requirements remain.",
        params=[value(0,1)], default=0, reset="craftt7 0", api="tools.loot_crafting_backend.allow_t7(value)",
        current="liveState.craftread.allowT7", requires=("loaded_actor",), doc="docs/loot-crafting.md")
    add("craft_corrupted", "crafting", "Craft corrupted items", "toggle", "craftcorrupted {value}", "session",
        "Craft a corrupted item in the forge as before it was corrupted. It has no Forging Potential left, so a craft costs none (the forge shows 1), and the item stays corrupted.",
        params=[value(0,1)], default=0, reset="craftcorrupted 0", api="tools.loot_crafting_backend.allow_corrupted(value)",
        current="liveState.craftread.allowCorrupted", requires=("loaded_actor",), doc="docs/loot-crafting.md")
    add("loot_autoshatter", "loot", "Shatter what the filter hides", "toggle", "autoshatter {value}", "session",
        "Items your loot filter hides on the ground are shattered at once, with the game's own Rune of Shattering rule and without using a rune: their shards go to your materials. Uniques, Sets, Legendaries, idols and items without affixes are left alone. Nothing happens without an active filter.",
        params=[value(0, 1)], default=0, reset="autoshatter 0", api="tools.loot_crafting_backend.auto_shatter(value)",
        current="liveState.craftread.autoShatter", requires=("loaded_actor",), doc="docs/loot-crafting.md")
    add("loot_shatterquiet", "loot", "Hide shatter notices", "toggle", "autoshatterquiet {value}", "session",
        "No notice on the left for the shards of items shattered automatically. Shards you pick up yourself keep theirs.",
        params=[value(0, 1)], default=0, reset="autoshatterquiet 0", api="tools.loot_crafting_backend.shatter_quiet(value)",
        current="liveState.craftread.autoShatterQuiet", requires=("loaded_actor",), doc="docs/loot-crafting.md")
    add("craft_exalted", "crafting", "Add new affixes to Exalted items", "toggle", "craftexalted {value}", "session",
        "Let a shard add a new affix to an Exalted item that has a free place, as on a Rare item. The game's limits stay: two prefixes, two suffixes, Forging Potential and level. The item stays Exalted and the new affix starts at T1.",
        params=[value(0,1)], default=0, reset="craftexalted 0", api="tools.loot_crafting_backend.allow_exalted(value)",
        current="liveState.craftread.allowExalted", requires=("loaded_actor",), doc="docs/loot-crafting.md")
    for glyph, label in (("hope", "Glyph of Hope FP koruma ihtimali"), ("despair", "Glyph of Despair seal ihtimali")):
        add("craft_"+glyph, "crafting", label, "selector", "craft"+glyph+" {value}", "session",
            "Yüzde 0–100 veya reset; native glyph/affix uygunluğu gerekir. Despair T1–T4; Greater Hope ayrı desteklenmez.",
            params=[parameter("value", "number_or_reset", 0, 100)], default=None, reset="craft"+glyph+" reset",
            api=f'tools.loot_crafting_backend.glyph_chance("{glyph}", value)', current=f"liveState.craftread.{glyph}Percent", requires=("loaded_actor",), doc="docs/loot-crafting.md")
    add("craft_shards", "crafting", "Craft sırasında affix shard koru", "toggle", "craftshards {value}", "session",
        "Gerçekten tüketilen bir shardı normal AddShard API ile geri verir.", params=[value(0, 1)],
        default=0, reset="craftshards 0", api="tools.loot_crafting_backend.preserve_shards(value)", current="liveState.craftread.preserveShards", requires=("loaded_actor",), doc="docs/loot-crafting.md")
    for key, field in (("runes", "preserveRunes"), ("glyphs", "preserveGlyphs"), ("level", "bypassLevel")):
        add("craft_"+key, "crafting","Craft "+key,"toggle","craft"+key+" {value}","session",
            "Local normal forge only; other item and equipment rules remain.", params=[value(0,1)], default=0,
            reset="craft"+key+" 0", api=f"tools.loot_crafting_backend.{ {'runes':'preserve_runes','glyphs':'preserve_glyphs','level':'bypass_level'}[key]}(value)",
            current="liveState.craftread."+field, requires=("loaded_actor",), doc="docs/ce-feature-additions.md")
    add("craft_forge", "crafting","Forge selected item","button","craftforge {save_id}","game_save",
        "Perform exactly one normal craft on the current game forge selection. Requires an eligible item/material and matching offline character; snapshot before craft.",
        params=[save_id], api="tools.loot_crafting_backend.forge(save_id)", requires=("loaded_actor",), doc="docs/ce-feature-additions.md")
    add("craft_custom_catalog", "crafting", "Load workshop templates", "read", "craftmods", "read_only",
        "Read the game's public Unique/Set templates and affix names. Does not create or modify items.",
        api="tools.build_backend.workshop_catalog()", requires=("loaded_actor",), doc="docs/build-controls.md")
    add("craft_custom", "crafting", "Create custom gear", "button", "craftmix {save_id} {template_id} {affixes} {perfect} {modifiers}", "game_save",
        "Replace the selected forge item with a recovery backup. Combine a template, regular affixes (T1-T8, any of them T8, with a chosen or random roll) and up to 64 individual Unique/Set modifier lines. Mixed modifiers use one affix slot and require EpochPact plus workshop-recipes.txt on every installation; restore original gear before uninstalling.",
        params=[save_id, parameter("template_id", "integer", -1, 65535), parameter("affixes", "single_token"), parameter("perfect", "integer", 0, 1),parameter("modifiers","optional_single_token")],
        api="tools.build_backend.custom(save_id, template_id, affixes, perfect, modifiers='none')", requires=("loaded_actor",), doc="docs/build-controls.md")
    items[-1]["parameters"][2]["maximumLength"] = 160
    items[-1]["parameters"][4]["maximumLength"] = 2048
    add("craft_tiers", "crafting", "Change affix tiers and values", "button", "crafttiers {save_id} {tiers}", "game_save",
        "Change the tiers and values of the affixes already on the item in the game's forge (T1-T8, any of them T8; a value 0-100% of the tier's range, as ID:tier:value), without making a new item. The rest of the item stays. Creates a recovery backup.",
        params=[save_id, parameter("tiers", "single_token")], api="tools.build_backend.tiers(save_id, tiers)", requires=("loaded_actor",), doc="docs/build-controls.md")
    items[-1]["parameters"][1]["maximumLength"] = 200  # up to 16 changes of ID:tier:value
    add("item_lp_read", "crafting", "Load items with Legendary Potential", "read", "lpread", "read_only",
        "Read the Uniques in your inventory that can have Legendary Potential. Changes nothing.",
        requires=("loaded_actor",), doc="docs/player-conveniences.md")
    add("item_lp", "crafting", "Change Legendary Potential", "button", "setlp {save_id} {changes}", "game_save",
        "Change the Legendary Potential of Uniques in your inventory, from 0 to 4, without making a new item. Rolls and the rest of the item stay. Sets, Legendaries and Uniques the game gives no Legendary Potential are not listed. Creates a recovery backup.",
        params=[save_id, parameter("changes", "single_token")], api="tools.build_backend.set_legendary_potential(save_id, changes)", requires=("loaded_actor",), doc="docs/player-conveniences.md")
    add("spawn_list", "crafting", "Load spawnable items", "read", "spawnlist", "read_only",
        "Read the base items, Uniques and Sets the game can make. Does not create items.",
        requires=("loaded_actor",), doc="docs/player-conveniences.md")
    add("transmog_read", "equipment", "Item looks", "read", "transmogread", "read_only", "Read the looks of the equipped items: each visible slot's item, the look it shows and the looks that fit.", doc="docs/player-conveniences.md")
    add("transmog_mirror", "equipment", "Character mirror", "read", "transmogshot {yaw}", "read_only", "A picture of the loaded character, from the front or turned, with the looks it wears.",
        params=[parameter("yaw", "integer", -360, 360)], doc="docs/player-conveniences.md")
    add("transmog_set", "equipment", "Change an item's look", "selector", "transmog {slot} {look}", "actor", "Make an equipped item look like another item of the same type: any base item or Unique of that type, with the game's own art. The look stays when you change zone or equip another item of that type, until you set it back to the item's own look. Shop cosmetics are not touched. Remembered per character by EpochPact. Slot all with none takes every look off.",
        params=[parameter("slot", "enum", choices=["helmet", "body", "gloves", "boots", "belt", "weapon", "offhand", "all"]), parameter("look", "single_token")], doc="docs/player-conveniences.md")
    items[-1]["parameters"][1]["maximumLength"] = 16
    add("spawn_item", "crafting", "Spawn item", "button", "spawnitem {save_id} {item} {rarity} {lp} {item_level} {count}", "actor",
        "The game makes the chosen base item, Unique or Set with its own rules and drops it next to your character, like a monster drop. "
        "Base items: Normal, Magic, Rare or Exalted. Uniques: the game's Legendary Potential roll or a chosen 0-4 (Weaver's Will Uniques and Sets roll their own). "
        "Item level 1-100, up to 20 at a time. Nothing is saved until you pick the items up.",
        params=[save_id, parameter("item", "single_token"), parameter("rarity", "integer", 0, 3), parameter("lp", "integer", -1, 4),
                parameter("item_level", "integer", 1, 100), parameter("count", "integer", 1, 20)],
        requires=("loaded_actor",), doc="docs/player-conveniences.md")
    add("spawn_custom", "crafting", "Spawn with chosen affixes", "button", "spawncustom {save_id} {item} {affixes} {item_level} {count}", "actor",
        "The game makes the chosen base item (gear, idol or idol altar) with the affixes you choose, each with its tier (any of them can be T8), and drops it next to your character. Up to twelve affixes, item level 1-100, up to 20 at a time. Nothing is saved until you pick the items up.",
        params=[save_id, parameter("item", "single_token"), parameter("affixes", "single_token"),
                parameter("item_level", "integer", 1, 100), parameter("count", "integer", 1, 20)],
        requires=("loaded_actor",), doc="docs/player-conveniences.md")
    items[-1]["parameters"][1]["maximumLength"] = 16
    items[-1]["parameters"][2]["maximumLength"] = 160  # twelve ID:tier:roll affixes, as craft_custom
    add('map_minimapsize',"display",'Minimap size',"number","mapset minimapsize {value}","session",
        "Scale the corner minimap, including its frame. 1 is the game's size.",
        params=[parameter("value","number",0.5,2.5)],default=1,reset="mapset minimapsize 1",doc="docs/player-conveniences.md")
    add('map_minimapzoom',"display",'Minimap zoom',"number","mapset minimapzoom {value}","session",
        "Below 1 zooms the corner minimap in, above 1 shows more of the area. 1 is the game's zoom.",
        params=[parameter("value","number",0.25,4)],default=1,reset="mapset minimapzoom 1",doc="docs/player-conveniences.md")
    add('map_minimapopacity',"display",'Minimap opacity',"number","mapset minimapopacity {value}","session",
        "Opacity of the corner minimap, its frame and icons. 0 keeps the game's own value.",
        params=[parameter("value","number",0,1)],default=0,reset="mapset minimapopacity 0",doc="docs/player-conveniences.md")
    add('map_hideoutbutton',"display",'Hideout button under the minimap',"toggle","mapset hideoutbutton {value}","session",
        "The small house button under the minimap that takes you to your hideout. It hides by itself while your inventory or another game window is open. Off: it is never shown, and F6 > Hideout still takes you there.",
        params=[parameter("value","integer",0,1)],default=1,reset="mapset hideoutbutton 1",doc="docs/player-conveniences.md")
    add('tier_icons',"display",'Affix tiers on item icons',"toggle",'tierset icons {value}',"session",
        'Show each affix tier as coloured digits on inventory, stash and equipment icons (for example 7 6 5 4). Display only; items are unchanged.',
        params=[parameter("value","integer",0,1)],default=0,reset='tierset icons 0',doc="docs/player-conveniences.md")
    add('tier_tooltips',"display",'Tier tags in tooltips',"toggle",'tierset tooltips {value}',"session",
        'Add a coloured T1-T8 tag in front of each affix in item tooltips. The tags are removed when switched off.',
        params=[parameter("value","integer",0,1)],default=0,reset='tierset tooltips 0',doc="docs/player-conveniences.md")
    add('tier_lines',"display",'Colour affix lines by tier',"toggle",'tierset lines {value}',"session",
        'Colour each affix line in item tooltips with its tier colour. The original text returns when switched off.',
        params=[parameter("value","integer",0,1)],default=0,reset='tierset lines 0',doc="docs/player-conveniences.md")
    add('tier_rules',"display",'Loot filter rule in tooltips',"toggle",'tierset rules {value}',"session",
        "Show which loot filter rule matches an item in its tooltip: rule number, Show/Hide/Highlight and the rule name, in the colour the rule gives the item's label.",
        params=[parameter("value","integer",0,1)],default=0,reset='tierset rules 0',doc="docs/player-conveniences.md")
    add('tier_rule_position',"display",'Rule line position',"number",'tierset rulepos {value}',"session",
        "Where the loot filter rule line appears in item tooltips: under the item type, before the affixes, or at the end of the tooltip.",
        params=[parameter("value","integer",0,2,choices=[0,1,2])],default=0,reset='tierset rulepos 0',doc="docs/player-conveniences.md")
    items[-1]["parameters"][0]["choiceLabels"]=["Top: under the item type","Middle: before the affixes","Bottom: end of the tooltip"]
    add('tier_rule_parts',"display",'Rule line shows',"number",'tierset ruleparts {value}',"session",
        "What the loot filter rule line in item tooltips shows: the \"Loot filter:\" label, the rule number, Show, Hide or Highlight, and the rule name. For a rule without a name the game's own description is used, without its \"Show All\" or \"Hide All\" words.",
        params=[parameter("value","integer",2,15,choices=[15, 14, 10, 12, 8, 6, 2])],default=15,reset='tierset ruleparts 15',doc="docs/player-conveniences.md")
    items[-1]["parameters"][0]["choiceLabels"]=['Everything', 'Number, Show/Hide and name', 'Number and name', 'Show/Hide and name', 'Name only', 'Number and Show/Hide', 'Number only']
    add('tier_filter_colors',"loot",'More loot filter colours',"toggle",'tierset filtercolors {value}',"session",
        "26 more colours in the game's loot filter window for label and beam colours (pinks, violets, blues, teals, greens, golds, oranges, reds, browns and greys), after the game's own. A filter saved with one of them shows the game's last colour where EpochPact does not run. Off: the game's own colours.",
        params=[parameter("value","integer",0,1)],default=0,reset='tierset filtercolors 0',doc="docs/player-conveniences.md")
    add('tier_name_colors',"loot",'Colours in loot filter rule names',"toggle",'tierset namecolors {value}',"session",
        "Colour words in your loot filter rule names: put a colour tag before a word and a closing colour tag after it, or bold, italic, underline and strikethrough tags (examples below). Colours: red, blue, green, yellow, orange, purple, white, black or a #RRGGBB code. The game's filter window and the rule line in item tooltips show them; other tags stay plain text. Off: the game's own display.",
        params=[parameter("value","integer",0,1)],default=1,reset='tierset namecolors 1',doc="docs/player-conveniences.md")
    add('tier_special',"display",'Mark Personal, Champion and Experimental affixes',"toggle",'tierset special {value}',"session",
        "Put a small coloured square before Personal (sky blue), Champion (amber) and Experimental (orchid) affix lines in item tooltips, so they stand apart from regular affixes. Shown with the tier tags or tier colours.",
        params=[parameter("value","integer",0,1)],default=1,reset='tierset special 1',doc="docs/player-conveniences.md")
    add("tier_color","display","Tier colour","selector","tiercolor {tier} {color}","session",
        "Choose the colour for one affix tier (six hexadecimal digits, for example E0315A).",
        params=[parameter("tier","integer",1,8),parameter("color","single_token")],reset="tiercolor reset",doc="docs/player-conveniences.md")
    add("tier_rule_color","display","Rule line colour","selector","tiercolor rule {color}","session",
        "Colour of the loot filter rule line in item tooltips: the colour the item's label has on the ground (label), or one colour you choose (six hexadecimal digits, for example E0315A).",
        params=[parameter("color","single_token")],reset="tiercolor rule label",doc="docs/player-conveniences.md")
    add("tier_read","display","Tier display status","read","tierread","read_only","Read tier display settings, palette and counters.",doc="docs/player-conveniences.md")
    add("map_settings_read","display","Map display settings","read","mapsettings","read_only","Read minimap and overlay display settings.",doc="docs/player-conveniences.md")
    add("report_read","session","In-game report","read","reportread","read_only","Read the in-game report hotkey and the reports folder.",doc="docs/player-conveniences.md")
    add("report_key","session","In-game report hotkey","selector","reportkey {key}","view",
        "Key that saves a report while the game window is in front: screenshot, game and EpochPact state and recent logs in <game>/EpochPact/reports. Remembered by the mod; off disables it.",
        params=[parameter("key","enum",choices=["F5","F6","F7","F8","F9","F10","F11","F12","off"])],default="F8",doc="docs/player-conveniences.md")
    add("report_now","session","Create in-game report now","button","reportnow","view",
        "Save the same report as the hotkey, from EpochPact.",doc="docs/player-conveniences.md")
    add("font_family","display","Interface font","selector","fontset family {family}","session",
        "Use a Windows font for the game's interface text; game restores the original fonts. Characters the font lacks use the game's font.",
        params=[parameter("family","single_token")],default="game",reset="fontset family game",doc="docs/player-conveniences.md")
    add("font_scale","display","Interface text size","number","fontset scale {value}","session",
        "Multiply the size of the game's interface text. 1 is the game's size.",
        params=[parameter("value","number",0.7,1.5)],default=1,reset="fontset scale 1",doc="docs/player-conveniences.md")
    add("font_case","display","Letter case as written","toggle","fontset case {value}","session",
        "Show names and texts in the letter case they were written in: the game draws many texts in capitals, lower case or small capitals. With the game font lower-case letters still look like small capitals; choose a Windows font above for real lower-case letters. Undone when you switch it off or close EpochPact.",
        params=[parameter("value","integer",0,1)],default=0,reset="fontset case 0",doc="docs/player-conveniences.md")
    add("font_read","display","Font status","read","fontread","read_only","Read the font choice, Windows font families and counters.",doc="docs/player-conveniences.md")
    for key,label,low,high,default,description in (
        ("enabled","In-game effect HUD",0,1,0,"Show live effect names, game icons, stack counts and available timers while playing. Click-through, offline and session only."),
        ("player","Show effects on you",0,1,1,"Show the buffs and debuffs exposed by the game's own player effect UI."),
        ("target","Show target effects",0,1,1,"Show the ailments exposed by the currently displayed target's native health bar. Changing target clears the previous effects."),
        ("descriptions","Show effect descriptions",0,1,1,"Show a short description read from the game's effect definition. Unknown values are not estimated."),
        ("scale","Effect HUD size",0.7,1.5,1,"Scale the effect panels. Their row count is limited to the available screen space."),
        ("rows","Maximum visible effect rows",1,12,5,"Limit rows per panel; additional active effects are counted below the visible rows. This does not limit which game icons can appear."),
    ):
        add("effects_"+key,"display",label,"toggle" if high==1 else "number","effectsset "+key+" {value}","session",description,
            params=[parameter("value","number" if key=="scale" else "integer",low,high)],default=default,
            reset="effectsset "+key+" "+str(default),current="liveState.effectsread.settings."+key+".value",doc="docs/effects-hud.md")
    add("effects_read","display","Effect HUD status","read","effectsread","read_only","Read effect HUD settings and availability without enabling it.",doc="docs/effects-hud.md")
    add("map_reveal","world","Reveal zone map","toggle","mapreveal {value}","session",
        "Display the whole minimap/overlay using a fog shader substitution. Does not change exploration saves or spawn enemies. Off restores the current native fog texture.",
        params=[value(0,1)], default=0,reset="mapreveal 0",api="tools.loot_crafting_backend.reveal_map(value)",current="liveState.mapread.enabled",requires=("loaded_actor",),doc="docs/ce-feature-additions.md")
    add("map_read","world","Map display status","read","mapread","read_only","Read map visibility and active hooks.",api="tools.loot_crafting_backend.map_read()",doc="docs/ce-feature-additions.md")
    add("craft_reset", "crafting", "Crafting ayarlarını normale döndür", "button", "craftreset", "session",
        "FP=1, doğal glyph şansları, normal shard tüketimi; tüm crafting hook'ları kaldırılır.", api="tools.loot_crafting_backend.reset_craft()", doc="docs/loot-crafting.md")
    add("sheet_catalog", "stats", "Tüm C satırlarını oku", "read", "sheetstats", "read_only",
        "206 doğrulanmış satır; güncel sheet instance gerektiğinde kullanılabilir.", response="text", doc="docs/stat-editor.md")
    add("sheet_row", "stats", "C satırı düzenleyici", "stat_editor", "sheetstat {row} {mode} {value}", "actor",
        "Mod katkısını değiştirir. Secondary modifier için sheetstat {row} modifier {mode} {value}. Row ID instance'a aittir.",
        params=[parameter("row", "integer", 0, None, source="fresh sheetstats row ID"), stat_mode, stat_value],
        default=0, reset="sheetstat {row} reset", response="text", requires=stat_requires, doc="docs/stat-editor.md")
    add("raw_stat", "stats", "Full-key stat düzenleyici", "stat_editor", "statraw {sp} {tags} {special} {extra} {mode} {value}", "actor",
        "134 SP; kimlik SP/tags/special/extra. increased/more >= −1; nötr katkı tüm modlarda 0. Player/AbilityProperty tags indeks olabilir.",
        params=[parameter("sp", "integer", source="characterStats.properties.id"), parameter("tags", "integer", -2147483648, 2147483647),
                parameter("special", "integer", 0, 255), parameter("extra", "integer", -2147483648, 2147483647), stat_mode, stat_value],
        default=0, reset="statraw {sp} {tags} {special} {extra} reset", response="text", requires=stat_requires, doc="docs/stat-editor.md")
    add("stat_alias", "stats", "Hazır stat adları", "stat_editor", "stat {name} {value}", "actor",
        "characterStats.aliases içindeki isim/mode/birimleri kullan. Okumak için stat {name}.",
        params=[parameter("name", "enum", source="characterStats.aliases.name"), stat_value], default=0,
        response="text", requires=stat_requires, doc="docs/stat-editor.md")
    items[-1]["resetCommandSource"] = "characterStats.aliases[name].resetCommand"
    add("stat_reset", "stats", "Tüm mod stat katkılarını kaldır", "button", "statreset", "actor",
        "Yalnız EpochPact'in sahip olduğu kayıtları kaldırır; aynı key'i kullanan tüm UI kontrollerini yenile.", response="text", requires=stat_requires, doc="docs/stat-editor.md")
    add("stat_restore", "stats", "Hatırlanan karakter bonuslarını geri yükle", "button", "statrestore", "actor",
        "Yüklü karakter için hatırlanan bonusları yeniden uygular (yeniden başlatma veya karakter yükleme sonrası); oyunda zaten olanları göndermez.", response="text", requires=stat_requires, doc="docs/stat-editor.md")
    add("sheet_open", "stats", "C panelini aç / kapat", "toggle", "sheetopen {value}", "view",
        "Normal UIBase aç/kapat; salt veri yenilemesi değildir.", params=[value(0, 1)], response="text", requires=stat_requires, doc="docs/stat-editor.md")
    add("resistance_labels", "stats", "Direnç yazılarını oku", "read", "sheetread", "read_only",
        "Yedi TMP_Text; sheet kapalı/yoksa kullanılamaz, inactive label eski olabilir.", response="text", doc="docs/stat-editor.md")
    add("progress_read", "campaign", "Görev / waypoint kataloğu", "read", "progressread", "read_only",
        "Yüklü id, seviye/XP/ödüller, eligibility ve gerçek waypoint sahneleri.", api="tools.progression_backend.read()", doc="docs/progression.md")
    add("mastery_choose", "campaign", "Choose Mastery", "button", "masteryopen {save_id}", "view",
        "Open the game's first mastery selection screen after the mastery quest is completed. Choose and confirm in the game. Existing masteries, passive allocations and rewards are unchanged by opening the screen.",
        params=[save_id], api="tools.progression_backend.open_mastery(save_id)",
        requires=("loaded_id_matches", "progressread.mastery.available=true"), doc="docs/progression.md")
    add("campaign_complete", "campaign", "Ana + yan kampanyayı tamamla", "button", "questscomplete {save_id} {level_mode}", "game_save",
        "Henüz bitmemiş eligible kampanya görevleri ve normal ödülleri; level_mode raise: en az seviye 55, keep: görev XP'si yok, seviye aynı kalır; End of Time, MonolithHub, M_Rest waypointleri. Tekrar ödül vermez.",
        params=[save_id, parameter("level_mode", "enum", choices=["raise", "keep"], default="raise")],
        api='tools.progression_backend.apply("questscomplete", save_id, level_mode)',
        requires=("loaded_id_matches", "snapshot_before_write"), doc="docs/progression.md")
    add("waypoints_unlock", "campaign", "Tüm gerçek waypointleri aç", "button", "waypointsunlock {save_id}", "game_save",
        "Gerçek waypoint sahnelerini açar; Monolith timeline difficulty unlock ayrı işlemdir.",
        params=[save_id], api='tools.progression_backend.apply("waypointsunlock", save_id)',
        requires=("loaded_id_matches", "snapshot_before_write"), doc="docs/progression.md")
    add("character_level", "campaign", "Set character level", "button", "setlevel {save_id} {level}", "game_save",
        "Raise the loaded character to a level from 2 to 100 with the game's own level-ups: the passive and attribute points of each level come with them. A lower level is not offered. Creates a recovery backup.",
        params=[save_id, parameter("level", "integer", 2, 100)], api="tools.progression_backend.set_level(save_id, level)",
        requires=("loaded_id_matches", "snapshot_before_write"), doc="docs/progression.md")
    add("monolith_read", "monolith", "Monolith kataloğu / güncel run", "read", "monolithread", "read_only",
        "10 timeline / 20 difficulty; sınırlar, unlock/run, editable ve seçim.", api="tools.monolith_backend.read()", doc="docs/monolith.md")
    hub = ("loaded_id_matches", "monolithread.editable=true", "snapshot_before_write")
    add("monolith_unlock", "monolith", "Normal + Empowered timeline'ları aç", "button", "monolithunlock {save_id}", "game_save",
        "Tüm normal/Empowered unlock; mevcutları atlar.", params=[save_id], api="tools.monolith_backend.unlock(save_id)", requires=hub, doc="docs/monolith.md")
    add("monolith_select", "monolith", "Timeline / difficulty seç", "selector", "monolithselect {save_id} {timeline} {difficulty}", "game_save",
        "Normal panel seçimi; echo başlatmaz/teleport etmez. Python empowered parametresi bool.",
        params=[save_id, timeline, difficulty], api="tools.monolith_backend.select(save_id, timeline, empowered)", requires=hub, doc="docs/monolith.md")
    for id, label, high, source in (
        ("corruption", "Corruption", 65535, "selected timeline.difficulties: minCorruption/maxCorruption"),
        ("stability", "Stability", 2147483647, "selected timeline.difficulties.maxStability"),
    ):
        v = value(0, high); v["runtimeBoundsSource"] = source
        add(id, "monolith", label, "number", id + " {save_id} {timeline} {difficulty} {value}", "game_save",
            "Seçili run/difficulty için mutlak değer; UI sınırlarını runtime asset'ten al. Python empowered bool.",
            params=[save_id, timeline, difficulty, v], api=f"tools.monolith_backend.{id}(save_id, timeline, empowered, value)", requires=hub, doc="docs/monolith.md")
        items[-1]["currentSource"] = f"liveState.monolithread.timelines[id=timeline].difficulties[index=difficultyIndex].run.{id}"
    mult("stability_multiplier", "monolith", "Stability kazanım çarpanı", "stabilitymult", 100,
         "Pozitif doğal kazanç; kayıpları/elle mutlak değer ayarını çarpmaz.", "tools.monolith_backend.multiplier(value)", "liveState.monolithread.stabilityMultiplier", "docs/monolith.md")
    add("monolith_noblessing", "monolith", "No blessing choice", "toggle", "noblessing {value}", "session",
        "The blessing choice does not open after a timeline boss, on every boss while this is on. You get no new blessing from those kills; the blessings you have stay. Drops and the way out are as usual.",
        params=[value(0, 1)], default=0, reset="noblessing 0", api="tools.monolith_backend.no_blessing(value)",
        current="liveState.monolithread.noBlessing", requires=("loaded_actor",), doc="docs/monolith.md")
    add("monolith_bossdoors", "monolith", "Boss doors and Boss Rush", "toggle", "bossdoors {value}", "session",
        "A rock next to the waypoint in the Monolith Hub takes you to the Boss Hall. Ten doors there start a timeline's boss straight away, even a locked one. One switches Normal, Empowered (with your corruption) and Empowered with its Harbinger. One runs all ten in turn: the portal that opens after a kill starts the next boss, a town portal only takes you to town, and the same door goes on later. Bosses drop as usual. Go to the Monolith Hub from the map.",
        params=[value(0, 1)], default=0, reset="bossdoors 0", api="tools.monolith_backend.boss_doors(value)",
        current="liveState.monolithread.bossDoors", requires=("loaded_actor",), doc="docs/monolith.md")
    add("monolith_questskip", "monolith", "Boss'tan önceki görev echo'larını atla", "toggle", "questskip {value}", "session",
        "Normal timeline'da Stability dolunca boss'tan önceki görev echo'ları tamamlanmış sayılır (MonolithRun.questCompletion boss'un sırasına); açılırken dolu run'lara EoT/Hub/Rest'te yedekle hemen uygulanır.",
        params=[value(0, 1)], default=0, reset="questskip 0", api="tools.monolith_backend.quest_skip(value)",
        current="liveState.monolithread.questSkip", doc="docs/monolith.md")
    add("cof_read", "cof", "CoF kataloğu / güncel durum", "read", "cofread", "read_only",
        "Rank/Favor/Reputation/yuvalar/lensler/ödül uygunluğu ve tuning telemetrisi.", api="tools.cof_backend.read()", doc="docs/cof.md")
    cof_persist = ("loaded_id_matches", "snapshot_before_write")
    add("cof_join", "cof", "CoF'ye katıl", "button", "cofjoin {save_id}", "game_save",
        "MG'den geçiş ayrı açık seçim: cofjoin {save_id} switch; mevcut üyelik bırakılır.", params=[save_id],
        api="tools.cof_backend.join(save_id, switch_from_merchant=False)", requires=cof_persist, doc="docs/cof.md")
    for id, label, cmd, low, high, function, description in (
        ("cof_rank", "CoF rank", "cofrank", 1, 12, "rank", "Rank azaltma yuva/bonusları kapatabilir; rank içi Reputation sıfırlanır."),
        ("cof_favor", "Favor bakiyesi", "coffavor", 0, 999999, "favor", "Mutlak bakiye; prophecy/Rep kazancı üretmez."),
        ("cof_reputation_grant", "Reputation EKLE", "cofreputation", 0, 1000000, "reputation", "Eklenecek miktar; mutlak bakiye ayarı değildir; gain çarpanını bypass eder."),
    ):
        add(id, "cof", label, "number", cmd + " {save_id} {value}", "game_save", description,
            params=[save_id, value(low, high)], api=f"tools.cof_backend.{function}(save_id, value)", requires=cof_persist, doc="docs/cof.md")
        if id == "cof_reputation_grant": items[-1]["default"] = 0
        else: items[-1]["currentSource"] = f"liveState.cofread.cof.{function}"
    add("cof_lenses_unlock", "cof", "Rank'ın izin verdiği lensleri aç", "button", "coflenses {save_id}", "game_save",
        "Henüz alınmamış uygun lensleri normal satın alma yoluyla açar.", params=[save_id],
        api="tools.cof_backend.unlock_lenses(save_id)", requires=cof_persist, doc="docs/cof.md")
    for preview in (True, False):
        cmd = "cofpreview" if preview else "cofprophecy"
        add(cmd, "cof", "Prophecy değişikliğini önizle" if preview else "Prophecy ödül / lens seç",
            "preview" if preview else "selector", cmd + " {save_id} {slot} {reward} {lens}", "read_only" if preview else "game_save",
            "none seçimi kaldırır. Ödül değişince şarj sıfırlanır; lens değişikliğini önizle. Aynı ödül/lens iki yuvada olamaz.",
            params=[save_id, slot, reward, lens], api=f"tools.cof_backend.prophecy(save_id, slot, reward_id, lens_id, preview={preview})",
            requires=("loaded_id_matches",) if preview else cof_persist, doc="docs/cof.md")
    add("cof_charges", "cof", "Tamamlanmış prophecy şarjları", "number", "cofcharges {save_id} {slot} {value}", "game_save",
        "0–99 şarj; hemen eşya üretmez. Azaltma kesirli ilerlemeyi de sıfırlar.", params=[save_id, slot, value(0, 99)],
        api="tools.cof_backend.charges(save_id, slot, value)", current="liveState.cofread.slots[index=slot].charges",
        requires=cof_persist, doc="docs/cof.md")
    for id, label, cmd, high, function, description, current in (
        ("cof_favor_multiplier", "Favor kazanım çarpanı", "coffavormult", 100, "favor_multiplier", "Normal pozitif Favor; doğal türetilen Reputation ve prophecy akışı devam eder.", "liveState.cofread.favorMultiplier"),
        ("cof_reputation_multiplier", "Reputation kazanım çarpanı", "cofrepmult", 100, "reputation_multiplier", "Favor kazanım/harcamasından gelen Rep; elle ekleme hariç. Favor kazancında iki çarpan birleşir.", "liveState.cofread.reputationMultiplier"),
        ("cof_charge_multiplier", "Prophecy şarj hızı", "cofchargemult", 100, "charge_multiplier", "Kehanetlerin, kazandığınız Favor'dan ne hızla dolduğu; deneyim ve Favor çarpanları bunu artık hızlandırmaz. 1 oyunun kendi hızı, 0 durdurur, en fazla 100. Favor/Rep bakiyesini değiştirmez; Tyranny harcama maliyetini artırmaz.", "liveState.cofread.tuning.settings.charge"),
        ("cof_reward_multiplier", "Prophecy ödül adedi", "cofrewardmult", 25, "reward_multiplier", "Normal spawn başına temel adet üst sınırı 250; rank12/Duplication birleşir; ek şarj tüketmez.", "liveState.cofread.tuning.settings.reward"),
        ("cof_exalted_multiplier", "Exalted roll katsayısı", "cofexaltedmult", 100, "exalted_multiplier", "Native coefficient × ayar (rank12: 1.5); Rare→Exalted gerçek şansına da uygulanır. Yüzde değildir.", "liveState.cofread.tuning.settings.exalted"),
        ("cof_t7_multiplier", "T7 roll katsayısı", "coft7mult", 100, "t7_multiplier", "Native coefficient × ayar (rank12: 2); seviye/tier uygunluğu oyunda kalır. Yüzde değildir.", "liveState.cofread.tuning.settings.t7"),
        ("cof_lp_multiplier", "Unique LP roll katsayısı", "coflpmult", 100, "lp_multiplier", "Yalnız native CoF bonusuna uygun Unique. LP 0–4; Weaver's Will istisnası; garanti LP adedi değildir.", "liveState.cofread.tuning.settings.lp"),
    ):
        mult(id, "cof", label, cmd, high, description, f"tools.cof_backend.{function}(value)", current, "docs/cof.md", requires=("cof_member_to_enable",))
        if id == "cof_charge_multiplier":
            items[-1]["parameters"][0]["minimum"] = 0  # 0 stops prophecies
        if id == "cof_reward_multiplier":
            # charges a triggered prophecy spends: 0 the game's own (1-6 by its charges), n up to n, 100 all
            add("cof_spend_charges", "cof", "Prophecy başına harcanan şarj", "number", "cofspend {value}", "session",
                "Kehanet tetiklenince oyun birikmiş şarja göre 1-6 şarj harcar (3'ten 3, 11'den 4, 20'den 5, 30'dan 6) ve harcanan her şarj için ödülünü bir kez verir. 0 oyunun kendisi; n en fazla n şarj harcar (oyununkinden az değil); 100 hepsini harcar. Fazla şarjlar oyunun kendi ödül çağrısıyla harcanır, ödül adedi çarpanı onlara da uygulanır.",
                params=[parameter("value", "integer", 0, 100)], default=0, reset="cofspend 0", response="json",
                api="tools.cof_backend.spend_charges(value)", current="liveState.cofread.tuning.settings.spend",
                requires=("cof_member_to_enable",), doc="docs/cof.md")
    for source, label in (("enemy", "Düşman çift eşya ihtimali (%)"), ("echo", "Normal Monolith çift eşya ihtimali (%)")):
        add("cof_double_" + source, "cof", label, "number", f"cofdouble {source} {{value}}", "session",
            "Ayar doğrudan yüzde; 0 etkisiz çift şans, reset normal rank bonusu. Echo: eşya ödülü, Tomb/Gold/XP istisnaları normal.",
            params=[parameter("value", "number_or_reset", 0, 100)], default=None, reset=f"cofdouble {source} reset",
            api=f'tools.cof_backend.double_drop_chance("{source}", percent_or_None)',
            current=f"liveState.cofread.tuning.settings.{source}", requires=("cof_member_to_enable",), doc="docs/cof.md")
    for lens_name, label, description in (
        ("celerity", "Celerity lens gücü", "+%50 ekstra şarj katkısını ölçekler: x3 → +%150 (toplam x2.5)."),
        ("charity", "Charity lens gücü", "Diğer yuvaya +%10 ekstra şarj katkısı: x5 → +%50."),
        ("duplication", "Duplication lens gücü", "%40 ek ödül şansını ölçekler; %100'e sınırlandırılır."),
    ):
        mult("cof_lens_" + lens_name, "cof", label, "coflensmult " + lens_name, 100, description,
             f'tools.cof_backend.lens_multiplier("{lens_name}", value)', f"liveState.cofread.tuning.settings.{lens_name}",
             "docs/cof.md", requires=("cof_member_to_enable", "corresponding_lens_equipped_for_effect"))
    add("factions_read", "factions", "CoF / MG / Knights / Weaver bilgileri", "read", "factionread", "read_only",
        "Dört faction'ın rank asset'leri/durumları; Weaver earned points ve 13+40=53 sınırı. MG/Weaver mutation API hazır değil.",
        api='tools.progression_backend.request("factionread")', doc="research/weaver-1.5.md")
    for id, label, cmd, description, response in (
        ("session_read", "Bağlantı / geçiş durumu", "sessionread", "InGame ve transitioning=false kontrolü.", "json"),
        ("status", "Tüm mod ayarları / sayaçlar", "status", "Offline gate, etkin çarpanlar ve hata/hook durumları.", "text"),
        ("player_read", "Yüklü karakter kimliği", "playerread", "İsim/seviye/IsOffline; save id için progressread kullan.", "text"),
        ("characters", "Çevrimdışı karakterler", "characters", "Normal karakter seçim paneli okunur.", "text"),
    ):
        add(id, "session", label, "read", cmd, "read_only", description, response=response, doc="GEMINI.md")
    add("play_offline", "session", "Play Offline", "button", "playoffline", "view", "Normal Login paneli; geçiş bittikten sonra çalışır.", response="text", requires=("Login_and_not_transitioning",), doc="GEMINI.md")
    add("load_character", "session", "Çevrimdışı karakter yükle", "selector", "loadname {name} {level}", "view",
        "Normal seçim tile double-click; boşluksuz tam isim, isteğe bağlı seviye. Sonra yüklü id'yi tekrar oku.",
        params=[parameter("name", "single_token", source="characters"), parameter("level", "optional_integer", 1, 100)],
        response="text", requires=("CharacterSelect_and_not_transitioning",), doc="GEMINI.md")
    add("undo", "recovery", "Son işlemin yedeğini geri yükle", "button", None, "recovery",
        "Snapshot ve yüklü karakteri doğrular, oyunu normal kapatır, geri yükler. UI kullanıcının seçtiği işleme bağlamalı.",
        params=[parameter("backup", "path", source="mutation reply.backup")], api="tools.progression_backend.undo(Path(backup))", doc="docs/progression.md")
    for item in items:
        if item["widget"] == "stat_editor":
            item["valueLimitsSource"] = "characterStats.modeLimits[alias.mode]" if item["id"] == "stat_alias" else "characterStats.modeLimits[mode]"
    return items


def enum_catalog(field_table):
    names = {"SP": "properties", "AT": "tags", "AilmentID": "ailments", "CharacterStatDisplay.DisplayType": "displayTypes", "ProphecySlot.LensType": "lensTypes",
             "AbilityID": "abilityIds", "ConditionalDamageProperty": "conditionalDamageProperties", "TrackerPropertyID": "trackerProperties", "IdolAltarPropertyID": "idolAltarProperties",
             "QuestType": "questTypes", "QuestState": "questStates", "ZoneChapterManager.Chapter": "questChapters",
             "ItemRarity": "itemRarities", "ItemCreationProperties.RarityGroup": "itemCreationRarityGroups", "BazaarItemRarity": "bazaarRarities"}
    enums = {value: [] for value in names.values()}
    with field_table.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.reader(f, delimiter="\t"):
            if len(row) >= 8 and row[0] == "LE.dll" and row[2] in names and row[5] == "const" and row[7]:
                enums[names[row[2]]].append({"id": int(row[7], 0), "name": row[3]})
    if any(not values for values in enums.values()): raise ValueError("Güncel dump enum'ları eksik.")
    return enums


KEY = r"SP=(\d+) \(([^)]+)\) tags=(-?\d+) special=(\d+) extra=(-?\d+)"
def stat_key(match):
    return dict(sp=int(match[0]), property=match[1], tags=int(match[2]), special=int(match[3]), extra=int(match[4]))


def raw_prefix(key):
    return f'statraw {key["sp"]} {key["tags"]} {key["special"]} {key["extra"]}'


def sheet_rows(text):
    header = re.match(r"sheetstats: (\d+) display components;", text)
    if not header: raise ValueError("Doğrulanmış sheetstats çıktısı bekleniyor.")
    result = []
    for line in text.splitlines():
        match = re.match(r"(\d+) name=(.*?) " + KEY, line)
        if not match: continue
        key = stat_key(match.groups()[2:])
        flags = dict(re.findall(r"(display|ignoreAdded|ignoreIncreased|exact|base|quotient|inverse|attackRate|cap|derived)=([^ ]+)", line.split(" cachedText=", 1)[0]))
        flags = {k: None if v == "none" else float(v) if k in ("base", "cap") else int(v) for k, v in flags.items()}
        mod = re.search(r"modifier=\{" + KEY + r"\}", line)
        modifier_key = stat_key(mod.groups()) if mod else None
        derived = bool(flags.get("derived") or flags.get("quotient") or flags.get("inverse") or flags.get("attackRate"))
        result.append(dict(rowIdAtCapture=int(match[1]), objectName=match[2], key=key,
            sharedKey=f'{key["sp"]}:{key["tags"]}:{key["special"]}:{key["extra"]}', displayMetadata=flags,
            modifierKey=modifier_key, derived=derived, modes=["added", "increased", "more"],
            readCommand=raw_prefix(key), setCommand=raw_prefix(key)+" {mode} {value}", resetCommand=raw_prefix(key)+" reset",
            modifierSetCommand=raw_prefix(modifier_key)+" {mode} {value}" if modifier_key else None))
    if len(result) != int(header[1]): raise ValueError("Sheet satırı parse sayısı başlıkla eşleşmiyor.")
    return result


def aliases(properties):
    source = (ROOT / "native/core/player.cpp").read_text(encoding="utf-8")
    body = re.search(r"const StatDef kStatDefs\[\] = \{(.*?)\n\};", source, re.S)[1]
    tags = {name: int(n) for name, n in re.findall(r"(AT_\w+)\s*=\s*(\d+)", source)}
    names = {p["id"]: p["name"] for p in properties}
    fractions = {"fire", "cold", "lightning", "void", "necrotic", "poison", "physical", "allres", "wardretention", "block", "endurance", "critavoid", "glancing", "parry", "healthleech", "reflect", "damagereflected", "firepen", "coldpen", "lightningpen", "physicalpen", "voidpen", "necroticpen", "poisonpen"}
    result = []
    for name, sp, expression, increased in re.findall(r'\{"([^"]+)",\s*(\d+),\s*([^,]+),\s*(true|false)\}', body):
        bits = 0
        for term in expression.split("|"):
            term = term.strip(); bits |= tags[term] if term.startswith("AT_") else int(term)
        mode = "increased" if increased == "true" else "added"
        key = dict(sp=int(sp), property=names[int(sp)], tags=bits, special=0, extra=0)
        fractional = mode == "increased" or name in fractions
        result.append(dict(name=name, key=key, mode=mode, default=0, unit="fraction" if fractional else "raw_game_units",
            percentUiScale=0.01 if fractional else None, readCommand="stat " + name, setCommand="stat " + name + " {value}",
            resetCommand=raw_prefix(key)+" reset", sharedKey=f'{sp}:{bits}:0:0'))
    if not result: raise ValueError("Native stat alias tablosu boş.")
    return result


def refresh():
    session = json.loads(le_session.send("sessionread", timeout=15))
    if not session.get("ok") or session.get("state") != "InGame" or session.get("transitioning"):
        raise RuntimeError("Önce offline karakterde normal InGame durumuna gir.")
    result = {"sessionread": session}
    for command in READ_COMMANDS[1:]:
        text = le_session.send(command, timeout=30)
        try: result[command] = json.loads(text)
        except json.JSONDecodeError: result[command] = text
    return result


def validate(catalog):
    stats = catalog["characterStats"]
    ids = {p["id"] for p in stats["properties"]}
    enum_line = catalog["liveState"]["statraw"].splitlines()[1]
    runtime = {int(i): name for i, name in re.findall(r"(?:^|\s)(\d+)=(\w+)", enum_line)}
    if runtime != {p["id"]: p["name"] for p in stats["properties"]}: raise ValueError("Dump ve runtime SP eşleşmiyor.")
    native_aliases = catalog["liveState"]["stat"].splitlines()[0].removeprefix("stat names:").split()
    if native_aliases != [a["name"] for a in stats["aliases"]]: raise ValueError("Native alias listesi eşleşmiyor.")
    for row in stats["sheetRows"]:
        for key in (row["key"], row["modifierKey"]):
            if key and (key["sp"] not in ids or not 0 <= key["special"] <= 255): raise ValueError("Geçersiz sheet full key.")
    controls = catalog["controls"]
    if len({c["id"] for c in controls}) != len(controls): raise ValueError("Tekrarlanan kontrol id.")
    native = (ROOT / "native/core/commands.cpp").read_text(encoding="utf-8")
    for c in controls:
        if c["group"] not in GROUPS: raise ValueError("Geçersiz grup.")
        if c["commandTemplate"] and '"'+c["commandTemplate"].split()[0]+'"' not in native: raise ValueError("Native komut bulunamadı.")
        for p in c["parameters"]:
            if p.get("maximum") is not None and p.get("minimum", -FLOAT_MAX) > p["maximum"]:
                raise ValueError("Ters değer sınırı.")
        if c["pythonApi"]:
            call = ast.parse(c["pythonApi"], mode="eval").body
            module_name, function_name = c["pythonApi"].split("(", 1)[0].rsplit(".", 1)
            module = importlib.import_module(module_name if __package__ else module_name.removeprefix("tools."))
            function = getattr(module, function_name)
            inspect.signature(function).bind(*[None for _ in call.args], **{kw.arg: None for kw in call.keywords})
        for template in (c["commandTemplate"], c["resetCommand"]):
            placeholders = set(re.findall(r"\{(\w+)\}", template or ""))
            if placeholders - {p["name"] for p in c["parameters"]}:
                raise ValueError(f"Şablonda tanımsız parametre: {c['id']}")
    normal_lines, research_depth = [], 0
    for line in native.splitlines():
        if line.startswith(("#ifdef EPOCHPACT_RESEARCH", "#if defined(EPOCHPACT_RESEARCH)")): research_depth += 1
        elif line.startswith("#endif") and research_depth: research_depth -= 1
        elif not research_depth: normal_lines.append(line)
    roots = set(re.findall(r'cmd\s*==\s*"(\w+)"', "\n".join(normal_lines)))
    exposed = {c["commandTemplate"].split()[0] for c in controls if c["commandTemplate"]}
    # Private transport helpers used by existing backends, not additional user
    # features. Never expose a second travel/mutation button for these helpers.
    internal = {"connectionping", "identityread", "frameread", "framereset", "monolithpanelready", "monolithrest", "craftcustom"}
    if roots - exposed - internal: raise ValueError(f"UI kataloğunda eksik normal komut: {roots - exposed - internal}")
    player = catalog["liveState"]["progressread"]["player"]
    for cmd in ("cofread", "monolithread", "factionread"):
        other = catalog["liveState"][cmd]["player"]
        if other["id"] != player["id"] or other["name"] != player["name"]: raise ValueError("Snapshot karakteri değişmiş.")


def build(snapshot, field_table, fallback):
    for cmd in ("progressread", "cofread", "monolithread", "factionread"):
        if not isinstance(snapshot.get(cmd), dict) or not snapshot[cmd].get("ok"): raise ValueError(f"{cmd} snapshot eksik/hatalı.")
    if "CharacterData.IsOffline=true" not in snapshot["playerread"]: raise ValueError("Snapshot offline doğrulanmadı.")
    live_sheet = snapshot.get("sheetstats", "")
    is_live = live_sheet.startswith("sheetstats:")
    text = live_sheet if is_live else fallback.read_text(encoding="utf-8-sig")
    enums = enum_catalog(field_table)
    rows = sheet_rows(text)
    now = datetime.now(timezone(timedelta(hours=7))).isoformat(timespec="seconds")
    current = {}
    for name, val in re.findall(r"^(xp|gold|drops|density|rarity|speed|cooldown): x([\d.]+)", snapshot["status"], re.M): current[name] = float(val)
    auto = re.search(r"^autopickup: (on|off)\b", snapshot["status"], re.M)
    if auto: current["autopickup"] = int(auto[1] == "on")
    result = dict(schemaVersion=1, project="EpochPact", gameVersion=snapshot.get("craftread", {}).get("gameVersion", "1.5.0.1"), generatedAt=now, timezone="Asia/Bangkok",
        groups=[dict(id=id, label=label) for id, label in GROUPS.items()], controls=controls(),
        contract=dict(transport="tools.le_session.send(command); JSON actions use existing *_backend.py wrappers",
            serializeAllIpc=True, onlineSupported=False, defaultVsCurrent="default = neutral/startup value; current = timestamped snapshot, never a saved profile",
            statNeutral=0, moreFormula="total multiplier contribution = 1 + value", percentageConversion="percent UI / 100 for fraction stats; CoF double chances use direct 0..100",
            lifetimes={"session":"Process lifetime; reapply desired UI profile after restart.", "actor":"Current actor only; reconcile after zone/character reload.",
                       "game_save":"Normal save; snapshot included in mutation result.", "view":"Game UI/navigation state.", "read_only":"No save/stat edits.", "recovery":"Normal close and validated snapshot restoration."}),
        characterStats=dict(**{k:v for k,v in enums.items() if k in ("properties", "tags", "ailments", "displayTypes")}, aliases=aliases(enums["properties"]), sheetRows=rows,
            sheetSource=dict(kind="live" if is_live else "previously_verified_capture", path="sheetstats" if is_live else str(fallback.relative_to(ROOT)),
                rowIdsValidForCurrentPlayer=is_live, liveReadResult=None if is_live else live_sheet,
                note="Key metadata is mapped; capture-time labels are omitted. Regenerate row IDs when sheet is available; raw keys avoid stored row indices."),
            modeLimits={"added":{"minimum":-FLOAT_MAX,"maximum":FLOAT_MAX,"neutral":0}, "increased":{"minimum":-1,"maximum":FLOAT_MAX,"neutral":0}, "more":{"minimum":-1,"maximum":FLOAT_MAX,"neutral":0}}),
        currentValues=current, liveState=snapshot, lensTypes=enums["lensTypes"],
        referenceEnums={k:v for k,v in enums.items() if k not in ("properties", "tags", "ailments", "displayTypes", "lensTypes")},
        researchOnly=[
            dict(id="merchants_guild_management", label="Merchant's Guild yönetimi", availability="read_only", readCommand="factionread", documentation="research/factions-1.5.md"),
            dict(id="weaver_rank_amber_tree", label="Weaver rank / Amber / ağaç yazma", availability="researched_not_implemented", readCommand="factionread", documentation="research/weaver-1.5.md",
                 details="Rank/puanlar okunuyor; Amber cüzdanı ve rank/Amber/node/Woven yazma API'leri hazır değil. 13 rank puanı + 40 echo puanı = 53."),
            dict(id="permanent_profiles", label="Kalıcı mod profilleri", availability="ui_work_remaining", documentation="GEMINI.md", details="Mevcut native ayarlar profil olarak kaydedilmez; kullanıcı UI katmanında yapacak."),
        ], referenceFiles=["GEMINI.md","research/stat-map.md","research/findings.md","docs/stat-editor.md","docs/monster-density.md","docs/progression.md","docs/monolith.md","docs/cof.md","docs/loot-crafting.md","docs/ce-feature-additions.md","research/factions-1.5.md","research/weaver-1.5.md"],
        sources=dict(fieldTable=str(field_table), fieldTableSha256=hashlib.sha256(field_table.read_bytes()).hexdigest(), nativeAliases="native/core/player.cpp"))
    validate(result)
    plain = lambda s: re.sub(r"<[^>]+>", "", s)
    result["optionCatalogs"] = dict(
        campaignQuests=[q for q in snapshot["progressread"]["quests"] if q["eligible"]],
        waypoints=[w for w in snapshot["progressread"]["waypoints"] if not w["noWaypoint"]],
        timelines=snapshot["monolithread"]["timelines"],
        prophecyRewards=[dict(r, uiLabel=plain(r["name"])) for r in snapshot["cofread"]["rewards"]],
        lenses=[dict(l, uiLabel=plain(l["name"]), uiEffect=plain(l["effect"])) for l in snapshot["cofread"]["lenses"]],
        factions=snapshot["factionread"]["factions"])
    result["counts"] = dict(controls=len(result["controls"]), properties=len(enums["properties"]), statAliases=len(result["characterStats"]["aliases"]), sheetRows=len(rows),
        distinctSheetKeys=len({r["sharedKey"] for r in rows}), atTags=len(enums["tags"]), ailmentIds=len(enums["ailments"]),
        quests=len(snapshot["progressread"]["quests"]), eligibleCampaignQuests=sum(q["eligible"] for q in snapshot["progressread"]["quests"]),
        sceneMarkers=len(snapshot["progressread"]["waypoints"]), waypoints=len(result["optionCatalogs"]["waypoints"]),
        timelines=len(snapshot["monolithread"]["timelines"]), lenses=len(snapshot["cofread"]["lenses"]), prophecyRewards=len(snapshot["cofread"]["rewards"]))
    return result


def guide(catalog):
    """Keep the readable index synchronized with the machine catalog."""
    counts = catalog["counts"]
    life = {"session":"Oturum", "actor":"Yüklü aktör", "game_save":"Oyun kaydı", "view":"Görünüm", "read_only":"Okuma", "recovery":"Geri alma"}
    esc = lambda s: str(s).replace("|", "\\|").replace("\n", " ")
    lines = [
        "# EpochPact — UI için tek özellik ve değer kataloğu", "",
        "Ana veri dosyası: [ui/catalog.json](../ui/catalog.json). Bu rehber ve JSON,",
        "[tools/export_ui_catalog.py](../tools/export_ui_catalog.py) ile aynı metadata'dan üretilir.",
        "Native komutlar, Python API'leri, parametre sınırları, nötr başlangıç değerleri,",
        "kalıcılık, gerçek seçenek ID'leri ve kaynak dosyalar burada bir arada.", "",
        f"Üretim: `{catalog['generatedAt']}`; oyun okumalarının zamanı: `{catalog['snapshotCapturedAt']}` (Asia/Bangkok).",
        "`default` nötr/başlangıç değeridir; `liveState`/`currentValues` yalnız tarihli okumadır.",
        "JSON yüklemek hiçbir ayarı oyuna uygulamaz; kayıtlı mod profili oluşturmaz.", "",
        "## İçerik", "", "| Katalog | Adet |", "|---|---:|",
    ]
    for label, field in (("Panel kontrolü / işlem", "controls"), ("SP stat türü", "properties"), ("Hazır stat adı", "statAliases"),
                         ("Doğrulanmış C satırı", "sheetRows"), ("C satırlarının farklı temel full key'i", "distinctSheetKeys"),
                         ("AT tag adı", "atTags"), ("Ailment ID", "ailmentIds"), ("Kampanya tamamlama kapsamındaki görev", "eligibleCampaignQuests"),
                         ("Gerçek waypoint", "waypoints"), ("Monolith timeline", "timelines"), ("Lens", "lenses"), ("Prophecy ödül asset'i", "prophecyRewards")):
        lines.append(f"| {label} | {counts[field]} |")
    lines += ["", "## JSON alanları", "", "| Alan | UI kullanımı |", "|---|---|",
        "| `groups`, `controls` | Türkçe panel grupları, sabit kontrol ID'si, widget, komut şablonu, Python API, cevap biçimi, parametreler, reset ve kalıcılık. |",
        "| `characterStats.properties` | 134 SP adı ve gerçek ID. |",
        "| `characterStats.aliases` | 72 hazır isim; full key, hangi mode'a yazdığı, birim dönüşümü ve reset komutu. |",
        "| `characterStats.sheetRows` | 206 satır; full key, secondary modifier, paylaşılmış key, display/cap/derived metadata ve raw komutlar. |",
        "| `characterStats.tags`, `ailments`, `displayTypes` | AT bitleri, AilmentID ve oyun format kodları. |",
        "| `referenceEnums` | AbilityID, ConditionalDamageProperty, TrackerPropertyID, IdolAltarPropertyID; QuestType/QuestState/chapter ve farklı rarity enum'ları. |",
        "| `optionCatalogs` | Filtrelenmiş 85 kampanya görevi / 109 waypoint; 10 timeline; 123 ödül; 12 lens; faction/rank verileri. |",
        "| `liveState` | Ham ve tarihli session/progression/Monolith/CoF/faction okumaları. İşlemden önce yeniden oku. |",
        "| `currentValues` | `status` içinde bildirilen genel ayarların tarihli değerleri; nihai combat toplamları değildir. |",
        "| `researchOnly` | MG/Weaver yazma işlemleri ve kalıcı profiller için hazır olmayan kısımların durumu. |",
        "| `referenceFiles`, `sources` | Derin araştırma ve runtime dump kaynağı/hash'i. |", "",
        "## UI'nin izleyeceği kurallar", "",
        "1. `sessionread` ile geçişin bittiğini doğrula; değişiklikler offline karakterde yapılır.",
        "2. Kalıcı işlemlerin `save_id` değerini güncel `progressread`/ilgili modül okumasından al; örnek `0` kimliğini sabitleme.",
        "3. Native IPC tek kanaldır. İstekleri sıraya koy; aynı anda birden çok komut yazma.",
        "4. JSON cevaplı işlemlerde `ok` kontrol et, hata/backup bilgisini göster. Text cevaplı stat/genel komutları JSON sanarak parse etme.",
        "5. `actor` stat ayarlarını aktör/karakter/harita yenilenmesinde uzlaştır; `session` çarpanlarını yeniden başlatınca istenen profil ile uygula.",
        "6. `game_save` butonlarını profil yüklenince otomatik tekrar çalıştırma. Bunlar ilerleme, ödül veya bakiye değiştirir.",
        "7. Aynı `sharedKey`/`statBinding` için iki ayrı kalıcı katkı oluşturma. `speed`, `stat movespeed` ve raw Movespeed aynı mod kaydını kullanır.",
        "8. Katalogları/scene taramalarını ihtiyaç olduğunda yenile; her frame tekrar isteme.", "",
        "Login/karakter seçimindeki bağlantı okumaları ve `playoffline`, yüklü offline aktör koşulu istemez.",
        "Kontrolün `requirements` alanını kullan; tüm kontrolleri yalnız InGame durumunda açma.", "",
        "### C satırlarının durumu", "",
        ("Eşlemeler bu snapshot'taki canlı C ekranından okundu." if catalog["characterStats"]["sheetSource"]["rowIdsValidForCurrentPlayer"] else
         "206 eşleme son doğrulanmış C ekranı çıktısından alındı. Son okumada C sheet instance'ı mevcut değildi."),
        "`sheetSource.kind` ve `rowIdsValidForCurrentPlayer` kaynağı açıkça taşır.",
        "Önceki satırların cached yazıları canlı değer gibi verilmez.",
        "`setCommand`/`readCommand` full key ile `statraw` kullanır.",
        "C paneli normal kullanımda hazır olduğunda `sheetstats` ile yeni Row ID'leri alınabilir.",
        "Stored `rowIdAtCapture` değerlerini yeni oyuna körlemesine gönderme.", "",
        "`added` düz katkı, `increased` yüzde artış katkısı, `more` ek çarpan katkısıdır.",
        "Üçünde de nötr değer **0**. `more 0.5` ×1.5, `more -0.5` ×0.5 demektir;",
        "`increased` ve `more` alt sınırı −1. Nihai karakter statını doğrudan atamıyorsun.",
        "Armor mitigation, cap, quotient/inverse, attack rate ve koşullu/derived satırlar",
        "oyunun hesabını izler. Level/XP/isim ve level'dan türeyen minion power combat",
        "modifier editor'ün dışında. `tags` PlayerProperty/AbilityProperty için indeks olabilir;",
        "AT bitlerini bu indekslere OR'lama. Secondary modifier full key'leri JSON'da ayrı.", "",
        "### Birim örnekleri", "", "| UI isteği | Gönderilecek değer / komut |", "|---|---|",
        "| Tüm dirençlere +65 yüzde puan | `stat allres 0.65` |",
        "| Strength'e +80 katkı | `stat strength 80` |",
        "| Bow / melee attack speed +500% increased | `stat bowattackspeed 5` / `stat meleeattackspeed 5` |",
        "| Parry +50 yüzde puan | `stat parry 0.5` |",
        "| Damage reflected +1000% | `stat reflect 10` |",
        "| +25% increased / +50% more | `increased 0.25` / `more 0.5` |",
        "| CoF düşman çift drop %65 | `cofdouble enemy 65` (100'e bölünmez) |",
        "| CoF T7 x5 | `coft7mult 5` (katsayı, yüzde değildir) |", "",
        "Yalnız `fraction` birimli alias'larda UI yüzde değeri /100 yapılır.",
        "Diğer `raw_game_units` değerlerinin tümünü yüzde gibi dönüştürme.",
        "`displayTypes` format bilgisi girdi birimiyle aynı şey değildir. Reference enum",
        "ID'leri kendi türüne aittir; ItemRarity ve ItemCreationRarityGroup numaraları karıştırılmaz.", "",
    ]
    for group, group_label in GROUPS.items():
        lines += [f"## {group_label}", "", "| Kontrol ID / adı | Komut | Aralık / seçenek | Başlangıç | Kalıcılık |", "|---|---|---|---|---|"]
        selected = [item for item in catalog["controls"] if item["group"] == group]
        for item in selected:
            ranges = []
            for p in item["parameters"]:
                if p["name"] in ("save_id", "name", "backup"): continue
                if "choices" in p: detail = "/".join(map(str, p["choices"]))
                elif p.get("maximum") is not None: detail = f'{p.get("minimum", "—")}…{p["maximum"]}'
                else: detail = p.get("optionsSource", p["type"])
                if p.get("runtimeBoundsSource"): detail += " (runtime sınırı)"
                if p["type"] == "number_or_reset": detail += "/reset"
                if p["type"] == "integer_or_none": detail += "/none"
                ranges.append(p["name"]+": "+detail)
            default = item["default"]
            if default is None: default = "normal rank" if item["id"].startswith("cof_double_") else "—"
            cmd = f'`{esc(item["commandTemplate"])}`' if item["commandTemplate"] else "Python API"
            lines.append(f'| `{item["id"]}` — {esc(item["label"])} | {cmd} | {esc("; ".join(ranges) or "—")} | {default} | {life[item["lifetime"]]} |')
        lines.append("")
        for item in selected:
            entry = f'- **{item["label"]}:** {item["description"]}'
            if item["pythonApi"]: entry += f' API: `{item["pythonApi"]}`.'
            if item["resetCommand"]: entry += f' Reset: `{item["resetCommand"]}`.'
            if item.get("resetCommandSource"): entry += f' Reset kaynağı: `{item["resetCommandSource"]}`.'
            lines.append(entry)
        lines.append("")
    lines += ["## Seçenek listeleri ve kalıcılık", "",
        "- `optionCatalogs.waypoints` yalnız `noWaypoint=false` kayıtları içerir: 160 harita sahne işaretinden 109 gerçek waypoint.",
        "- 85 eligible kampanya kaydı (41 ana, 44 yan). 148 toplam quest asset'inin test/repeatable/endgame/Minilith kapsamı bu butona dahil değildir.",
        "- Monolith kontrolünde `editable` gerçek runtime koşuludur. Düzenleme EoT/MonolithHub/M_Rest'te; normal corruption 0–50, Empowered 100–65535. Stability üst sınırı seçili difficulty asset'indedir.",
        "- Prophecy asset'in sırası ID değildir; `available=true` seçeneklerini göster. Yuva rank'ları 1/3/6/9. Lens rank/purchased koşulu ve mevcut seçimleri güncel okumadan al; değişikliği preview ile kontrol et.",
        "- CoF rank/Reputation/lens paylaşımı kasa/cycle/solo kurallarını izler. Üyelik ve prophecy karakter kaydını izler; UI profili ile bu ilerleme kayıtlarını karıştırma.",
        "- CoF Exalted/T7 native alanları doğrudan roll katsayısıdır (rank12: 1.5/2). LP uygun native bonusu ölçekler; LP 0–4 ve Weaver's Will istisnaları oyunda kalır.",
        "- Weaver/MG için `factionread` hazır. Weaver rank/Amber/tree yazma, MG yönetimi ve kalıcı mod profili henüz hazır backend kontrolü değildir.", "",
        "## Hazır 72 stat adı", "", "Aynı full key'e bağlı alias'lar aynı katkıyı değiştirir.", "",
        "| İsim | SP | Tags | Mode | Girdi birimi |", "|---|---:|---:|---|---|"]
    for a in catalog["characterStats"]["aliases"]:
        lines.append(f'| `{a["name"]}` | {a["key"]["sp"]} {a["key"]["property"]} | {a["key"]["tags"]} | {a["mode"]} | {a["unit"]} |')
    lines += ["", "## 134 SP türü", "", "Her SP için tags/special/extra ile ayrı full key oluşturulabilir; tek isim farklı saldırı/minion/ailment bağlamlarını kapsar.", "",
              "| ID | SP | ID | SP | ID | SP |", "|---:|---|---:|---|---:|---|"]
    properties = catalog["characterStats"]["properties"]
    for start in range(0, len(properties), 3):
        cells = []
        for p in properties[start:start+3]: cells.extend([str(p["id"]), p["name"]])
        cells.extend([""] * (6-len(cells)))
        lines.append("| " + " | ".join(cells) + " |")
    lines += ["", "## UI bağlantısı", "", "Proje kökünden Python örneği (aşağıdaki çağrılar UI olayında çalıştırılır):", "", "```python",
        "import json", "from pathlib import Path", "from tools import cof_backend, monolith_backend, progression_backend, le_session", "",
        'catalog = json.loads(Path("ui/catalog.json").read_text(encoding="utf-8"))',
        "", "def on_complete_campaign_click():", '    save_id = progression_backend.read()["player"]["id"]',
        '    return progression_backend.apply("questscomplete", save_id, "raise")', "",
        "def on_unlock_waypoints_click():", '    save_id = progression_backend.read()["player"]["id"]',
        '    return progression_backend.apply("waypointsunlock", save_id)', "",
        "def on_reward_multiplier_change(value):", '    return cof_backend.reward_multiplier(value)', "",
        '# Text cevaplı kontrol örneği, yalnız UI olayında çağrılır:', "def on_density_x3_click():",
        '    return le_session.send("density 3", timeout=15)', "```", "",
        "Komut şablonlarına yalnız doğrulanmış parametre koy. `integer_or_none` için Python `None`,",
        "native metin komutunda `none`; çift drop reset için Python `None`, native `reset` kullan.",
        "Kazanç ve bakiyeyi aynı input'a bağlama: `cofreputation` EKLER, `coffavor` mutlak bakiye yazar.", "",
        "## Kataloğu yenileme", "", "```powershell", "py -3 tools/export_ui_catalog.py --refresh", "```", "",
        "Yalnız okumaları çalıştırır. Stats/görev/ödül/waypoint/faction değişikliği, oyun restart'ı veya C panelini açma yapmaz.",
        "Progression okuması kendi normal harita refresh işlemini tamamlayıp önceki açık/kapalı duruma döner.",
        "C yoksa son doğrulanmış `research/live/character-sheet-catalog.txt` metadata'sı kullanılır ve kaynak açıkça etiketlenir.",
        "Exporter runtime SP/alias listesi, tüm normal komutların kapsamı, Python API imzaları, full key'ler, ID tekrarı ve snapshot karakter eşleşmesini doğrular.", "",
        "## Ayrıntılı kaynaklar", ""]
    for path in catalog["referenceFiles"]: lines.append(f"- [{path}](../{path})")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--refresh", action="store_true", help="Read-only IPC snapshot; no stat/action writes, no UI opening.")
    source.add_argument("--snapshot", type=Path, help="Existing read-only snapshot JSON.")
    parser.add_argument("--fields", type=Path, default=le_session.GAME / "EpochPact/dump/fields.tsv")
    parser.add_argument("--sheet-fallback", type=Path, default=ROOT / "research/live/character-sheet-catalog.txt")
    parser.add_argument("--output", type=Path, default=ROOT / "ui/catalog.json")
    parser.add_argument("--guide-output", type=Path, default=ROOT / "docs/ui-catalog.md")
    args = parser.parse_args()
    snapshot = refresh() if args.refresh else json.loads(args.snapshot.read_text(encoding="utf-8-sig"))
    catalog = build(snapshot, args.fields, args.sheet_fallback)
    captured = datetime.now(timezone(timedelta(hours=7))) if args.refresh else datetime.fromtimestamp(args.snapshot.stat().st_mtime, timezone(timedelta(hours=7)))
    catalog["snapshotCapturedAt"] = captured.isoformat(timespec="seconds")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(catalog, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    args.guide_output.parent.mkdir(parents=True, exist_ok=True)
    args.guide_output.write_text(guide(catalog), encoding="utf-8")
    print(json.dumps(catalog["counts"], ensure_ascii=False, indent=2))
    print("written:", args.output)
    print("written:", args.guide_output)


if __name__ == "__main__":
    main()
