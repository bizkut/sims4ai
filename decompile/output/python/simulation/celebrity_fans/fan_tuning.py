# Decompiled with unpyc3
from sims4.resources import Types
from sims4.tuning.tunable import TunablePackSafeReference, TunableSet, TunableReference
from sims4.utils import classproperty
from tag import TunableTag
import services

class FanTuning:
    FANNABLE_CELEBRITY_SITUATION = TunablePackSafeReference(description="""
        Situation that will store all celebrity Sims that can be used to
        spawn fan or stan situations. 
        """, manager=services.get_instance_manager(Types.SITUATION), class_restrictions='FannableCelebritySimsSituation')
    FAN_TARGETTING_TAG = TunableTag(description="""
        Tag applied to celebrities that can be targeted by fans.
        
        Used in conjunction with autonomy modifiers so we can consider
        celebrities without caring about whether or not they are on or off lot.
        """, filter_prefixes=('Func',))
    FAN_SITUATION_TAG = TunableTag(description="""
        Tag which delineates which situations are fan situations.
        """, filter_prefixes=('Situation',))
    STAN_DISABLING_BITS = TunableSet(description="""
        Rel bits, which if any are found on the stan, prevents the stan
        from kicking off their situation. 
        
        Used to prevent a stan from being too stanny. 
        """, tunable=TunableReference(services.get_instance_manager(Types.RELATIONSHIP_BIT), pack_safe=True))
    STAN_FILTER = TunablePackSafeReference(description="""
        Filter used to find the stan for a given Sim.  This should 
        only contain the minimum required filter terms for a Stan.
        """, manager=services.get_instance_manager(Types.SIM_FILTER))
    STAN_PERK = TunablePackSafeReference(description="""
        Perk used to determine if a Sim is stannable.
        """, manager=services.get_instance_manager(Types.BUCKS_PERK))

    @classproperty
    def are_fans_supported(cls):
        return cls.FANNABLE_CELEBRITY_SITUATION is not None

