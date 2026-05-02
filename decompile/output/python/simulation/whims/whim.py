# Decompiled with unpyc3
import services
import sims4
from objects.mixins import SuperAffordanceProviderMixin, TargetSuperAffordanceProviderMixin
from sims4.localization import TunableLocalizedStringFactory
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import TunableReference, TunableEnumEntry, Tunable, OptionalTunable, TunableList, TunableTuple
from whims.whims_tracker import WhimType
logger = sims4.log.Logger('Whims', default_owner='mjuskelis')

class TunableWeightedWhimCollection(TunableList):

    def __init__(self, description, **kwargs):
        super().__init__(description=description, tunable=TunableWeightedWhimReference())

    def entries_by_whim_type_gen(self, whim_type):
        for entry in self:
            if entry is not None and entry.whim is not None and entry.whim.type is whim_type:
                yield entry

class TunableWeightedWhimReference(TunableTuple):

    def __init__(self, **kwargs):
        super().__init__(weight=Tunable(description="""
                A higher number means a higher chance of being selected.
                """, tunable_type=float, default=1.0), whim=TunableReference(description="""
                The whim that will be used when selecting this entry.
                """, manager=services.get_instance_manager(sims4.resources.Types.WHIM), pack_safe=True))

class Whim(SuperAffordanceProviderMixin, TargetSuperAffordanceProviderMixin, metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.WHIM)):
    INSTANCE_TUNABLES = {'goal': TunableReference(description="""
            The goal for this whim.
            """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_GOAL)), 'type': TunableEnumEntry(description="""
            The type of whim that this whim is.
            """, tunable_type=WhimType, default=WhimType.INVALID, invalid_enums=(WhimType.INVALID,)), 'fluff_description': TunableLocalizedStringFactory(description="""
            A description of the whim from the owning sim's perspective.
            For example, if the whim is \"buy a pool\", the fluff description might be
            \"I've always wanted to swim in my own backyard. I should get a pool.\"
            """), 'chaining_whimset_chance_multiplier': OptionalTunable(description="""
            When this whim completes and if this field is tuned,
            we will multiply this whim's source whimset's
            'chance to be picked' by this multiplier. This
            allows us to have a higher chance of \"chaining\"
            whims from the same whimset, without outright
            forcing it.
            """, tunable=Tunable(description="""
                The multiplier to apply to the whimset's
                'chance to be picked'.
                """, tunable_type=float, default=1.0)), 'commodity': OptionalTunable(description="""
            If set, this whim will give a commodity when enabled.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Commodity',)))}

    @classmethod
    def _verify_tuning_callback(cls):
        if cls.commodity and cls.commodity.persisted_tuning:
            logger.error('Commodity {0} tuned in whim {1} should not be set to persist.', cls.commodity, cls)

