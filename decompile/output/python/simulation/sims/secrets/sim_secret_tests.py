# Decompiled with unpyc3
import services
import sims4
from event_testing.test_base import BaseTest
from interactions import ParticipantTypeSingleSim, ParticipantTypeSim
from sims.secrets.sim_secret_enums import RelationshipSecretStatus, SecretSeverity, SecretStatus
from sims4.resources import Types
from sims4.tuning.tunable import HasTunableSingletonFactory, AutoFactoryInit, TunableEnumEntry, TunableOperator, TunableRange, OptionalTunable, TunableReference, Tunable
from event_testing.results import TestResult
from sims4.math import Operator

class ScandalSecretQuantityTest(HasTunableSingletonFactory, AutoFactoryInit, BaseTest):
    FACTORY_TUNABLES = {'secret_severity': OptionalTunable(description="""
            If set, it will check if there are any secrets with the chosen severity.
            """, tunable=TunableEnumEntry(tunable_type=SecretSeverity, default=SecretSeverity.MINOR)), 'secret_type': OptionalTunable(description="""
            If set, it will check if there are any secrets with the chosen secret type.
            """, tunable=TunableReference(description="""
                A secret reference.
                """, manager=services.get_instance_manager(Types.SNIPPET), class_restrictions=('SimSecret',), pack_safe=True)), 'secret_relationship_status': OptionalTunable(description="""
            If set, it will check if there are any secrets with the chosen keeper status (Discovered, blackmailed..)
            """, tunable=TunableEnumEntry(tunable_type=RelationshipSecretStatus, default=RelationshipSecretStatus.DISCOVERED)), 'secret_status': OptionalTunable(description="""
            If set, it will check if there are any secrets with the chosen keeper status (Discovered, blackmailed..)
            """, tunable=TunableEnumEntry(tunable_type=SecretStatus, default=SecretStatus.SECRET)), 'secret_owner_participants': OptionalTunable(description="""
            If set, it will check if there are any secrets that the chosen participant owns.
            """, tunable=TunableEnumEntry(description="""
                The sim that should own the selected number of secrets.
                """, tunable_type=ParticipantTypeSim, default=ParticipantTypeSim.Actor)), 'secret_keeper_participant': OptionalTunable(description="""
            If set, it will check if there are any secrets that the chosen participant knows.
            """, tunable=TunableEnumEntry(tunable_type=ParticipantTypeSingleSim, default=ParticipantTypeSingleSim.TargetSim)), 'has_linked_sim': Tunable(description="""
            If set, it will check if there are any secrets with a linked sim (complicit sim)
            """, tunable_type=bool, default=False), 'linked_sim_participant': OptionalTunable(description="""
            If set, it will check if there are any secrets with the selected participant as an involved sim 
            """, tunable=TunableEnumEntry(tunable_type=ParticipantTypeSingleSim, default=ParticipantTypeSingleSim.TargetSim)), 'comparison': TunableOperator(description="""
            The comparison to perform against the subject's number of secrets.
            """, default=sims4.math.Operator.GREATER_OR_EQUAL), 'secret_count': TunableRange(description="""
            The number of secrets we want to compare against
            the sim's actual number of secrets.
            """, tunable_type=int, minimum=0, default=0), 'not_sold': Tunable(description="""
            If True, test will only count secrets that were not sold.
            """, tunable_type=bool, default=False), 'negate': Tunable(description="""
            If True, test will return true if there are not enough secrets fulfilling the rules.
            """, tunable_type=bool, default=False), 'check_if_safe_for_tuned_participant': OptionalTunable(description="""
            If enabled and the tuned participant is a child or a teen, the test will only count child-teen-safe secrets.
            """, tunable=TunableEnumEntry(tunable_type=ParticipantTypeSingleSim, default=ParticipantTypeSingleSim.Actor))}

    def get_expected_args(self):
        expected_args = {}
        if self.secret_owner_participants is not None:
            expected_args['secret_owner_participants'] = self.secret_owner_participants
        if self.secret_keeper_participant is not None:
            expected_args['secret_keeper_participant'] = self.secret_keeper_participant
        if self.linked_sim_participant is not None:
            expected_args['linked_sim_participant'] = self.linked_sim_participant
        if self.check_if_safe_for_tuned_participant is not None:
            expected_args['check_if_safe_for_tuned_participant'] = self.check_if_safe_for_tuned_participant
        return expected_args

    def __call__(self, secret_owner_participants=None, secret_keeper_participant=None, linked_sim_participant=None, check_if_safe_for_tuned_participant=None):
        sim_secret_service = services.sim_secrets_service()
        if sim_secret_service is None:
            return TestResult(False, 'Failed getting the Sim Secret Service. ')
        filtered_secrets = []
        secret_list = []
        operator_symbol = Operator.from_function(self.comparison).symbol
        threshold = sims4.math.Threshold(self.secret_count, self.comparison)
        secret_owner_ids = set()
        if secret_owner_participants is not None:
            for secret_owner in secret_owner_participants:
                if secret_owner is None:
                    continue
                secret_list.extend(sim_secret_service.get_sim_secrets_scandals(secret_owner.sim_id))
                secret_owner_ids.add(secret_owner.sim_id)
        else:
            secret_list.extend(sim_secret_service.get_all_secrets())
        for secret in secret_list:
            if self.secret_severity is not None and self.secret_severity != secret.secret_severity:
                continue
            if self.secret_type is not None and secret.guid64 != self.secret_type.guid64:
                continue
            if self.secret_status is not None and secret.secret_status != self.secret_status:
                continue
            if self.not_sold and secret.sold:
                continue
            if self.secret_keeper_participant is None and len(secret.secret_keepers) > 0:
                continue
            if self.secret_relationship_status == RelationshipSecretStatus.UNDISCOVERED and self.secret_keeper_participant is not None and len(secret_keeper_participant) > 0 and sim_secret_service.check_if_sim_has_or_knows_secret(secret_keeper_participant[0].sim_id, secret.secret_id):
                continue
            if self.secret_relationship_status is not None and self.secret_relationship_status != RelationshipSecretStatus.UNDISCOVERED and self.secret_relationship_status not in secret.secret_keepers.values():
                continue
            if check_if_safe_for_tuned_participant is not None and len(check_if_safe_for_tuned_participant) > 0 and not secret.is_child_teen_safe(check_if_safe_for_tuned_participant[0]):
                continue
            if secret_keeper_participant is not None and len(secret_keeper_participant) > 0:
                secret_keeper_id = secret_keeper_participant[0].sim_id
                if secret_owner_participants is None:
                    secret_owner_ids = secret.complicit_sims
                secret_keeper_key_found = False
                for secret_owner_id in secret_owner_ids:
                    secret_keeper_key = sim_secret_service.get_secret_keeper_key_tuple(secret_owner_id, secret_keeper_id)
                    if secret_keeper_key in secret.secret_keepers:
                        if self.secret_relationship_status is not None and self.secret_relationship_status != RelationshipSecretStatus.UNDISCOVERED and secret.secret_keepers[secret_keeper_key] != self.secret_relationship_status:
                            continue
                        secret_keeper_key_found = True
                if secret_keeper_key_found and self.secret_relationship_status is not None and self.secret_relationship_status == RelationshipSecretStatus.UNDISCOVERED:
                    pass
                elif secret_keeper_key_found or self.secret_relationship_status is None:
                    if self.secret_relationship_status != RelationshipSecretStatus.UNDISCOVERED:
                        pass
                    elif self.has_linked_sim and len(secret.complicit_sims) == 1:
                        pass
                    elif linked_sim_participant is not None and linked_sim_participant[0].id not in secret.complicit_sims:
                        pass
                    else:
                        filtered_secrets.append(secret)
                        if not (threshold.compare(len(filtered_secrets)) and self.negate and threshold.compare(len(filtered_secrets))) and self.negate:
                            break
            elif self.has_linked_sim and len(secret.complicit_sims) == 1:
                pass
            elif linked_sim_participant is not None and linked_sim_participant[0].id not in secret.complicit_sims:
                pass
            else:
                filtered_secrets.append(secret)
                if not (threshold.compare(len(filtered_secrets)) and self.negate and threshold.compare(len(filtered_secrets))) and self.negate:
                    break
        if not threshold.compare(len(filtered_secrets)):
            if self.negate:
                return TestResult.TRUE
            return TestResult(False, 'Failed Number of secrets Comparison Check: Number of secrets({}) {} ({})', len(filtered_secrets), operator_symbol, self.secret_count, tooltip=self.tooltip)
        if self.negate:
            return TestResult(False, 'Failed Number of secrets Comparison Check: Number of secrets({}) {} ({})', len(filtered_secrets), operator_symbol, self.secret_count, tooltip=self.tooltip)
        return TestResult.TRUE

