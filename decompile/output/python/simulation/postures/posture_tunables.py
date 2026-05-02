# Decompiled with unpyc3
from postures.posture_cost import TunablePostureCostVariant
from postures.posture_validators import TunablePostureValidatorVariant
from sims.sim_info_types import Species
from sims4.tuning.tunable import OptionalTunable, TunableTuple, TunableList, TunableMapping, TunableEnumEntry, Tunable

class TunableSupportedPostureTransitionData(OptionalTunable):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, tunable=TunableTuple(cost=TunablePostureCostVariant(), target_species_cost_modifiers=TunableMapping(description="""
                    Define a set of multiplicative cost modifiers for this transition 
                    per target species. Only applicable for postures with sims as targets.
                    
                    Generally, this should be handled case-by-case via cost overrides or
                    modifiers on relevant interactions and objects. In certain
                    circumstances this may be useful if a particular transition
                    between a specific pair of postures should always be modified.
                    
                    If a species does not appear in the mapping, it will stay at
                    its original value.
                    
                    e.g. going from stand to beCarried when the target is a horse
                    is always a higher cost than when the target is a human.
                    """, key_type=TunableEnumEntry(description="""
                        The species this cost modifier applies to.
                        """, tunable_type=Species, default=Species.HUMAN, invalid_enums=(Species.INVALID,)), value_type=Tunable(description="""
                        The value to multiply the cost by.
                        """, tunable_type=float, default=1)), validators=TunableList(description="""
                    Define under what circumstances this transition is valid.
                    There are performance implications of adding tested edges to
                    the posture graph. 
                    
                    In general, this should be handled by testing posture-
                    providing interactions altogether. This should really only
                    be used to restrict the ability to go from a specific
                    posture to another specific posture under certain
                    circumstances.
                    
                    e.g. Prevent Squeamish Sims from sitting on dirty toilets.
                     * Do not use this tuning. Instead, test out the interaction
                     directly.
                     
                    e.g. Prevent Toddlers with low motor skill from entering the
                    High Chair posture from stand. However, allow them to be
                    placed on the High Chair from carry.
                     * Use this tuning.
                    """, tunable=TunablePostureValidatorVariant())), enabled_by_default=True, **kwargs)

