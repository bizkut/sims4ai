# Decompiled with unpyc3
import event_testing.tests
import services
import sims4.resources
from bucks.bucks_enums import BucksType
from event_testing.test_events import TestEvent
from event_testing.test_variants import RegionTest
from sims4.tuning.dynamic_enum import DynamicEnumLocked
from sims4.tuning.tunable import TunableEnumEntry, TunablePackSafeReference, TunablePercent, TunableMapping, TunableRange, TunableVariant
from sims4.tuning.tunable_base import ExportModes

class LifestyleBrandTargetMarket(DynamicEnumLocked):
    INVALID = 0

class LifestyleBrandProduct(DynamicEnumLocked):
    INVALID = 0

class TrailblazerEffectAvailableTestVariant(TunableVariant):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, region=RegionTest.TunableFactory(locked_args={'tooltip': None}), default='region', **kwargs)

class TrailblazerEffectAvailableTestList(event_testing.tests.TestListLoadingMixin):
    DEFAULT_LIST = event_testing.tests.TestList()

    def __init__(self, description=None):
        super().__init__(description=description, tunable=TrailblazerEffectAvailableTestVariant())

class FameTunables:
    FAME_RANKED_STATISTIC = TunablePackSafeReference(description="""
        The ranked statistic that is to be used for tracking fame progress.
        
        This should not need to be tuned at all. If you think you need to tune
        this please speak with a GPE before doing so.
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('RankedStatistic',), export_modes=(ExportModes.ClientBinary,))
    FAME_PERKS_BUCKS_TYPE = TunableEnumEntry(description="""
        A reference to the bucks type used for Fame Perks.
        """, tunable_type=BucksType, default=BucksType.INVALID, pack_safe=True)
    FAME_MOMENT_EVENT = TunableEnumEntry(description="""
        The event to register for when waiting for a Fame Moment to occur.
        """, tunable_type=TestEvent, default=TestEvent.Invalid)
    CAREER_HOPPER_PERK = TunablePackSafeReference(description="""
        A reference to the Career Hopper perk. You shouldn't need to tune this.
        If you do please see your GPE partner.
        """, manager=services.get_instance_manager(sims4.resources.Types.BUCKS_PERK))
    TRAILBLAZER_PERK = TunablePackSafeReference(description="""
        A reference to the perk that is used to identify a Sim as being a 
        trailblazer when it is unlocked in that Sims bucks tracker.
        """, manager=services.get_instance_manager(sims4.resources.Types.BUCKS_PERK))
    TRAILBLAZER_EFFECT_AVAILABLE_TESTS = TrailblazerEffectAvailableTestList(description="""
        A set of tests, all of which must pass in order for the trailblazer perk to be able to activate.
        """)
    CHANCE_TO_WEAR_TRAILBLAZER_OUTFIT = TunablePercent(description="""
        a percentage chance for a sim in a situation without an overriding
        outfit will wear the same outfit as a trend setting sim.
        """, default=50)
    SHUNNED_REL_BIT = TunablePackSafeReference(description="""
        A reference to the relbit that identifies that a sim is being shunned &#xA;by another sim in the relationship panel.
        """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), export_modes=(ExportModes.ClientBinary,))
    LIFESTYLE_BRAND_PERK = TunablePackSafeReference(description="""
        A reference to the perk that is used to unlock the lifestyle brand 
        interactions.
        """, manager=services.get_instance_manager(sims4.resources.Types.BUCKS_PERK))
    END_FEUD_LOOT = TunablePackSafeReference(description="""
        The loot to apply in order to remove the feud and clean up all of the
        stuff that comes along with ending a feud.
        """, manager=services.get_instance_manager(sims4.resources.Types.ACTION))
    PARENT_FAME_AGE_UP_BONUS = TunableMapping(description="""
        This is a mapping of difference in Fame Rank Level between the Sim and
        the highest fame parent, and the amount of fame to award the Sim as a
        bonus.
        
        The calculation looks something like this:
        
        Sim A is aging up and is Fame Rank 1.
        Sim A's Father is Fame Rank 3.
        Sim A's mother is Fame Rank 4.
        
        The value we will use for the calculation is Sim A's Parent with the 
        most Fame minus Sim A's Fame. In this case this is Sim A's mom has the
        highest Rank Fame so we will use her value, 4. Subtracting 1 from 4 
        results in a difference of 3. 
        
        Using 3 as the lookup we find the amount of Fame the child gets just
        for their parent being famous and add that amount to their Fame.
        """, key_type=TunableRange(description="""
            The difference in Fame between the parent and child.
            """, tunable_type=int, minimum=0, maximum=5, default=1), value_type=TunableRange(description="""
            The amount of Fame to award the child.
            """, tunable_type=int, minimum=0, default=10))

