# Decompiled with unpyc3
from event_testing.tests import TunableTestSet
from filters.tunable import FilterTermVariant
from sims.sim_info_types import Gender
from sims.university.university_enums import UniversityHousingRoommateRequirementCriteria
from sims4.tuning.tunable import TunableReference, TunableMapping, TunableEnumEntry, TunablePackSafeReference, TunableEnumWithFilter
from tag import Tag
from tunable_time import TunableTimeSpan
import services
import sims4
logger = sims4.log.Logger('UniversityHousingTuning', default_owner='bnguyen')

class UniversityHousingTuning:
    UNIVERSITY_HOUSING_KICK_OUT_SITUATION = TunableReference(description="""
        The situation to kick a sim out of university housing.
        """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION), class_restrictions=('UniversityHousingKickOutSituation',), pack_safe=True)
    UNIVERSITY_HOUSING_ROOMMATE_FILTER_TERM_TEMPLATES = TunableMapping(description="""
        Template filter terms for each university housing roommate requirement criteria.
        We will be modifying these terms in code based on what the player sets
        in the venue's configuration UI. For example, the template gender filter
        term is set to male, but if the player sets their university housing
        venue as female only, we will modify this filter term before retrieving
        roommates.  These values are set in tuning so the majority of the filter
        terms' values are initialized to their defaults, instead of having
        to do so in code.
        """, key_type=TunableEnumEntry(tunable_type=UniversityHousingRoommateRequirementCriteria, default=UniversityHousingRoommateRequirementCriteria.NONE, invalid_enums=UniversityHousingRoommateRequirementCriteria.NONE, pack_safe=True), key_name='Requirement Criteria', value_type=FilterTermVariant(), value_name='Filter Term Template')
    UNIVERSITY_HOUSING_VENUE_TUNING = TunablePackSafeReference(description="""
        The university housing venue.
        """, manager=services.get_instance_manager(sims4.resources.Types.VENUE))
    UNIVERSITY_HOUSING_PREGNANCY_TEST = TunableTestSet(description="""
        Test to determine if a sim is at the appropriate stage in a pregnancy
        in order to be kicked out of university housing.
        """)
    UNIVERSITY_HOUSING_VALIDATION_CADENCE = TunableTimeSpan(description="""
        When a university housing venue is loaded, the timespan between updates
        where we validate household sims to decide if they need to be kicked out.
        """)
    UNIVERSITY_HOUSING_KICKOUT_SITUATION_BLOCKER_TAG = TunableEnumWithFilter(description="""
        If a situation with this tag is running, we won't start any kickout situations.  We use this tag to prevent
        edge cases such as multiple kickouts running at the same time, or kicking out sims who have died.
        """, tunable_type=Tag, filter_prefixes=['situation'], default=Tag.INVALID, pack_safe=True)

    @staticmethod
    def get_university_housing_zone_ids():
        university_venue_tuning = UniversityHousingTuning.UNIVERSITY_HOUSING_VENUE_TUNING
        if university_venue_tuning is None:
            return ()
        return tuple(services.venue_service().get_zones_for_venue_type_gen(university_venue_tuning))

