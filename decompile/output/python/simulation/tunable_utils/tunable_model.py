# Decompiled with unpyc3
from sims4.tuning.tunable import TunableSingletonFactory, AutoFactoryInit, HasTunableSingletonFactory, TunableResourceKey, TunableReference, Tunable, TunableVariant, OptionalTunable
import services
import sims4.log
import sims4.resources
logger = sims4.log.Logger('Objects', default_owner='epanero')

class TunableModel(TunableSingletonFactory):

    class _ModelFromResource(AutoFactoryInit, HasTunableSingletonFactory):
        FACTORY_TUNABLES = {'model': TunableResourceKey(description="""
                The model's resource.
                """, resource_types=(sims4.resources.Types.MODEL,))}

        def get_model(self):
            return self.model

    class _ModelFromDefinition(AutoFactoryInit, HasTunableSingletonFactory):
        FACTORY_TUNABLES = {'definition': TunableReference(description="""
                The model's definition. 
                """, manager=services.definition_manager()), 'apply_definition': Tunable(description="""
                If set, the definition is also swapped. Otherwise, only the
                model is swapped.
                """, tunable_type=bool, default=False)}

        def get_model(self):
            if self.apply_definition:
                return self.definition
            return self.definition.get_model(index=0)

    @staticmethod
    def _factory(model):
        return model.get_model()

    FACTORY_TYPE = _factory

    def __init__(self, **kwargs):
        super().__init__(model=TunableVariant(description="""
                Define the model to use.
                """, from_resource=TunableModel._ModelFromResource.TunableFactory(), from_definition=TunableModel._ModelFromDefinition.TunableFactory(), default='from_resource'), **kwargs)

class TunableModelOrDefault(OptionalTunable):

    def __init__(self, **kwargs):
        super().__init__(disabled_name='set_to_default_model', enabled_name='set_to_custom_model', tunable=TunableModel(description="""
                Specify the model to use.
                """), **kwargs)

