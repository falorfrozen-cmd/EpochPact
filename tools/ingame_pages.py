"""Page composition of the in-game interface. Mirrors renderPage() in ui/app.js: the same pages,
titles and setting panels in the same order. Sections the in-game interface does not draw yet
are kept as "pending" so their place and title stay visible.

tools/test_ingame_assets.py checks every setting panel here against the settingPanel(...)
calls in ui/app.js, so the two cannot drift apart unnoticed.
"""

# id, navigation label, symbol, hero title, hero subtitle: the `pages` table of app.js.
PAGES = [
    ("overview", "Overview", "◈", "Your timeline. Your rules.", "Shape your journey, your loot and your character."),
    ('whatsnew', "What's New", '✦', 'See what changed.', 'The newest version first, with its settings right here.'),
    ("game_setup", "Game setup", "⌁", "Connect your game.", "Choose Last Epoch.exe, install the player mod and launch offline."),
    ("general", "General settings", "⚙", "Your journey. Your rules.", "Experience, loot, enemies and everyday conveniences."),
    ("loot", "Loot & Pickup", "▣", "Keep what matters.", "Automatic collection, loot filters and crafting material pickup."),
    ("crafting", "Crafting", "⚒", "Make every craft count.", "Forge your selected item, preserve materials and customize crafting costs."),
    ("stats", "Character", "♜", "Refine your character.", "Find a stat and customize its bonus."),
    ("skills", "Skills & Trees", "✧", "Build beyond the branches.", "Skill experience, point budgets, tree connections and projectiles."),
    ("equipment", "Equipment", "⚔", "Equip your imagination.", "Offhand combinations, set bonuses, primordial items and level requirements."),
    ("wardrobe", "Wardrobe", "♛", "Dress the legend.", "Try every look on your character before you wear it."),
    ('hideout', 'Hideout', '♜', 'Make it yours.', 'A place of your own, with anything of the game in it.'),
    ("summons", "Summons", "♧", "Command your companions.", "Minion bonuses and temporary summon duration."),
    ("combat", "Combat", "⚔", "Read every fight.", "Damage meter and death recap."),
    ("display", "Display & Camera", "◉", "See Eterra your way.", "Camera pitch, zoom and temporary graphics overrides."),
    ("world", "World & Exploration", "⌖", "Explore without friction.", "Map visibility and nearby chest, shrine and portal interactions."),
    ("inventory", "Inventory", "▤", "Your workshop, anywhere.", "Extra pages, sorting and stash tabs from your loot filter."),
    ("atlas", "Unique Atlas", "✦", "Every relic has a story.", "Your collection, missing treasures and the next item to chase."),
    ("stash", "Stash Assistant", "▤", "Find the keeper.", "Compare your copies and mark what matters."),
    ("campaign", "Campaign", "⌘", "Begin a new chapter.", "Quests, their normal rewards and waypoints across the world."),
    ("monolith", "Monolith", "◇", "Reshape your destiny.", "Timelines, Normal / Empowered progression and Stability."),
    ("cof", "Circle of Fortune", "✧", "Forge your fortune.", "Favor, Reputation, prophecies, lenses and loot quality."),
    ("factions", "Factions", "♧", "The factions of Eterra.", "Circle of Fortune, Merchant’s Guild, Knights and Weaver."),
    ("settings", "Settings", "☷", "Make this workshop yours.", "Themes, saved profiles and recovery backups."),
]

# What's New, newest first: (version, what changed, setting cards shown right there, pages for the rest).
# A new release adds its row at the top, here and in app.js whatsNew. Only settings that apply at once.
WHATS_NEW = [
    ('v0.1.2-dev.72', "Custom Items: maximum roll quality now gives every Unique line its best value, also the lines where the game's best is the low end of the range (Advent of the Erased: 35% less damage over time taken, Hand of Judgement: -12 mana cost).", [], ['crafting']),
    ('v0.1.2-dev.71', "Crafting: change affix values (0-100%) as well as tiers. Custom Items and Spawn Items take up to twelve affixes. Woven Echo station uses now count for every echo station, the altar that shatters set items too. Bags go to your next inventory page when the page is full. Circle of Fortune: choose how many charges a prophecy spends. Works with the 29 November game update.", ['enchanteruses', 'cof_spend_charges'], ['crafting', 'general', 'inventory', 'cof']),
    ('v0.1.2-dev.70', "Skill points: bonus points from the skill point multiplier are no longer taken back after you restart the game. The multiplier you last set is remembered (Skills page).", ['build_skillpoints'], ['skills']),
    ('v0.1.2-dev.69', "Simplified Chinese: EpochPact in 简体中文, in the desktop app and the F6 window (Settings page). Hideout editor and settings texts that were still in English are now translated into Turkish, Russian and Chinese.", [], ['settings']),
    ('v0.1.2-dev.68', "Cannot die: you take damage as usual, but lethal damage cannot kill you (Combat page). The Hideout button under the minimap hides while your inventory or another game window is open, and can be turned off (Display page).", ['build_immortalplayer', 'map_hideoutbutton'], ['combat', 'display']),
    ('v0.1.2-dev.67', "Rogue look: Zerrick, a man's body and voice for your Rogue, chosen for each character in Wardrobe. Custom Items: a corrupted affix on a Unique template. Picked-up items no longer get equipped or go to other pages after you switch characters.", ['build_zerrickbody'], ['wardrobe', 'crafting', 'inventory']),
    ('v0.1.2-dev.66', "Your own hideout (alpha): anything of the game placed where you want it, an editor, ready designs, templates and its own minimap. Quad stash tabs: four times the items, chosen in the game's Configure Tab window, safe without EpochPact. Every idol page counts. Ailment stack cap and duration for your own ailments. Minions without acceleration.", ['inventory_idolsall', 'ailment_stacks', 'ailment_duration', 'build_minionsnap'], ['hideout', 'inventory', 'combat', 'summons']),
    ('v0.1.2-dev.55', 'A Boss Hall of its own with boss doors and Boss Rush, with Empowered and Harbinger. Quest echo skip, no blessing window. Eternity Cache anywhere, with one affix choice per Legendary Potential. New affixes on Exalted items, Legendary Potential of your Uniques, corrupted affixes in Custom Items. Inventory and idol pages, all idol slots open, shatter what the filter hides. Loot Lizard and Nemesis chance, more companions, a Combat page. Works on Last Epoch 1.5.4.', ['monolith_bossdoors', 'monolith_questskip', 'monolith_noblessing', 'inventory_pages', 'inventory_idolslots', 'loot_autoshatter', 'rage_lizards', 'rage_nemesis'], ['monolith', 'crafting', 'inventory', 'combat']),
    ('v0.1.2-dev.54', "Campaign at your current level. Omen idols' affixes in Spawn Items.", [], ['campaign', 'crafting']),
    ('v0.1.2-dev.53', 'T8 on any affix, affix tiers changed in place, character level, Spawn with chosen affixes.', [], ['crafting', 'campaign']),
    ('v0.1.2-dev.52', 'Custom Items keeps affixes the game would convert from being chosen.', [], ['crafting']),
    ('v0.1.2-dev.51', 'Class tags on affixes, gear above your level, crafting corrupted items.', ['build_anylevel'], ['crafting']),
    ('v0.1.2-dev.50', 'Wardrobe: a click wears the look and keeps it at once.', [], ['wardrobe']),
    ('v0.1.2-dev.49', 'The Wardrobe page, skills of your other masteries, always the most idol affixes.', ['build_masteryskills'], ['wardrobe', 'general']),
]
WEAVER_SETTINGS = ["weaverswill", "weaversdrop", "weaversupgrades"]
# app.js nameTagExamples: shown as written in the Loot filter window note
NAME_TAG_EXAMPLES = ["<color=#FF4040>red</color>", "<color=yellow>yellow</color>", "<b>bold</b>", "<i>italic</i>", "<u>underlined</u>"]


def general_ids(controls):
    """The General settings panel: app.js filters the catalog the same way."""
    return [c["id"] for c in controls if c["group"] == "general" and c["widget"] in ("number", "toggle")
            and not c["id"].startswith(("loot_", "craft_", "map_")) and c["id"] not in WEAVER_SETTINGS]


def graphics_ids(controls):
    return [c["id"] for c in controls if c["group"] == "display" and c["id"].startswith("qol_")]


def native(kind, **fields):
    """A section the window draws natively (ingame_sections.cpp): "controls" lists the catalog
    controls it shows, so their labels, descriptions and commands are in ui.json."""
    return {"kind": "native", "native": kind, **fields}


def settings(title, ids, text=None, note=None, overrides=None, head=None, facts=None, note_tail=None, tail=None, tail_controls=None, tab=None, look=None,
             details=None):
    """A settingPanel: heading (its badge, or head="refresh": a Refresh button as the Weaver's Will
    panel has), optional muted paragraph, the cards, optional note below. tail: a native part inside
    the panel after the cards (ingame_sections.cpp RegisterTail); tail_controls are the controls it shows.
    tab: the page's tab it belongs to; look "craft": the Crafting content's cards (no icon, no
    description min-height, a lone card spans the grid); details: the panel inside a <details>
    {"summary", "key"}."""
    section = {"kind": "settings", "title": title, "controls": ids}
    if tab:
        section["tab"] = tab
    if look:
        section["look"] = look
    if details:
        section["details"] = details
    if text:
        section["text"] = text
    if note:
        section["note"] = note
    if overrides:
        section["overrides"] = overrides
    if head:
        section["head"] = head
    if facts:
        section["facts"] = facts          # a live note under the text (app.js rageFacts)
    if note_tail:
        section["noteTail"] = note_tail   # shown after the translated note, as written
    if tail:
        section["tail"] = tail
        section["tailControls"] = tail_controls or []
    return section


WEAVER_TEXT = ("Weaver's Will Uniques: how much Weaver's Will they roll, how often they drop and how their upgrades go. "
               "When a kill near you upgrades an equipped Weaver's Will item, the game adds a new affix or raises one by a tier; "
               "choose below which affixes it should prefer. Minimum Weaver's Will for auto pickup is under Loot & Pickup → Quality rules.")
RAGE_TEXT = ("These change only the values the game loaded, while you play offline; nothing is saved to your character. "
             "1 (or the game's own) puts the game's values back.")
EFFECTS_NOTE = ("Uses live game icons and descriptions. Effects with no readable timer show —. The panels let clicks pass through "
                "and only show effects exposed by the game's native UI.")
GRAPHICS_NOTE = ("Graphics overrides last for this character session. Turning them off restores the previous renderer values. "
                 "Your saved graphics preferences are kept.")
MONOLITH_NOTE = "Apply before entering the next Echo; restarting the game resets these session settings."


# Crafting (app.js renderCrafting): three tabs; Apply changes belongs to Forge Settings.
PAGE_EXTRA = {"crafting": {"tab": "forge", "draftTab": "forge", "hero": "compact"}, "hideout": {"tab": "templates", "hero": "compact"}}
CRAFT_OVERRIDES = {
    "craft_shards": {"label": "Keep affix shards", "description": "Keep the shard used for a craft. You need at least one to begin."},
    "craft_runes": {"label": "Keep runes", "description": "Keep the rune used for a craft. You need at least one to begin."},
    "craft_glyphs": {"label": "Keep glyphs", "description": "Keep the glyph used for a craft. You need at least one to begin."},
    "craft_fp": {"label": "Forging Potential cost", "description": "0 = no FP cost · 0.5 = half cost · 1 = normal cost. Does not add FP to an item."},
    "craft_level": {"label": "Ignore affix crafting level",
                    "description": "Skip the selected affix upgrade’s level check. Equipment level requirements stay unchanged."},
}


AILMENT_TEXT = ("These change the ailments you and your minions apply, while you play offline; nothing is saved to your character. "
               "Enemies' ailments, also those on you, keep the game's own values.")
DEATH_TEXT = ("When your character dies, the hits of the 10 seconds before it are kept: who hit, with which skill or ailment, the damage by type and the "
              "health left after each hit, with the buffs and debuffs you had. Kept until the game closes; the damage window shows it under ☠.")


AUTOSORT_TEXT = ("Sorting uses the game's own Sort: your inventory each time it opens, a stash tab each time it is shown. "
                 "These choices are remembered by EpochPact.")


def pending(title):
    return {"kind": "pending", "title": title}


def sections(page, controls, counts):
    """The sections of one page, in app.js order."""
    if page == "overview":
        player = [c for c in controls if c["id"] not in DEVELOPER_CONTROLS]
        return [
            {"kind": "summary", "items": [[str(len(player)), "Available tools"], [str(counts["sheetRows"]), "Character bonuses"],
                                          [str(counts["timelines"]), "Monolith timelines"], [str(counts["statAliases"]), "Common stats"]]},
        ]
    if page == "whatsnew":
        out = []
        for version, text, ids, links in WHATS_NEW:
            out.append(settings(version, ids, text=text, head=None if ids else "none"))
            out.append({"kind": "links", "title": "Where to find it", "pages": links})
        return out
    if page == "general":
        return [settings("General game settings", general_ids(controls)),
                settings("Weaver's Will", WEAVER_SETTINGS, text=WEAVER_TEXT, head="refresh", tail="weaver_affixes",
                         tail_controls=["weaver_affixes"])]
    if page == "stats":
        return [native("stats_filters", controls=["stat_reset", "sheet_row", "stat_alias", "raw_stat"], group="stats"),
                native("stats_results", group="stats")]
    if page in ("atlas", "stash"):
        options = {"mode": page, "group": "collection-" + page}
        result = [native("collection_head", controls=["atlas_read" if page == "atlas" else "stash_read"], **options),
                  native("collection_results", **options), native("collection_comparison", **options)]
        if page == "stash":
            result.append(native("stash_search_help"))
        return result
    if page == "loot":
        return [settings("Automatic collection", ["autopickup", "pickup_radius", "pickup_interval"]),
                settings("Pick up from afar", ["remotepickup"]),
                settings("Stash tabs on pickup", ["stashpickup"]),
                settings("Hidden items", ["loot_autoshatter", "loot_shatterquiet"]),
                native("recent_pickups", controls=["loot_log", "loot_log_clear"]), native("collect_now", controls=["pickup_now"]),
                settings("Quality rules", ["loot_lp", "loot_ww", "loot_t7", "loot_filter"]),
                native("filter_files"),
                settings("Loot filter window", ["tier_filter_colors", "tier_name_colors"], note="Rule name examples",
                         note_tail=": " + "   ".join(NAME_TAG_EXAMPLES)),
                native("pickup_selections", controls=["loot_mode", "loot_category", "loot_affixes"]),
                native("pickup_rules", controls=["loot_reset"])]
    if page == "display":
        return [settings("Buffs & debuffs in game", ["effects_enabled", "effects_player", "effects_target", "effects_descriptions", "effects_scale", "effects_rows"],
                         note=EFFECTS_NOTE),
                settings("Camera", ["build_zoom", "build_cameraangle"]),
                settings("Minimap", ["map_minimapsize", "map_minimapzoom", "map_minimapopacity", "map_hideoutbutton"]),
                settings("Item tiers", ["tier_icons", "tier_tooltips", "tier_lines", "tier_special", "tier_rules", "tier_rule_position", "tier_rule_parts"]),
                native("tier_colours", controls=["tier_color", "tier_rule_color"]),
                native("interface_font", controls=["font_family", "font_read"]),
                settings("Text size and letter case", ["font_scale", "font_case"]),
                settings("Graphics effects", graphics_ids(controls), note=GRAPHICS_NOTE)]
    if page == "world":
        return [settings("Map visibility", ["map_reveal"]),
                settings("Nearby interactions", ["qol_chests", "qol_shrines", "qol_portals", "qol_arearadius", "qol_areashape", "qol_areashow"]),
                native("area_colour", controls=["qol_areacolor"]),
                settings("Rage of Morditas (Season 5)", ["rage_spawn", "rage_hunttime", "rage_charges", "rage_buffs", "rage_blood"], text=RAGE_TEXT,
                         facts="rage"),
                settings("Rare encounters", ["rage_lizards", "rage_nemesis"])]
    if page == "skills":
        return [native("cached_summary", read="buildread"), native("skill_budgets"),
                settings("Experience and skill points", ["build_skillxp", "build_skillpoints", "build_passivepoints"]),
                settings("Weaver points", ["build_weaverpoints", "build_weaverflat"]),
                settings("Tree connections", ["build_skillnodes", "build_passivenodes", "build_weavernodes"]),
                settings("Mastery skills", ["build_masteryskills"]),
                settings("Projectiles", ["build_projectiles", "build_projectileflat"]),
                native("free_respec", controls=["respec_skills", "respec_passives", "respec_weaver"])]
    if page == "equipment":
        return [native("cached_summary", read="buildread"), settings("Equipment rules", ["build_offhand", "build_fullsets", "build_primordials", "build_anylevel"])]
    if page == "wardrobe":
        return [settings("Rogue look", ["build_zerrickbody"]),
                native("wardrobe", controls=["transmog_read", "transmog_set"])]
    if page == "summons":
        return [native("summon_allies", controls=["summons_read"]),
                settings("Summon lifetime", ["build_summonduration"]),
                settings("Minion counts", ["build_minionextra", "build_totemextra", "build_ballistaextra", "build_forgedextra", "build_companionextra", "build_immortalminions", "build_minionsnap"]),
                native("minion_bonuses", controls=["stat_alias"])]
    if page == "hideout":
        return [native("hideout_main", read="hideoutread"), native("hideout_tabs"), native("hideout_templates", read="hideoutread",tab="templates"), native("hideout_ground", read="hideoutread",tab="ground"), native("hideout_add",tab="library"), native("hideout_results",tab="library"), native("hideout_items", read="hideoutread",tab="placed")]
    if page == "combat":
        return [native("damage_meter", controls=["damage_session", "damage_session_read"]),
                settings("Survival", ["build_immortalplayer"]),
                settings("Ailments", ["ailment_stacks", "ailment_duration"], text=AILMENT_TEXT),
                settings("Death recap", ["death_recap"], text=DEATH_TEXT, head="tail", tail="death_recap",
                         tail_controls=["death_recap_read", "death_recap_clear"])]
    if page == "monolith":
        return [native("cached_summary", read="monolithread"),
                settings("Echo modifiers", ["stability_multiplier", "monolith_questskip", "monolith_bossdoors", "monolith_noblessing"], note=MONOLITH_NOTE),
                settings("Boss blessing rewards", ["build_blessingoptions", "build_blessingrolls"]),
                native("monolith_management", controls=["monolith_read", "monolith_unlock", "monolith_select", "corruption", "stability"]),
                native("echo_head", group="navigator", controls=["echo_read"]),
                native("echo_results", group="navigator", controls=["echo_focus"])]
    if page == "campaign":
        return [native("cached_summary", read="progressread"),
                native("campaign", controls=["campaign_complete", "waypoints_unlock", "character_level"]), native("mastery", controls=["mastery_choose"])]
    if page == "inventory":
        return [native("inventory_shortcuts", controls=["inventory_read", "inventory_pagesstash"]),
                native("inventory_quad", read="quadread"),
                settings("Extra pages", ["inventory_pages", "inventory_idolsall", "inventory_idolslots"], head="none"),
                settings("Automatic sorting and Sell all", ["inventory_autosort", "inventory_autosortall", "inventory_sellkeep"], text=AUTOSORT_TEXT,
                         head="none", tail="sort_tabs", tail_controls=["inventory_tools_read", "inventory_sorttab", "stash_rules_read"]),
                native("stash_rules", controls=["stash_rules_read", "stash_rule_assign", "stash_rules_sort"])]
    if page == "cof":
        return [native("cached_summary", read="cofread"),
                native("cof_main", controls=["cof_read", "cof_join", "cof_rank", "cof_favor", "cof_reputation_grant", "cof_lenses_unlock"]),
                native("cof_prophecies", controls=["cofprophecy", "cofpreview", "cof_charges"]),
                settings("Gain, drop and quality multipliers", [c["id"] for c in controls if c["group"] == "cof" and c["lifetime"] == "session"])]
    if page == "factions":
        return [native("factions")]
    if page == "crafting":
        forge = {"tab": "forge", "look": "craft"}
        ws = {"tab": "custom", "group": "workshop"}
        over = lambda *ids: {i: CRAFT_OVERRIDES[i] for i in ids}  # noqa: E731
        return [native("craft_tabs"),
                native("craft_note", tab="forge"),
                settings("Affix upgrade limit", ["craft_t7"], **forge),
                settings("Corrupted items", ["craft_corrupted"], **forge),
                settings("Exalted items", ["craft_exalted"], **forge),
                settings("Preserve materials", ["craft_shards", "craft_runes", "craft_glyphs"], overrides=over("craft_shards", "craft_runes", "craft_glyphs"), **forge),
                settings("Forging Potential cost", ["craft_fp"], overrides=over("craft_fp"), **forge),
                native("glyph_chances", tab="forge", controls=["craft_hope", "craft_despair"]),
                settings("Level requirement", ["craft_level"], overrides=over("craft_level"), tail="craft_forge", tail_controls=["craft_read", "craft_forge"],
                         details={"summary": "Advanced forge options", "key": "advanced"}, **forge),
                native("craft_defaults", tab="forge", controls=["craft_reset"]),
                native("craft_materials", tab="materials", controls=["craft_materials_read", "craft_materials"]),
                # Custom Items (customWorkshop): one panel, built in parts
                native("ws_head", controls=["craft_custom_catalog"], **ws), native("ws_item", **ws), native("ws_template", **ws),
                native("ws_affix_head", **ws), native("ws_affix_list", **ws), native("ws_affix_rows", **ws),
                native("ws_extra_head", **ws), native("ws_mod_list", **ws), native("ws_mod_rows", **ws),
                native("ws_review", controls=["craft_custom"], **ws),
                native("ws_tiers", tab="custom", group="tiers", controls=["craft_tiers"]),
                native("ws_lp", tab="custom", group="lp", controls=["item_lp_read", "item_lp"]),
                # Spawn Items: one panel in three sections (typing builds only the results again)
                native("spawn_head", tab="spawn", group="spawn", controls=["spawn_list"]),
                native("spawn_list", tab="spawn", group="spawn"),
                native("spawn_affix_head", tab="spawn", group="spawn"), native("spawn_affix_list", tab="spawn", group="spawn"),
                native("spawn_options", tab="spawn", group="spawn", controls=["spawn_item", "spawn_custom"])]
    if page == "settings":
        return [native("settings_language"), native("settings_profiles"), native("settings_version"),
                native("settings_report"), native("settings_recovery"), native("settings_navigation"),
                native("settings_text_size"), native("settings_hidden")]
    if page == "game_setup":
        return [native("setup_status")]
    raise ValueError(f"Page has no in-game composition: {page}")


DEVELOPER_CONTROLS = {"density_read", "map_read", "pickup_radius_read", "tier_read", "map_settings_read", "font_read", "sheet_catalog",
                      "sheet_open", "resistance_labels", "session_read", "status", "player_read", "characters", "play_offline", "load_character",
                      "stat_restore"}
