# Decompiled with unpyc3
from sims.sim_info_types import Age
from sims4.tuning.tunable import HasTunableSingletonFactory, AutoFactoryInit, Tunable, TunableMapping, TunableEnumEntry
from snippets import define_snippet

class CrossAgeTuning(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'default_value': Tunable(description="""
            The default value, if the mapping requested is not found in the cross age tuning.
            For example:
            - for multipliers, you would want to set this to 1
            - for modifiers which are additive, you would want to set this to 0 
            """, tunable_type=float, default=1), 'cross_age_tuning': TunableMapping(description="""
            A mapping of subject's age to another map of target's age to a tuned value.
            """, key_name='subject_age', key_type=TunableEnumEntry(description="""
                The subject's age.
                """, tunable_type=Age, default=Age.ADULT), value_name='target_age_to_multiplier', value_type=TunableMapping(description="""
                The data associated with the subject's age.

                Contains a map of the target's age to a multiplier.
                """, key_name='target_age', key_type=TunableEnumEntry(description="""
                    The target's age.
                    """, tunable_type=Age, default=Age.ADULT), value_name='multiplier', value_type=Tunable(description="""
                    The tuned value when this is the target's age.
                    """, tunable_type=float, default=1)))}

    def get_value(self, subject_age, target_age):
        target_mapping = self.cross_age_tuning.get(subject_age, None)
        if target_mapping is None:
            return self.default_value
        target_value = target_mapping.get(target_age, self.default_value)
        return target_value

(_, CrossAgeTuningSnippet) = define_snippet('cross_age_tuning', CrossAgeTuning.TunableFactory())
