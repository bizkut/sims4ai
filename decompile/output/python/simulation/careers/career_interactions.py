# Decompiled with unpyc3
import random
import itertools
from away_actions.away_actions import AwayAction
from careers.career_enums import CareerCategory
from careers.career_tuning import Career
from element_utils import build_critical_section_with_finally
from event_testing.resolver import SingleSimResolver, DoubleSimResolver, InteractionResolver
from event_testing.results import TestResult
from fame.fame_tuning import FameTunables
from interactions.context import InteractionContext
from interactions.base.picker_interaction import PickerSingleChoiceSuperInteraction
from interactions.base.super_interaction import SuperInteraction
from interactions.priority import Priority
from interactions.utils.success_chance import SuccessChance
from interactions.utils.tunable import TunableContinuation
from objects.terrain import TerrainSuperInteraction
from sims.sim_info_interactions import SimInfoInteraction
from sims4.tuning.tunable import OptionalTunable, TunableList, Tunable, TunableVariant, TunableEnumSet, HasTunableSingletonFactory, AutoFactoryInit, TunableRange, TunableReference, HasTunableFactory
from sims4.tuning.tunable_base import GroupNames
from sims4.utils import flexmethod
from statistics.commodity import RuntimeCommodity, CommodityTimePassageFixupType
from ui.ui_dialog_picker import ObjectPickerRow
import alarms
import clock
import date_and_time
import event_testing
import interactions.base.super_interaction
import interactions.rabbit_hole
import services
import sims4
import terrain
logger = sims4.log.Logger('Careers')
with sims4.reload.protected(globals()):
    _force_fame_moment = False
    _debug_force_fame_moment = False

def set_force_fame_moment(value):
    global _force_fame_moment
    _force_fame_moment = value

def set_debug_force_fame_moment(value):
    global _debug_force_fame_moment
    _debug_force_fame_moment = value

class CareerSuperInteraction(interactions.base.super_interaction.SuperInteraction):

    def __init__(self, aop, context, career_uid=None, **kwargs):
        super().__init__(aop, context, **kwargs)
        if career_uid is None:
            career = self.sim.sim_info.career_tracker.career_currently_within_hours
            if career is not None:
                career_uid = career.guid64
        self._career_uid = career_uid
        self._fame_moment_active = False

    @property
    def interaction_parameters(self):
        kwargs = super().interaction_parameters
        kwargs['career_uid'] = self._career_uid
        return kwargs

    @property
    def career_uid(self):
        return self._career_uid

    def get_career(self, career_id=None):
        return self.sim.sim_info.career_tracker.get_career_by_uid(self._career_uid)

    @classmethod
    def _test(cls, target, context, career_uid=None, skip_safe_tests=False, **kwargs):
        career = context.sim.sim_info.career_tracker.get_career_by_uid(career_uid)
        if career is None:
            career = context.sim.sim_info.career_tracker.career_currently_within_hours
        if career is None:
            return event_testing.results.TestResult(False, 'Sim({}) does not have career: {}.', context.sim, career_uid)
        if not career.is_work_time:
            return event_testing.results.TestResult(False, 'Not currently a work time for Sim({})', context.sim)
        return event_testing.results.TestResult.TRUE

    def on_added_to_queue(self, *args, **kwargs):
        self.add_liability(interactions.rabbit_hole.HIDE_SIM_LIABILTIY, interactions.rabbit_hole.HideSimLiability(self))
        return super().on_added_to_queue(*args, **kwargs)

    def build_basic_elements(self, sequence=()):
        career = self.get_career()
        career_level = career.current_level_tuning()
        if career_level.fame_moment is not None and self._should_run_fame_moment(career, career_level):
            self._start_fame_moment(career, career_level.fame_moment)
        if career.scholarship_info_loot is not None and not career.seen_scholarship_info:
            self._start_scholarship_info_loot(career, career.scholarship_info_loot)
        sequence = super().build_basic_elements(sequence=sequence)
        sequence = build_critical_section_with_finally(sequence, self.interaction_end)
        return sequence

    def _should_run_fame_moment(self, career, level):
        if _debug_force_fame_moment:
            return True
        if career.fame_moment_completed:
            return False
        if _force_fame_moment:
            return True
        resolver = self.get_resolver()
        chance = level.fame_moment.chance_to_occur.get_chance(resolver)
        return random.random() <= chance

    def _start_fame_moment(self, career, fame_moment):
        self.add_additional_instance_basic_extra(fame_moment.moment)
        self.register_for_fame_moment_callback()
        self._fame_moment_active = True

    def _start_scholarship_info_loot(self, career, scholarship_info_loot):
        scholarship_info_loot.apply_to_resolver(SingleSimResolver(self._sim.sim_info))
        self.register_for_scholarship_info_loot_callback()

    def interaction_end(self, _):
        if services.current_zone().is_zone_shutting_down:
            return
        career = self.get_career()
        if career is not None:
            self.unregister_for_fame_moment_callback()
            self.unregister_for_scholarship_info_loot_callback()

    def register_for_fame_moment_callback(self):
        services.get_event_manager().register_single_event(self, FameTunables.FAME_MOMENT_EVENT)

    def register_for_scholarship_info_loot_callback(self):
        services.get_event_manager().register_single_event(self, Career.SCHOLARSHIP_INFO_EVENT)

    def unregister_for_scholarship_info_loot_callback(self):
        services.get_event_manager().unregister_single_event(self, Career.SCHOLARSHIP_INFO_EVENT)

    def unregister_for_fame_moment_callback(self):
        services.get_event_manager().unregister_single_event(self, FameTunables.FAME_MOMENT_EVENT)

    def handle_event(self, sim_info, event, resolver):
        if self.has_been_canceled:
            self.unregister_for_fame_moment_callback()
            self.unregister_for_scholarship_info_loot_callback()
            return
        if event == Career.SCHOLARSHIP_INFO_EVENT and self._sim.sim_info is sim_info:
            career = self.get_career()
            if career is not None:
                career.on_scholarship_info_shown()
        if event == FameTunables.FAME_MOMENT_EVENT and self._sim.sim_info is sim_info:
            career = self.get_career()
            if career is not None:
                career.on_fame_moment_complete()

    @property
    def fame_moment_active(self):
        return self._fame_moment_active

class CareerPickerSuperInteraction(PickerSingleChoiceSuperInteraction):

    class CareerPickerFilter(HasTunableSingletonFactory, AutoFactoryInit):

        def is_valid(self, inter_cls, inter_inst, target, context, career, **kwargs):
            raise NotImplementedError

    class CareerPickerFilterAll(CareerPickerFilter):

        def is_valid(self, inter_cls, inter_inst, target, context, career, **kwargs):
            return True

    class CareerPickerFilterWhitelist(CareerPickerFilter):
        FACTORY_TUNABLES = {'whitelist': TunableEnumSet(description="""
                Only careers of this category are allowed. If this set is
                empty, then no careers are allowed.
                """, enum_type=CareerCategory)}

        def is_valid(self, inter_cls, inter_inst, target, context, career, **kwargs):
            return career.career_category in self.whitelist

    class CareerPickerFilterBlacklist(CareerPickerFilter):
        FACTORY_TUNABLES = {'blacklist': TunableEnumSet(description="""
                Careers of this category are not allowed. All others are
                allowed.
                """, enum_type=CareerCategory)}

        def is_valid(self, inter_cls, inter_inst, target, context, career, **kwargs):
            return career.career_category not in self.blacklist

    class CareerPickerFilterTested(CareerPickerFilter):
        FACTORY_TUNABLES = {'tests': event_testing.tests.TunableTestSet(description="""
                A set of tests that are run against the prospective careers. At least
                one test must pass in order for the prospective career to show. All
                careers will pass if there are no tests. PickedItemId is the 
                participant type for the prospective career.
                """)}

        def is_valid(self, inter_cls, inter_inst, target, context, career, **kwargs):
            if inter_inst:
                interaction_parameters = inter_inst.interaction_parameters.copy()
            else:
                interaction_parameters = kwargs.copy()
            interaction_parameters['picked_item_ids'] = {career.guid64}
            resolver = InteractionResolver(inter_cls, inter_inst, target=target, context=context, **interaction_parameters)
            if not self.tests.run_tests(resolver):
                return False
            return True

    INSTANCE_TUNABLES = {'continuation': OptionalTunable(description="""
            If enabled, you can tune a continuation to be pushed. PickedItemId
            will be the id of the selected career.
            """, tunable=TunableContinuation(description="""
                If specified, a continuation to push with the chosen career.
                """), tuning_group=GroupNames.PICKERTUNING), 'career_filter': TunableVariant(description="""
            Which career types to show.
            """, all=CareerPickerFilterAll.TunableFactory(), blacklist=CareerPickerFilterBlacklist.TunableFactory(), whitelist=CareerPickerFilterWhitelist.TunableFactory(), tested=CareerPickerFilterTested.TunableFactory(), default='all', tuning_group=GroupNames.PICKERTUNING)}

    @flexmethod
    def _valid_careers_gen(cls, inst, target, context, **kwargs):
        sim = context.sim
        if sim is None:
            return
        yield from (career for career in sim.sim_info.careers.values() if cls.career_filter.is_valid(cls, inst, target, context, career, **kwargs))

    @classmethod
    def has_valid_choice(cls, target, context, **kwargs):
        return any(cls._valid_careers_gen(target, context, **kwargs))

    def _run_interaction_gen(self, timeline):
        self._show_picker_dialog(self.sim, target_sim=self.target)
        return True
        yield

    @flexmethod
    def picker_rows_gen(cls, inst, target, context, **kwargs):
        inst_or_cls = inst if inst is not None else cls
        for career in inst_or_cls._valid_careers_gen(target, context, **kwargs):
            track = career.current_track_tuning
            row = ObjectPickerRow(name=track.get_career_name(context.sim), icon=track.icon, row_description=track.get_career_description(context.sim), tag=career)
            yield row

    def on_choice_selected(self, choice_tag, **kwargs):
        career = choice_tag
        if career is not None and self.continuation is not None:
            picked_item_set = set()
            picked_item_set.add(career.guid64)
            self.interaction_parameters['picked_item_ids'] = picked_item_set
            self.push_tunable_continuation(self.continuation, picked_item_ids=picked_item_set)

class CareerProxyInteractionMixin:

    @classmethod
    def _test(cls, target, context, *args, sim_info=None, **kwargs):
        if context is None:
            return TestResult(False, 'No sim info')
        career = context.sim.sim_info.career_tracker.career_currently_within_hours
        if career is None or career.currently_at_work or career.on_assignment:
            return TestResult(False, 'Not currently at work')
        return super(CareerProxyInteractionMixin, cls)._test(target, context, *args, **kwargs)

    @flexmethod
    def get_icon_info(cls, inst, target=None, context=None, **kwargs):
        if context is None and inst is not None:
            context = InteractionContext(inst.sim, InteractionContext.SOURCE_SCRIPT, Priority.High)
        if context is not None and context.sim is not None:
            career = context.sim.sim_info.career_tracker.career_currently_within_hours
            if career is not None:
                career_interaction = career.career_rabbit_hole.affordance
                icon_info = career_interaction.get_icon_info(target=target, context=context)
            if icon_info is not None:
                return icon_info
        logger.error('Failed to get rabbit hole travel icon for rabbit hole: {}', cls)
        return super(CareerProxyInteractionMixin, cls).get_icon_info(cls, inst, target=target, context=context, **kwargs)

    @flexmethod
    def get_name(cls, inst, target=None, context=None, **interaction_parameters):
        if context is None and inst is not None:
            context = InteractionContext(inst.sim, InteractionContext.SOURCE_SCRIPT, Priority.High)
        if context is not None and context.sim is not None:
            career = context.sim.sim_info.career_tracker.career_currently_within_hours
            name = None
            if career is not None:
                career_interaction = career.career_rabbit_hole.get_affordance(context.sim.sim_info, career.guid64)
                if career_interaction is None:
                    career_interaction = career.career_rabbit_hole.get_travel_affordance(context.sim.sim_info, career.guid64)
                if career_interaction is not None:
                    name = career_interaction.get_name(target=target, context=context, **interaction_parameters)
            if name is not None:
                return name
        logger.error('Failed to get rabbit hole travel display name for rabbit hole: {}', cls)
        return super(CareerProxyInteractionMixin, cls).get_name(cls, inst, target=target, context=context, **interaction_parameters)

    def _run_interaction_gen(self, timeline):
        self.context.sim.sim_info.career_tracker.career_currently_within_hours.put_sim_in_career_rabbit_hole()
        return True
        yield

class CareerProxySuperInteraction(CareerProxyInteractionMixin, SuperInteraction):
    pass

class CareerTerrainProxySuperInteraction(CareerProxyInteractionMixin, TerrainSuperInteraction):

    @classmethod
    def potential_interactions(cls, target, context, **kwargs):
        (position, _, result) = cls._get_target_position_surface_and_test_off_lot(target, context)
        if not result:
            return
        if position is not None and not terrain.is_position_in_street(position):
            return
        yield from super().potential_interactions(context.sim, context, **kwargs)

class CareerLeaveWorkEarlyInteraction(SimInfoInteraction):

    @classmethod
    def _test(cls, *args, sim_info=None, **kwargs):
        if sim_info is None:
            return TestResult(False, 'No sim info')
        career = sim_info.career_tracker.get_at_work_career()
        if career is None:
            return TestResult(False, 'Not currently at work')
        return super()._test(*args, **kwargs)

    def _run_interaction(self):
        career = self._sim_info.career_tracker.get_at_work_career()
        if career is not None:
            career.leave_work_early()
        return True

class CareerStayLateInteraction(SimInfoInteraction):

    @classmethod
    def _test(cls, *args, sim_info=None, **kwargs):
        if sim_info is None:
            return TestResult(False, 'No sim info')
        career = sim_info.career_tracker.get_at_work_career()
        if career is None:
            return TestResult(False, 'Not currently at work')
        if career.career_session_extended:
            return TestResult(False, 'Already extended career session. This can only be done once per session.')
        return super()._test(*args, **kwargs)

    def _run_interaction(self):
        career = self._sim_info.career_tracker.get_at_work_career()
        if career is not None:
            career.extend_career_session()
        return True

class SimFilterPeriodicLoots(HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'sim_filter': TunableReference(description="""
            Filter for specifying who to set at target Sims for loot
            application.
            """, manager=services.get_instance_manager(sims4.resources.Types.SIM_FILTER), class_restrictions=('TunableSimFilter',)), 'max_sims': OptionalTunable(description="""
            If enabled and the Sim filter finds more than the specified
            number of Sims, the loot will only be applied a random
            selection of this many Sims.
            """, tunable=TunableRange(tunable_type=int, default=1, minimum=1)), 'loot': TunableReference(description="""
            Loot actions to apply to the two Sims. The Sim in the 
            career is Actor, and if Targeted is enabled those Sims
            will be TargetSim.
            """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True), 'chance': SuccessChance.TunableFactory(description="""
            Chance per hour of loot being applied.
            """)}

    def __init__(self, sim_info, resolver, **kwargs):
        super().__init__(**kwargs)
        self._sim_info = sim_info
        self._resolver = resolver

    def apply_loots(self, source_fn, elapsed_time):
        chance = self.chance.get_chance(self._resolver)*elapsed_time.in_hours()
        if random.random() > chance:
            return
        services.sim_filter_service().submit_filter(self.sim_filter, self._sim_filter_loot_response, callback_event_data=self, requesting_sim_info=self._sim_info, gsi_source_fn=source_fn)

    def _sim_filter_loot_response(self, filter_results, callback_event_data):
        entry = callback_event_data
        if entry.max_sims is None:
            targets = tuple(result.sim_info for result in filter_results)
        else:
            sample_size = min(len(filter_results), entry.max_sims)
            targets = tuple(result.sim_info for result in random.sample(filter_results, sample_size))
        for target in targets:
            resolver = DoubleSimResolver(self._sim_info, target)
            entry.loot.apply_to_resolver(resolver)

class WorkingSimPeriodicLoots(HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'loot': TunableReference(description="""
            Loot actions to apply to the working/Actor Sim.
            """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True), 'chance': SuccessChance.TunableFactory(description="""
            Chance per hour of loot being applied.
            """)}

    def __init__(self, sim_info, resolver, **kwargs):
        super().__init__(**kwargs)
        self._sim_info = sim_info
        self._resolver = resolver

    def apply_loots(self, source_fn, elapsed_time):
        chance = self.chance.get_chance(self._resolver)*elapsed_time.in_hours()
        if random.random() > chance:
            return
        self.loot.apply_to_resolver(self._resolver)

class CareerTone(AwayAction):
    INSTANCE_TUNABLES = {'dominant_tone_loot_actions': TunableList(description="""
            Loot to apply at the end of a work period if this tone ran for the
            most amount of time out of all tones.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions', 'RandomWeightedLoot'))), 'performance_multiplier': Tunable(description="""
            Performance multiplier applied to work performance gain.
            """, tunable_type=float, default=1), 'sim_filter_periodic_loots': TunableList(description="""
            Periodic loots applied to sims from a sim filter.  
            """, tunable=SimFilterPeriodicLoots.TunableFactory()), 'working_sim_periodic_loots': TunableList(description="""
            Periodic loots applied to the working sim. 
            """, tunable=WorkingSimPeriodicLoots.TunableFactory())}
    runtime_commodity = None

    @classmethod
    def _tuning_loaded_callback(cls):
        if cls.runtime_commodity is not None:
            return
        commodity = RuntimeCommodity.generate(cls.__name__)
        commodity.decay_rate = 0
        commodity.convergence_value = 0
        commodity.remove_on_convergence = True
        commodity.visible = False
        commodity.max_value_tuning = date_and_time.SECONDS_PER_WEEK
        commodity.min_value_tuning = 0
        commodity.initial_value = 0
        commodity._time_passage_fixup_type = CommodityTimePassageFixupType.DO_NOT_FIXUP
        cls.runtime_commodity = commodity

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._update_alarm_handle = None
        self._last_update_time = None

    def run(self, callback):
        super().run(callback)
        self._last_update_time = services.time_service().sim_now
        time_span = clock.interval_in_sim_minutes(Career.CAREER_PERFORMANCE_UPDATE_INTERVAL)
        self._update_alarm_handle = alarms.add_alarm(self, time_span, lambda alarm_handle: self._update(), repeating=True)

    def stop(self):
        if self._update_alarm_handle is not None:
            alarms.cancel_alarm(self._update_alarm_handle)
            self._update_alarm_handle = None
        self._update()
        super().stop()

    def _update(self):
        career = self.sim_info.career_tracker.get_at_work_career()
        if career is None:
            logger.error('CareerTone {} trying to update performance when Sim {} not at work', self, self.sim_info, owner='tingyul')
            return
        gig = career.get_current_gig()
        if gig is not None and gig.odd_job_tuning is not None:
            return
        now = services.time_service().sim_now
        elapsed = now - self._last_update_time
        self._last_update_time = now
        career.apply_performance_change(elapsed, self.performance_multiplier)
        career.resend_career_data()
        resolver = SingleSimResolver(self.sim_info)
        for entry in itertools.chain(self.working_sim_periodic_loots, self.sim_filter_periodic_loots):
            entry(self.sim_info, resolver).apply_loots(self.get_sim_filter_gsi_name, elapsed)

    def get_sim_filter_gsi_name(self):
        return str(self)

    def apply_dominant_tone_loot(self):
        resolver = self.get_resolver()
        for loot in self.dominant_tone_loot_actions:
            loot.apply_to_resolver(resolver)

