# Decompiled with unpyc3
from interactions import ParticipantType
from sims4.resources import Types
from sims4.tuning.tunable import TunablePackSafeResourceKey, TunablePackSafeReference, TunableRange, TunableTuple, TunableList, TunableThreshold, TunableReference
from sims4.tuning.tunable_base import ExportModes
from statistics.skill_tests import SkillRangeTest, SkillThreshold
import enum
import services
import sims4
logger = sims4.log.Logger('VetClinicTuning', default_owner='jdimailig')

class VetEmployeeOutfitType(enum.Int, export=False):
    MALE_EMPLOYEE = 0
    FEMALE_EMPLOYEE = 1

def verify_value_of_service(instance_class, tunable_name, source, value, **kwargs):
    if value:
        previous_threshold_value = None
        for item in reversed(value):
            if previous_threshold_value is not None and item.markup_threshold.value > previous_threshold_value:
                logger.error('Thresholds should be ordered from less to greater thresholds {}', value)
            previous_threshold_value = item.markup_threshold.value

def verify_difficulty_bonuses(instance_class, tunable_name, source, value, **kwargs):
    if value:
        previous_threshold_value = None
        for item in reversed(value):
            if previous_threshold_value is not None and item.threshold.value > previous_threshold_value:
                logger.error('Thresholds should be ordered from less to greater thresholds {}', value)
            previous_threshold_value = item.threshold.value

def set_vet_skill_on_threshold_test(instance_class, tunable_name, source, value):
    value.skill = VetClinicTuning.VET_SKILL

class VetClinicTuning:
    UNIFORM_EMPLOYEE_MALE = TunablePackSafeResourceKey(description="""
        The SimInfo file to use to edit male employee uniforms.
        """, default=None, resource_types=(sims4.resources.Types.SIMINFO,), export_modes=ExportModes.All)
    UNIFORM_EMPLOYEE_FEMALE = TunablePackSafeResourceKey(description="""
        The SimInfo file to use to edit female employee uniforms.
        """, default=None, resource_types=(sims4.resources.Types.SIMINFO,), export_modes=ExportModes.All)
    VET_CLINIC_VENUE = TunablePackSafeReference(description="""
        This is a tunable reference to the type of this Venue.
        """, manager=services.get_instance_manager(sims4.resources.Types.VENUE))
    DEFAULT_PROFIT_PER_TREATMENT_FOR_OFF_LOT_SIMULATION = TunableRange(description="""
        This is used as the default profit for a treatment for off-lot simulation.
        Once enough actual treatments have been performed, this value becomes 
        irrelevant and the MAX_COUNT_FOR_OFF_LOT_PROFIT_PER_TREATMENT tunable comes into use. 
        """, tunable_type=int, default=20, minimum=1)
    MAX_COUNT_FOR_OFF_LOT_PROFIT_PER_TREATMENT = TunableRange(description="""
        The number of treatments to keep a running average of for the profit
        per treatment calculations during off lot simulations.
        """, tunable_type=int, default=10, minimum=2)
    VET_SKILL = TunablePackSafeReference(description="""
        The vet skill for reference in code.  This can resolve to None
        if the pack providing the skill is not installed, so beware.
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Skill',))
    VALUE_OF_SERVICE_AWARDS = TunableList(description="""
        A threshold matrix that maps buffs to level of markup and vet skill.

        Order is important.  The list is processed in reverse order.
        The first threshold that passes returns the amount associated with it.
        Because of this, optimal order is thresholds is ordered from lesser 
        to greater threshold values.
        """, tunable=TunableTuple(description="""
            A pair of markup threshold and skill threshold-to-buff list.
            """, markup_threshold=TunableThreshold(description='The threshold at which this item will match.'), skill_to_buffs=TunableList(description="""
                Mapping of skill threshold to the value of service that is applied.
                
                Order is important.  The list is processed in reverse order.
                The first threshold that passes returns the amount associated with it.
                Because of this, optimal order is thresholds is ordered from lesser 
                to greater threshold values.
                """, tunable=TunableTuple(description="""
                    A pair of skill threshold to the buff that will apply
                    if this threshold is met when the patient is billed
                    for a vet's services.
                    """, skill_range=SkillRangeTest.TunableFactory(skill_range=SkillThreshold.TunableFactory(), callback=set_vet_skill_on_threshold_test, locked_args={'subject': ParticipantType.Actor, 'skill': None, 'tooltip': None}), value_of_service_buff=TunableReference(manager=services.get_instance_manager(Types.BUFF), pack_safe=True)))), verify_tunable_callback=verify_value_of_service)
    DIFFICULTY_BONUS_PAYMENT = TunableList(description="""
        When an NPC or player Sim treats an NPC Sim, they can get a difficulty
        bonus depending on the difficulty of the sickness (if it is the correct
        and ideal treatment for the sickness).
        
        Order is important.  The list is processed in reverse order.
        The first threshold that passes returns the amount associated with it.
        Because of this, optimal order is thresholds is ordered from lesser 
        to greater threshold values.
        
        If no thresholds pass, returned bonus amount is 0.
        """, tunable=TunableTuple(description="""
            A pair of payment amount and threshold that the payment applies to.
            """, bonus_amount=TunableRange(tunable_type=int, default=100, minimum=0), threshold=TunableThreshold()), verify_tunable_callback=verify_difficulty_bonuses)

