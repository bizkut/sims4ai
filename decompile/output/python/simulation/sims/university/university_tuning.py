# Decompiled with unpyc3
import random
from event_testing.resolver import SingleSimResolver
from event_testing.tests import TunableTestSet
from interactions.utils.display_mixin import get_display_mixin
from interactions.utils.tunable_icon import TunableIcon
from sims.university.university_enums import FinalCourseRequirement
from sims4.localization import TunableLocalizedStringFactory, TunableLocalizedString
from sims4.resources import Types
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import OptionalTunable, TunableTuple, TunableMapping, TunableEnumEntry, TunableInterval, TunableList, TunablePackSafeReference, TunableReference, TunableSet, TunableEnumWithFilter, TunableThreshold, TunableRange, Tunable
from sims4.tuning.tunable_base import ExportModes, GroupNames
from sims4.utils import classproperty
from tag import Tag, TunableTags
from tunable_multiplier import TunableMultiplier
import services
import sims4.log
logger = sims4.log.Logger('UniversityTuning', default_owner='nabaker')
_UniversityDisplayMixin = get_display_mixin(has_description=True, has_icon=True, has_tooltip=True, enabled_by_default=True, has_secondary_icon=True, export_modes=ExportModes.All)

class University(_UniversityDisplayMixin, metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(Types.UNIVERSITY)):
    COURSE_ELECTIVES = TunableTuple(description="""
        Tuning structure holding all electives data.
        """, electives=TunableList(description="""
            A list of weighted elective courses that will be available in 
            all university.
            """, tunable=TunableTuple(description="""
                Weighted elective course data.
                """, elective=TunableReference(description="""
                    Elective course data.
                    """, manager=services.get_instance_manager(Types.UNIVERSITY_COURSE_DATA), pack_safe=True), weight=TunableMultiplier.TunableFactory(description="""
                    The weight of this elective relative to other electives 
                    in this list.
                    """))), elective_count=TunableInterval(description="""
            The number of elective courses to choose for enrollment from the 
            elective list. Random number will be chosen from the interval.
            """, tunable_type=int, default_lower=8, default_upper=10, minimum=1, maximum=100), elective_change_frequency=TunableRange(description="""
            The frequency, in Sim days, at which the electives option will
            regenerate.
            """, tunable_type=int, default=1, minimum=1, maximum=50))
    ALL_UNIVERSITIES = TunableList(description="""
        A list of all available universities in the game.
        """, tunable=TunableReference(manager=services.get_instance_manager(Types.UNIVERSITY), pack_safe=True), unique_entries=True)
    ALL_DEGREES = TunableList(description="""
        A list of all available degrees that will be available in all 
        university.
        """, tunable=TunableReference(manager=services.get_instance_manager(Types.UNIVERSITY_MAJOR), pack_safe=True), unique_entries=True)
    SKILL_TO_MAJOR_TUNING = TunableMapping(description="""
        A mapping of Skill -> Majors that we can use to determine what the 
        appropriate major is for an existing Sim. Each Skill can be mapped to 
        a list of Majors. If more than one is specified then a random major 
        will be chosen if the Sim is being assigned a major based on that skill.
        """, key_type=TunableReference(description="""
            The skill being used to assign the major.
            """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Skill',)), value_type=TunableList(description="""
            The set of majors to choose from when assigning a major based on 
            the associated skill type. If this has more than one entry then
            one of the majors will be chosen at random.
            """, tunable=TunableReference(description="""
                The university major to enroll the Sim in.
                """, manager=services.get_instance_manager(sims4.resources.Types.UNIVERSITY_MAJOR), pack_safe=True), minlength=1, unique_entries=True))
    PROFESSOR_ARCHETYPES = TunableMapping(description="""
        A mapping of school to professor archetypes so that we can get
        professors with the correct skill set for the college they will be
        teaching at.
        """, key_type=TunableReference(description="""
            The university that the professor archetype will belong to.
            """, manager=services.get_instance_manager(sims4.resources.Types.UNIVERSITY), pack_safe=True), value_type=TunableList(description="""
            A list of Sim Filters used to find sims that match a certain archetype
            and make them a professor by giving them the correct trait.
            """, tunable=TunableReference(description="""
                A single Sim filter defining a professor archetype to search for.
                
                A search will be run using this filter as the archetype when
                creating a professor and if no Sims match or can be conformed to
                this filter then a new Sim will be created using the tuned Sim 
                Template.
                """, manager=services.get_instance_manager(sims4.resources.Types.SIM_FILTER), pack_safe=True)))
    INSTANCE_TUNABLES = {'prestige_degrees': TunableList(description="""
            List of prestige degrees.
            """, tunable=TunableReference(manager=services.get_instance_manager(Types.UNIVERSITY_MAJOR)), unique_entries=True, export_modes=ExportModes.All), 'organizations': TunableList(description="""
            List of organizations which are available in this university.
            """, tunable=TunableReference(manager=services.get_instance_manager(Types.SNIPPET), class_restrictions=('Organization',)), unique_entries=True, export_modes=ExportModes.All), 'brochure_loot': TunableReference(description="""
            The loot to show university brochure.
            """, manager=services.get_instance_manager(Types.ACTION), class_restrictions=('LootActions',)), 'mascot_label': Tunable(description="""
            Mascot label name to be used by enrollment wizard UI. 
            """, tunable_type=str, default='', export_modes=ExportModes.All, tuning_group=GroupNames.UI)}
    _all_degree_ids = None
    _prestige_degree_ids = None
    _non_prestige_degree_ids = None
    _non_prestige_degrees = None

    @classmethod
    def _verify_tuning_callback(cls):
        all_degrees = set(University.ALL_DEGREES)
        prestige_degrees = set(cls.prestige_degrees)
        if not prestige_degrees.issubset(all_degrees):
            logger.error('Prestige Degrees {} in University {} is not tuned as All Degrees in sims.university.university_tuning.', prestige_degrees - all_degrees, cls.__name__, owner='mkartika')

    @classproperty
    def all_degree_ids(cls):
        if cls._all_degree_ids is None:
            cls._all_degree_ids = [d.guid64 for d in cls.ALL_DEGREES]
        return cls._all_degree_ids

    @classproperty
    def prestige_degree_ids(cls):
        if cls._prestige_degree_ids is None:
            cls._prestige_degree_ids = [d.guid64 for d in cls.prestige_degrees]
        return cls._prestige_degree_ids

    @classproperty
    def non_prestige_degree_ids(cls):
        if cls._non_prestige_degree_ids is None:
            cls._non_prestige_degree_ids = [d.guid64 for d in cls.non_prestige_degrees]
        return cls._non_prestige_degree_ids

    @classproperty
    def non_prestige_degrees(cls):
        if cls._non_prestige_degrees is None:
            cls._non_prestige_degrees = [d for d in University.ALL_DEGREES if d not in cls.prestige_degrees]
        return cls._non_prestige_degrees

    @staticmethod
    def generate_elective_courses(resolver):
        elective_courses = []
        elective_count = random.randint(University.COURSE_ELECTIVES.elective_count.lower_bound, University.COURSE_ELECTIVES.elective_count.upper_bound)
        weighted_electives = []
        for e in University.COURSE_ELECTIVES.electives:
            if e.elective.course_skill_data.related_skill is None:
                continue
            weighted_electives.append((e.weight.get_multiplier(resolver), e.elective))
        for _ in range(elective_count):
            if not weighted_electives:
                break
            index = sims4.random.weighted_random_index(weighted_electives)
            if index is not None:
                weighted_elective = weighted_electives.pop(index)
                elective_courses.append(weighted_elective[1])
        return elective_courses

    @staticmethod
    def choose_random_university():
        if not University.ALL_UNIVERSITIES:
            return
        return random.choice(University.ALL_UNIVERSITIES)

    @staticmethod
    def choose_random_major():
        if not University.ALL_DEGREES:
            return
        return random.choice(University.ALL_DEGREES)

class UniversityCourseData(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(Types.UNIVERSITY_COURSE_DATA)):
    INSTANCE_TUNABLES = {'spawn_point_tag': TunableMapping(description="""
            University specific spawn point tags.
            Used by course related interactions to determine which spawn
            point to use for the constraint. (i.e. the one in front of the
            appropriate building)
            """, key_type=TunableReference(manager=services.get_instance_manager(Types.UNIVERSITY)), value_type=TunableSet(tunable=TunableEnumWithFilter(tunable_type=Tag, default=Tag.INVALID, filter_prefixes=('Spawn',)), minlength=1)), 'classroom_tag': TunableMapping(description="""
            University specific classroom tags.
            Used by university interactions on shells to determine which building
            shell should have the interaction(s) available.
            """, key_type=TunableReference(manager=services.get_instance_manager(Types.UNIVERSITY)), value_type=TunableSet(tunable=TunableEnumEntry(tunable_type=Tag, default=Tag.INVALID), minlength=1)), 'university_course_mapping': TunableMapping(description="""
            University specific course name and description.
            Each university can have its own course name and description
            defined.
            """, key_type=TunableReference(manager=services.get_instance_manager(Types.UNIVERSITY)), value_type=TunableTuple(course_name=TunableLocalizedStringFactory(description="""
                    The name of this course.
                    """), course_description=TunableLocalizedString(description="""
                    A description for this course.
                    """, allow_none=True), export_class_name='UniversityCourseDisplayData'), tuple_name='UniversityCourseDataMapping', export_modes=ExportModes.All), 'course_skill_data': TunableTuple(description="""
            The related skill data for this specific course.  Whenever a Sim 
            does something that increases their course grade performance (like
            attending lecture or studying), this skill will also increase by
            the tunable amount.  Likewise, whenever this related skill 
            increases, the course grade will also increase.
            """, related_skill=OptionalTunable(description="""
                The related skill associated with this course.
                """, tunable=TunablePackSafeReference(manager=services.get_instance_manager(Types.STATISTIC), class_restrictions=('Skill',)))), 'icon': TunableIcon(description="""
            Icon for this university course.
            """, export_modes=ExportModes.All, allow_none=True), 'cost': TunableRange(description="""
            The cost of this course.
            """, tunable_type=int, default=200, minimum=0, export_modes=ExportModes.All), 'course_tags': TunableTags(description="""
            The tag for this course.  Used for objects that may be shared 
            between courses.
            """, filter_prefixes=['course']), 'final_requirement_type': TunableEnumEntry(description="""
            The final requirement for this course.  This requirement must be 
            completed before the course can be considered complete.
            """, tunable_type=FinalCourseRequirement, default=FinalCourseRequirement.NONE), 'final_requirement_aspiration': TunableReference(description="""
            An aspiration to use for tracking the final course requirement. 
            """, manager=services.get_instance_manager(sims4.resources.Types.ASPIRATION), class_restrictions='AspirationAssignment', allow_none=True), 'professor_assignment_trait': TunableMapping(description="""
            A mapping of University -> professor assignment trait.
            
            This is needed because each of the universities shipped with EP08
            use the exact same classes but we want different teachers for each
            university.
            """, key_type=TunableReference(description="""
                A reference to the University that the professor will belong to.
                """, manager=services.get_instance_manager(sims4.resources.Types.UNIVERSITY)), value_type=TunableReference(description="""
                The trait used to identify the professor for this course.
                """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT)))}

    @classproperty
    def is_elective(cls):
        return any(cls is e.elective for e in University.COURSE_ELECTIVES.electives)

class UniversityMajor(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(Types.UNIVERSITY_MAJOR)):
    INSTANCE_TUNABLES = {'courses': TunableList(description="""
            List of courses, in order, for this major
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.UNIVERSITY_COURSE_DATA), class_restrictions=('UniversityCourseData',)), minlength=1), 'acceptance_score': TunableTuple(description="""
            Score requirement to be accepted in this major as prestige degree.
            """, score=TunableMultiplier.TunableFactory(description="""
                Define the base score and multiplier to calculate acceptance
                score of a Sim.
                """), score_threshold=TunableThreshold(description="""
                The threshold to perform against the score to see if a Sim 
                can be accepted in this major.
                """)), 'basic_acceptance_tests': TunableTestSet(description="""
            Tests that must be passed in order to be eligible for the basic university degrees.
            """), 'display_name': TunableLocalizedString(description="""
            The major's name.
            """, tuning_group=GroupNames.UI, export_modes=ExportModes.All), 'display_description': TunableLocalizedString(description="""
            The major's description.
            """, tuning_group=GroupNames.UI, export_modes=ExportModes.All), 'icons': TunableTuple(description="""
            Display icons for this major.
            """, icon=TunableIcon(description="""
                The major's icon.
                """), icon_prestige=TunableIcon(description="""
                The major's prestige icon.
                """), icon_high_res=TunableIcon(description="""
                The major's high resolution icon.
                """), icon_prestige_high_res=TunableIcon(description="""
                The major's prestige high resolution icon.
                """), export_class_name='UniversityMajorIconTuple', tuning_group=GroupNames.UI, export_modes=ExportModes.All), 'major_benefit_map': TunableMapping(description="""
            University specific major benefit description. Each university can 
            have its own description defined for this University Major.
            """, key_type=TunableReference(manager=services.get_instance_manager(Types.UNIVERSITY)), value_type=TunableLocalizedString(description="""
                Major benefit description.
                """), tuple_name='UniversityMajorBenefitMapping', tuning_group=GroupNames.UI, export_modes=ExportModes.All), 'graduation_reward': TunableMapping(description="""
            Loot on graduation at each university for each GPA threshold
            """, key_type=TunableReference(manager=services.get_instance_manager(Types.UNIVERSITY)), value_type=TunableList(description="""
                Loot for each GPA range (lower bound inclusive, upper bound
                exclusive.
                """, tunable=TunableTuple(gpa_range=TunableInterval(description="""
                        GPA range to receive this loot.
                        Lower bound inclusive, upper bound exclusive.
                        """, tunable_type=float, default_lower=0, default_upper=10), loot=TunableList(tunable=TunableReference(description="""
                            The loot action applied.
                            """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))))), 'career_tracks': TunableList(description="""
            List of career tracks for which the UI will indicate this major
            will provide benefit.  Is not used to actually provide said benefit.
            """, tunable=TunableReference(description="""
                These are the career tracks that will benefit from this major.
                """, manager=services.get_instance_manager(sims4.resources.Types.CAREER_TRACK), pack_safe=True), tuning_group=GroupNames.UI, export_modes=ExportModes.ClientBinary, unique_entries=True)}

    @classmethod
    def graduate(cls, sim_info, university, gpa):
        resolver = SingleSimResolver(sim_info)
        if university in cls.graduation_reward:
            for grad_reward in cls.graduation_reward[university]:
                if grad_reward.gpa_range.lower_bound <= gpa < grad_reward.gpa_range.upper_bound:
                    for loot_action in grad_reward.loot:
                        loot_action.apply_to_resolver(resolver)

    @classmethod
    def get_sim_acceptance_score(cls, sim_info, acceptance_score):
        resolver = SingleSimResolver(sim_info)
        return acceptance_score.score.get_multiplier(resolver)

    @classmethod
    def can_sim_be_accepted(cls, sim_info, acceptance_score):
        sim_score = cls.get_sim_acceptance_score(sim_info, acceptance_score)
        return acceptance_score.score_threshold.compare(sim_score)

