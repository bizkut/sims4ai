# Decompiled with unpyc3
from event_testing.resolver import DoubleSimResolver
from interactions.utils.loot_basic_op import BaseLootOperation, BaseTargetedLootOperation
from sims4.tuning.tunable import TunableReference, TunableSet
import services
import sims4.resources

class LoopingLootOp(BaseLootOperation):
    FACTORY_TUNABLES = {'loots_to_apply': TunableSet(description="""
            A list of loot action references to apply to each of the objects 
            specified by the subject participant type on this loop.
            """, tunable=TunableReference(description="""
                A reference to a loot to apply to any object returned by 
                the specified ParticipantType in Subject. To reference the new
                object that is the current object in the loop use the
                ParticipantType.OBJECT option.
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION)))}

    def __init__(self, *args, loots_to_apply=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.loots_to_apply = loots_to_apply

    def _apply_to_subject_and_target(self, subject, target, resolver):
        new_resolver = resolver.interaction.get_resolver(target=subject)
        for loot in self.loots_to_apply:
            loot.apply_to_resolver(new_resolver)

class LoopingLootOpWithTarget(BaseTargetedLootOperation):
    FACTORY_TUNABLES = {'loots_to_apply': TunableSet(description="""
            A list of loot action references to apply to each of the objects 
            specified by the subject participant type on this loop.
            """, tunable=TunableReference(description="""
                A reference to a loot to apply to any object returned by 
                the specified ParticipantType in Subject. To reference the new
                object that is the current object in the loop use the
                ParticipantType.OBJECT option.
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION)))}

    def __init__(self, *args, loots_to_apply=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.loots_to_apply = loots_to_apply

    def _apply_to_subject_and_target(self, subject, target, resolver):
        new_resolver = DoubleSimResolver(subject, target)
        for loot in self.loots_to_apply:
            loot.apply_to_resolver(new_resolver)

