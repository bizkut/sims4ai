# Decompiled with unpyc3
import operator
import random
from sims4.localization import TunableLocalizedString
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import Tunable, TunableResourceKey, TunableEnumEntry, TunableTuple, TunableInterval, OptionalTunable
from sims4.tuning.tunable_base import ExportModes
from sims4.utils import classproperty, flexmethod
from statistics.base_statistic import BaseStatistic, GalleryLoadBehavior
from statistics.tunable import TunableStatAsmParam
import services
import sims4.resources

class Statistic(BaseStatistic, metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC)):
    INSTANCE_TUNABLES = {'initial_tuning': TunableTuple(description=""" 
            The Initial value for this statistic. Can either be a single
            value, range, or use auto satisfy curve to determine initial
            value.  Range value will take precedence over single value
            range.
            """, _use_stat_value_on_init=Tunable(description="""
                If enabled, we will use the initial tuning to set the
                statistic in the place of other systems (like states).
                Otherwise, those states or systems will set the initial
                value of the statistic (a state linked to this stat for
                example, will set the statistic to whatever default tuning
                is on the state). 
                TLDR: If checked, the statistic sets the
                state. Otherwise, the state sets up this statistic. 
                Note:
                If unchecked, we error if any initial values are tuned as
                they imply that we want to use them.
                """, tunable_type=bool, default=False), _value_range=OptionalTunable(description="""
                If enabled then when we first add this statistic to an object,
                the initial value of the statistic will be set to a random
                value within this interval.
                """, tunable=TunableInterval(description="""
                    An interval that will be used for the initial value of this
                    statistic.
                    """, tunable_type=int, default_lower=0, default_upper=100)), _initial_value=Tunable(description="""
                The initial value for this stat.
                """, tunable_type=int, default=0)), 'stat_asm_param': TunableStatAsmParam.TunableFactory(locked_args={'use_effective_skill_level': True}), 'min_value_tuning': Tunable(description="""
            The minimum value that this statistic can reach.
            """, tunable_type=int, default=0, export_modes=ExportModes.All), 'max_value_tuning': Tunable(description="""
            The maximum value that this statistic can reach.
            """, tunable_type=int, default=100, export_modes=ExportModes.All), 'stat_name': TunableLocalizedString(description="""
            Localized name of this statistic.
            """, allow_none=True, export_modes=ExportModes.All), 'icon': TunableResourceKey(description="""
            Icon to be displayed for the Statistic.
            """, allow_none=True, resource_types=sims4.resources.CompoundTypes.IMAGE), 'persisted_tuning': Tunable(description="""
            Whether this statistic will persist when saving a Sim or an object.
            For example, a Sims's SI score statistic should never persist.
            """, tunable_type=bool, default=True), 'gallery_load_behavior': TunableEnumEntry(description="""
            When owner of commodity is loaded from the gallery, tune this to
            determine if commodity should be loaded or not.
            
            DONT_LOAD = Don't load statistic when owner is coming from gallery
            
            LOAD_ONLY_FOR_OBJECT = Load only if statistic is being added to an
            object.  If this statistic is tuned as a linked stat to a state, make
            sure the state is also marked as gallery persisted. i.e. Statistics
            like fish_freshness or gardening_groth. Switching on this bit has
            performance implications when downloading a lot from the gallery.
            Please discuss with a GPE when setting this tunable.
    
            LOAD_ONLY_FOR_SIM = Load only if statistic is being added to a sim.
            LOAD_FOR_ALL = Always load commodity.  This has the same ramifications
            as LOAD_ONLY_FOR_OBJECT if owner is an object.
            """, tunable_type=GalleryLoadBehavior, default=GalleryLoadBehavior.LOAD_ONLY_FOR_SIM), 'apply_value_to_object_cost': Tunable(description="""
            Whether the value of this statistic should be added to the value of the owner
            of statistic. Affects the price when sold.
            """, tunable_type=bool, default=False)}

    def __init__(self, tracker):
        super().__init__(tracker, self.get_initial_value())
        self._static_modifiers = None
        self._update_modified_value()

    def _update_modified_value(self):
        value = self._value
        default_value = self.default_value
        if self._static_modifiers is not None:
            for modifier in self._static_modifiers:
                value = modifier.apply(value, default_value)
        value = self.clamp(value)
        self._modified_value = value

    @classproperty
    def name(cls):
        return cls.__name__

    @classproperty
    def max_value(cls):
        return cls.max_value_tuning

    @classproperty
    def min_value(cls):
        return cls.min_value_tuning

    @classproperty
    def best_value(cls):
        return cls.max_value

    @classproperty
    def persisted(cls):
        return cls.persisted_tuning

    @classproperty
    def persists_across_gallery_for_state(cls):
        if cls.gallery_load_behavior == GalleryLoadBehavior.LOAD_FOR_ALL or cls.gallery_load_behavior == GalleryLoadBehavior.LOAD_ONLY_FOR_OBJECT:
            return True
        return False

    @classproperty
    def use_stat_value_on_initialization(cls):
        return cls.initial_tuning._use_stat_value_on_init

    @classproperty
    def initial_value(cls):
        return cls.initial_tuning._initial_value

    @classproperty
    def initial_value_range(cls):
        return cls.initial_tuning._value_range

    @classmethod
    def get_initial_value(cls):
        if cls.initial_value_range is None:
            return cls.initial_value
        return random.uniform(cls.initial_value_range.lower_bound, cls.initial_value_range.upper_bound)

    @classproperty
    def default_value(cls):
        return cls.initial_value

    def get_asm_param(self):
        return self.stat_asm_param.get_asm_param(self)

    def add_statistic_static_modifier(self, modifier):
        if self._static_modifiers is None:
            self._static_modifiers = []
        self._static_modifiers.append(modifier)
        self._static_modifiers.sort(key=operator.attrgetter('priority'))
        old_value = self._modified_value
        self._update_modified_value()
        if self._modified_value != old_value:
            self._notify_change(old_value, None)

    def remove_statistic_static_modifier(self, modifier):
        if self._static_modifiers is not None and modifier in self._static_modifiers:
            self._static_modifiers.remove(modifier)
            if not self._static_modifiers:
                self._static_modifiers = None
            old_value = self._modified_value
            self._update_modified_value()
            if self._modified_value != old_value:
                self._notify_change(old_value, None)

    def set_value(self, value:float, from_load:bool=False, **kwargs) -> None:
        old_value = self._modified_value
        self._value = value
        self._clamp()
        self._update_modified_value()
        self._notify_change(old_value, value, from_load=from_load)

    def _add_value(self, amount, **kwargs):
        new_value = self._value + amount
        self.set_value(new_value, **kwargs)

    @flexmethod
    def get_value(cls, inst):
        if inst is not None:
            return inst._modified_value
        else:
            return cls.default_value

    @flexmethod
    def get_raw_value(cls, inst) -> float:
        if inst is not None:
            return inst._value
        else:
            return cls.default_value

    @classproperty
    def valid_for_stat_testing(cls):
        return True

