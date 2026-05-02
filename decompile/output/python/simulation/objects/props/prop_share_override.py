# Decompiled with unpyc3
import itertools
from sims4.tuning.tunable import AutoFactoryInit, HasTunableSingletonFactory, Tunable, TunableList, TunableVariant, OptionalTunable

class PropShareOverride(HasTunableSingletonFactory, AutoFactoryInit):

    class _PropShareKeyActor(HasTunableSingletonFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'actor_name': Tunable(description="""
                The actor that is to be used as a key.
                """, tunable_type=str, default='x')}

        def get_resolved_key(self, asm):
            return asm.get_actor_by_name(self.actor_name)

    class _PropShareKeyParameter(HasTunableSingletonFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'actor_name': OptionalTunable(description="""
                The actor for which this parameter's value is to be used.
                """, tunable=Tunable(description="""
                    The actor name.
                    """, tunable_type=str, default='x'), enabled_name='Specified', disabled_name='Global'), 'parameter_name': Tunable(description="""
                The parameter whose value is to be used.
                """, tunable_type=str, default=None)}

        def get_resolved_key(self, asm):
            for (key, param_value) in itertools.chain.from_iterable(d.items() for d in asm.get_all_parameters()):
                if not isinstance(key, str):
                    if key[1] != self.actor_name:
                        continue
                    key = key[0]
                if key != self.parameter_name:
                    continue
                return param_value

    class _PropShareKeyStringLiteral(HasTunableSingletonFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'literal': Tunable(description="""
                The literal string that is to be used as a key.
                """, tunable_type=str, default='')}

        def get_resolved_key(self, asm):
            return self.literal

    FACTORY_TUNABLES = {'key': TunableList(description="""
            A list of elements that form the key for this share. For keys that
            are identical, props are shared.
            """, tunable=TunableVariant(actor=_PropShareKeyActor.TunableFactory(), parameter=_PropShareKeyParameter.TunableFactory(), literal=_PropShareKeyStringLiteral.TunableFactory(), default='actor'), minlength=1)}

    def get_prop_share_key(self, asm):
        return tuple(key.get_resolved_key(asm) for key in self.key)

