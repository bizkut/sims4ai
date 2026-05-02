# Decompiled with unpyc3
from event_testing.tests import TunableTestSet
from objects.components.state_references import TunableStateValueReference, TunableStateTypeReference
from sims.outfits.outfit_enums import OutfitCategory
from sims4.tuning.tunable import TunableReference, TunableEnumWithFilter, TunableTuple, TunablePercent, TunableSimMinute, TunableList, TunableSet, TunableEnumEntry, TunableMapping, TunablePackSafeReference
from tag import TunableTags, Tag
import services
import sims4.log
logger = sims4.log.Logger('Laundry', default_owner='mkartika')

class LaundryTuning:
    GENERATE_CLOTHING_PILE = TunableTuple(description="""
        The tunable to generate clothing pile on the lot. This will be called
        when we find laundry hero objects on the lot and there is no hamper
        available.
        """, loot_to_apply=TunableReference(description="""
            Loot to apply for generating clothing pile.
            """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True), naked_outfit_category=TunableSet(description="""
            Set of outfits categories which is considered naked.
            When Sim switches FROM these outfits, it won't generate the pile.
            When Sim switches TO these outfits, it won't apply laundry reward
            or punishment.
            """, tunable=TunableEnumEntry(tunable_type=OutfitCategory, default=OutfitCategory.EVERYDAY, invalid_enums=(OutfitCategory.CURRENT_OUTFIT,))), no_pile_outfit_category=TunableSet(description="""
            Set of outfits categories which will never generate the pile.
            When Sim switches FROM or TO these outfits, it won't generate the
            pile.
            
            Laundry reward or punishment will still be applied to the Sim when 
            switching FROM or TO these outfits.
            """, tunable=TunableEnumEntry(tunable_type=OutfitCategory, default=OutfitCategory.EVERYDAY, invalid_enums=(OutfitCategory.CURRENT_OUTFIT,))), no_pile_interaction_tag=TunableEnumWithFilter(description="""
            If interaction does spin clothing change and has this tag, it will
            generate no clothing pile.
            """, tunable_type=Tag, default=Tag.INVALID, filter_prefixes=('interaction',)))
    HAMPER_OBJECT_TAGS = TunableTags(description="""
        Tags that considered hamper objects.
        """, filter_prefixes=('func',))
    LAUNDRY_HERO_OBJECT_TAGS = TunableTags(description="""
        Tags of laundry hero objects. Placing any of these objects on the lot
        will cause the service to generate clothing pile for each Sims on the
        household after spin clothing change.
        """, filter_prefixes=('func',))
    NOT_DOING_LAUNDRY_PUNISHMENT = TunableTuple(description="""
        If no Sim in the household unload completed laundry in specific
        amount of time, the negative loot will be applied to Sim household 
        on spin clothing change to engage them doing laundry.
        """, timeout=TunableSimMinute(description="""
            The amount of time in Sim minutes, since the last time they're 
            finishing laundry, before applying the loot.
            """, default=2880, minimum=1), loot_to_apply=TunableReference(description="""
            Loot defined here will be applied to the Sim in the household
            on spin clothing change if they are not doing laundry for 
            a while.
            """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))
    PUT_AWAY_FINISHED_LAUNDRY = TunableTuple(description="""
        The tunable to update laundry service on Put Away finished laundry
        interaction.
        """, interaction_tag=TunableEnumWithFilter(description="""
            Tag that represent the put away finished laundry interaction which 
            will update Laundry Service data.
            """, tunable_type=Tag, default=Tag.INVALID, filter_prefixes=('interaction',)), laundry_condition_states=TunableTuple(description="""
            This is the state type of completed laundry object condition 
            which will aggregate the data to the laundry service.
            """, condition_states=TunableList(description="""
                A list of state types to be stored on laundry service.
                """, tunable=TunableStateTypeReference(pack_safe=True), unique_entries=True), excluded_states=TunableList(description="""
                A list of state values of Condition States which will not 
                be added to the laundry service.
                """, tunable=TunableStateValueReference(pack_safe=True), unique_entries=True)), laundry_condition_timeout=TunableSimMinute(description="""
            The amount of time in Sim minutes that the individual laundry
            finished conditions will be kept in the laundry conditions 
            aggregate data.
            """, default=1440, minimum=0), conditions_and_rewards_map=TunableMapping(description="""
            Mapping of laundry conditions and loot rewards.
            """, key_type=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), pack_safe=True), value_type=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)))
    PUT_CLOTHING_PILE_ON_HAMPER = TunableTuple(description="""
        The Tunable to directly put generated clothing pile in the hamper.
        """, chance=TunablePercent(description="""
            The chance that a clothing pile will be put directly in the hamper. 
            Tune the value in case putting clothing pile in hamper every 
            spin-outfit-change feeling excessive.
            """, default=100), clothing_pile=TunableTuple(description="""
            Clothing pile object that will be created and put into the hamper 
            automatically. 
            
            You won't see the object on the lot since it will go directly to 
            the hamper. We create it because we need to transfer all of the 
            commodities data and average the values into the hamper precisely.
            """, definition=TunablePackSafeReference(description="""
                Reference to clothing pile object definition.
                """, manager=services.definition_manager()), initial_states=TunableList(description="""
                A list of states to apply to the clothing pile as soon as it 
                is created.
                """, tunable=TunableTuple(description="""
                    The state to apply and optional to decide if the state 
                    should be applied.
                    """, state=TunableStateValueReference(pack_safe=True), tests=TunableTestSet()))), full_hamper_state=TunableStateValueReference(description="""
            The state of full hamper which make the hamper is unavailable to 
            add new clothing pile in it.
            """, pack_safe=True), loots_to_apply=TunableList(description="""
            Loots to apply to the hamper when clothing pile is being put.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), tests=TunableTestSet(description="""
            The test to run on the Sim that must pass in order for putting
            clothing pile automatically to the hamper. These tests will only 
            be run when we have available hamper on the lot.
            """))

