# Decompiled with unpyc3
import services
import sims4.log
from event_testing.resolver import SingleSimResolver, DoubleSimResolver
from family_tree.family_tree_forgery_tuning import FamilyTreeForgeryTunables
from family_tree.family_tree_service import FamilyTreeService
from interactions import ParticipantType
from interactions.utils.interaction_elements import XevtTriggeredElement
from interactions.utils.loot_basic_op import BaseLootOperation, BaseTargetedLootOperation
from relationships.relationship_enums import RelationshipType
from sims.pregnancy.pregnancy_tracker import PregnancyTracker
from sims4.tuning.tunable import TunableEnumEntry, TunableList, TunableReference
from family_tree.family_tree_forgery_service import SecretChildChosenPartnerParentOption
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from sims.sim_info import SimInfo
    from family_tree.family_tree_forgery_service import FamilyTreeForgeryService, FamilyTreeForgeryData
    from sims.secrets.sim_secrets_service import SimSecretsService
    from sims.secrets.tunable_sim_secret import SimSecret
logger = sims4.log.Logger('FamilyTreeForgery')

class ForgeryDiscoveryElement(XevtTriggeredElement):
    FACTORY_TUNABLES = {'subject': TunableEnumEntry(description="""
            The Sim that is looking for forgeries
            """, tunable_type=ParticipantType, default=ParticipantType.Actor), 'target': TunableEnumEntry(description="""
            The picked Sim for the family to search for forgeries
            """, tunable_type=ParticipantType, default=ParticipantType.PickedSim), 'loot_on_discovered': TunableList(description="""
            Loots to happen if a forgery is discovered, right after it
            """, tunable=TunableReference(description="""
                Loot to happen if a forgery is discovered, right after it
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), 'loot_on_discovered_and_removed': TunableList(description="""
            Loots to happen when the forgery is removed, to the the Sim removing the forgery.
            This only happens when the Sim searches for forgeries and finds one without a secret (forger is dead)
            Also applies to secret children.
            """, tunable=TunableReference(description="""
                Loot to happen when the forgery is removed, to the the Sim removing the forgery
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), 'loot_on_nothing_discovered': TunableList(description="""
            Loots if there was no forgery found
            """, tunable=TunableReference(description="""
                Loot if there was no forgery found
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))}

    def _do_behavior(self, *args, **kwargs):
        forgery_service = services.family_tree_forgery_service()
        if forgery_service is None:
            return
        subject_sim = self.interaction.get_participant(self.subject)
        target_sim = self.interaction.get_participant(self.target)
        if subject_sim is None or target_sim is None:
            return
        secrets_service = services.sim_secrets_service()
        sim_info_manager = services.sim_info_manager()
        chosen_forgery = None
        for f in forgery_service.forgeries_in_sims_edges_gen(target_sim.sim_id):
            checked_forgery = f
            if not checked_forgery.sim_id_is_aware(target_sim.sim_id):
                checked_secret = forgery_service.get_secret_for_forgery(checked_forgery)
                if checked_secret is None:
                    chosen_forgery = checked_forgery
                    break
                if chosen_forgery is None:
                    chosen_forgery = checked_forgery
                else:
                    chosen_forger = sim_info_manager.get(chosen_forgery.forger_sim_id)
                    checked_forger = sim_info_manager.get(checked_forgery.forger_sim_id)
                    if chosen_forger is not None and (checked_forger is None or checked_forger.age > chosen_forger.age):
                        chosen_forgery = checked_forgery
        if chosen_forgery is not None:
            chosen_secret = forgery_service.get_secret_for_forgery(chosen_forgery)
            if chosen_secret is not None:
                result = secrets_service.discover_sim_secret(subject_sim.sim_info, chosen_forgery.forger_sim_id, chosen_secret.secret_id, show_confirmation_dialog=False)
                if result:
                    actor_loot_resolver = SingleSimResolver(subject_sim)
                    if self.loot_on_discovered is not None and self.loot_on_discovered:
                        for loot in self.loot_on_discovered:
                            loot.apply_to_resolver(actor_loot_resolver)
            else:
                forgery_service.remove_forgery(chosen_forgery)
                actor_loot_resolver = SingleSimResolver(subject_sim)
                if self.loot_on_discovered_and_removed is not None and self.loot_on_discovered_and_removed:
                    for loot in self.loot_on_discovered_and_removed:
                        loot.apply_to_resolver(actor_loot_resolver)
        else:
            actor_loot_resolver = DoubleSimResolver(subject_sim, target_sim)
            if self.loot_on_nothing_discovered is not None and self.loot_on_nothing_discovered:
                for loot in self.loot_on_nothing_discovered:
                    loot.apply_to_resolver(actor_loot_resolver)

class SecretChildChosenPartnerParentElement(XevtTriggeredElement):
    FACTORY_TUNABLES = {'pregnant_sim': TunableEnumEntry(description="""
            The pregnant Sim
            """, tunable_type=ParticipantType, default=ParticipantType.Actor), 'chosen_sim': TunableEnumEntry(description="""
            The Sim to be the other parent of a (secret) child, aside from the pregnant Sim.
            If the partner is not found, NONE will automatically be selected!
            """, tunable_type=SecretChildChosenPartnerParentOption, default=SecretChildChosenPartnerParentOption.PARTNER)}

    def _do_behavior(self, *args, **kwargs):
        pregnant_sim = self.interaction.get_participant(self.pregnant_sim)
        self.apply_chosen_sim(pregnant_sim, self.chosen_sim)

    @staticmethod
    def apply_chosen_sim(pregnant_sim, chosen_sim:SecretChildChosenPartnerParentOption):
        if pregnant_sim is None:
            return
        pregnancy_tracker = pregnant_sim.sim_info.pregnancy_tracker
        if not pregnancy_tracker.is_pregnant:
            return
        pregnancy_partner_id = pregnancy_tracker.get_partner_id()
        chosen_sim_id = None
        if chosen_sim == SecretChildChosenPartnerParentOption.OTHER_BIO_PARENT:
            chosen_sim_id = pregnancy_partner_id
        elif chosen_sim == SecretChildChosenPartnerParentOption.PARTNER:
            so_info = pregnant_sim.get_significant_other_sim_info()
            if so_info is not None and so_info.sim_id != pregnancy_partner_id:
                chosen_sim_id = so_info.sim_id
        pregnancy_tracker.set_chosen_partner_parent(chosen_sim_id)

class ForgeryRevealLootOp(BaseLootOperation):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _apply_to_subject_and_target(self, subject, target, resolver):
        subject_sim = subject
        if subject_sim is None:
            return
        forgery_service = services.family_tree_forgery_service()
        if forgery_service is None:
            return
        forgery = forgery_service.get_forgery_for_forger(subject_sim.sim_id)
        forgery_service.remove_forgery(forgery)

class SecretChildRevealLootOp(BaseTargetedLootOperation):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _apply_to_subject_and_target(self, subject, target, resolver):
        loot_resolver = resolver
        secret = loot_resolver.get_participant(ParticipantType.PickedSecret)
        if secret is None:
            logger.error('SecretChild Secret not found!')
        forgery_service = services.family_tree_forgery_service()
        if forgery_service is None:
            return
        if len(secret.original_complicit_sims) != 2:
            logger.error(f'SecretChild Secret {secret} does not contain two Original Complicit Sims')
        forgery = forgery_service.get_forgery_for_secret(secret)
        if forgery is None:
            logger.error(f'Forgery for SecretChild Secret {secret} not found!')
        forgery_service.remove_forgery(forgery)

class ForgeryAddAwareSimLootOp(BaseLootOperation):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _apply_to_subject_and_target(self, subject, target, resolver):
        subject_sim = subject
        if subject_sim is None:
            return
        forgery_service = services.family_tree_forgery_service()
        secrets_service = services.sim_secrets_service()
        if forgery_service is not None and secrets_service is not None:
            known_secrets = secrets_service.get_sim_known_secrets(subject_sim.sim_id)
            for checked_secret in known_secrets:
                checked_secret_complicit_sim_ids = list(checked_secret.original_complicit_sims)
                found_forgery = None
                if checked_secret.guid64 == FamilyTreeForgeryTunables.SECRET_CHILD_SECRET.guid64:
                    complicit_0 = checked_secret_complicit_sim_ids[0]
                    complicit_1 = checked_secret_complicit_sim_ids[0]
                    if len(checked_secret_complicit_sim_ids) > 1:
                        complicit_1 = checked_secret_complicit_sim_ids[1]
                    found_forgery = forgery_service.get_forgery_for_forger(complicit_0, secret_child_secret_parent_id=complicit_1)
                    if found_forgery is None:
                        found_forgery = forgery_service.get_forgery_for_forger(complicit_1, secret_child_secret_parent_id=complicit_0)
                elif checked_secret.guid64 == FamilyTreeForgeryTunables.FORGERY_SECRET.guid64:
                    found_forgery = forgery_service.get_forgery_for_forger(checked_secret_complicit_sim_ids[0])
                if found_forgery is not None and not found_forgery.sim_id_is_aware(subject_sim.sim_id):
                    found_forgery.add_sim_id_aware(subject_sim.sim_id)

