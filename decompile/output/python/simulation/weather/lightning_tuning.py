# Decompiled with unpyc3
from broadcasters.broadcaster_request import BroadcasterRequest
from sims4.tuning.tunable import TunableTuple, TunableRange, TunableReference, TunableList, TunablePercent, TunablePackSafeReference, TunableRealSecond
from tag import TunableTags
from vfx import PlayEffect
import services
import sims4.resources

class LightningTuning:
    ACTIVE_LIGHTNING = TunableTuple(description="""
        Active Lightning Tuning
        """, weights=TunableTuple(description="""
            Weights for striking various objects.
            """, weight_terrain=TunableRange(description="""
                Weighted chance of striking terrain versus other locations.
                """, tunable_type=float, default=1.0, minimum=0.0), weight_object=TunableRange(description="""
                Weighted chance of striking non-Sim objects versus other locations.
                """, tunable_type=float, default=1.0, minimum=0.0), weight_sim=TunableRange(description="""
                Weighted chance of striking Sims versus other locations.
                """, tunable_type=float, default=1.0, minimum=0.0)))
    STRIKE_TERRAIN_TUNING = TunableTuple(description="""
        Tuning for when we want a lightning bolt to strike the ground.
        """, effect_off_lot=PlayEffect.TunableFactory(description="""
            The effect we want to spawn at the terrain location if it is off
            lot.
            """), effect_on_lot=PlayEffect.TunableFactory(description="""
            The effect we want to spawn at the object's location if it is on
            lot. This will also have a scorch mark associated with it.
            """), scorch_mark_delay=TunableRealSecond(description="""
            The delay, in real seconds, before we place a scorch mark for on-
            lot lightning strikes.
            """, default=0), create_object_tuning=TunableTuple(description="""
            Tuning related to creating objects when lightning strikes the
            ground.
            """, chance=TunablePercent(description="""
                Chance to spawn one of the objects tuned here when lightning
                strikes the terrain.
                """, default=10), definition_weights=TunableList(description="""
                List of definitions and their weighted chance of being created
                at the location of the lightning strike.
                """, tunable=TunableTuple(description="""
                    The object definition and weighted chance of it being
                    created.
                    """, weight=TunableRange(description="""
                        The weighted chance of creating this object.
                        """, tunable_type=float, default=1.0, minimum=0.0), definition=TunableReference(description="""
                        The object we want to create at the strike location.
                        """, manager=services.definition_manager())))), broadcaster=BroadcasterRequest.TunableFactory(description="""
            The broadcaster we want to fire when a lightning bolt strikes the
            terrain.
            """))
    STRIKE_OBJECT_TUNING = TunableTuple(description="""
        Tuning for when we want a lightning bolt to strike an object.
        
        For an object to be considered for a lightning strike, it must have one
        of the tags tuned here. We will increase its chance based on lightning
        multiplier tuning on it's Weather Aware Component if it has one, and
        apply both the generic loot tuned here, as well as any loot that is
        registered for Struck By Lightning.
        """, effect=PlayEffect.TunableFactory(description="""
            The effect we want to spawn at the object's location.
            """), scorch_mark_delay=TunableRealSecond(description="""
            The delay, in real seconds, before we place a scorch mark for on-
            lot lightning strikes.
            """, default=0), generic_loot_on_strike=TunableList(description="""
            Loot to apply to all objects when struck by lightning.
            
            Objects that have a weather aware component can tune loot when
            listening for Struck By Lightning.
            """, tunable=TunableReference(description="""
                A loot action to apply to the object struck by lightning.
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION))), tags=TunableTags(description="""
            A set of tags that determine if an object can be struck by
            lightning. Each object has a weight of 1 to be struck by lightning,
            but can be multiplied in the weather aware component to give
            preference to electronics, etc.
            """), broadcaster=BroadcasterRequest.TunableFactory(description="""
            The broadcaster we want to fire when a lightning bolt strikes an
            object.
            """))
    STRIKE_SIM_TUNING = TunableTuple(description="""
        Tuning for when we want a lightning bolt to strike a Sim.
        """, affordance=TunablePackSafeReference(description="""
            The interaction to push on a Sim that is struck by lightning.
            """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION)))

