# Decompiled with unpyc3
import enum
import random
import services
import sims4
from interactions import ParticipantType, ParticipantTypeSim
from interactions.utils.death_enums import DeathType
from interactions.utils.loot_basic_op import BaseTargetedLootOperation, BaseLootOperation
from sims.household_enums import HouseholdChangeOrigin
from sims.secrets.sim_secret_enums import SecretStatus, RelationshipSecretStatus
from sims.sim_info_types import Age
from sims4.tuning.tunable import TunableReference, TunableEnumEntry, HasTunableSingletonFactory, AutoFactoryInit, TunableVariant, OptionalTunable, Tunable, TunableList, TunableTuple, TunableRange
from event_testing.resolver import SingleSimResolver
from tunable_utils.tunable_white_black_list import TunableWhiteBlackList
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from sims.sim_info import SimInfo
    from sims.secrets.sim_secrets_service import SimSecretsService
    from sims.secrets.tunable_sim_secret import SimSecret
    from tunable_utils.tunable_white_black_list import WhiteBlackList
logger = sims4.log.Logger('SimSecretLootOps', default_owner='mlopezsierra')

class _CreateScandalSecretLoot(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'scandal_secret': TunableReference(description="""
            The scandal-secret that is going to be created for the Target Sim
            """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('SimSecret',), pack_safe=True), 'status': TunableEnumEntry(tunable_type=SecretStatus, default=SecretStatus.SECRET, invalid_enums=(SecretStatus.INVALID,)), 'discover_and_confirm_participant': OptionalTunable(description="""
            If set, it will be displayed a confirmation modal that if confirmed it is discovered by this participant 
            type when it is created.
            If it is rejected the secret is not created at all.
            """, tunable=TunableEnumEntry(description="""
                The participant type to use to request the filter.
                """, tunable_type=ParticipantType, default=ParticipantType.Actor)), 'loot_on_discovery': TunableList(description="""
            A list of loot operations that will be applied to the secret owner when the scandal is created and discovered.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), 'loot_on_creation': TunableList(description="""
            A list of loot operations that will be applied to given subject and target after secret creation and discovery.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))}

    def run_on_creation_loot(self, secret, resolver, saved_actor=None):
        if secret is not None:
            for loot in self.loot_on_creation:
                if saved_actor is not None:
                    resolver.interaction.set_saved_participant(0, saved_actor)
                loot.apply_to_resolver(resolver)

    def perform(self, subject, target, resolver):
        target_id = None if target is None else target.sim_id
        if self.discover_and_confirm_participant is not None:
            discoverer_sim_info = resolver.get_participant(self.discover_and_confirm_participant)
            saved_actor = resolver.get_participant(ParticipantType.SavedActor1)
            services.sim_secrets_service().discover_sim_secret(discoverer_sim_info, subject.sim_id, secret_guid=self.scandal_secret.guid64, new_secret_discovery_loot=self.loot_on_discovery, complicit_sim_id=target_id, on_new_secret_created=lambda secret: self.run_on_creation_loot(secret, resolver, saved_actor))
        else:
            result = created_secret = services.sim_secrets_service().add_secret_for_sims(subject.sim_id, self.scandal_secret.guid64, self.status, target_id)
            if result:
                self.run_on_creation_loot(created_secret, resolver)

class _DiscoverScandalSecretLoot(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'scandal_secret_participant': TunableEnumEntry(description="""
            The secret that will be discovered.
            """, tunable_type=ParticipantType, default=ParticipantType.PickedSecret), 'discoverer_participant': TunableEnumEntry(description="""
            The participant type that will learn the secret.
            """, tunable_type=ParticipantTypeSim, default=ParticipantTypeSim.Actor), 'show_confirmation_dialog': Tunable(description=""": If ticked, checks if we have a rel who is a member of the specific dynasty. 
            If unticked, we check if we have a rel who is not a member of the dynasty
            """, tunable_type=bool, default=True)}

    def perform(self, subject, target, resolver):
        secret = resolver.get_participant(self.scandal_secret_participant)
        if secret is None:
            logger.warn("Attempting to discover a secret that doesn't exist")
            return False
        else:
            discoverer_sim_info = resolver.get_participant(self.discoverer_participant)
            secret_id = secret.secret_id if secret is not None else None
            sim_secret_service = services.sim_secrets_service()
            secret_owner_id = target.sim_id if target is not None else subject.sim_id
            if target is not None:
                for complicit_sim in secret.complicit_sims:
                    secret_keepers_key = sim_secret_service.get_secret_keeper_key_tuple(complicit_sim, subject.sim_id)
                    if secret_keepers_key in secret.secret_keepers:
                        secret_owner_id = complicit_sim
            if secret_owner_id is not None:
                sim_secret_service.discover_sim_secret(discoverer_sim_info, secret_owner_id, existing_secret_id=secret_id, show_confirmation_dialog=self.show_confirmation_dialog)
            else:
                logger.warn('The secret owner id is None')
                return False

class _UpdateStatusScandalSecretLoot(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'status': TunableEnumEntry(tunable_type=SecretStatus, default=SecretStatus.INVALID, invalid_enums=(SecretStatus.INVALID,)), 'scandal_secret_participant': OptionalTunable(description="""
            If set it will be updated the status of this participant type secret.
            """, tunable=TunableEnumEntry(description="""
                The secret that will be discovered.
                """, tunable_type=ParticipantType, default=ParticipantType.PickedSecret)), 'secret_type': OptionalTunable(description="""
            If set it will be taken the secret type from the subject (secret owner) and target sim (complicit sim) in 
            order to update the status.
            """, tunable=TunableReference(description="""
                The scandal-secret type that we are testing against 
                """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('SimSecret',), pack_safe=True))}

    def perform(self, subject, target, resolver):
        if self.scandal_secret_participant is not None:
            secret = resolver.get_participant(self.scandal_secret_participant)
            if secret is None or not hasattr(secret, 'secret_id'):
                secret = None
        sim_secret_service = services.sim_secrets_service()
        if self.secret_type is not None and subject.is_sim:
            target_id = target.sim_id if target is not None and target.is_sim else None
            secret = sim_secret_service.get_sim_secret_by_type({subject.sim_id, target_id}, self.secret_type.guid64)
        if secret is None:
            logger.warn("Attempting to update the status of a secret that doesn't exist")
            return False
        if secret.secret_status == self.status:
            logger.warn('Secret with id {} is already having same status - {}'.format(secret.secret_id, self.status))
            return False
        sim_secret_service.update_secret_status(secret.secret_id, self.status)
        if self.status == SecretStatus.REVEALED:
            sim_secret_service.reveal_secret(secret.secret_id)

class _UpdateRelationshipStatusScandalSecretLoot(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'secret_relationship_status': TunableEnumEntry(tunable_type=RelationshipSecretStatus, default=RelationshipSecretStatus.INVALID, invalid_enums=(RelationshipSecretStatus.INVALID,)), 'scandal_secret_participant': OptionalTunable(description="""
            If set it will be updated the relationship status of this participant type secret.
            """, tunable=TunableEnumEntry(description="""
                The secret that will be discovered.
                """, tunable_type=ParticipantType, default=ParticipantType.PickedSecret)), 'secret_type': OptionalTunable(description="""
            If set it will be taken the secret type from the subject (secret owner) and target sim (complicit sim) in 
            order to update the relationship status.
            """, tunable=TunableReference(description="""
                The scandal-secret type that we are testing against 
                """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('SimSecret',), pack_safe=True))}

    def perform(self, subject, target, resolver):
        if target is None:
            return False
        secret = None
        if self.scandal_secret_participant is not None:
            secret = resolver.get_participant(self.scandal_secret_participant)
            if secret is None or not hasattr(secret, 'secret_id'):
                secret = None
        sim_secret_service = services.sim_secrets_service()
        if self.secret_type is not None and subject.is_sim:
            secret = sim_secret_service.get_sim_secret_by_type({subject.sim_id}, self.secret_type.guid64)
        if secret is None:
            logger.warn("Attempting to update the relationship of a secret that doesn't exist")
            return False
        sim_secret_service = services.sim_secrets_service()
        sim_secret_service.update_relationship_secret_status(secret.secret_id, target.sim_id, subject.sim_id, self.secret_relationship_status)

class _SetSoldSecretLoot(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'scandal_secret_participant': TunableEnumEntry(description="""
            The secret that is being sold.
            """, tunable_type=ParticipantType, default=ParticipantType.PickedSecret), 'sold': Tunable(description="""
            Whether the secret should be set to sold.
            """, tunable_type=bool, default=True)}

    def perform(self, subject, target, resolver):
        secret = None
        if self.scandal_secret_participant is not None:
            secret = resolver.get_participant(self.scandal_secret_participant)
            if secret is None or not hasattr(secret, 'secret_id'):
                secret = None
        if secret is None:
            logger.warn("Attempting to update the sold status of a secret that doesn't exist")
            return False
        secret.sold = self.sold

class ScandalSecretLootActions(BaseTargetedLootOperation):
    FACTORY_TUNABLES = {'secret_scandal_op': TunableVariant(description="""
            The secret-scandal operation to perform
            """, create_scandal_secret=_CreateScandalSecretLoot.TunableFactory(), discover_scandal_secret=_DiscoverScandalSecretLoot.TunableFactory(), update_status_scandal_secret=_UpdateStatusScandalSecretLoot.TunableFactory(), update_relationship_status_secret=_UpdateRelationshipStatusScandalSecretLoot.TunableFactory(), set_secret_sold=_SetSoldSecretLoot.TunableFactory(), default='create_scandal_secret')}

    def __init__(self, secret_scandal_op, **kwargs):
        super().__init__(**kwargs)
        self.secret_scandal_op = secret_scandal_op

    def _apply_to_subject_and_target(self, subject, target, resolver):
        self.secret_scandal_op.perform(subject, target, resolver)
        return True

class RemoveChildFromHouseholdLootAction(BaseLootOperation):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _apply_to_subject_and_target(self, subject, target, resolver):
        if not subject.is_sim:
            logger.warn('Subject {} is not a sim', subject)
            return False
        if subject.age not in [Age.BABY, Age.CHILD, Age.INFANT, Age.TODDLER]:
            logger.warn('Subject {} is not a child', subject)
            return False
        household = subject.household
        household_manager = services.household_manager()
        dependent_household = household_manager.create_household(subject.account)
        dependent_household.set_to_dependent()
        household_manager.switch_sim_from_household_to_target_household(subject, household, dependent_household, reason=HouseholdChangeOrigin.DEPENDENT)
        return True

class SimDeceasedType(enum.Int):
    SUBJECT = 0
    FILTERED_SIM = 1

class SetSimToDeceasedLootAction(BaseLootOperation):
    FACTORY_TUNABLES = {'death_types': TunableList(description="""
            List of death types from which we can select a random death type for the sim
            """, tunable=TunableEnumEntry(description="""
                The type of death.
                """, tunable_type=DeathType, default=DeathType.NONE, invalid_enums=(DeathType.NONE,), pack_safe=True)), 'filter_settings': OptionalTunable(description="""
            Fetches the sims based on the filter options
            """, tunable=TunableTuple(allow_instanced_sims=Tunable(description="""
                    If checked, allow instanced sims to be selected by the filter.
                    """, tunable_type=bool, default=False), sim_filter=TunableReference(description="""
                    A filter to apply on the sim population.
                    """, manager=services.get_instance_manager(sims4.resources.Types.SIM_FILTER)), desired_sim_count=TunableRange(description="""
                    The desired number of Sims to add rel bits to.
                    """, tunable_type=int, default=1, minimum=1), use_requesting_sim=Tunable(description="""
                    If checked, use the subject as the requesting sim info
                    for the usage of using relationship constraints.
                    """, tunable_type=bool, default=False))), 'select_sim_to_be_deceased': TunableEnumEntry(description="""
            Select which Sim needs to be set to deceased
            Either subject or the filtered sim
            """, tunable_type=SimDeceasedType, default=SimDeceasedType.SUBJECT)}

    def __init__(self, death_types, filter_settings, select_sim_to_be_deceased, **kwargs):
        super().__init__(**kwargs)
        self._death_types = death_types
        self._filter_settings = filter_settings
        self._select_sim_to_be_deceased = select_sim_to_be_deceased

    def _apply_to_subject_and_target(self, subject, target, resolver):

        def set_to_deceased(selected_sim):
            if selected_sim is None or not not (selected_sim.is_sim and selected_sim.is_npc):
                return
            household = selected_sim.household
            death_type = random.choice(self._death_types) if self._death_types else DeathType.NONE
            selected_sim.death_tracker.set_death_type(death_type, is_off_lot_death=True)
            household.handle_adultless_household()

        def filter_callback(filter_results, bouncer_request):
            for result in filter_results:
                set_to_deceased(result.sim_info)

        if self._select_sim_to_be_deceased is SimDeceasedType.SUBJECT:
            set_to_deceased(subject)
        elif self._select_sim_to_be_deceased is SimDeceasedType.FILTERED_SIM and self._filter_settings:
            requesting_sim = subject if self._filter_settings.use_requesting_sim else None
            filter_service = services.sim_filter_service()
            filter_service.submit_matching_filter(number_of_sims_to_find=self._filter_settings.desired_sim_count, sim_filter=self._filter_settings.sim_filter, callback=filter_callback, requesting_sim_info=requesting_sim, blacklist_sim_ids={subject.id}, allow_instanced_sims=self._filter_settings.allow_instanced_sims, gsi_source_fn=lambda : 'SetSimToDeceased Loot: Setting deceased to filtered sims')

class DiscoverFamilySecretLootAction(BaseTargetedLootOperation):
    FACTORY_TUNABLES = {'loot_on_discovered': TunableList(description="""
            Loots to happen if a secret is discovered, right after it
            """, tunable=TunableReference(description="""
                Loot to happen if a secret is discovered, right after it
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), 'loot_on_nothing_discovered': TunableList(description="""
            Loots if there was no secret found
            """, tunable=TunableReference(description="""
                Loot if there was no secret found
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), 'secret_types': TunableWhiteBlackList(description="""
            The types of secret to black list or white list.
            """, tunable=TunableReference(description="""
                Allowed and disallowed secret types.
                """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('SimSecret',), pack_safe=True))}

    def __init__(self, loot_on_discovered, loot_on_nothing_discovered, secret_types, **kwargs):
        super().__init__(**kwargs)
        self._loot_on_discovered = loot_on_discovered
        self._loot_on_nothing_discovered = loot_on_nothing_discovered
        self._secret_types = secret_types

    def _apply_to_subject_and_target(self, subject, target, resolver):
        secrets_service = services.sim_secrets_service()
        if secrets_service is None:
            return
        subject_sim = subject
        target_sim = target
        if subject_sim is None or target_sim is None:
            return
        found_secret = None
        found_secret_sim_id = None
        for (s, family_sim_id) in secrets_service.secrets_in_sim_family(target_sim.sim_id):
            checked_secret = s
            if self._secret_types.test_item(checked_secret) and subject_sim not in checked_secret.secret_keepers:
                found_secret = checked_secret
                found_secret_sim_id = family_sim_id
                break
        if found_secret is not None:
            result = secrets_service.discover_sim_secret(subject_sim.sim_info, found_secret_sim_id, found_secret.secret_id, show_confirmation_dialog=False)
            if result:
                actor_loot_resolver = SingleSimResolver(subject_sim)
                if self._loot_on_discovered is not None and self._loot_on_discovered:
                    for loot in self._loot_on_discovered:
                        loot.apply_to_resolver(actor_loot_resolver)
        else:
            actor_loot_resolver = SingleSimResolver(subject_sim)
            if self._loot_on_nothing_discovered is not None and self._loot_on_nothing_discovered:
                for loot in self._loot_on_nothing_discovered:
                    loot.apply_to_resolver(actor_loot_resolver)

