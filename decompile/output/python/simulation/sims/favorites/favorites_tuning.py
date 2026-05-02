# Decompiled with unpyc3
import services
from animation.tunable_animation_overrides import TunableAnimationOverrides
from sims4.tuning.tunable import TunableReference, TunableList, TunableSet, TunableTuple

class FavoritesTuning:
    FAVORITES_ANIMATION_OVERRIDES = TunableList(description="""
        A list of favorite object definitions and animation overrides. These will
        be applied any time one of these favorites is used (currently only with 
        prop overrides).
        """, tunable=TunableTuple(description="""
            A set of favorite object definitions and animation overrides to apply
            when one of those definitions is used as a favorite.
            """, favorite_definitions=TunableSet(description="""
                A set of object definitions. If any object in this set is used as a 
                favorite, the corresponding Animation Overrides will be applied.
                """, tunable=TunableReference(description="""
                    The definition of the favorite.
                    """, manager=services.definition_manager(), pack_safe=True)), animation_overrides=TunableAnimationOverrides(description="""
                Any animation overrides to use when one of the listed favorite 
                objects is used. Currently, this only applies to prop overrides.
                """)))

