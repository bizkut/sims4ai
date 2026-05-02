# Decompiled with unpyc3
import services
from objects.components.inventory_enums import InventoryType
from objects.components.state_references import TunableStateValueReference
from services import get_instance_manager
from sims4.localization import TunableLocalizedStringFactory, TunableLocalizedString
from sims4.tuning.tunable import TunableMapping, TunableReference, TunableTuple, Tunable, TunableRange, TunableEnumEntry
from sims4.utils import classproperty
from statistics.statistic import Statistic
import sims4

class CraftingTuning:
    STATIC_CRAFTING_COMMODITY = TunableReference(description="""
        The static commodity all interactions used in recipes must be tagged
        with.
        """, manager=services.get_instance_manager(sims4.resources.Types.STATIC_COMMODITY), class_restrictions=('StaticCommodity',))
    TURN_STATISTIC = TunableReference(description="""
        The statistic used to track turns during a crafting process. Value will
        be reset to 0 at the start of each phase.
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Statistic',))
    MAX_TURNS_FOR_AUTOSMOKE = TunableRange(description="""
        The maximum number of turns a phase should take during the autosmoke.
        """, tunable_type=int, default=2, minimum=2)
    PROGRESS_STATISTIC = TunableReference(description="""
        The statistic used to track crafting progress during a crafting process.
        Recipes using this are complete when the stat maxes out.
        """, manager=get_instance_manager(sims4.resources.Types.STATISTIC))
    PROGRESS_VIRTUAL_TURNS = Tunable(description="""
        When a phase is progress-based, this controlls how many turns it appears
        to have in the crafting quality UI.
        """, tunable_type=int, default=10)
    SERVINGS_STATISTIC = TunableReference(description="""
        The statistic to link to the servings.
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Statistic',))
    STATE_EFFECT_MAP = TunableMapping(description="""
        A mapping of states to effects that take place when advancing
        phases.
        """, key_type=TunableStateValueReference(description="""
            A state value. The Object of the interaction will be considered
            first. If the state is not present, the ActorSurface will be
            considered.
            """), value_type=TunableReference(description="""
            Actions to apply if the specified state is enabled when advancing
            phases.
            """, manager=get_instance_manager(sims4.resources.Types.ACTION)))
    INSUFFICIENT_FUNDS_TOOLTIP = TunableLocalizedStringFactory(description="""
        Grayed-out tooltip message when sim lacks sufficient funds.
        """, default=1906305656)
    INSUFFICIENT_BUCKS_TOOLTIP = TunableLocalizedStringFactory(description="""
        Grayed-out tooltip message when sim lacks sufficient bucks.
        """, default=1906305656)
    QUALITY_STATE = TunableReference(description="""
         The statistic used to track quality during a crafting process.
         """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='CommodityBasedObjectState')
    CONSUMABLE_STATE = TunableReference(description="""
         The statistic used to track consumed state during a crafting process.
         """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='CommodityBasedObjectState')
    FRESHNESS_STATE = TunableReference(description="""
         The object state used to track freshness.
         """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='CommodityBasedObjectState')
    SPOILED_STATE_VALUE = TunableStateValueReference(description="""
         The object state used to track freshness.
         """, class_restrictions='CommodityBasedObjectStateValue')
    SPOILED_STATE_VALUE = TunableStateValueReference(description="""
         The object state used to track freshness.
         """, class_restrictions='CommodityBasedObjectStateValue')
    SPOILED_STRING = TunableLocalizedString(description="""
         The spoiled object string.
         """)
    CONSUMABLE_EMPTY_STATE_VALUE = TunableStateValueReference(description="""
         The object state value for empty consumable. Empty consumable doesn't have hovertip.
         """, class_restrictions='CommodityBasedObjectStateValue')
    LOCK_FRESHNESS_STATE_VALUE = TunableStateValueReference(description="""
         Does this object have a lock freshness state value
         """)
    MASTERWORK_STATE = TunableReference(description="""
        The object state used to track if this is a masterwork or not.
        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectState')
    MASTERWORK_STATE_VALUE = TunableStateValueReference(description="""
        The masterwork state value, as opposed to the normal work state value.
        """)
    QUALITY_STATE_VALUE_MAP = TunableMapping(description="""
        The quality mapping to the UI numbers.
        """, key_type=TunableStateValueReference(description="""
            The quality state values.
            """), value_type=TunableTuple(state_star_number=Tunable(description="""
                The number of stars shows in UI.
                """, tunable_type=int, default=0), state_string=TunableLocalizedStringFactory(description="""
                The quality state string in Crafting Inspector.
                """)))
    CONSUMABLE_STATE_VALUE_MAP = TunableMapping(description="""
        The consumable state mapping to the UI numbers.
        """, key_type=TunableStateValueReference(description="""
            The consumable state values.
            """), value_type=TunableLocalizedString(description="""
            The consumable state string in consumable tooltip UI.
            """))
    DEFAULT_RESUME_AFFORDANCE = TunableReference(description="""
        The affordance that is run when choosing to resume a crafting process.
        """, manager=get_instance_manager(sims4.resources.Types.INTERACTION), class_restrictions=('CraftingResumeInteraction',))
    SHARED_FRIDGE_INVENTORY_TYPE = TunableEnumEntry(description="""
        Type of inventory used by the fridge objects.
        """, tunable_type=InventoryType, default=InventoryType.UNDEFINED)
    FOOD_POISONING_STATE = TunableReference(description="""
        The object state used to track food poisoning.
        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectState', pack_safe=True)
    FOOD_POISONING_STATE_VALUE = TunableStateValueReference(description="""
        The object state used when food is contaminated with food poisoning.
        """, pack_safe=True)
    COPY_STATE_VALUE = TunableStateValueReference(description="""
        The object state value used to mark something as a copy and not an 
        original.
        """, pack_safe=True)
    COPY_VALUE_MULTIPLIER = Tunable(description="""
        A modifier value to apply when determining the craftables value if the
        craftable has the COPY_STATE_VALUE set.
        """, tunable_type=float, default=1.0)
    SERVINGS_STATE = TunableReference(description="""
         The state where the different serving states are stored.
         """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='CommodityBasedObjectState')
    MARK_UP_STATE = TunableReference(description="""
         The state where the different markup value states are stored.
         """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectState')

    @classproperty
    def QUALITY_STATISTIC(cls):
        return cls.QUALITY_STATE.linked_stat

    @classproperty
    def CONSUME_STATISTIC(cls):
        return cls.CONSUMABLE_STATE.linked_stat

    @classmethod
    def get_quality_state_value(cls, stat_type, quality_stat_value):
        for (quality_state, value) in cls.QUALITY_STATE_VALUE_MAP.items():
            if quality_state.state is not None and quality_state.state.linked_stat is stat_type and quality_stat_value >= quality_state.range.lower_bound and quality_stat_value < quality_state.range.upper_bound:
                return value

