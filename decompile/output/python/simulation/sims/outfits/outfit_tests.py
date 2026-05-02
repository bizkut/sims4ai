# Decompiled with unpyc3
import services
import tag
from cas.cas import get_caspart_bodytype, get_tags_from_outfit
from event_testing.results import TestResult
from event_testing.test_base import BaseTest
from caches import cached_test
from interactions import ParticipantType, ParticipantTypeSingle, ParticipantTypeSim
from sims.outfits.outfit_enums import BodyType, OutfitCategory
from sims.outfits.outfit_utils import get_maximum_outfits_for_category
from sims4.tuning.tunable import TunableEnumEntry, HasTunableSingletonFactory, AutoFactoryInit, TunableTuple, Tunable, OptionalTunable, TunableVariant, TunableEnumSet, TunableInterval
from tunable_utils.tunable_white_black_list import TunableWhiteBlackList
import sims4.log
logger = sims4.log.Logger('OutfitTests', default_owner='rmccord')

class OutfitBodyTypeTest(HasTunableSingletonFactory, AutoFactoryInit, BaseTest):
    FACTORY_TUNABLES = {'subject': TunableEnumEntry(description="""
            The Sim we want to test the body type outfit for.
            """, tunable_type=ParticipantType, default=ParticipantType.Actor), 'outfit_override': OptionalTunable(description="""
            If enabled, specify a particular outfit to check the body types of.
            Otherwise we check the subject's current outfit.
            """, tunable=TunableTuple(description="""
                The outfit we want to check the body types of.
                """, outfit_category=TunableEnumEntry(description="""
                    The outfit category.
                    """, tunable_type=OutfitCategory, default=OutfitCategory.EVERYDAY), index=Tunable(description="""
                    The outfit index.
                    """, tunable_type=int, default=0))), 'body_types': TunableWhiteBlackList(description="""
            The allowed and disallowed body types required to pass this test.
            All CAS parts of the subject will be used to determine success or
            failure.
            """, tunable=TunableEnumEntry(description="""
                The body type we want the CAS part to support or not support.
                """, tunable_type=BodyType, default=BodyType.FULL_BODY, invalid_enums=BodyType.NONE))}

    def get_expected_args(self):
        return {'subjects': self.subject}

    @cached_test
    def __call__(self, subjects, *args, **kwargs):
        for subject in subjects:
            if subject is None or not subject.is_sim:
                return TestResult(False, 'OutfitBodyTypeTest cannot test {}.', subject, tooltip=self.tooltip)
            outfit_category_and_index = subject.get_current_outfit() if self.outfit_override is None else (self.outfit_override.outfit_category, self.outfit_override.index)
            if not subject.has_outfit(outfit_category_and_index):
                return TestResult(False, 'OutfitBodyTypeTest cannot test {} since they do not have the requested outfit {}.', subject, outfit_category_and_index, tooltip=self.tooltip)
            outfit = subject.get_outfit(*outfit_category_and_index)
            if not self.body_types.test_collection(outfit.body_types):
                return TestResult(False, 'OutfitBodyTypeTest subject {} failed list of body types for outfit {}.', subject, outfit_category_and_index, tooltip=self.tooltip)
        return TestResult.TRUE

class OutfitCASPartTagsTest(HasTunableSingletonFactory, AutoFactoryInit, BaseTest):

    class _FromPreferenceTraits(HasTunableSingletonFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'use_likes': Tunable(description="""
                If checked, the test will use likes tags. If not checked, the test
                will use dislikes tags.
                """, tunable_type=bool, default=True)}

        def get_tags(self, sim, **kwargs):
            if sim is None:
                return
            pref_tags = set()
            preferences = sim.trait_tracker.likes if self.use_likes else sim.trait_tracker.dislikes
            for preference_trait in preferences:
                if preference_trait is None:
                    continue
                item_tags = preference_trait.preference_item.get_any_tags()
                if item_tags is not None:
                    pref_tags = pref_tags.union(item_tags)
            return pref_tags

    class _FromGenericTags(HasTunableSingletonFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'tags': tag.TunableTags(description="""
                A list of tags to test against. The test will pass if the sim's CAS parts match any of the tags.
                """)}

        def get_tags(self, **kwargs):
            return self.tags

    FACTORY_TUNABLES = {'participant': TunableEnumEntry(description="""
            Who or what to apply this test to.
            """, tunable_type=ParticipantTypeSingle, default=ParticipantTypeSingle.Actor), 'body_type': OptionalTunable(description="""
            Enable this if we want to search a specific body part for a tag,
            disable if doesn't apply.
            """, tunable=TunableEnumEntry(description="""
                Which Body Type to search for tags.
                """, tunable_type=BodyType, default=BodyType.NONE, invalid_enums=(BodyType.NONE,))), 'tags_source': TunableVariant(description="""
            The source of the tags to test against
            """, from_preference_traits=_FromPreferenceTraits.TunableFactory(description="""
                The tags will come from preference traits.
                """), from_generic_tags=_FromGenericTags.TunableFactory(description="""
                The tags will come from generic tags.
                """), default='from_generic_tags'), 'invert': Tunable(description="""
            If checked, the test will pass if we did NOT find the tag.
            """, tunable_type=bool, default=False), 'tags_needed': TunableInterval(description="""
            Number of tags needed to count as 'passed'; having less than lower or more than upper will fail.
            Checked before invert.
            """, tunable_type=int, default_lower=1, default_upper=100, minimum=1)}

    def get_expected_args(self):
        return {'test_targets': self.participant}

    @cached_test
    def __call__(self, test_targets, **kwargs):
        result = TestResult(False, 'Sim has no matching tags', tooltip=self.tooltip)
        sim = next(iter(test_targets))
        try:
            caspartid_tags_dic = get_tags_from_outfit(sim._base, *sim.get_current_outfit(), body_type_filter=self.body_type or BodyType.NONE)
        except Exception as exc:
            logger.error("""Failed to calculate CAS Tags for Sim {} with current outfit: {}
Exception: {}""", sim, sim.get_current_outfit(), exc, owner='mbilello', trigger_breakpoint=True)
            return TestResult(False, 'Failed to calculate CAS Tags for Sim ', tooltip=self.tooltip)
        tags_to_look_for = self.tags_source.get_tags(sim=sim)
        match_count = 0
        if self.body_type is None:
            flattened_tags = list(item for entry in caspartid_tags_dic.values() for item in entry)
            for t in tags_to_look_for:
                match_count += flattened_tags.count(t)
        else:
            for (key, value) in caspartid_tags_dic.items():
                if value.intersection(tags_to_look_for):
                    match_count += 1
        if self.tags_needed.lower_bound <= match_count <= self.tags_needed.upper_bound:
            result = TestResult.TRUE
        else:
            result = TestResult(False, 'Sim does not have enough matching tags', tooltip=self.tooltip)
        if self.invert:
            if result:
                return TestResult(False, 'Sim has enough matching tags', tooltip=self.tooltip)
            else:
                return TestResult.TRUE
        return result

class OutfitTest(HasTunableSingletonFactory, AutoFactoryInit, BaseTest):
    OUTFIT_CURRENT = 0
    OUTFIT_PREVIOUS = 1
    TEST_CAN_ADD = 0
    TEST_CANNOT_ADD = 1

    class _OutfitCategoryFromEnum(HasTunableSingletonFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'outfit_category': TunableEnumEntry(description="""
                The outfit category for which we must be able to add an outfit.
                """, tunable_type=OutfitCategory, default=OutfitCategory.EVERYDAY)}

        def get_expected_args(self):
            return {}

        def get_outfit_category(self, **kwargs):
            return self.outfit_category

    class _OutfitCategoryFromParticipant(HasTunableSingletonFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'participant': TunableEnumEntry(description="""
                The participant whose current outfit will determine the
                resulting outfit category.
                """, tunable_type=ParticipantTypeSingle, default=ParticipantTypeSingle.Actor)}

        def get_expected_args(self):
            return {'outfit_category_targets': self.participant}

        def get_outfit_category(self, outfit_category_targets=(), **kwargs):
            outfit_category_target = next(iter(outfit_category_targets), None)
            if outfit_category_target is not None:
                outfit = outfit_category_target.get_current_outfit()
                return outfit[0]

    FACTORY_TUNABLES = {'participant': TunableEnumEntry(description="""
            The participant against which to run this outfit test.
            """, tunable_type=ParticipantType, default=ParticipantType.Actor), 'outfit': TunableVariant(description="""
            The outfit to use for the blacklist/whitelist tests.
            """, locked_args={'current_outfit': OUTFIT_CURRENT, 'previous_outfits': OUTFIT_PREVIOUS}, default='current_outfit'), 'blacklist_outfits': TunableEnumSet(description="""
            If the specified participant's outfit matches any of these
            categories, the test will fail.
            """, enum_type=OutfitCategory), 'whitelist_outfits': TunableEnumSet(description="""
            If set, then the participant's outfit must match any of these
            entries, or the test will fail.
            """, enum_type=OutfitCategory), 'outfit_addition_test': OptionalTunable(description="""
            If enabled, then the test will verify whether or not the specified
            participant can add an outfit to a specific category.
            """, tunable=TunableTuple(description="""
                Tunables controlling the nature of this test.
                """, outfit_category=TunableVariant(description="""
                    Define the outfit category for which we need to test addition.
                    """, from_enum=_OutfitCategoryFromEnum.TunableFactory(), from_participant=_OutfitCategoryFromParticipant.TunableFactory(), default='from_enum'), test_type=TunableVariant(description="""
                    The condition to test for.
                    """, locked_args={'can_add': TEST_CAN_ADD, 'cannot_add': TEST_CANNOT_ADD}, default='can_add')))}

    def get_expected_args(self):
        expected_args = {'test_targets': self.participant}
        if self.outfit_addition_test is not None:
            expected_args.update(self.outfit_addition_test.outfit_category.get_expected_args())
        return expected_args

    @cached_test
    def __call__(self, test_targets=(), **kwargs):
        for target in test_targets:
            if self.outfit == self.OUTFIT_CURRENT:
                outfit = target.get_current_outfit()
            elif self.outfit == self.OUTFIT_PREVIOUS:
                outfit = target.get_previous_outfit()
            if any(outfit[0] == blacklist_category for blacklist_category in self.blacklist_outfits):
                return TestResult(False, '{} is wearing a blacklisted outfit category', target, tooltip=self.tooltip)
            if self.whitelist_outfits and not any(outfit[0] == whitelist_category for whitelist_category in self.whitelist_outfits):
                return TestResult(False, '{} is not wearing any whitelisted outfit category', target, tooltip=self.tooltip)
            outfit_addition_test = self.outfit_addition_test
            if outfit_addition_test is not None:
                outfit_category = outfit_addition_test.outfit_category.get_outfit_category(**kwargs)
                outfits = target.get_outfits()
                outfits_in_category = outfits.get_outfits_in_category(outfit_category)
                if outfit_addition_test.test_type == self.TEST_CAN_ADD:
                    if outfits_in_category is not None and len(outfits_in_category) >= get_maximum_outfits_for_category(outfit_category):
                        return TestResult(False, '{} cannot add a new {} outfit, but is required to be able to', target, outfit_category, tooltip=self.tooltip)
                elif outfit_addition_test.test_type == self.TEST_CANNOT_ADD and (outfits_in_category is None or len(outfits_in_category) < get_maximum_outfits_for_category(outfit_category)):
                    return TestResult(False, '{} can add a new {} outfit, but is required not to not be able to', target, outfit_category, tooltip=self.tooltip)
        return TestResult.TRUE

class OutfitPrevalentTrendTagTest(HasTunableSingletonFactory, AutoFactoryInit, BaseTest):
    FACTORY_TUNABLES = {'participant': TunableEnumEntry(description="""
            Who or what to apply this test to.
            """, tunable_type=ParticipantTypeSingle, default=ParticipantTypeSingle.Actor), 'trend_tags': tag.TunableTags(description="""
            A list of tags to test against. The test will pass if the sim's CAS 
            parts match the prevalent trend tag for the outfit.
            """, filter_prefixes=('style',)), 'invert': Tunable(description="""
            If checked, the test will pass if we did NOT find the tag.
            """, tunable_type=bool, default=False)}

    def get_expected_args(self):
        return {'test_targets': self.participant}

    @cached_test
    def __call__(self, test_targets, **kwargs):
        sim = next(iter(test_targets))
        try:
            current_outfit_data = sim.get_outfit(*sim.get_current_outfit())
        except Exception as exc:
            logger.error("""Failed to current outfit for Sim {}: {}
Exception: {}""", sim, sim.get_current_outfit(), exc, owner='anchavez', trigger_breakpoint=True)
            return TestResult(False, 'Failed to get current outfit for Sim ', tooltip=self.tooltip)
        fashion_trend_service = services.fashion_trend_service()
        if fashion_trend_service is None:
            return TestResult(False, 'Could not access fashion trend service', tooltip=self.tooltip)
        prevalent_trend = fashion_trend_service.get_outfit_trend(current_outfit_data)
        if prevalent_trend in self.trend_tags:
            result = TestResult.TRUE
        else:
            result = TestResult(False, "Sim's outfit doesn't match any tags", tooltip=self.tooltip)
        if self.invert:
            if result:
                return TestResult(False, "Sim's outfit has matching tags", tooltip=self.tooltip)
            else:
                return TestResult.TRUE
        return result

