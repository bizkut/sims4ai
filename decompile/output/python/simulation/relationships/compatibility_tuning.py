# Decompiled with unpyc3
from sims4.localization import TunableLocalizedString
from sims4.tuning.tunable import TunableMapping, TunableEnumEntry, TunableInterval, TunableRange, TunableTuple, TunableResourceKey, TunableReference, TunableList
import enum
import services
import sims4

class CompatibilityLevel(enum.Int):
    AMAZING = 0
    GOOD = 1
    NEUTRAL = 2
    BAD = 3
    AWFUL = 4

class CompatibilityTuning:
    COMPATIBILITY_LEVEL_THRESHOLDS = TunableMapping(description="""
        A mapping of Compatibility levels to the Compatibility score interval.
        """, key_type=TunableEnumEntry(description="""
            The CompatibilityLevel enum.
            """, tunable_type=CompatibilityLevel, default=CompatibilityLevel.NEUTRAL), value_type=TunableInterval(description="""
            The score interval that this level corresponds to.
            """, tunable_type=int, default_lower=0, default_upper=1))
    COMPATIBILITY_SCORE_RANGE = TunableInterval(description="""
        The acceptable max/min bounds for a Compatibility score.
        """, tunable_type=int, default_lower=-100, default_upper=100)
    COMPATIBILITY_SCORE_DEFAULT = TunableRange(description="""
        The default score that all Compatibility scores start at.
        """, tunable_type=int, default=0)
    COMPATIBILITY_LEVEL_ICONS_MAP = TunableMapping(description="""
        A mapping of Compatibility levels to the icons used in the UI.
        """, key_type=TunableEnumEntry(description="""
            The CompatibilityLevel enum.
            """, tunable_type=CompatibilityLevel, default=CompatibilityLevel.NEUTRAL), value_type=TunableTuple(description="""
            A tuple of the icons and text that represent this CompatibilityLevel in the UI.
            """, icon=TunableResourceKey(description="""
                The larger of the two icons for this CompatibilityLevel.  This is used
                for the Relationship tooltip and Sim Profile panel.
                """, default=None, resource_types=sims4.resources.CompoundTypes.IMAGE, allow_none=True), small_icon=TunableResourceKey(description="""
                The smaller of the two icons for this CompatibilityLevel.  This is used 
                for the Sim portraits in the Relationship panel and Sim Picker.
                """, default=None, resource_types=sims4.resources.CompoundTypes.IMAGE, allow_none=True), level_name=TunableLocalizedString(description="""
                Name of this Compatibility level.
                """, allow_none=True), descriptive_text=TunableLocalizedString(description="""
                Descriptive text for this Compatibility level, used for various tooltips.
                """, allow_none=True)))
    COMPATIBILITY_LEVEL_LOOT_MAP = TunableMapping(description="""
        A mapping of Compatibility levels to loot that will be applied whenever there 
        is a level change.
        """, key_type=TunableEnumEntry(description="""
            The CompatibilityLevel enum.
            """, tunable_type=CompatibilityLevel, default=CompatibilityLevel.NEUTRAL), value_type=TunableReference(description="""
            The loot to applied to the Sim upon CompatibilityLevel update.
            """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))
    NPC_PREFERENCE_LOOT = TunableList(description="""
        Loots to apply to NPCs when setting up their Preferences.  This allows Preference  
        traits to be assigned randomly, but (ideally) weighted against the Sim's existing
        traits.
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions', 'RandomWeightedLoot'), pack_safe=True))
    NPC_PREFERENCE_COUNT_MAX = TunableRange(description="""
        The max number of Preference traits an NPC may be assigned.
        """, tunable_type=int, default=1, minimum=0)

