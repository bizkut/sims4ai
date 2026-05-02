# Decompiled with unpyc3
from __future__ import annotations
import operator
from sims.sim_info_types import Age
from sims4.localization import TunableLocalizedString
from sims4.math import Threshold
from sims4.tuning.tunable import Tunable, OptionalTunable, TunableReference, TunableEnumEntry, TunableList, TunableTuple, TunableInterval, TunableSimMinute
from sims4.tuning.tunable_base import GroupNames
from singletons import UNSET
from statistics.base_statistic import GalleryLoadBehavior
from tag import Tag
from ui.ui_dialog_notification import TunableUiDialogNotificationSnippet
import services
import sims4.tuning.tunable
import sims4.utils
import statistics.continuous_statistic
import statistics.tunable
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
logger = sims4.log.Logger('ContinuousStatisticTuning', default_owner='msantander')

class _DecayOverrideNode:

    def __init__(self, lower_bound, upper_bound, decay_override, initial_delay_override=UNSET, final_delay_override=UNSET):
        self.lower_bound = lower_bound
        self.upper_bound = upper_bound
        self.decay_override = decay_override
        self.initial_delay_override = initial_delay_override
        self.final_delay_override = final_delay_override

    def __repr__(self):
        return '_DecayOverrideNode: {} from {} to {}'.format(self.decay_override, self.lower_bound, self.upper_bound)

class TunedContinuousStatistic(statistics.continuous_statistic.ContinuousStatistic):
    INSTANCE_SUBCLASSES_ONLY = True
    INSTANCE_TUNABLES = {'decay_rate': sims4.tuning.tunable.TunableRange(description="""
            The decay rate for this stat (per sim minute).
            """, tunable_type=float, default=0.001, minimum=0.0, tuning_group=GroupNames.CORE), '_interval_decay_rates': TunableList(description="""
            A list of decay rate overrides.  Whenever the value of the stat
            falls into this range, the decay rate is overridden with the value
            specified. This overrides the base decay, so all decay modifiers
            will still apply. The ranges are inclusive on the lower bound and
            exclusive on the upper bound.  Overlapping values are not allowed
            and will behave in an undefined manner.
            """, tunable=TunableTuple(description="""
                The interval/decay_override pair.
                """, interval=TunableInterval(description="""
                    The range at which this override will apply.  It is inclusive
                    on the lower bound and exclusive on the upper bound.
                    """, tunable_type=float, default_lower=-100, default_upper=100), decay_override=Tunable(description="""
                    The value that the base decay will be overridden with.
                    """, tunable_type=float, default=0.0)), tuning_group=GroupNames.CORE), 'delayed_decay_rate': OptionalTunable(description="""
            When enabled contains the tuning for delayed decay. Delayed decay
            is decay that happens if the value of the commodity hasn't changed
            in some time.
            """, tunable=TunableTuple(description="""
                All of the tuning for delayed decay rate.
                """, initial_delay=TunableSimMinute(description="""
                    Time, in sim minutes, before the warning that a decay will
                    start will be shown.
                    """, default=30, minimum=0), final_delay=TunableSimMinute(description="""
                    Tim, in sim minutes, after the warning is shown that the
                    decay will actually begin.
                    """, default=30, minimum=0), delayed_decay_rate=sims4.tuning.tunable.TunableRange(description="""
                    The decay rate for this stat that starts after a delayed
                    amount of time where the value of the skill does not change.
                    """, tunable_type=float, default=0.001, minimum=0.0), decay_warning=OptionalTunable(description="""
                    If enabled, the notification to show to warn the user that
                    a specific statistic is about to start decaying.
                    """, tunable=TunableUiDialogNotificationSnippet(), enabled_by_default=True), decay_rate_overrides=TunableList(description="""
                    A list of decay rate overrides.  Whenever the value of the 
                    stat falls into this range, the decay rate is overridden 
                    with the value specified. This overrides the base decay, 
                    so all decay modifiers will still apply. The ranges are 
                    inclusive on the lower bound and exclusive on the upper 
                    bound.  Overlapping values are not allowed and will behave 
                    in an undefined manner.
                    """, tunable=TunableTuple(description="""
                        The interval/decay_override pair.
                        """, interval=TunableInterval(description="""
                            The range at which this override will apply.  It is 
                            inclusive on the lower bound and exclusive on the 
                            upper bound.
                            """, tunable_type=float, default_lower=-100, default_upper=100), decay_override=Tunable(description="""
                            The value that the base decay will be overridden with.
                            """, tunable_type=float, default=0.0), initial_delay_override=TunableSimMinute(description="""
                            The override for how long, in Sim Minutes, the 
                            initial delay is before the warning is given about 
                            decay starting.
                            """, default=30, minimum=0), final_delay_override=TunableSimMinute(description="""
                            The override for how long, in Sim Minutes, the 
                            final delay is before the actual decay begins, 
                            after displaying the warning.
                            """, default=30, minimum=0))), npc_decay=Tunable(description="""
                    By default decay doesn't happen for NPC sims. If enabled
                    this will turn on decay of this statistic for NPC sims.
                    """, tunable_type=bool, default=False)), tuning_group=GroupNames.CORE), '_default_convergence_value': Tunable(description="""
            The value toward which the stat decays.
            """, tunable_type=float, default=0.0, tuning_group=GroupNames.CORE), 'stat_asm_param': statistics.tunable.TunableStatAsmParam.TunableFactory(tuning_group=GroupNames.SPECIAL_CASES), 'min_value_tuning': Tunable(description="""
            The minimum value for this stat.
            """, tunable_type=float, default=-100, tuning_group=GroupNames.CORE), 'max_value_tuning': Tunable(description="""
            The maximum value for this stat.
            """, tunable_type=float, default=100, tuning_group=GroupNames.CORE), 'initial_value': Tunable(description="""
            The initial value for this stat.
            """, tunable_type=float, default=0.0, tuning_group=GroupNames.CORE), 'persisted_tuning': Tunable(description="""
            Whether this statistic will persist when saving a Sim or an object.
            For example, a Sims's SI score statistic should never persist.
            """, tunable_type=bool, default=True, tuning_group=GroupNames.SPECIAL_CASES), 'communicable_by_interaction_tag': OptionalTunable(description="""
            List of Tag and loot pairs that will trigger if either the actor or
            target of an interaction has this statistic to give the first loot
            whose tag matches any tag on the interaction.
            
            So you could do one loot for high risk socials, (tagged as such) a
            different loot for low risk socials (tagged as such) a third loot
            for high risk object interactions (licking bowl, maybe?), and
            fourth loot for low risk object interaction
            \"generically using an object\".
            """, tunable=TunableList(tunable=TunableTuple(tag=TunableEnumEntry(description="""
                        Tag on interaction required to apply this loot.
                        """, tunable_type=Tag, default=Tag.INVALID), loot=TunableReference(description="""
                        The loot to give.
                        """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',)))), tuning_group=GroupNames.SPECIAL_CASES), 'gallery_load_behavior': TunableEnumEntry(description="""
            When owner of commodity is loaded from the gallery, tune this to
            determine if commodity should be loaded or not.
            
            DONT_LOAD = Don't load statistic when owner is coming from gallery
            
            LOAD_ONLY_FOR_OBJECT = Load only if statistic is being added to an
            object.  If this statistic is tuned as a linked stat to a state,
            make sure the state is also marked as gallery persisted. i.e.
            Statistics like fish_freshness or gardening_groth. Switching on
            this bit has performance implications when downloading a lot from
            the gallery. Please discuss with a GPE when setting this tunable.
    
            LOAD_ONLY_FOR_SIM = Load only if statistic is being added to a sim.
            LOAD_FOR_ALL = Always load commodity.  This has the same
            ramifications as LOAD_ONLY_FOR_OBJECT if owner is an object.
            """, tunable_type=GalleryLoadBehavior, default=GalleryLoadBehavior.LOAD_ONLY_FOR_SIM, tuning_group=GroupNames.SPECIAL_CASES), 'stat_name': TunableLocalizedString(description="""
            Localized name of this statistic.
            """, allow_none=True), '_send_telemetry_on_decay_rate_change': Tunable(description="""
            If True, we will send telemetry when this statistic changes its decay rate.
            By default, we are not sending this telemetry since it's too spammy.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.SPECIAL_CASES)}

    @classmethod
    def _verify_tuning_callback(cls):
        if cls._interval_decay_rates and cls.delayed_decay_rate is not None:
            logger.error("""A Continous Statistic ({}) has tuned interval decay rates 
            and tuned delayed decay rates. This is not supported. The interval rates 
            will always be used and the delayed decay rate will never work. 
            Please choose one or the other or see a GPE if you really need this
            to work for some reason. rfleig """, cls)

    def __init__(self, tracker, initial_value):
        super().__init__(tracker, initial_value)
        self._decay_override_calllback_handles = None
        self._interval_decay_rates_override = None
        self._decay_enabled_override = None
        self._cached_decay_enabled = self._decay_enabled
        if self._tracker is not None and not self._tracker.suppress_callback_setup_during_load:
            self._create_new_override_callbacks()

    @sims4.utils.classproperty
    def max_value(cls):
        return cls.max_value_tuning

    @sims4.utils.classproperty
    def min_value(cls):
        return cls.min_value_tuning

    @sims4.utils.classproperty
    def best_value(cls):
        return cls.max_value

    @classmethod
    def get_initial_value(cls):
        return cls.initial_value

    def get_asm_param(self):
        return self.stat_asm_param.get_asm_param(self)

    @sims4.utils.classproperty
    def persisted(cls):
        return cls.persisted_tuning

    @sims4.utils.classproperty
    def persists_across_gallery_for_state(cls):
        if cls.gallery_load_behavior == GalleryLoadBehavior.LOAD_FOR_ALL or cls.gallery_load_behavior == GalleryLoadBehavior.LOAD_ONLY_FOR_OBJECT:
            return True
        return False

    @classmethod
    def _tuning_loaded_callback(cls):
        cls._interval_decay_rates_list = cls._initialize_interval_decay_rates_list(cls._interval_decay_rates, cls.decay_rate)
        if cls.delayed_decay_rate:
            cls._delayed_decay_override_list = cls._initialize_interval_decay_rates_list(cls.delayed_decay_rate.decay_rate_overrides, cls.delayed_decay_rate.delayed_decay_rate, delay=True)

    @classmethod
    def _initialize_interval_decay_rates_list(cls, override_tuning, default_decay, delay=False):
        if not override_tuning:
            return ()
        if delay:
            decay_override_list = [_DecayOverrideNode(override_data.interval.lower_bound, override_data.interval.upper_bound, override_data.decay_override, override_data.initial_delay_override, override_data.final_delay_override) for override_data in override_tuning]
        else:
            decay_override_list = [_DecayOverrideNode(override_data.interval.lower_bound, override_data.interval.upper_bound, override_data.decay_override) for override_data in override_tuning]
        decay_override_list.sort(key=lambda node: node.lower_bound)
        final_decay_override_list = []
        last_lower_bound = cls.max_value + 1
        for node in reversed(decay_override_list):
            if last_lower_bound > node.upper_bound:
                default_node = _DecayOverrideNode(node.upper_bound, last_lower_bound, default_decay)
                final_decay_override_list.insert(0, default_node)
            elif last_lower_bound < node.upper_bound:
                logger.error('Tuning error: two nodes are overlapping in continuous statistic decay overrides: {}', cls)
                node.upper_bound = last_lower_bound
            final_decay_override_list.insert(0, node)
            last_lower_bound = node.lower_bound
        if final_decay_override_list and final_decay_override_list[0].lower_bound > cls.min_value:
            default_node = _DecayOverrideNode(cls.min_value, final_decay_override_list[0].lower_bound, default_decay)
            final_decay_override_list.insert(0, default_node)
        return tuple(final_decay_override_list)

    def fixup_callbacks_during_load(self):
        super().fixup_callbacks_during_load()
        self._remove_decay_override_callbacks()
        self._create_new_override_callbacks()

    def set_interval_decay_rate_override(self, new_interval_decay_rates:'List[Any]') -> 'None':
        self._interval_decay_rates_override = self._initialize_interval_decay_rates_list(new_interval_decay_rates, self.decay_rate)
        self._on_decay_rate_override_changed(None)

    def clear_interval_decay_rate_override(self) -> 'None':
        self._interval_decay_rates_override = None
        self._on_decay_rate_override_changed(None)

    def set_decay_enabled_override(self, value:'bool') -> 'None':
        if value and self._decay_enabled_override is None:
            self._cached_decay_enabled = self._decay_enabled
        self._decay_enabled_override = value
        super()._set_decay_enabled(self._decay_enabled_override)

    def clear_decay_enabled_override(self) -> 'None':
        self._decay_enabled_override = None
        super()._set_decay_enabled(self._cached_decay_enabled)

    def _get_decay_enabled(self) -> 'bool':
        if self._decay_enabled_override is not None:
            return self._decay_enabled_override
        return super()._get_decay_enabled()

    def _set_decay_enabled(self, value:'bool') -> 'None':
        if self._decay_enabled_override is not None:
            self._cached_decay_enabled = value
        else:
            super()._set_decay_enabled(value)

    def _add_decay_override_callbacks(self, override_data, callback):
        if not override_data:
            return
        self._decay_override_calllback_handles = []
        value = self.get_value()
        for override in override_data:
            if value >= override.lower_bound and value < override.upper_bound:
                threshold = Threshold(override.lower_bound, operator.lt)
                self._decay_override_calllback_handles.append(self.create_and_add_callback_listener(threshold, callback))
                threshold = Threshold(override.upper_bound, operator.ge)
                self._decay_override_calllback_handles.append(self.create_and_add_callback_listener(threshold, callback))
                break

    def _remove_decay_override_callbacks(self):
        if not self._decay_override_calllback_handles:
            return
        for callback_listener in self._decay_override_calllback_handles:
            self.remove_callback_listener(callback_listener)
        self._decay_override_calllback_handles.clear()

    def _try_get_decay_node_in_interval(self, interval:'List[_DecayOverrideNode]') -> 'Optional[_DecayOverrideNode]':
        value = self.get_value()
        for override in interval:
            if override.lower_bound <= value < override.upper_bound:
                return override

    def _on_decay_rate_override_changed(self, _):
        override = self._try_get_decay_node_in_interval(self._try_get_active_decay_rates_list())
        if override is None:
            logger.error('No node found for stat value of {} on {}', self.get_value(), self)
            return
        self._remove_decay_override_callbacks()
        old_value = self.get_decay_rate()
        self._decay_rate_override = override.decay_override
        new_value = self.get_decay_rate()
        self._create_new_override_callbacks()
        if old_value != new_value:
            if self._send_telemetry_on_decay_rate_change:
                self._send_decay_rate_changed_telemetry(old_value, new_value)
            if self.is_visible:
                self.send_commodity_progress_msg(is_rate_change=True)

    def _on_delayed_decay_rate_override_changed(self, _):
        override = self._try_get_decay_node_in_interval(self._delayed_decay_override_list)
        if override is None:
            logger.error('No node found for stat value of {} on {}', self.get_value(), self)
            return
        self._remove_decay_override_callbacks()
        old_value = self.get_decay_rate()
        self._delayed_decay_rate_override = override.decay_override
        self._initial_delay_override = override.initial_delay_override
        self._final_delay_override = override.final_delay_override
        new_value = self.get_decay_rate()
        self._create_new_override_callbacks()
        if old_value != new_value and self._send_telemetry_on_decay_rate_change:
            self._send_decay_rate_changed_telemetry(old_value, new_value)

    def _send_decay_rate_changed_telemetry(self, old_value:'float', new_value:'float') -> 'None':
        pass

    def _try_get_active_decay_rates_list(self) -> 'Optional[List[_DecayOverrideNode]]':
        if self._interval_decay_rates_override is not None:
            return self._interval_decay_rates_override
        if self._interval_decay_rates:
            return self._interval_decay_rates_list
        elif self.delayed_decay_rate is not None and self.delayed_decay_rate.decay_rate_overrides:
            return self._delayed_decay_override_list

    def _try_get_active_change_callback(self) -> 'Optional[Callable[[Any], None]]':
        if self._interval_decay_rates_override is not None:
            return self._on_decay_rate_override_changed
        if self._interval_decay_rates:
            return self._on_decay_rate_override_changed
        elif self.delayed_decay_rate is not None and self.delayed_decay_rate.decay_rate_overrides:
            return self._on_delayed_decay_rate_override_changed

    def _create_new_override_callbacks(self):
        active_list = self._try_get_active_decay_rates_list()
        active_callback = self._try_get_active_change_callback()
        if active_list is not None and active_callback is not None:
            self._add_decay_override_callbacks(active_list, active_callback)
        self._update_callback_listeners()

    def is_valid_for_age(self, age:'Age') -> 'bool':
        return True

