# Decompiled with unpyc3
from sims4.tuning.tunable import TunableTuple, TunableVariant, TunableReference, AutoFactoryInit, TunablePercent, TunableList, TunableMapping, TunableRange, HasTunableSingletonFactory, TunablePackSafeReference, Tunable
from tunable_multiplier import TunableMultiplier
import enum
import services
import sims4.resources
logger = sims4.log.Logger('Scholarship Tuning', default_owner='shipark')

class ScholarshipTuning:
    APPLICATION_RESPONSE_TUNING = TunableTuple(description="""
        Loot actions to be run on scholarship acceptance or rejection.
        
        Reward object(s) given through the loot actions must have the
        Scholarship Letter Component enabled in order to store information about
        the resolved scholarship and sim applicant on the object.
        """, value_threshold=Tunable(description="""
            A value threshold that when exceeds runs the 'accepted_beyond_value_
            threshold' loot action.
            """, tunable_type=int, default=1), accepted_beyond_value_threshold=TunablePackSafeReference(description="""
            Loot action to be called when a Sim is accepted to
            a scholarship and the value earned exceeds the tuned value threshold.
            """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',)), accepted_below_value_threshold=TunablePackSafeReference(description="""
            Loot action to be called when a Sim is accepted to a scholarship and
            the value does not exceed the tuned value threshold.
            """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',)), rejected=TunablePackSafeReference(description="""
            Loot action to be called when a Sim is rejected from a scholarship.
            """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',)))
    FULL_RIDE_LOOT = TunablePackSafeReference(description="""
        Loot to run if a sim has applied for scholarships and successfully
        earned a full ride to attend university.
        """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',))
    MERIT_SCHOLARSHIP = TunablePackSafeReference(description="""
        The merit scholarship to evaluate on enrollment. One Merit Scholarship
        is earned at enrollment if any prestige degrees are earned.
        """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions='Scholarship')

class EvaluationBase(HasTunableSingletonFactory, AutoFactoryInit):

    def get_value(self, sim_info):
        raise NotImplementedError

    def get_score(self, sim_info, resolver, **kwargs):
        raise NotImplementedError

class MeritEvaluation(EvaluationBase):
    DEGREES_EARNED_TO_VALUE_OF_MERIT_SCHOLARSHIP = TunableMapping(key_type=TunableRange(description="""
            The threshold of prestige degrees earned.
            """, tunable_type=int, minimum=0, default=1), value_type=TunableRange(description="""
            The value to award for a merit scholarship.
            """, tunable_type=int, minimum=0, default=50))
    FACTORY_TUNABLES = {'prestige_majors': TunableList(description="""
            All prestige majors considered towards the merit scholarship.
            """, tunable=TunableReference(description="""
                The Major a student Sim must have qualified for at enrollment in order
                to qualify for this scholarship.
                """, manager=services.get_instance_manager(sims4.resources.Types.UNIVERSITY_MAJOR)))}
    PERCENT_SUCCESS_CHANCE_PRESTIGE_MAJOR_EARNED = 100
    PERCENT_SUCCESS_CHANCE_PRESTIGE_MAJOR_UNEARNED = 0
    VALUE_NO_THRESHOLD_ACHIEVED = 0

    @classmethod
    def _verify_tuning_callback(cls):
        prev_key = 0
        for key in cls.DEGREES_EARNED_TO_VALUE_OF_MERIT_SCHOLARSHIP.keys():
            if key < prev_key:
                logger.error('Keys for ({}) must be in order by value. Entry with key {} is invalid', cls, key)
            prev_key = key

    def get_value(self, sim_info):
        degree_tracker = sim_info.degree_tracker
        if degree_tracker is None:
            return logger.error('Attempting to get scholarship value from sim ({}), but degree tracker has None value.', sim_info)
        prestige_degrees_earned = []
        for university_prestige_degree_list in degree_tracker.get_accepted_prestige_degrees().values():
            prestige_degrees_earned.extend(university_prestige_degree_list)
        prev_threshold = 0
        for key_threshold in self.DEGREES_EARNED_TO_VALUE_OF_MERIT_SCHOLARSHIP.keys():
            if len(prestige_degrees_earned) > key_threshold:
                prev_threshold = key_threshold
            else:
                if prev_threshold != 0:
                    return self.DEGREES_EARNED_TO_VALUE_OF_MERIT_SCHOLARSHIP.get(prev_threshold)
                return self.VALUE_NO_THRESHOLD_ACHIEVED
        return self.VALUE_NO_THRESHOLD_ACHIEVED

    def get_score(self, sim_info, resolver, from_get_scholarship_chances=False):
        if sim_info.degree_tracker.accepted_degrees is None or from_get_scholarship_chances:
            return
        accepted_prestige_degrees_mapping = sim_info.degree_tracker.get_accepted_prestige_degrees()
        for (_, accepted_prestige_degrees) in accepted_prestige_degrees_mapping.items():
            for valid_prestige_major in self.prestige_majors:
                if valid_prestige_major.guid64 in accepted_prestige_degrees:
                    return self.PERCENT_SUCCESS_CHANCE_PRESTIGE_MAJOR_EARNED
        return self.PERCENT_SUCCESS_CHANCE_PRESTIGE_MAJOR_UNEARNED

class NeedEvaluation(EvaluationBase):
    FACTORY_TUNABLES = {'success_chance': TunableMultiplier.TunableFactory(description="""
            Base success percentage and tested multipliers that evaluate to the
            sum chance of earning the scholarship.
            """)}

    def get_value(self, sim_info):
        pass

    def get_score(self, _, resolver, **kwargs):
        return self.success_chance.get_multiplier(resolver)

class OtherEvaluation(EvaluationBase):
    FACTORY_TUNABLES = {'base_chance': TunablePercent(description="""
            The base chance a scholarship is earned.
            """, default=20), 'additive_chance_scores': TunableReference(description="""
            For each passing score, the sum is added onto the base
            scholarship acceptance chance.
            """, manager=services.get_instance_manager(sims4.resources.Types.TEST_BASED_SCORE))}

    def get_value(self, sim_info):
        pass

    def get_score(self, _, resolver, **kwargs):
        return self.base_chance*100 + self.additive_chance_scores.get_score(resolver)

class ScholarshipEvaluationType(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'evaluation_type': TunableVariant(description="""
            The evaluation type that determines whether or not a Sim will earn
            a scholarship.            
            """, merit=MeritEvaluation.TunableFactory(), need=NeedEvaluation.TunableFactory(), other=OtherEvaluation.TunableFactory())}

    def get_value(self, sim_info):
        return self.evaluation_type.get_value(sim_info)

class ScholarshipMaintenanceEnum(enum.Int):
    ACADEMIC = 1
    ACTIVITY = 2

class ScholarshipMaintenaceType(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'maintenance_type': TunableVariant(description="""
            The type of requirement needed for a student to retain scholarship
            benefits throughout the university term.
            """, academic=TunableTuple(description="""
                The scholarship is dependent on staying enrolled in school.
                
                Dropping out, getting suspended or graduating all will cause the
                Sim to lose the active scholarship status.
                """, locked_args={'maintenance_enum': ScholarshipMaintenanceEnum.ACADEMIC}), activity=TunableTuple(description="""
                The scholarship is dependent on staying enrolled in an after-school
                activity.
                
                If the sim is accepted to this scholarship on enrollment, they
                will automatically be enrolled in this activity at the beginning
                of the term. Dropping out of the activity will cause them to lose
                this scholarship.
                """, activity=TunableReference(description="""
                    The activity that this scholarship is dependent on.
                    """, manager=services.get_instance_manager(sims4.resources.Types.CAREER)), locked_args={'maintenance_enum': ScholarshipMaintenanceEnum.ACTIVITY}))}

