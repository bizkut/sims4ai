# Decompiled with unpyc3
from sims4.tuning.tunable import AutoFactoryInit, HasTunableSingletonFactory, TunableVariant, TunableReference
import services
import sims4.resources

class _PostureValidator(HasTunableSingletonFactory, AutoFactoryInit):

    def __eq__(self, other):
        if type(self) is not type(other):
            return False
        return self.__dict__ == other.__dict__

    def __hash__(self):
        return hash(self.__dict__)

class PostureValidatorTest(_PostureValidator):
    FACTORY_TUNABLES = {'test_set': TunableReference(description="""
            This test set is provided with a DoubleSimResolver. The Actor
            participant is the transitioning Sim. The Object/TargetSim
            participant is the posture container we're testing against.
            
            Should the test fail, the posture transition is deemed invalid and
            is discarded.
            """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('TestSetInstance',))}

    def __call__(self, resolver):
        return self.test_set(resolver)

class TunablePostureValidatorVariant(TunableVariant):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, test=PostureValidatorTest.TunableFactory(), default='test', **kwargs)

