# Decompiled with unpyc3
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import TunableReference, TunableList, Tunable, OptionalTunable, TunableTuple, TunableRange
from sims4.tuning.tunable_hash import TunableStringHash32
import services
import sims4.resources
logger = sims4.log.Logger('Conditional Layer')

class ConditionalLayer(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.CONDITIONAL_LAYER)):
    INSTANCE_TUNABLES = {'layer_name': TunableStringHash32(description="""
            The name of the layer that will be loaded.
            World Building should tell you what this should be.
            """), 'client_only': Tunable(description="""
            If checked, this layer is loaded as a client side layer. All 
            objects on the layer will exist as scene models only and have no
            gameplay (e.g. no interactions, no footprint).
            
            This is useful for layers that are purely decorative. And unlike
            regular game objects, client side objects can be placed outside of
            routable/interactable areas, e.g. decorative cards in the distance.
            
            We do not support mixing game objects and client only objects on
            the same layer. Please separate them out onto their on layers.
            """, tunable_type=bool, default=False), 'fade_data': OptionalTunable(description="""
            If enabled, the conditional layer will fade in rather than pop.
            """, tunable=TunableTuple(fade_duration=Tunable(description="""
                    The duration of the fade in sim minutes.
                    """, tunable_type=float, default=10.0), delay_min=TunableRange(description="""
                    The minimum length of the fade delay in sim minutes.
                    """, tunable_type=float, default=10.0, minimum=0.0), delay_max=TunableRange(description="""
                    The maximum length of the fade delay in sim minutes.
                    """, tunable_type=float, default=20.0, minimum=0.0)))}

    @classmethod
    def _verify_tuning_callback(cls):
        if cls.fade_data is not None and cls.fade_data.delay_min >= cls.fade_data.delay_max:
            logger.error('The fade data for {} has a delay min ({}) greater than the delay max ({}). This is not allowed.', cls, cls.fade_data.delay_min, cls.fade_data.delay_max)

