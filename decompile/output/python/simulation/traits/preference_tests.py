# Decompiled with unpyc3
import services
import sims4.log
import sims4.resources
from event_testing.results import TestResult
from event_testing.test_base import BaseTest
from caches import cached_test
from interactions import ParticipantType, ParticipantTypeObject, ParticipantTypeSingleSim
from sims4.tuning.tunable import AutoFactoryInit, HasTunableSingletonFactory, TunableEnumEntry, Tunable, TunableReference, TunableVariant, TunableList
from traits.preference_enums import PreferenceTypes, PreferenceSubject
logger = sims4.log.Logger('PreferenceTests', default_owner='trevor')

class ObjectPreferenceTest(HasTunableSingletonFactory, AutoFactoryInit, BaseTest):
    FACTORY_TUNABLES = {'sims': TunableEnumEntry(description="""
            The Sim(s) to test.
            """, tunable_type=ParticipantType, default=ParticipantType.Actor), 'targets': TunableEnumEntry(description="""
            The object(s) to test.
            """, tunable_type=ParticipantTypeObject, default=ParticipantType.Object), 'preference_type': TunableEnumEntry(description="""
            The preference-value to check for the existence of on the Sim for the object.
            """, tunable_type=PreferenceTypes, default=PreferenceTypes.LIKE), 'preference_subjects': TunableList(description="""
            The list of preference subjects to validate the
            target object against. 
            
            For example, a sim can have a preference for defined object sets,
            or they can have a preference for a decor style. 
            """, tunable=TunableEnumEntry(description="""
                The Preference Subject to consider.
                """, tunable_type=PreferenceSubject, default=PreferenceSubject.OBJECT))}

    def get_expected_args(self):
        return {'sims': self.sims, 'targets': self.targets}

    @cached_test
    def __call__(self, sims, targets):
        for sim in sims:
            preferences = sim.trait_tracker.get_preferences_for_subjects((self.preference_type,), self.preference_subjects)
            for preference in preferences:
                for target in targets:
                    if preference.preference_item.target_is_preferred(target):
                        return TestResult.TRUE
        return TestResult(False, "The target object {} does not match Sim {}'s preference: {}", targets, sims, self.preference_type)

class GigPreferenceTest(HasTunableSingletonFactory, AutoFactoryInit, BaseTest):

    class _GigPreferenceTestCategory(HasTunableSingletonFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'preference_category': TunableReference(description="""
                The preference category to test against.
                """, manager=services.get_instance_manager(sims4.resources.Types.CAS_PREFERENCE_CATEGORY), pack_safe=True), 'known': Tunable(description="""
                If checked, this test will pass if the sim knows a preference from
                the tuned category. If unchecked, this test will pass if the sim
                does not know a preference from the tune category.
                """, tunable_type=bool, default=True)}

        def run_test(self, gig):
            if not hasattr(gig, 'get_known_client_preferences'):
                logger.error("Gig {} doesn't use preferences.", gig)
                return TestResult(False, "Trying to run a gig preference test on a gig that doesn't use preferences.")
            known_preferences = gig.get_known_client_preferences()
            trait_manager = services.get_instance_manager(sims4.resources.Types.TRAIT)
            for preference_id in known_preferences:
                preference_trait = trait_manager.get(preference_id)
                if preference_trait.preference_category is self.preference_category:
                    if self.known:
                        return TestResult.TRUE
                    return TestResult(False, "Sim knows a preference in the tuned category and the test is tuned to pass if they don't know.")
            if self.known:
                return TestResult(False, 'Sim does not know any preference in the tuned category.')
            return TestResult.TRUE

    class _GigPreferenceTestCompletion(HasTunableSingletonFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'discovered_all_preferences': Tunable(description="""
                If checked, this test will pass if the Sim has discovered all of
                the preferences for the gig. If unchecked, the test will pass if
                the Sim has not discovered all of the preferences for the gig.
                """, tunable_type=bool, default=True)}

        def run_test(self, gig):
            if not hasattr(gig, 'all_preferences_revealed'):
                logger.error("Gig {} doesn't use preferences.", gig)
                return TestResult(False, "Trying to run a gig preference test on a gig that doesn't use preferences.")
            if gig.all_preferences_revealed():
                if self.discovered_all_preferences:
                    return TestResult.TRUE
                return TestResult(False, "The sim discovered all the preferences but the test is tuned to pass if they're not all discovered.")
            if self.discovered_all_preferences:
                return TestResult(False, 'The sim has not discovered all the preferences.')
            return TestResult.TRUE

    FACTORY_TUNABLES = {'sim': TunableEnumEntry(description="""
            The Sim to test against.
            """, tunable_type=ParticipantTypeSingleSim, default=ParticipantTypeSingleSim.Actor), 'career': TunableReference(description="""
            The career to look at for gig preferences. As of now, this is only
            used for the Decorator career.
            """, manager=services.get_instance_manager(sims4.resources.Types.CAREER)), 'preference_test': TunableVariant(description="""
            The type of test to run against the current Gig's preferences.
            """, preference_category=_GigPreferenceTestCategory.TunableFactory(), preference_completion=_GigPreferenceTestCompletion.TunableFactory())}

    def get_expected_args(self):
        return {'sim': self.sim}

    @cached_test
    def __call__(self, sim):
        if len(sim) != 1:
            logger.error('Running a Gig Preference and got {} sims. Only 1 sim should have been found.', len(sim))
            return TestResult(False, 'Got the incorrect number of Sims.')
        current_sim = sim[0]
        career = current_sim.career_tracker.get_career_by_uid(self.career.guid64)
        if career is None:
            logger.error('Running a Gig Preference test but the Sim {} does have the career {}.', current_sim, self.career)
            return TestResult(False, "Sim doesn't have the tuned career.")
        gig = career.get_current_gig()
        if gig is None:
            logger.error("Running a Gig Preference test but the Sim {} doesn't have any gig in the career {}.", current_sim, self.career)
            return TestResult(False, 'Sim has no current gig.')
        return self.preference_test.run_test(gig)

