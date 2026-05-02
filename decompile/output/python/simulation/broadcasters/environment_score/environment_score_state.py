# Decompiled with unpyc3
from objects.components.needs_state_value import NeedsStateValue
from sims4.tuning.tunable import HasTunableFactory, AutoFactoryInit, TunableMapping, TunableReference
from statistics.mood import TunableEnvironmentScoreModifiers
import objects
import services
import sims4

class EnvironmentScoreState(HasTunableFactory, AutoFactoryInit, NeedsStateValue):
    FACTORY_TUNABLES = {'base_modifiers': TunableEnvironmentScoreModifiers.TunableFactory(description="""
            Modifiers for this object's Environment Score based on it's Client State.
            
            Example: Broken objects should emit a negative environment score and should
            have an added negative modifier.
            
            Example: Blooming Flowers should emit a positive emotion when they are blooming
            """), 'trait_modifiers': TunableMapping(description="""
                Each trait can put modifiers on any number of moods as well as the negative environment scoring.
                
                Example: Neat trait could set the negative score multiplier
                to 2 for spoiled/dirty/broken objects.
                
                Example: For a dirty object, a Sim with the Slob trait
                could set the negative score multiplier to 0, and even set
                the happy mood to +2.
                """, key_type=TunableReference(description="""
                    The Trait that the Sim must have to enable these modifiers.
                    """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True), value_type=TunableEnvironmentScoreModifiers.TunableFactory(description="""
                    The Environmental Score modifiers for a particular trait.
                    """), key_name='trait', value_name='modifiers')}

    def __init__(self, target, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.target = target

    def start(self, *_, **__):
        if self.target.environmentscore_component is None:
            self.target.add_dynamic_component(objects.components.types.ENVIRONMENT_SCORE_COMPONENT)
        if self.target.environmentscore_component is not None:
            self.target.environmentscore_component.add_state_environment_score(self)

    def stop(self, *_, **__):
        env_score_component = self.target.environmentscore_component
        if env_score_component is not None:
            env_score_component.remove_state_environment_score(self)

