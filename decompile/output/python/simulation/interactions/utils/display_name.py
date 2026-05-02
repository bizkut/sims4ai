# Decompiled with unpyc3
from event_testing.results import TestResult
from interactions.utils.tunable_icon import TunableIconVariant
from sims4.localization import TunableLocalizedStringFactory
from sims4.tuning.tunable import HasTunableSingletonFactory, TunableList, TunableTuple, TunableVariant, AutoFactoryInit, TunableSimMinute, OptionalTunable, TunableReference, Tunable
from singletons import DEFAULT
import event_testing.tests
import services
import sims4.log
import sims4.resources
logger = sims4.log.Logger('DisplayName')

class TestableDisplayName(HasTunableSingletonFactory, AutoFactoryInit):

    @staticmethod
    def _verify_tunable_callback(instance_class, tunable_name, source, value):
        for (index, override_data) in enumerate(value.overrides):
            if override_data.new_display_name is not None and not override_data.new_display_name:
                logger.error('name override not set for display name override in {} at index:{}', instance_class, index)

    FACTORY_TUNABLES = {'overrides': TunableList(description="""
            Potential name overrides for this interaction. The first test in
            this list which passes will be the new display name show to the
            player. If none pass the tuned display_name will be used.
            """, tunable=TunableTuple(description="""
                A tuple of a test and the name that would be chosen if the test
                passes.
                """, test=event_testing.tests.TunableTestSet(description="""
                    The test to run to see if the display_name should be
                    overridden.
                    """), new_display_name=OptionalTunable(description="""
                    If enabled, we will override the display name. Sometimes
                    you might not want to do this, such as with crafting
                    interactions that show the recipe name.
                    """, tunable=TunableLocalizedStringFactory(description="""
                        The localized name of this interaction. it takes two tokens,
                        the actor (0) and target object (1) of the interaction.
                        """), enabled_by_default=True), new_pie_menu_icon=OptionalTunable(description="""
                    If this display name overrides the default display name,
                    this will be the icon that is shown. If this is not tuned
                    then the default pie menu icon for this interaction will be
                    used.
                    """, tunable=TunableIconVariant(description="""
                        The icon to display in the pie menu.
                        """, icon_pack_safe=True)), new_display_tooltip=OptionalTunable(description="""
                    Tooltip to show on this pie menu option.
                    """, tunable=TunableLocalizedStringFactory()), new_pie_menu_category=TunableReference(description="""
                    Pie menu category to put interaction under.
                    """, manager=services.get_instance_manager(sims4.resources.Types.PIE_MENU_CATEGORY), allow_none=True, pack_safe=True), parent_name=OptionalTunable(description="""
                    If enabled, we will insert the name into this parent string
                    in the pie menu.
                    """, tunable=TunableLocalizedStringFactory(description="""
                        The localized parent name of this interaction.
                        token 0 is actor, token 1 is normal pie name
                        """)))), 'verify_tunable_callback': _verify_tunable_callback}

    def get_display_names_gen(self):
        for override in self.overrides:
            if override.new_display_name is not None:
                yield override.new_display_name

    def get_display_name_and_result(self, interaction, target=DEFAULT, context=DEFAULT, **interaction_parameters):
        resolver = interaction.get_resolver(target=target, context=context, **interaction_parameters)
        for override in self.overrides:
            result = override.test.run_tests(resolver)
            if result:
                return (override, result)
        return (None, TestResult.NONE)

class RandomDisplayName(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'overrides': TunableList(description="""
            A list of random strings and icons to select randomly using their weights.
            Will only select options whose tests pass.
            """, tunable=TunableTuple(new_display_name=OptionalTunable(description="""
                    If enabled, we will override the display name. Sometimes
                    you might not want to do this, such as with crafting
                    interactions that show the recipe name.
                    """, tunable=TunableLocalizedStringFactory(description="""
                        The localized name of this interaction. it takes two tokens,
                        the actor (0) and target object (1) of the interaction.
                        """), enabled_by_default=True), new_pie_menu_icon=OptionalTunable(description="""
                    If this display name overrides the default display name,
                    this will be the icon that is shown. If this is not tuned
                    then the default pie menu icon for this interaction will be
                    used.
                    """, tunable=TunableIconVariant(description="""
                        The icon to display in the pie menu.
                        """, icon_pack_safe=True)), new_display_tooltip=OptionalTunable(description="""
                    Tooltip to show on this pie menu option.
                    """, tunable=TunableLocalizedStringFactory()), parent_name=OptionalTunable(description="""
                    If enabled, we will insert the name into this parent string
                    in the pie menu.
                    """, tunable=TunableLocalizedStringFactory(description="""
                        The localized parent name of this interaction.
                        token 0 is actor, token 1 is normal pie name
                        """)), test=event_testing.tests.TunableTestSet(description="""
                    The test to run to see if the display_name can be overwritten
                    by this random choice.
                    """), weight=Tunable(description="""
                    The weight to apply to this option when randomly selecting.
                    """, default=1, tunable_type=float), new_pie_menu_category=TunableReference(description="""
                    Pie menu category to put interaction under.
                    """, manager=services.get_instance_manager(sims4.resources.Types.PIE_MENU_CATEGORY), allow_none=True, pack_safe=True))), 'timeout': TunableSimMinute(description="""
            The time it will take for a new string to be generated given the
            same set of data.
            """, minimum=0, default=10)}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._key_map = {}

    def get_display_names_gen(self):
        for override in self.overrides:
            if override.new_display_name is not None:
                yield override.new_display_name

    def get_display_name_and_result(self, interaction, target=DEFAULT, context=DEFAULT, **interaction_parameters):
        context = interaction.context if context is DEFAULT else context
        target = interaction.target if target is DEFAULT else target
        resolver = interaction.get_resolver(target=target, context=context, **interaction_parameters)
        key = (context.sim.id, 0 if target is None else target.id, interaction.affordance)
        random_names = getattr(context, 'random_names', dict())
        result = random_names.get(key)
        if result is not None:
            test_result = result.test.run_tests(resolver)
            if test_result:
                return (result, test_result)
        now = services.time_service().sim_now
        (result, time_stamp) = self._key_map.get(key, (None, None))
        if result is not None:
            test_result = result.test.run_tests(resolver)
            if test_result:
                time_delta = now - time_stamp
                if self.timeout > time_delta.in_minutes():
                    self._key_map[key] = (result, now)
                    return (result, TestResult.NONE)
        valid_choices = []
        for potential_override in self.overrides:
            test_result = potential_override.test.run_tests(resolver)
            if test_result:
                valid_choices.append((potential_override.weight, (potential_override, test_result)))
        if not valid_choices:
            return (None, TestResult.NONE)
        (result, test_result) = sims4.random.weighted_random_item(valid_choices)
        random_names[key] = result
        setattr(context, 'random_names', random_names)
        self._key_map[key] = (result, now)
        return (result, test_result)

class TunableDisplayNameVariant(TunableVariant):

    def __init__(self, **kwargs):
        super().__init__(testable=TestableDisplayName.TunableFactory(), random=RandomDisplayName.TunableFactory(), **kwargs)

class TunableDisplayNameWrapper(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'wrappers': TunableList(description="""
            Each wrapper is a localized string matched with a test set. The 
            wrapper that tests in first is applied to the display name.
            
            NOTE: The wrapper is override independent, and if enabled will be 
            applied to all display name variants. Anything that depends on override
            context should not be tuned here, but instead be tuned manually under
            Display Name Overrides.
            
            NOTE: The format of the wrapper will take in the original string
            and should be written in this form: \"[0.String] Wrapper\" .
            """, tunable=TunableTuple(description="""
                A tuple of test sets and the wrapper.
                """, test=event_testing.tests.TunableTestSet(description="""
                    The tests that control the condition of when the wrapper is
                    displayed.
                    """), wrapper=TunableLocalizedStringFactory(description="""
                    The localized wrapper.
                    """)))}

    def get_first_passing_wrapper(self, interaction, target=DEFAULT, context=DEFAULT, **interaction_parameters):
        resolver = interaction.get_resolver(target=target, context=context, **interaction_parameters)
        for wrapper in self.wrappers:
            result = wrapper.test.run_tests(resolver)
            if result:
                return wrapper

