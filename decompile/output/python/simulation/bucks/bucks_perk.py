# Decompiled with unpyc3
from bucks.bucks_enums import BucksType
from buffs.tunable import TunableBuffReference
from event_testing.tests import TunableTestSetWithTooltip
from interactions.utils.tunable_icon import TunableIconFactory
from rewards.reward_tuning import TunableSpecificReward
from sims4.localization import TunableLocalizedStringFactory, TunableLocalizedString
from sims4.tuning.dynamic_enum import DynamicEnumLocked
from sims4.tuning.instances import TunedInstanceMetaclass
from sims4.tuning.tunable import TunableReference, TunableEnumEntry, Tunable, TunableList, TunableTuple, OptionalTunable, TunableRange, TunableMapping, TunableEnumFlags
from sims4.tuning.tunable_base import GroupNames, ExportModes
import enum
import services
import sims4
logger = sims4.log.Logger('Bucks', default_owner='tastle')

class BucksUIDisplayFlag(enum.IntFlags):
    LINK_TOP = 1
    ALIGN_LEFT = 2
    STEM_LEFT = 4
    STEM_RIGHT = 8

class BucksPerkTunables:
    PERK_UNLOCKED_TOOLTIP = TunableLocalizedStringFactory(description="""
        A tooltip that will be shown on Perks unlocked manually by the user.
        
        Expected Arguments: None.
        """)
    LINKED_PERK_UNLOCKED_TOOLTIP = TunableLocalizedStringFactory(description="""
        A tooltip that will be shown on Perks unlocked because another Perk's
        linked_perks list referenced them. Lets the user know why this Perk is
        no longer available for purchase even though they never explicitely
        bought it.
        
        Expected Arguments: {0.String} - The display name of the Perk that
        unlocked this one.
        """)

class BucksPerk(metaclass=TunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.BUCKS_PERK)):
    INSTANCE_TUNABLES = {'associated_bucks_type': TunableEnumEntry(description="""
            The type of Bucks required to unlock this Perk.
            """, tunable_type=BucksType, default=BucksType.INVALID, pack_safe=True, invalid_enums=(BucksType.INVALID,)), 'unlock_cost': Tunable(description="""
            How many Bucks of the specified type this Perk costs to unlock.
            """, tunable_type=int, default=100), 'rewards': TunableList(description="""
            A list of rewards to grant the household when this Perk is
            unlocked.
            """, tunable=TunableSpecificReward()), 'linked_perks': TunableList(description="""
            A list of Perks that will be unlocked along with this one if not
            already unlocked.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.BUCKS_PERK))), 'next_level_perk': TunableReference(description="""
            The next perk within this particular chain of perks. 
            If tunable is None, then it either does not belong to a chain
            or is the last in the chain.
            """, manager=services.get_instance_manager(sims4.resources.Types.BUCKS_PERK), allow_none=True), 'temporary_perk_information': OptionalTunable(TunableTuple(description="""
            Tunables associated with temporary Perks.
            """, duration=TunableRange(description="""
                The tunable number of Sim hours this Perk should last for, if
                temporary.
                """, tunable_type=int, default=1, minimum=1), unlocked_tooltip=OptionalTunable(TunableLocalizedStringFactory(description="""
                A tooltip that will be shown on this Perk when unlocked so the
                user knows when they will be able to buy it again. No expected
                arguments.
                """)))), 'display_name': TunableLocalizedStringFactory(description="""
            This Perk's display name. No expected arguments.
            """, tuning_group=GroupNames.UI), 'perk_description': TunableLocalizedStringFactory(description="""
            The description for this Perk. No expected arguments.
            """, tuning_group=GroupNames.UI), 'undiscovered_description': OptionalTunable(description="""
            When enabled will cause a different description to be displayed 
            if the Perk has never been acquired by the Sim.
            """, tunable=TunableLocalizedStringFactory(description="""
                The description for this perk when it has never been acquired
                by this Sim.
                """), tuning_group=GroupNames.UI), 'icon': TunableIconFactory(tuning_group=GroupNames.UI), 'ui_display_flags': TunableEnumFlags(description="""
            The display flags for this Perk in the Perks Panel UI.
            LINK_TOP: Display a line connecting this perk to the perk above it
            """, enum_type=BucksUIDisplayFlag, allow_no_flags=True, tuning_group=GroupNames.UI), 'required_unlocks': OptionalTunable(description="""
            A list of all of the bucks perks that must be unlocked for this one
            to be available for purchase.
            """, tunable=TunableList(description="""
                List of required perks for this perk to be available.
                """, tunable=TunableReference(description="""
                    Reference to a bucks perk that must be unlocked.
                    """, manager=services.get_instance_manager(sims4.resources.Types.BUCKS_PERK)))), 'lock_on_purchase': OptionalTunable(description="""
            A list of perks to lock when this perk is purchased.
            """, tunable=TunableList(description="""
                List of perks to lock when this perk is unlocked.
                """, tunable=TunableReference(description="""
                    Reference to a bucks perk that must be locked.
                    """, manager=services.get_instance_manager(sims4.resources.Types.BUCKS_PERK)))), 'buffs_to_award': TunableList(description="""
            A list of references to buffs to add to the owner of 
            bucks tracker this perk is unlocked in and optional reason for the
            buffs.
            """, tunable=TunableBuffReference(description="""
                A pair of Buff and Reason for the buff.
                """, pack_safe=True)), 'traits_to_award': TunableList(description="""
            A list of references to traits to add to the owner of 
            bucks tracker this perk is unlocked on. Traits will be
            removed when the perk is locked.
            """, tunable=TunableReference(description="""
                A reference to a trait to be awarded.
                """, pack_safe=True, manager=services.get_instance_manager(sims4.resources.Types.TRAIT))), 'conflicting_perks': TunableList(description="""
            A list of perks that this perk is mutually exclusive with.
            
            When a perk is mutually exclusive with another perk it means that
            the perk cannot be purchased if that perk has already been purchased.
            """, tunable=TunableReference(description="""
                A reference to a perk that this perk is mutually exclusive with.
                """, manager=services.get_instance_manager(sims4.resources.Types.BUCKS_PERK))), 'loots_on_unlock': TunableList(description="""
            A list of loots to award when this perk is Unlocked.
            """, tunable=TunableReference(description="""
                A loot to be applied.
                
                Actor is the Sim that the perk is being unlocked for.
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), pack_safe=True)), 'loots_on_lock': TunableList(description="""
            A list of loots to award when this perk is Locked.
            """, tunable=TunableReference(description="""
                A loot to be applied.
                
                Actor is the Sim that the Perk is being locked for.
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), pack_safe=True)), 'available_for_puchase_tests': TunableTestSetWithTooltip(description="""
            A set of tests that must pass in order for this perk to be
            available for purchase. 
            
            This is enforced on the UI side. If the tests returns False then
            we will mark the perk as locked and pass along a tooltip, the one
            from the failed test.
            
            For the tooltip the first token is the Sim attempting to unlock the
            perk. 
            """), 'progression_statistic': OptionalTunable(description="""
            If enabled, this ranked statistic tracks the progress towards
            unlocking this perk. This statistic should tune an AwardPerkLoot
            in its event data with the ability to award this perk.
            
            Use an AwardPerkLoot with the progress strategy to give progress 
            to obtaining the perk.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('RankedStatistic',)))}

    @classmethod
    def _verify_tuning_callback(cls):
        if cls.temporary_perk_information is not None and cls.linked_perks:
            logger.error("A Bucks Perk has been created that's both temporary and has linked Perks. This is not supported. {}", cls)

