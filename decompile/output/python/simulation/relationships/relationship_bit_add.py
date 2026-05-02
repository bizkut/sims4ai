# Decompiled with unpyc3
from __future__ import annotations
import interactions.utils
import services
import sims4
from interactions.utils.loot_basic_op import BaseLootOperation
from sims4.tuning.tunable import TunableReference, TunableRange, TunableList, TunableTuple, Tunable, TunablePackSafeReference
from singletons import DEFAULT
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from event_testing.resolver import Resolver
    from sims.sim_info import SimInfo

class RelationshipBitOnFilteredSims(BaseLootOperation):
    FACTORY_TUNABLES = {'rel_bits': TunableList(description="""
            List of relationship bits to add onto the sims that match the filter.
            """, tunable=TunablePackSafeReference(description="""
                A relationship bit to add onto the sims that match the filter.
                """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), class_restrictions=('RelationshipBit',))), 'relationship_score': Tunable(description="""
            The relationship score to add to sims that match the filter.
            """, default=1, tunable_type=int), 'relationship_track': TunablePackSafeReference(description="""
            The relationship track to which the score is applied
            """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions='RelationshipTrack', allow_none=True), 'filter_settings': TunableTuple(allow_instanced_sims=Tunable(description="""
                If checked, allow instanced sims to be selected by the filter.
                """, tunable_type=bool, default=False), sim_filter=TunableReference(description="""
                A filter to apply on the sim population.
                """, manager=services.get_instance_manager(sims4.resources.Types.SIM_FILTER)), desired_sim_count=TunableRange(description="""
                The desired number of Sims to add rel bits to.
                """, tunable_type=int, default=1, minimum=1), use_requesting_sim=Tunable(description="""
                If checked, use the subject as the requesting sim info
                for the usage of using relationship constraints.
                """, tunable_type=bool, default=False))}

    def __init__(self, rel_bits, relationship_score, relationship_track, filter_settings, **kwargs):
        super().__init__(**kwargs)
        self._rel_bits = rel_bits
        self._rel_score = relationship_score
        self._rel_track = relationship_track
        self._filter_settings = filter_settings

    @property
    def loot_type(self):
        return interactions.utils.LootType.RELATIONSHIP_BIT

    def _apply_to_subject_and_target(self, subject:'SimInfo', target:'SimInfo', resolver:'Resolver') -> 'None':
        relationship_tracker = subject.relationship_tracker

        def filter_callback(filter_results, bouncer_request):
            for result in filter_results:
                relationship_tracker.add_relationship_score(target_sim_id=result.sim_info.sim_id, increment=self._rel_score, track=self._rel_track if self._rel_track else DEFAULT)
                for rel_bit in self._rel_bits:
                    relationship_tracker.add_relationship_bit(result.sim_info.sim_id, rel_bit)

        requesting_sim = subject if self._filter_settings.use_requesting_sim else None
        filter_service = services.sim_filter_service()
        filter_service.submit_matching_filter(number_of_sims_to_find=self._filter_settings.desired_sim_count, sim_filter=self._filter_settings.sim_filter, callback=filter_callback, requesting_sim_info=requesting_sim, blacklist_sim_ids={subject.id}, allow_instanced_sims=self._filter_settings.allow_instanced_sims, gsi_source_fn=lambda : 'RelationshipBitOnFilteredSims Loot: Adding {} to filtered sims'.format(str(self._rel_bits)))

