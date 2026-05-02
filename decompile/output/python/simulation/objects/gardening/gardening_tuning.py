# Decompiled with unpyc3
from __future__ import annotations
from objects.collection_manager_enums import ObjectCollectionRarity
from seasons.seasons_tuning import SeasonsTuning
from sims4.localization import TunableLocalizedString, TunableLocalizedStringFactory, LocalizationHelperTuning
from sims4.tuning.tunable import TunableList, TunableRange, TunableInterval, TunableMapping, TunableReference, TunableEnumEntry, TunableTuple, TunableVariant, TunablePercent, Tunable, TunableSet, TunablePackSafeReference
from tag import TunableTags, TunableTag
from ui.ui_dialog_notification import UiDialogNotification
import services
import sims4.resources
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from objects.definition import Definition
    from objects.game_object import GameObject

class GardeningTuning:
    INHERITED_STATE = TunableReference(description="""
        Controls the state value that will be inherited by offspring.
        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectState')
    SPONTANEOUS_GERMINATION_COMMODITY = TunableReference(manager=services.get_instance_manager(sims4.resources.Types.STATISTIC))
    SPONTANEOUS_GERMINATION_COMMODITY_VARIANCE = TunableRange(description="""
        Max variance to apply when the spawn commodity is reset.  This helps
        plants all not to sprout from seeds at the same time.
        """, tunable_type=int, default=10, minimum=0)
    SCALE_COMMODITY = TunableReference(manager=services.get_instance_manager(sims4.resources.Types.STATISTIC))
    SCALE_VARIANCE = TunableInterval(description="""
        Control how much the size of child fruit can vary from its father's
        size.
        """, tunable_type=float, default_lower=0.8, default_upper=1.2)
    EVOLUTION_STATE = TunableReference(description="""
        Object state which will represent the icon behind the main icon of 
        the gardening tooltip.  This should be tied to the evolution state
        of gardening objects.
        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectState')
    SHOOT_DESCRIPTION_STRING = TunableLocalizedString(description="""
        Text that will be given to a shoot description following ':' to its 
        fruit name.
        e.g. 'Shoot taken from: Apple'
        """)
    DISABLE_DETAILS_STATE_VALUES = TunableList(description="""
            List of object state values where the gardening details should not 
            be shown.  This is for cases like Wild plants where we dont want
            details that will not be used.
            """, tunable=TunableReference(description="""
                The state that will disable the plant additional information.
                """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue'))
    DISABLE_TOOLTIP_STATE_VALUES = TunableList(description="""
            List of object state values where the gardening object will disable 
            its tooltip.
            """, tunable=TunableReference(description="""
                The state that will disable the object tooltip.
                """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue'))
    DISABLE_EVOLUTION_IN_TOOLTIP_STATE_VALUES = TunableList(description="""
        List of object state values where the gardening object will disable 
        the evolution details in its tooltip when showing the gardening details.
        """, tunable=TunableReference(description="""
                The state that will disable the evolution details in the tooltip.
                """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue'))
    SPLICED_PLANT_NAME = TunableLocalizedStringFactory(description="""
        Localized name to be set when a plant is spliced. 
        """)
    SPLICED_STATE_VALUE = TunableReference(description="""
        The state that will mean this plant has been already spliced.  
        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue')
    PICKUP_STATE_MAPPING = TunableMapping(description="""
        Mapping that will set a state that should be set on the fruit when 
        its picked up, depending on a state fruit is currently in.
        """, key_type=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue'), value_type=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue'))
    GARDENING_SLOT = TunableReference(description="""
        Slot type used by the gardening system to create its fruit.
        """, manager=services.get_instance_manager(sims4.resources.Types.SLOT_TYPE))
    GERMINATE_FAILURE_NOTIFICATION = UiDialogNotification.TunableFactory(description="""
        Notification that will tell the player that the plant has failed to
        germinate.
        """)
    UNIDENTIFIED_STATE_VALUE = TunableReference(description="""
        The state value all unidentified plants will have.  Remember to add this
        as the default value for a state in the identifiable plants state
        component tuning.
        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue')
    SEASONAL_STATUS_STATE = TunablePackSafeReference(description="""
        A reference to the state that determines whether a plant is
        Dormant/Sheltered/In Season/Out of Season.
        
        The state value's display data is used in the UI tooltip for the plant.
        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectState')
    IN_SEASON_STATE_VALUE = TunablePackSafeReference(description="""
        A reference to the state value that marks a plant as being 'In Season'.
        
        This state value is used to determine which Seasons the plant is active in.
        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue')
    ALL_SEASONS_TEXT = TunableLocalizedString(description="""
        The seasons text to display if the plant is not tied to a specific season.
        """)
    ACTIVE_SEASONS_TEXT = TunableLocalizedStringFactory(description="""
        The text to display the plant's active seasons.
        e.g.:
        Seasons:
{0.String}
        """)
    FRUIT_STATES = TunableMapping(description="""
        A mapping that defines which states on plants support fruits, and the
        behavior when plants transition out of these states.
        """, key_type=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectState', pack_safe=True), value_type=TunableTuple(states=TunableList(description="""
                The list of states that supports fruit. If the object changes
                state (for the specified state track) and the new value is not
                in this list, the fruit is destroyed according to the specified
                rule.
                """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue', pack_safe=True), unique_entries=True), behavior=TunableVariant(description="""
                Define the fruit's behavior when plants exit a state that
                supports fruit.
                """, rot=TunablePercent(description="""
                    Define the chance that the fruit falls and rots, as opposed
                    to just being destroyed.
                    """, default=5), locked_args={'destroy': None}, default='destroy')))
    FRUIT_DECAY_COMMODITY = TunableReference(description="""
        The commodity that defines fruit decay (e.g. rotten/ripe).
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC))
    FRUIT_DECAY_COMMODITY_DROPPED_VALUE = Tunable(description="""
        Value to set the Fruit Decay Commodity on a harvestable that has
        been dropped from a plant during a seasonal transition.
        """, tunable_type=int, default=10)
    SPAWN_WEIGHTS = TunableMapping(description="""
        A fruit's chance to be spawned in a multi-fruit plant (e.g. via
        splicing/grafting) is determined by its rarity.
        
        The weight is meant to curb the chance of spawning rarer fruits growing
        on more common plants. It would never reduce the chance of the root
        stock from spawning on its original plant.
        
        e.g.
         A common Apple on a rare Pomegranate tree spawns at a 1:1 ratio.
         A rare Pomegranate on a common Apple tree spawns at a 1:5 ratio.
        """, key_type=TunableEnumEntry(tunable_type=ObjectCollectionRarity, default=ObjectCollectionRarity.COMMON), value_type=TunableRange(tunable_type=int, default=1, minimum=0))
    EXCLUSIVE_FRUITS = TunableSet(description="""
        A set of fruits, which, when added onto a plant, can restrict
        what other fruits the plant produces to this set of fruits. 
        This is done by adjusting spawn weight of non-exclusive fruits 
        on the plant to zero. 
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.OBJECT), pack_safe=True))
    PLANT_CONTAINER_OBJECT_TAGS = TunableTuple(description="""
        List of tags used to determine the pot object the plant is slotted in. Used when prohibiting spawn slots
        when the plant is slotted into these plant container objects.
        """, medium_pot_tag=TunableTag(description="""
            The object tag for the Medium size Planter Pots.
            """, filter_prefixes=('func',), pack_safe=True), vertical_garden_tag=TunableTag(description="""
            The object tag for the vertical garden wall object.
            """, filter_prefixes=('func',), pack_safe=True))
    PLANT_STATE_NAME_DECORATORS = TunableList(description="""
        This is a list of decorators to apply to the plant's name when its respective
        object state is enabled. The decorators are applied in the order they appear
        in this list.
        """, tunable=TunableTuple(required_state=TunableReference(description="""
                The object state that adds the decorator around the plant name. 
                """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue', pack_safe=True), name_decorator=TunableLocalizedStringFactory(description="""
                The text to decorate plant's name when state is active.
                e.g.:
                Blighted {0.String}
                """)))
    ENCHANTED_STATE = TunablePackSafeReference(description="""
        The object state that is used for the plant's State of Enchantment.
        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectState')
    ENCHANTED_STATE_VALUE_ON = TunablePackSafeReference(description="""
        The object state value for when the Enchantment State is On.
        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue')
    ENCHANTED_STATE_VALUE_OFF = TunablePackSafeReference(description="""
        The object state value for when the Enchantment State is Off.
        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue')
    ENCHANTED_STATE_VALUE_SUBSIDING = TunablePackSafeReference(description="""
        The object state value for when the Enchantment State is Subsiding or Wearing Off.
        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue')
    ALWAYS_GERMINATE_IF_NOT_SPAWNED_STATE = TunableReference(description="""
        If the specified state value is active on the gardening object, it will
        have a 100% germination chance for when it is placed in the world in
        any way other than through a spawner.
        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue')
    QUALITY_STATE_VALUE = TunableReference(description="""
        The quality state all gardening plants will have.  
        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectState')
    CROP_FRUIT_QUALITY_STATE = TunablePackSafeReference(description="""
        The quality state used to determine the quality of crop fruits.  
        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectState')

    @classmethod
    def is_spliced(cls, obj:'GameObject') -> 'bool':
        if obj.has_state(cls.SPLICED_STATE_VALUE.state) and obj.get_state(cls.SPLICED_STATE_VALUE.state) == cls.SPLICED_STATE_VALUE:
            return True
        return False

    @classmethod
    def is_unidentified(cls, obj:'GameObject') -> 'bool':
        if cls.UNIDENTIFIED_STATE_VALUE is not None and obj.has_state(cls.UNIDENTIFIED_STATE_VALUE.state) and obj.get_state(cls.UNIDENTIFIED_STATE_VALUE.state) == cls.UNIDENTIFIED_STATE_VALUE:
            return True
        return False

    @classmethod
    def is_enchanted(cls, obj:'GameObject') -> 'bool':
        if cls.ENCHANTED_STATE is not None and obj.has_state(cls.ENCHANTED_STATE):
            enchanted_state = obj.get_state(cls.ENCHANTED_STATE)
            if enchanted_state == cls.ENCHANTED_STATE_VALUE_ON or enchanted_state == cls.ENCHANTED_STATE_VALUE_SUBSIDING:
                return True
        return False

    @classmethod
    def get_active_seasons_text_from_plant(cls, plant_definition:'Definition') -> 'Optional[str]':
        season_component = plant_definition.cls._components.season_aware_component
        if season_component is not None:
            seasons = []
            season_tuned_values = season_component._tuned_values
            for (season_type, season_states) in season_tuned_values.seasonal_state_mapping.items():
                if any(s is GardeningTuning.IN_SEASON_STATE_VALUE for s in season_states):
                    season = SeasonsTuning.SEASON_TYPE_MAPPING[season_type]
                    seasons.append((season_type, season))
            if seasons:
                return GardeningTuning.ACTIVE_SEASONS_TEXT(LocalizationHelperTuning.get_comma_separated_list(*tuple(season.season_name for (_, season) in sorted(seasons))))

    @classmethod
    def is_slotted_in_vertical_garden(cls, obj:'GameObject') -> 'bool':
        if obj is None or obj.parent is None:
            return False
        obj_parent = obj.parent
        return obj_parent.has_tag(cls.PLANT_CONTAINER_OBJECT_TAGS.vertical_garden_tag)

    @classmethod
    def is_slotted_in_medium_pot(cls, obj:'GameObject') -> 'bool':
        if obj is None or obj.parent is None:
            return False
        obj_parent = obj.parent
        return obj_parent.has_tag(cls.PLANT_CONTAINER_OBJECT_TAGS.medium_pot_tag)

