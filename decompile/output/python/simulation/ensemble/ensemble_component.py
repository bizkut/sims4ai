# Decompiled with unpyc3
from objects.components import Component, types, componentmethod_with_fallback
from sims4.tuning.tunable import AutoFactoryInit, HasTunableFactory, TunableMapping, TunableReference
import services
import sims4.resources

class EnsembleComponent(Component, HasTunableFactory, AutoFactoryInit, component_name=types.ENSEMBLE_COMPONENT):
    FACTORY_TUNABLES = {'_rel_bit_ensembles': TunableMapping(description="""
            A mapping of relationship bit to ensemble. A Sim will generate an
            ensemble with a Sim with this particular bit.
            
            e.g.
                A dog might want to form an ensemble with one of their owners.
                Dogs who chose to form an ensemble with the same Sim will share
                an ensemble.
            """, key_type=TunableReference(description="""
                The relationship bit driving the behavior.
                """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), class_restrictions=('RelationshipBit',), pack_safe=True), value_type=TunableReference(description="""
                The ensemble to form.
                """, manager=services.get_instance_manager(sims4.resources.Types.ENSEMBLE), pack_safe=True))}

    @componentmethod_with_fallback(lambda : None)
    def create_auto_ensembles(self):
        ensemble_service = services.ensemble_service()
        rel_tracker = self.owner.relationship_tracker
        for (relationship_bit, ensemble_type) in self._rel_bit_ensembles.items():
            target_sims = []
            for target in rel_tracker.get_target_sim_infos():
                if target is None:
                    continue
                target_instance = target.get_sim_instance()
                if target_instance is None:
                    continue
                if not rel_tracker.has_bit(target.sim_id, relationship_bit):
                    continue
                target_sims.append(target_instance)
            if not target_sims:
                pass
            else:
                target_sim = max(target_sims, key=lambda s: ensemble_service.get_ensemble_for_sim(ensemble_type, s) is not None)
                ensemble_service.create_ensemble(ensemble_type, (self.owner, target_sim))

