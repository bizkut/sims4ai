# Decompiled with unpyc3
from __future__ import annotations
import alarms
import date_and_time
from date_and_time import create_time_span
from distributor.ops import GenericProtocolBufferOp, NotifyNotebookEntryDiscovered
from distributor.rollback import ProtocolBufferRollback
from distributor.shared_messages import create_icon_info_msg, IconInfoData
from distributor.system import Distributor
from event_testing.resolver import SingleSimResolver, DoubleSimResolver
from functools import partial
from interactions import ParticipantType
from interactions.utils.loot import LootActions
from sims.aging.aging_enums import AgeSpeeds
from sims.secrets.sim_secret_enums import SecretStatus, RelationshipSecretStatus, SecretSeverity, SecretNotebookEntryType, ScandalSecretMessageType, ScandalSecretOwnership
from sims.secrets.sim_secret_tunables import SimSecretTunables
from sims.sim_info_lod import SimInfoLODLevel
from singletons import DEFAULT
from typing import TYPE_CHECKING
from ui.notebook_tuning import NotebookTuning
from ui.ui_dialog import UiDialogOkCancel, CommandArgType
from ui.ui_dialog_notification import TunableUiDialogNotificationSnippet
if TYPE_CHECKING:
    from typing import Set
    from sims.sim_info import SimInfo
    from typing import Optional
    from typing import Tuple
    from typing import List, Generator
    from protocolbuffers.FileSerialization_pb2 import SaveGameData
    from family_tree.family_tree_service import FamilyTreeService
from protocolbuffers import GameplaySaveData_pb2, DistributorOps_pb2, UI_pb2
import random
import services
import sims4
from persistence_error_types import ErrorCodes
from sims.secrets.tunable_sim_secret import SimSecret
from sims.sim_info_types import Age
from sims4.common import Pack, is_available_pack
from sims4.service_manager import Service
from sims4.tuning.tunable import TunableRange, TunableTuple, Tunable
from sims4.utils import classproperty
import sims4.telemetry
import telemetry_helper
TELEMETRY_GROUP_SCRT = 'SCRT'
TELEMETRY_HOOK_SUCC = 'SUCC'
TELEMETRY_TARGET_SIM_ID = 'tsid'
TELEMETRY_SECRET_ID = 'seid'
TELEMETRY_SECRET_STRT = 'STRT'
TELEMETRY_SECRET_REVE = 'REVE'
TELEMETRY_SECRET_SCAN = 'SCAN'
TELEMETRY_SECRET_ENDS = 'ENDS'
TELEMETRY_SECRET_LERN = 'LERN'
TELEMETRY_SECRET_TYPE = 'type'
TELEMETRY_UNIQUE_SECRET_ID = 'stid'
TELEMETRY_SECRET_OUTCOME = 'outc'
sim_secret_service_telemetry_writer = sims4.telemetry.TelemetryWriter(TELEMETRY_GROUP_SCRT)
logger = sims4.log.Logger('Secrets Service', default_owner='cparrish')
MAX_WEIGHT_PRIORITY = 100
TELEMETRY_SCANDAL_REMOVAL_SOURCE_DEATH = 0
TELEMETRY_SCANDAL_REMOVAL_SOURCE_EXPIRED = 1

class SimSecretsService(Service):
    COOLDOWN_ON_SECRET_RECYCLE = TunableRange(description="""
        The number of secrets to find before it's possible for any one secret to appear again.
        """, tunable_type=int, default=15, minimum=0)
    MAXIMUM_SECRET_COUNT_PER_TARGET = TunableRange(description="""
        The maximum number of secrets one sim can find out about another sim.
        """, tunable_type=int, default=8, minimum=0)
    TNS_NOTIFICATION_DIALOGS = TunableTuple(description="""
        The notifications and dialogs that will be triggered when a secret has been created, revealed or discovered.
        """, new_secret_created_single_sim_tns=TunableUiDialogNotificationSnippet(description="""
            The notification to show when a secret has been created on a sim.
            """), new_secret_created_complicit_sim_tns=TunableUiDialogNotificationSnippet(description="""
            The notification to show when a secret has been created when multiple sims has participate in a secretive 
            interaction.
            """), involved_in_scandal_tns=TunableUiDialogNotificationSnippet(description="""
            The notification to show when a secret has been revealed.
            """), sim_secret_discovered_tns=TunableUiDialogNotificationSnippet(description="""
            The notification to show when a sim has discover a new secret.
            """), no_secret_discovered_tns=TunableUiDialogNotificationSnippet(description="""
            The notification to show when no secret is discovered.
            """), npc_scandal_tns=TunableUiDialogNotificationSnippet(description="""
            Notification to show when a secret has been revealed for a nearby NPC.
            """), max_secrets_reached_tns=TunableUiDialogNotificationSnippet(description="""
            TNS that is displayed when the max number of secrets per sim is reached.
            """))
    MAX_SECRET_COUNT_PER_SIM = Tunable(description="""
        Max secrets a sim can own or know.
        """, tunable_type=int, default=150)
    DISCOVER_SECRET_CONFIRMATION_DIALOG = UiDialogOkCancel.TunableFactory(description="""
        The dialog that will be displayed to the user to give them the option to decide if they want to discover
        the secret or not.
        """)
    CREATE_SECRET_CONFIRMATION_DIALOG = UiDialogOkCancel.TunableFactory(description="""
        The dialog that will be displayed to the user when we are going to create a new secret for a sim, to choose
        whether they want to create it or not.
        """)

    def __init__(self):
        self._unavailable_secrets = []
        self._secrets = {}
        self._sims_secrets = {}
        self._known_secrets = {}
        self._secret_expiration_alarm = None
        self._npc_blackmail_system_enabled = True
        self._scandal_system_enabled = True

    @classproperty
    def required_packs(cls) -> 'Tuple[Pack]':
        return (Pack.EP15, Pack.EP21)

    @classproperty
    def save_error_code(cls) -> 'ErrorCodes':
        return ErrorCodes.SERVICE_SAVE_FAILED_SIM_SECRETS_SERVICE

    @property
    def npc_blackmail_system_enabled(self) -> 'bool':
        return self._npc_blackmail_system_enabled

    def set_npc_blackmail_system_enabled(self, enabled:'bool') -> 'None':
        self._npc_blackmail_system_enabled = enabled

    @property
    def scandal_system_enabled(self) -> 'bool':
        return self._scandal_system_enabled

    def set_scandal_system_enabled(self, enabled:'bool') -> 'None':
        self._scandal_system_enabled = enabled
        if not enabled:
            self.clear_all_scandals()

    def save_options(self, options_proto):
        options_proto.npc_blackmail_system_enabled = self._npc_blackmail_system_enabled
        options_proto.scandal_system_enabled = self._scandal_system_enabled

    def load_options(self, options_proto):
        self._npc_blackmail_system_enabled = options_proto.npc_blackmail_system_enabled
        self._scandal_system_enabled = options_proto.scandal_system_enabled

    def save(self, save_slot_data:'SaveGameData'=None, **__) -> 'None':
        if save_slot_data is None or len(self._unavailable_secrets) == 0 and len(self._secrets) == 0:
            return
        sim_secret_service_proto = GameplaySaveData_pb2.PersistableSimSecretsService()
        if is_available_pack(Pack.EP15):
            for secret in self._unavailable_secrets:
                sim_secret_service_proto.unavailable_secrets.append(secret.guid64)
        if is_available_pack(Pack.EP21):
            scandal_secrets_data = sim_secret_service_proto.scandal_secrets_data
            removed_secrets = set()
            for secret in self._secrets.values():
                if secret.has_expired:
                    removed_secrets.add(secret.secret_id)
                else:
                    with ProtocolBufferRollback(scandal_secrets_data.secrets) as secret_msg:
                        secret_msg.secret_id = secret.secret_id
                        secret_msg.secret_guid = secret.guid64
                        secret_msg.status_id = secret.secret_status
                        secret_msg.initial_status_id = secret.initial_status
                        secret_msg.secret_remaining_time = secret.remaining_expiration_time
                        secret_msg.sold = secret.sold
                        if hasattr(secret_msg, 'secret_expiration_date'):
                            secret_msg.secret_expiration_date = services.time_service().sim_now + date_and_time.create_time_span(minutes=secret.remaining_expiration_time/60)
                        for complicit_sim_id in secret.complicit_sims:
                            secret_msg.complicit_sims_ids.append(complicit_sim_id)
                        for dead_complicit_sim_id in secret.dead_complicit_sims:
                            secret_msg.dead_complicit_sims_ids.append(dead_complicit_sim_id)
                        for (secret_keeper_tuple, relationship_status) in secret.secret_keepers.items():
                            with ProtocolBufferRollback(secret_msg.secret_keepers) as secret_keeper_msg:
                                secret_keeper_msg.secret_owner_id = secret_keeper_tuple[0]
                                secret_keeper_msg.secret_keeper_id = secret_keeper_tuple[1]
                                secret_keeper_msg.status_id = relationship_status
                        for (sim_id, is_new) in secret.notebook_status.items():
                            with ProtocolBufferRollback(secret_msg.notebook_status) as notebook_status_msg:
                                notebook_status_msg.sim_id = sim_id
                                notebook_status_msg.is_new = is_new
            for (sim_id, secret_id_list) in self._sims_secrets.items():
                filtered_secrets = [secret_id for secret_id in secret_id_list if secret_id not in removed_secrets]
                if len(filtered_secrets) > 0:
                    with ProtocolBufferRollback(scandal_secrets_data.sim_secrets) as sim_secret_msg:
                        sim_secret_msg.sim_id = sim_id
                        for secret_id in filtered_secrets:
                            sim_secret_msg.secret_ids.append(secret_id)
            for (sim_id, secret_id_list) in self._known_secrets.items():
                filtered_secrets = [secret_id for secret_id in secret_id_list if secret_id not in removed_secrets]
                if len(filtered_secrets) > 0:
                    with ProtocolBufferRollback(scandal_secrets_data.known_secrets) as sim_secret_msg:
                        sim_secret_msg.sim_id = sim_id
                        for secret_id in filtered_secrets:
                            sim_secret_msg.secret_ids.append(secret_id)
        save_slot_data.gameplay_data.sim_secrets_service = sim_secret_service_proto

    def load(self, **__) -> 'None':
        save_slot_data = services.get_persistence_service().get_save_slot_proto_buff()
        sim_secret_service_data = save_slot_data.gameplay_data.sim_secrets_service
        snippet_manager = services.get_instance_manager(sims4.resources.Types.SNIPPET)
        if is_available_pack(Pack.EP15):
            for secret_guid in sim_secret_service_data.unavailable_secrets:
                secret = snippet_manager.get(secret_guid)
                if secret:
                    self._unavailable_secrets.append(secret)
        if is_available_pack(Pack.EP21):
            scandals_secrets_data = sim_secret_service_data.scandal_secrets_data
            if scandals_secrets_data is not None:
                for scandal_secret in scandals_secrets_data.secrets:
                    secret_tuning = snippet_manager.get(scandal_secret.secret_guid)
                    if secret_tuning is not None:
                        sold = scandal_secret.sold if hasattr(scandal_secret, 'sold') else False
                        dead_complicit_sims_ids = set(scandal_secret.dead_complicit_sims_ids)
                        secret = secret_tuning(SecretStatus(scandal_secret.status_id), set(scandal_secret.complicit_sims_ids), scandal_secret.secret_id, scandal_secret.initial_status_id, scandal_secret.secret_remaining_time, sold, dead_complicit_sims_ids=dead_complicit_sims_ids, from_load=True)
                        for secret_keeper in scandal_secret.secret_keepers:
                            secret_keeper_key = self.get_secret_keeper_key_tuple(secret_keeper.secret_owner_id, secret_keeper.secret_keeper_id)
                            secret.secret_keepers[secret_keeper_key] = RelationshipSecretStatus(secret_keeper.status_id)
                        for note_status in scandal_secret.notebook_status:
                            secret.notebook_status[note_status.sim_id] = note_status.is_new
                        self._secrets[scandal_secret.secret_id] = secret
                for sim_secret in scandals_secrets_data.sim_secrets:
                    self._sims_secrets[sim_secret.sim_id] = set(sim_secret.secret_ids)
                for sim_secret in scandals_secrets_data.known_secrets:
                    self._known_secrets[sim_secret.sim_id] = set(sim_secret.secret_ids)

    def _update_secret_availability(self, secret:'SimSecret') -> 'None':
        self._unavailable_secrets.append(secret)
        if len(self._unavailable_secrets) > self.COOLDOWN_ON_SECRET_RECYCLE:
            self._unavailable_secrets.pop(0)

    def generate_secret_for_target_sim(self, source_sim:'SimInfo', target_sim_id:'int') -> 'Optional[SimSecret]':
        available_secrets = services.snippet_manager().get_ordered_types(only_subclasses_of=SimSecret)
        sim_knowledge = source_sim.relationship_tracker.get_knowledge(target_sim_id, initialize=True)
        target_sim_info = services.sim_info_manager().get(target_sim_id)
        if target_sim_info is None:
            logger.error('Cannot find target sim for secret.')
            return
        else:
            invalid_secrets = self._unavailable_secrets + sim_knowledge.get_all_secrets()
            valid_secrets = [secret for secret in available_secrets if secret not in invalid_secrets and secret.scandal_effects is None]
            if len(valid_secrets) > 0:
                resolver = SingleSimResolver(target_sim_info)
                weighted_pairs = [(secret.weight.get_multiplier(resolver), secret) for secret in valid_secrets]
                picked_secret = sims4.random.weighted_random_item(weighted_pairs)
                if picked_secret is not None:
                    self._update_secret_availability(picked_secret)
                    with telemetry_helper.begin_hook(sim_secret_service_telemetry_writer, TELEMETRY_HOOK_SUCC, sim_info=source_sim) as hook:
                        hook.write_guid(TELEMETRY_TARGET_SIM_ID, target_sim_id)
                        hook.write_guid(TELEMETRY_SECRET_ID, picked_secret.guid64)
                    return picked_secret()

    def determine_snooping_target(self, source_sim:'SimInfo', household_id:'int') -> 'Optional[SimInfo]':
        household = services.household_manager().get(household_id)
        valid_sims = [sim for sim in household.get_humans_gen() if sim.age >= Age.TEEN]
        while len(valid_sims) > 0:
            picked_sim = random.choice(valid_sims)
            sim_knowledge = source_sim.relationship_tracker.get_knowledge(target_sim_id=picked_sim.id, initialize=True)
            if sim_knowledge and (sim_knowledge.knows_unconfronted_secret or len(sim_knowledge.get_all_secrets()) >= self.MAXIMUM_SECRET_COUNT_PER_TARGET):
                valid_sims.remove(picked_sim)
            else:
                return picked_sim

    def display_notification(self, notification:'TunableUiDialogNotificationSnippet', target_sim_info:'SimInfo', resolver, complicit_sim_info:'SimInfo'=None, allow_local_npcs:'bool'=False, icon_override:'sims4.resources.Key'=None, *additional_tokens) -> 'None':
        if target_sim_info in services.active_household() or complicit_sim_info is not None and complicit_sim_info in services.active_household() or allow_local_npcs and target_sim_info.is_npc:
            dialog = notification(target_sim_info, resolver)
            notification_sim = services.get_active_sim() if target_sim_info.is_npc else target_sim_info
            if notification_sim is not None:
                dialog.show_dialog(additional_tokens=additional_tokens, response_command_tuple=(CommandArgType.ARG_TYPE_INT, notification_sim.id), icon_override=IconInfoData(icon_override) if icon_override else DEFAULT)

    def _create_scandal_secret(self, sim_id, secret) -> 'SimSecret':
        sim_info = services.sim_info_manager().get(sim_id)
        if sim_info is None:
            return
        complicit_sim_id = None
        for complicit_id in secret.complicit_sims:
            if sim_id != complicit_id:
                complicit_sim_id = complicit_id
                break
        complicit_sim_info = services.sim_info_manager().get(complicit_sim_id) if complicit_sim_id else None
        is_scandal = secret.secret_status == SecretStatus.REVEALED
        self._sims_secrets.setdefault(sim_id, set()).add(secret.secret_id)
        self._secrets[secret.secret_id] = secret
        if complicit_sim_id is not None:
            self._sims_secrets.setdefault(complicit_sim_id, set()).add(secret.secret_id)
        if is_scandal:
            self.reveal_secret(secret.secret_id)
        else:
            if complicit_sim_id is not None:
                if complicit_sim_info is not None:
                    resolver = DoubleSimResolver(sim_info, complicit_sim_info)
                    tns_message = self.TNS_NOTIFICATION_DIALOGS.new_secret_created_complicit_sim_tns
                    self.display_notification(tns_message, sim_info, resolver, complicit_sim_info, False, secret.display_icon, secret.display_description())
            else:
                resolver = SingleSimResolver(sim_info)
                tns_message = self.TNS_NOTIFICATION_DIALOGS.new_secret_created_single_sim_tns
                self.display_notification(tns_message, sim_info, resolver, complicit_sim_info, False, secret.display_icon, secret.display_description())
            with telemetry_helper.begin_hook(sim_secret_service_telemetry_writer, TELEMETRY_SECRET_STRT, sim_info=sim_info) as hook:
                hook.write_guid(TELEMETRY_SECRET_TYPE, secret.guid64)
                if complicit_sim_id is not None:
                    hook.write_guid(TELEMETRY_TARGET_SIM_ID, complicit_sim_id)
                hook.write_guid(TELEMETRY_UNIQUE_SECRET_ID, secret.secret_id)
        return secret

    def check_if_sim_can_own_or_learn_new_secret(self, sim_info) -> 'bool':
        total_secret_num = len(self._sims_secrets.get(sim_info.id, set())) + len(self._known_secrets.get(sim_info.id, set()))
        if total_secret_num >= self.MAX_SECRET_COUNT_PER_SIM:
            if sim_info is None:
                return False
            else:
                if not sim_info.is_npc:
                    resolver = SingleSimResolver(sim_info)
                    dialog = self.TNS_NOTIFICATION_DIALOGS.max_secrets_reached_tns(sim_info, resolver)
                    dialog.show_dialog()
                return False
        return True

    def check_if_sim_has_or_knows_secret(self, sim_id, secret_id) -> 'bool':
        if sim_id in self._sims_secrets and secret_id in self._sims_secrets[sim_id] or sim_id in self._known_secrets and secret_id in self._known_secrets[sim_id]:
            return True
        return False

    def add_secret_for_sims(self, sim_id:'int', secret_guid:'int', secret_status:'SecretStatus', complicit_sim_id:'int'=None) -> 'SimSecret':
        snippet_manager = services.get_instance_manager(sims4.resources.Types.SNIPPET)
        secret_tuning = snippet_manager.get(secret_guid)
        if secret_tuning is None:
            return
        if secret_status is SecretStatus.REVEALED and not self.scandal_system_enabled:
            return
        complicit_sims = {sim_id, complicit_sim_id} if complicit_sim_id else {sim_id}
        sim_info = services.sim_info_manager().get(sim_id)
        secret = secret_tuning(secret_status, complicit_sims)
        if not self.check_if_sim_can_own_or_learn_new_secret(sim_info):
            return
        if complicit_sim_id is not None:
            complicit_sim_info = services.sim_info_manager().get(complicit_sim_id)
            if complicit_sim_info is not None and not secret.is_child_teen_safe(complicit_sim_info):
                return
        if sim_info is None and (complicit_sim_id is None or complicit_sim_info is None):
            return
        if sim_info is not None and not secret.is_child_teen_safe(sim_info):
            return
        can_create_secret = True
        created_secret = None
        if sim_id in self._sims_secrets:
            for secret_id in self._sims_secrets[sim_id]:
                sim_secret = self._secrets[secret_id]
                if sim_secret.guid64 == secret.guid64 and not sim_secret.has_expired and (complicit_sim_id is None or sim_secret.complicit_sims == secret.complicit_sims):
                    can_create_secret = False
                    break
        if can_create_secret:
            created_secret = self._create_scandal_secret(sim_id, secret)
        if created_secret is not None:
            self.notify_notebook_update(sim_info, secret)
            self.distribute_scandal_secret_msg(ScandalSecretMessageType.ADD, ScandalSecretOwnership.MY_SECRET, sim_id, created_secret)
            if complicit_sim_id is not None and complicit_sim_info is not None:
                self.notify_notebook_update(complicit_sim_info, secret)
                self.distribute_scandal_secret_msg(ScandalSecretMessageType.ADD, ScandalSecretOwnership.MY_SECRET, complicit_sim_id, created_secret)
        return created_secret

    def get_secret_keeper_key_tuple(self, sim_id_a:'int', sim_id_b:'int'):
        if sim_id_a < sim_id_b:
            return (sim_id_a, sim_id_b)
        return (sim_id_b, sim_id_a)

    def discover_sim_secret_response(self, dialog_inst, discoverer_sim:'SimInfo', secret_owner_id:'int', secret:'SimSecret', new_secret_discovery_loot:'LootActions'=None, complicit_sim_id:'int'=None, on_new_secret_created=None) -> 'Optional[SimSecret]':
        if dialog_inst is not None and not dialog_inst.accepted:
            return
        if secret.secret_id not in self._secrets:
            created_secret = self.add_secret_for_sims(secret_owner_id, secret.guid64, secret.secret_status, complicit_sim_id)
            if created_secret is None:
                return
            secret_discovered = self._secrets[created_secret.secret_id]
            if on_new_secret_created is not None:
                on_new_secret_created(secret_discovered)
        else:
            secret_discovered = secret
        secret_keeper_id = self.get_secret_keeper_key_tuple(discoverer_sim.sim_id, secret_owner_id)
        secret_discovered.secret_keepers[secret_keeper_id] = RelationshipSecretStatus.DISCOVERED
        if discoverer_sim.sim_id not in self._known_secrets:
            self._known_secrets[discoverer_sim.sim_id] = set()
        self._known_secrets[discoverer_sim.sim_id].add(secret_discovered.secret_id)
        discovery_loots = secret.loot_on_discovery
        for loot in discovery_loots:
            resolver = SingleSimResolver(discoverer_sim)
            loot.apply_to_resolver(resolver)
        secret_owner_sim_info = services.sim_info_manager().get(secret_owner_id)
        for loot in secret.loot_on_discovery_owner_discoverer:
            resolver = DoubleSimResolver(secret_owner_sim_info, discoverer_sim)
            loot.apply_to_resolver(resolver)
        if len(secret.complicit_sims) > 1:
            complicit_sim_id = complicit_sim_id if complicit_sim_id is not None else (secret.complicit_sims - {secret_owner_id}).pop()
            complicit_sim_info = services.sim_info_manager().get(complicit_sim_id)
            for loot in secret.loot_on_discovery_complicit_discoverer:
                resolver = DoubleSimResolver(complicit_sim_info, discoverer_sim)
                loot.apply_to_resolver(resolver)
        secret_owner_info = services.sim_info_manager().get(secret_owner_id)
        if new_secret_discovery_loot is not None:
            if complicit_sim_id is not None:
                second_sim_info = services.sim_info_manager().get(complicit_sim_id)
                resolver = DoubleSimResolver(secret_owner_info, second_sim_info)
            else:
                resolver = SingleSimResolver(secret_owner_info)
            for loot in new_secret_discovery_loot:
                loot.apply_to_resolver(resolver)
        resolver = DoubleSimResolver(discoverer_sim, secret_owner_info)
        tns_message = self.TNS_NOTIFICATION_DIALOGS.sim_secret_discovered_tns
        self.display_notification(tns_message, discoverer_sim, resolver, None, False, secret_discovered.display_icon, secret_discovered.display_name())
        self.notify_notebook_update(discoverer_sim, secret_discovered)
        self.distribute_scandal_secret_msg(ScandalSecretMessageType.ADD, ScandalSecretOwnership.OTHERS_SECRET, secret_owner_id, secret_discovered, discoverer_sim.sim_id)
        with telemetry_helper.begin_hook(sim_secret_service_telemetry_writer, TELEMETRY_SECRET_LERN, sim_info=discoverer_sim) as hook:
            hook.write_guid(TELEMETRY_SECRET_TYPE, secret.guid64)
            hook.write_guid(TELEMETRY_TARGET_SIM_ID, secret_owner_id)
            hook.write_guid(TELEMETRY_UNIQUE_SECRET_ID, secret.secret_id)
        return secret_discovered

    def discover_sim_secret(self, discoverer_sim:'SimInfo', secret_owner_id:'int', existing_secret_id:'int'=None, secret_guid:'int'=None, show_confirmation_dialog:'bool'=True, new_secret_discovery_loot:'LootActions'=None, complicit_sim_id:'int'=None, on_new_secret_created=None) -> 'SimSecret':
        owner_sim_info = services.sim_info_manager().get(secret_owner_id)
        secret = None
        if existing_secret_id is None and secret_guid is None:
            tns_message = self.TNS_NOTIFICATION_DIALOGS.no_secret_discovered_tns
            resolver = SingleSimResolver(discoverer_sim.sim_id)
            self.display_notification(tns_message, discoverer_sim, resolver)
            return
        if not self.check_if_sim_can_own_or_learn_new_secret(discoverer_sim):
            return
        else:
            creating_secret = False
            if existing_secret_id is not None and existing_secret_id in self._secrets and not self._secrets[existing_secret_id].expired:
                secret = self._secrets[existing_secret_id]
            elif secret_guid is not None:
                snippet_manager = services.get_instance_manager(sims4.resources.Types.SNIPPET)
                secret = snippet_manager.get(secret_guid)()
                creating_secret = True
            if secret is not None and secret.display_name is not None:
                if show_confirmation_dialog and creating_secret:
                    confirmation_dialog = None
                    additional_participants = {ParticipantType.PickedSecret: (secret,)}
                    resolver = DoubleSimResolver(discoverer_sim, owner_sim_info, additional_participants=additional_participants)
                    if bool(secret.creating_secret_warning_text):
                        confirmation_dialog = self.CREATE_SECRET_CONFIRMATION_DIALOG(discoverer_sim, resolver=resolver)
                    elif owner_sim_info is None or not owner_sim_info.is_selectable:
                        confirmation_dialog = self.DISCOVER_SECRET_CONFIRMATION_DIALOG(discoverer_sim, resolver=resolver)
                    if confirmation_dialog is not None:
                        confirmation_dialog.show_dialog(on_response=lambda dialog_inst: self.discover_sim_secret_response(dialog_inst, discoverer_sim, secret_owner_id, secret, new_secret_discovery_loot, complicit_sim_id=complicit_sim_id, on_new_secret_created=on_new_secret_created))
                    else:
                        self.discover_sim_secret_response(None, discoverer_sim, secret_owner_id, secret, new_secret_discovery_loot, complicit_sim_id=complicit_sim_id, on_new_secret_created=on_new_secret_created)
                else:
                    self.discover_sim_secret_response(None, discoverer_sim, secret_owner_id, secret, new_secret_discovery_loot, complicit_sim_id=complicit_sim_id, on_new_secret_created=on_new_secret_created)
                return secret

    def get_all_secrets(self) -> 'list[SimSecret]':
        return self._secrets.values()

    def get_sim_secrets_scandals(self, sim_id:'int') -> 'list[SimSecret]':
        if sim_id not in self._sims_secrets:
            return []
        sim_secret_ids = self._sims_secrets[sim_id]
        sim_secret_list = []
        for secret_id in sim_secret_ids:
            secret = self._secrets[secret_id]
            if not secret.has_expired:
                sim_secret_list.append(secret)
        return sim_secret_list

    def get_sim_scandals(self, sim_id:'int') -> 'list[SimSecret]':
        if sim_id not in self._sims_secrets:
            return []
        sim_secret_ids = self._sims_secrets[sim_id]
        scandal_list = []
        for secret_id in sim_secret_ids:
            secret = self._secrets[secret_id]
            if secret.secret_status == SecretStatus.REVEALED and not secret.has_expired:
                scandal_list.append(secret)
        return scandal_list

    def get_sim_secret_by_type(self, complicit_sims:'Set[int]', secret_to_find_guid:'int', use_original_complicit_sims:'bool'=False) -> 'Optional[SimSecret]':
        if not complicit_sims:
            return
        for complicit_sim_id in complicit_sims:
            if complicit_sim_id not in self._sims_secrets.keys():
                return
        secret_ids_to_check = []
        for complicit_sim_id in complicit_sims:
            secret_ids_to_check.extend(list(self._sims_secrets[complicit_sim_id]))
        for secret_id in secret_ids_to_check:
            checked_secret = self._secrets[secret_id]
            if checked_secret.guid64 != secret_to_find_guid:
                continue
            found_secret = True
            checked_complicit_sims = checked_secret.original_complicit_sims if use_original_complicit_sims else checked_secret.complicit_sims
            for complicit_sim_id in complicit_sims:
                if complicit_sim_id not in checked_complicit_sims:
                    found_secret = False
            if found_secret:
                return checked_secret

    def get_weighted_sim_secrets(self, secret_owner_id:'int', discoverer_id:'int', secret_severity:'SecretSeverity'=None, secret_keeper_status:'RelationshipSecretStatus'=None, child_teen_safe_participant=None) -> 'list[SimSecret]':
        if secret_owner_id not in self._sims_secrets:
            return []
        sim_secret_ids = self._sims_secrets[secret_owner_id]
        sim_secret_list = []
        for secret_id in sim_secret_ids:
            secret = self._secrets[secret_id]
            if secret.has_expired:
                continue
            if any(discoverer_id in key for key in secret.secret_keepers.keys()):
                continue
            if secret_keeper_status == RelationshipSecretStatus.UNDISCOVERED and self.check_if_sim_has_or_knows_secret(discoverer_id, secret.secret_id):
                continue
            if not (secret_keeper_status is not None and secret_keeper_status not in secret.secret_keepers.values() and secret_keeper_status != RelationshipSecretStatus.UNDISCOVERED and discoverer_id not in self._known_secrets):
                if secret_id not in self._known_secrets[discoverer_id]:
                    continue
                if child_teen_safe_participant is not None and not secret.is_child_teen_safe(child_teen_safe_participant.sim_info):
                    continue
                if secret_severity is not None:
                    secret_weight = secret.secret_severity.value
                    if secret.secret_severity == secret_severity:
                        secret_weight = MAX_WEIGHT_PRIORITY
                else:
                    secret_weight = 1
                sim_secret_list.append((secret_weight, secret))
        return sim_secret_list

    def get_sim_known_secrets(self, sim_id, target_sim_id=None) -> 'list[SimSecret]':
        sim_secrets = self._known_secrets.get(sim_id)
        if not sim_secrets:
            return []
        sim_secret_list = []
        for secret_id in sim_secrets:
            if target_sim_id is not None and target_sim_id in self._sims_secrets and secret_id not in self._sims_secrets[target_sim_id]:
                continue
            if secret_id in self._secrets and not self._secrets[secret_id].has_expired:
                sim_secret_list.append(self._secrets[secret_id])
        return sim_secret_list

    def get_secret_owner_and_complicit_by_discoverer_id(self, secret, discoverer_sim_id) -> 'set(int, int)':
        if len(secret.complicit_sims) > 1:
            (complicit_sim_a, complicit_sim_b) = secret.complicit_sims
            secret_keeper_key_tuple = self.get_secret_keeper_key_tuple(discoverer_sim_id, complicit_sim_a)
            if secret_keeper_key_tuple in secret.secret_keepers:
                return (complicit_sim_a, complicit_sim_b)
            return (complicit_sim_b, complicit_sim_a)
        else:
            return (list(secret.complicit_sims)[0], None)

    def secrets_in_sim_family(self, target_sim_id:'int') -> 'Generator[Tuple[SimSecret, int]]':
        ft_service = services.family_tree_service()
        found_secrets = []
        for family_sim_id in ft_service.get_family_sim_ids_gen(target_sim_id):
            family_sim_secrets = self.get_sim_secrets_scandals(family_sim_id)
            for secret in family_sim_secrets:
                if secret not in found_secrets:
                    found_secrets.append(secret)
                    yield (secret, family_sim_id)

    def clear_all_secrets_scandals(self) -> 'None':
        for (sim_id, secret_list) in self._sims_secrets.items():
            for secret_id in secret_list:
                secret = self._secrets[secret_id]
                sim_info = services.sim_info_manager().get(sim_id)
                if secret.secret_status == SecretStatus.REVEALED:
                    self.remove_sim_scandal(sim_info, secret)
        self._known_secrets.clear()
        self._sims_secrets.clear()
        self._secrets.clear()

    def clear_all_scandals(self) -> 'None':
        scandal_set = set()
        for (sim_id, secret_id_list) in self._sims_secrets.items():
            for secret_id in secret_id_list:
                secret = self._secrets[secret_id]
                sim_info = services.sim_info_manager().get(sim_id)
                if secret.secret_status == SecretStatus.REVEALED:
                    self.remove_sim_scandal(sim_info, secret)
        for scandal in scandal_set:
            scandal.secret_status = SecretStatus.EXPIRED

    def on_zone_load(self):
        self._add_alarm()
        sim_ids_to_remove = []
        for (sim_id, secret_id_list) in self._sims_secrets.items():
            sim_info = services.sim_info_manager().get(sim_id)
            if sim_info is None:
                sim_ids_to_remove.append(sim_id)
            else:
                for secret_id in secret_id_list:
                    secret = self._secrets[secret_id]
                    if secret.secret_status == SecretStatus.REVEALED:
                        for buff in secret.scandal_effects.scandal_buffs:
                            sim_info.add_buff(buff.buff_type)
                        self.add_scandal_commodity_listener(secret, sim_info)
        for sim_id in sim_ids_to_remove:
            self.on_death(sim_id, False)

    def on_zone_unload(self):
        self._clear_alarm()

    def remove_expired_secrets(self, _) -> 'None':
        for (secret_id, secret) in list(self._secrets.items()):
            if secret.has_expired and secret.secret_status != SecretStatus.REVEALED:
                for (secret_owner, secret_id_list) in self._sims_secrets.items():
                    secret_id_list.discard(secret.secret_id)
                for (secret_keeper, secret_id_list) in self._known_secrets.items():
                    secret_id_list.discard(secret.secret_id)
                self.distribute_scandal_secret_msg(ScandalSecretMessageType.REMOVE, ScandalSecretOwnership.MY_SECRET, None, self._secrets[secret.secret_id])
                del self._secrets[secret.secret_id]

    def _add_alarm(self):
        now = services.time_service().sim_now
        time_until_first_alarm = now.time_till_next_day_time(SimSecretTunables.DAILY_UPDATE_TIME)
        self._secret_expiration_alarm = alarms.add_alarm(self, time_until_first_alarm, self.remove_expired_secrets, repeating=True, repeating_time_span=create_time_span(days=1))

    def _clear_alarm(self):
        if self._secret_expiration_alarm is not None:
            alarms.cancel_alarm(self._secret_expiration_alarm)
            self._secret_expiration_alarm = None

    def _on_scandal_commodity_threshold_reached(self, sim_info=None, secret_id=None, loots_to_apply=None, *args, **kwargs) -> 'None':
        if sim_info is not None and loots_to_apply is not None:
            resolver = SingleSimResolver(sim_info)
            for loot in loots_to_apply:
                loot.apply_to_resolver(resolver)
        if secret_id in self._secrets:
            self._secrets[secret_id].secret_status = SecretStatus.EXPIRED
            self.distribute_scandal_secret_msg(ScandalSecretMessageType.REMOVE, ScandalSecretOwnership.MY_SECRET, None, self._secrets[secret_id])
            secret = self._secrets[secret_id]
            scandal_effects = secret.scandal_effects
            for buff in scandal_effects.scandal_buffs:
                sim_info.remove_buff_by_type(buff.buff_type)
            self.remove_scandal_commodity_listener(secret, sim_info)
            if sim_info.household.is_active_household:
                with telemetry_helper.begin_hook(sim_secret_service_telemetry_writer, TELEMETRY_SECRET_ENDS, sim_info=sim_info) as hook:
                    hook.write_guid(TELEMETRY_SECRET_TYPE, secret.guid64)
                    if not secret.created_as_scandal:
                        hook.write_guid(TELEMETRY_UNIQUE_SECRET_ID, secret.secret_id)
                    hook.write_int(TELEMETRY_SECRET_OUTCOME, TELEMETRY_SCANDAL_REMOVAL_SOURCE_EXPIRED)

    def update_secret_status(self, secret_id:'int', status:'SecretStatus') -> 'bool':
        if secret_id in self._secrets:
            secret = self._secrets[secret_id]
            secret.secret_status = status
            if status == SecretStatus.EXPIRED or status == SecretStatus.BURIED:
                message_type = ScandalSecretMessageType.REMOVE
            else:
                message_type = ScandalSecretMessageType.UPDATE
            if status != SecretStatus.REVEALED:
                self.distribute_scandal_secret_msg(message_type, ScandalSecretOwnership.MY_SECRET, None, self._secrets[secret_id])
            return True
        return False

    def update_relationship_secret_status(self, secret_id, source_sim_id, target_sim_id, relationship_secret_status) -> 'bool':
        if secret_id in self._secrets:
            secret = self._secrets[secret_id]
            secret_relationship_status_key = self.get_secret_keeper_key_tuple(source_sim_id, target_sim_id)
            secret.secret_keepers[secret_relationship_status_key] = relationship_secret_status
            secret_discoverer_id = 0
            secret_owner_id = 0
            if source_sim_id not in secret.complicit_sims:
                secret_discoverer_id = source_sim_id
                secret_owner_id = target_sim_id
            elif target_sim_id not in secret.complicit_sims:
                secret_discoverer_id = target_sim_id
                secret_owner_id = source_sim_id
            if secret_discoverer_id not in self._known_secrets:
                self._known_secrets[secret_discoverer_id] = set()
            if secret_id not in self._known_secrets[secret_discoverer_id]:
                self._known_secrets[secret_discoverer_id].add(secret_id)
            self.distribute_scandal_secret_msg(ScandalSecretMessageType.UPDATE, ScandalSecretOwnership.OTHERS_SECRET, secret_owner_id, secret, secret_discoverer_id, relationship_secret_status)
            return True
        return False

    def add_scandal_commodity_listener(self, scandal, complicit_sim_info):
        scandal_commodity = scandal.scandal_effects.scandal_commodity
        if complicit_sim_info is not None and scandal_commodity is not None:
            callback = partial(self._on_scandal_commodity_threshold_reached, complicit_sim_info, scandal.secret_id, scandal.scandal_effects.loot_on_end)
            commodity = scandal_commodity.commodity
            scandal.scandal_commodity_handler = complicit_sim_info.commodity_tracker.create_and_add_listener(commodity, scandal_commodity.scandal_threshold, callback)
            self.update_scandal_duration_time(commodity, complicit_sim_info)

    def remove_scandal_commodity_listener(self, scandal, complicit_sim_info):
        tracker = complicit_sim_info.get_tracker(scandal.scandal_effects.scandal_commodity.commodity)
        tracker.remove_listener(scandal.scandal_commodity_handler)

    def reveal_secret(self, secret_id):
        if secret_id not in self._secrets:
            return
        if not self.scandal_system_enabled:
            return
        revealed_secret = self._secrets[secret_id]
        scandal_effects = revealed_secret.scandal_effects
        if scandal_effects is None:
            return
        complicit_sims = revealed_secret.complicit_sims
        complicit_sim_list = []
        for complicit_sim_id in complicit_sims:
            complicit_sim_info = services.sim_info_manager().get(complicit_sim_id)
            complicit_sim_list.append(complicit_sim_info)
            self.add_scandal_commodity_listener(revealed_secret, complicit_sim_info)
            resolver = SingleSimResolver(complicit_sim_info)
            for loot_action in scandal_effects.loot_on_start:
                loot_action.apply_to_resolver(resolver)
            for buff in revealed_secret.scandal_effects.scandal_buffs:
                complicit_sim_info.add_buff(buff.buff_type)
            is_npc = complicit_sim_info.is_npc and services.current_zone_id() == complicit_sim_info.zone_id
            tns_message = self.TNS_NOTIFICATION_DIALOGS.npc_scandal_tns if is_npc else self.TNS_NOTIFICATION_DIALOGS.involved_in_scandal_tns
            self.display_notification(tns_message, complicit_sim_info, resolver, None, is_npc, revealed_secret.display_icon, revealed_secret.display_name())
            with telemetry_helper.begin_hook(sim_secret_service_telemetry_writer, TELEMETRY_SECRET_SCAN) as hook:
                hook.write_guid(TELEMETRY_SECRET_TYPE, revealed_secret.guid64)
                if not revealed_secret.created_as_scandal:
                    hook.write_int(TELEMETRY_UNIQUE_SECRET_ID, revealed_secret.secret_id)
        if len(complicit_sim_list) == 1:
            complicit_sim_list.append(None)
        complicit_sims_loot_resolver = DoubleSimResolver(complicit_sim_list[0], complicit_sim_list[1])
        complicit_sims_loot_resolver.set_additional_participant(ParticipantType.PickedSecret, [revealed_secret])
        for loot_action in scandal_effects.loot_on_all_complicit_sims:
            loot_action.apply_to_resolver(complicit_sims_loot_resolver)
        self.distribute_scandal_secret_msg(ScandalSecretMessageType.UPDATE, ScandalSecretOwnership.MY_SECRET, None, revealed_secret)
        return revealed_secret

    def update_notebook_status(self, secret_id:'int', sim_id:'int', is_new:'bool'):
        if secret_id not in self._secrets:
            return
        secret = self._secrets[secret_id]
        secret.notebook_status[sim_id] = is_new

    def get_notebook_entry_type(self, secret, sim_id):
        if sim_id in secret.complicit_sims:
            if secret.secret_status == SecretStatus.REVEALED:
                notebook_entry = SimSecretTunables.NOTEBOOK_ENTRY_TYPES.own_scandals_entry_type(secret_scandal_data=secret, entry_type=SecretNotebookEntryType.MY_SCANDAL, secret_holder_id=sim_id)
            elif not secret.has_expired:
                notebook_entry = SimSecretTunables.NOTEBOOK_ENTRY_TYPES.own_secrets_entry_type(secret_scandal_data=secret, entry_type=SecretNotebookEntryType.MY_SECRET, secret_holder_id=sim_id)
        elif secret.secret_status == SecretStatus.REVEALED:
            notebook_entry = SimSecretTunables.NOTEBOOK_ENTRY_TYPES.other_sims_scandals_entry_type(secret_scandal_data=secret, entry_type=SecretNotebookEntryType.OTHERS_SCANDAL, secret_holder_id=sim_id)
        elif not secret.has_expired:
            notebook_entry = SimSecretTunables.NOTEBOOK_ENTRY_TYPES.other_sims_secrets_entry_type(secret_scandal_data=secret, entry_type=SecretNotebookEntryType.OTHERS_SECRET, secret_holder_id=sim_id)
        return notebook_entry

    def notify_notebook_update(self, sim_info, secret):
        if sim_info is None:
            return
        self.update_notebook_status(secret.secret_id, sim_info.sim_id, True)
        if sim_info.is_selectable:
            notebook_entry = self.get_notebook_entry_type(secret, sim_info.sim_id)
            if notebook_entry is not None:
                category_id = NotebookTuning.get_category_id(notebook_entry.subcategory_id)
                category_tuning = NotebookTuning.NOTEBOOK_CATEGORY_MAPPING[category_id]
                subcategory_tuning = category_tuning.subcategories[notebook_entry.subcategory_id]
                op = NotifyNotebookEntryDiscovered(subcategory_tuning.subcategory_name, sim_info.id, None)
                self._loc_tooltip = subcategory_tuning.subcategory_name
                Distributor.instance().add_op(sim_info, op)

    def distribute_scandal_secret_msg(self, message_type, secret_ownership, secret_owner_id, scandal_secret, secret_keeper_id=None, relationship_secret_status=None):
        distributor_op = DistributorOps_pb2.ScandalSecretInfo()
        distributor_op.message_type = message_type
        distributor_op.secret_ownership = secret_ownership
        distributor_op.secret_owner_id = secret_owner_id if secret_owner_id is not None else 0
        distributor_op.secret_keeper_id = secret_keeper_id if secret_keeper_id is not None else 0
        scandal_secret_data_msg = UI_pb2.ScandalSecretSimpleData()
        scandal_secret_data_msg.secret_id = scandal_secret.secret_id
        scandal_secret_data_msg.name = scandal_secret.display_name()
        scandal_secret_data_msg.description = scandal_secret.display_description()
        scandal_secret_data_msg.icon = create_icon_info_msg(IconInfoData(icon_resource=scandal_secret.display_icon))
        scandal_secret_data_msg.status_id = relationship_secret_status.value if relationship_secret_status is not None else scandal_secret.secret_status.value
        expiration_date = services.time_service().sim_now + date_and_time.create_time_span(minutes=scandal_secret.remaining_expiration_time/60)
        if hasattr(scandal_secret_data_msg, 'expiration_date'):
            scandal_secret_data_msg.expiration_date = int(expiration_date.absolute_ticks())
        distributor_op.scandal_secret = scandal_secret_data_msg
        scandal_secret_data_op = GenericProtocolBufferOp(DistributorOps_pb2.Operation.SEND_SCANDAL_SECRET_INFO, distributor_op)
        Distributor.instance().add_op_with_no_owner(scandal_secret_data_op)

    def change_scandal_duration_with_lifetime_update(self, previous_lifetime:'AgeSpeeds', current_lifetime:'AgeSpeeds'):
        active_household = services.active_household()
        if previous_lifetime != current_lifetime:
            for sim_info in active_household.sim_infos:
                if sim_info.sim_id in self._sims_secrets:
                    sim_secrets = self._sims_secrets[sim_info.sim_id]
                    for secret_id in sim_secrets:
                        secret = self._secrets[secret_id]
                        if secret.secret_status == SecretStatus.REVEALED and secret.scandal_effects is not None and secret.scandal_effects.scandal_commodity is not None:
                            scandal_commodity = secret.scandal_effects.scandal_commodity
                            self.update_scandal_duration_time(scandal_commodity.commodity, sim_info, previous_lifetime, current_lifetime)
                            self.distribute_scandal_secret_msg(ScandalSecretMessageType.UPDATE, ScandalSecretOwnership.MY_SECRET, None, secret)

    def update_scandal_duration_time(self, scandal_commodity, sim_info, previous_lifetime:'AgeSpeeds'=None, current_lifetime:'AgeSpeeds'=None):
        multiplier = 1
        if previous_lifetime is not None and current_lifetime is not None:
            if current_lifetime == AgeSpeeds.FAST:
                if previous_lifetime == AgeSpeeds.NORMAL:
                    multiplier = 0.5
                elif previous_lifetime == AgeSpeeds.SLOW:
                    multiplier = 0.25
                    if current_lifetime == AgeSpeeds.NORMAL:
                        if previous_lifetime == AgeSpeeds.SLOW:
                            multiplier = 0.5
                        elif previous_lifetime == AgeSpeeds.FAST:
                            multiplier = 2
                            if current_lifetime == AgeSpeeds.SLOW:
                                if previous_lifetime == AgeSpeeds.FAST:
                                    multiplier = 4
                                elif previous_lifetime == AgeSpeeds.NORMAL:
                                    multiplier = 2
                    elif current_lifetime == AgeSpeeds.SLOW:
                        if previous_lifetime == AgeSpeeds.FAST:
                            multiplier = 4
                        elif previous_lifetime == AgeSpeeds.NORMAL:
                            multiplier = 2
            elif current_lifetime == AgeSpeeds.NORMAL:
                if previous_lifetime == AgeSpeeds.SLOW:
                    multiplier = 0.5
                elif previous_lifetime == AgeSpeeds.FAST:
                    multiplier = 2
                    if current_lifetime == AgeSpeeds.SLOW:
                        if previous_lifetime == AgeSpeeds.FAST:
                            multiplier = 4
                        elif previous_lifetime == AgeSpeeds.NORMAL:
                            multiplier = 2
            elif current_lifetime == AgeSpeeds.SLOW:
                if previous_lifetime == AgeSpeeds.FAST:
                    multiplier = 4
                elif previous_lifetime == AgeSpeeds.NORMAL:
                    multiplier = 2
        else:
            aging_service = services.get_aging_service()
            if aging_service is not None:
                aging_speed = aging_service.aging_speed
                if aging_speed == AgeSpeeds.FAST:
                    multiplier = 0.5
                elif aging_speed == AgeSpeeds.SLOW:
                    multiplier = 2
        if multiplier != 1:
            commodity = sim_info.commodity_tracker.get_statistic(scandal_commodity)
            if commodity is not None:
                new_commodity_value = commodity.get_value()*multiplier
                if new_commodity_value > commodity.max_value_tuning:
                    commodity.max_value_tuning = new_commodity_value
                commodity.set_value(new_commodity_value)

    def add_multiple_secrets(self, sim_info:'SimInfo', number_of_secrets:'int'=0, secret_status:'SecretStatus'=SecretStatus.SECRET) -> 'int':
        available_secrets = services.snippet_manager().get_ordered_types(only_subclasses_of=SimSecret)
        valid_secrets = [secret for secret in available_secrets if secret.scandal_effects is not None]
        included_secrets = 0
        if len(valid_secrets) > 0:
            instanced_sim_list = services.sim_info_manager().get_sim_infos_with_lod(SimInfoLODLevel.BASE)
            for sim in instanced_sim_list:
                if sim.sim_id != sim_info.sim_id and sim.is_young_adult_or_older:
                    for secret in valid_secrets:
                        self._create_simple_scandal_secret(sim_info, secret.guid64, secret_status, sim.sim_id)
                        included_secrets += 1
                        if included_secrets >= number_of_secrets:
                            break
                if included_secrets >= number_of_secrets:
                    break
        return included_secrets

    def add_multiple_known_secrets(self, sim_info:'SimInfo', number_of_secrets:'int'=0, secret_status:'SecretStatus'=SecretStatus.SECRET) -> 'int':
        available_secrets = services.snippet_manager().get_ordered_types(only_subclasses_of=SimSecret)
        valid_secrets = [secret for secret in available_secrets if secret.scandal_effects is not None]
        included_secrets = 0
        if len(valid_secrets) > 0:
            instanced_sim_list = services.sim_info_manager().get_sim_infos_with_lod(SimInfoLODLevel.BASE)
            for sim in instanced_sim_list:
                if sim.sim_id != sim_info.sim_id and sim.is_young_adult_or_older:
                    for secret in valid_secrets:
                        secret_created = self._create_simple_scandal_secret(sim, secret.guid64, secret_status, None)
                        if secret_created is None:
                            continue
                        if sim_info.sim_id not in self._known_secrets:
                            self._known_secrets[sim_info.sim_id] = set()
                        if secret_created.secret_id not in self._known_secrets[sim_info.sim_id]:
                            self._known_secrets[sim_info.sim_id].add(secret_created.secret_id)
                        secret_keeper_id = self.get_secret_keeper_key_tuple(sim_info.sim_id, sim.sim_id)
                        secret_created.secret_keepers[secret_keeper_id] = RelationshipSecretStatus.DISCOVERED
                        included_secrets += 1
                        if included_secrets >= number_of_secrets:
                            break
                if included_secrets >= number_of_secrets:
                    break
        return included_secrets

    def _create_simple_scandal_secret(self, sim_info, secret_guid, secret_status, complicit_sim_id=None) -> 'SimSecret':
        snippet_manager = services.get_instance_manager(sims4.resources.Types.SNIPPET)
        secret_tuning = snippet_manager.get(secret_guid)
        complicit_sims = {sim_info.sim_id, complicit_sim_id} if complicit_sim_id else {sim_info.sim_id}
        secret = secret_tuning(secret_status, complicit_sims)
        is_scandal = secret.secret_status == SecretStatus.REVEALED
        self._sims_secrets.setdefault(sim_info.sim_id, set()).add(secret.secret_id)
        self._secrets[secret.secret_id] = secret
        if complicit_sim_id is not None:
            self._sims_secrets.setdefault(complicit_sim_id, set()).add(secret.secret_id)
        if is_scandal:
            scandal_effects = secret.scandal_effects
            if scandal_effects is None:
                return
            scandal_commodity = scandal_effects.scandal_commodity
            complicit_sims = secret.complicit_sims
            for complicit_sim in complicit_sims:
                complicit_sim_info = services.sim_info_manager().get(complicit_sim)
                if scandal_commodity is not None:
                    callback = partial(self._on_scandal_commodity_threshold_reached, complicit_sim_info, secret.secret_id, scandal_effects.loot_on_end)
                    commodity = scandal_commodity.commodity
                    complicit_sim_info.commodity_tracker.create_and_add_listener(commodity, scandal_commodity.scandal_threshold, callback)
                    self.update_scandal_duration_time(commodity, complicit_sim_info)
                resolver = SingleSimResolver(complicit_sim_info)
                for loot_action in scandal_effects.loot_on_start:
                    loot_action.apply_to_resolver(resolver)
                for buff in secret.scandal_effects.scandal_buffs:
                    complicit_sim_info.add_buff(buff.buff_type)
        return secret

    def remove_sim_scandal(self, sim_info:'SimInfo', secret:'SimSecret'):
        if sim_info is not None:
            scandal_effects = secret.scandal_effects
            for buff in scandal_effects.scandal_buffs:
                sim_info.remove_buff_by_type(buff.buff_type)
            sim_info.remove_statistic(scandal_effects.scandal_commodity.commodity)
            resolver = SingleSimResolver(sim_info)
            for loot_action in scandal_effects.loot_on_end:
                loot_action.apply_to_resolver(resolver)
        self.distribute_scandal_secret_msg(ScandalSecretMessageType.REMOVE, ScandalSecretOwnership.MY_SECRET, None, self._secrets[secret.secret_id])

    def remove_known_secret(self, keeper_id:'int', secret:'SimSecret'):
        keeper_entries = [entry for entry in secret.secret_keepers if keeper_id in entry]
        if len(keeper_entries) == 0 and keeper_id in self._known_secrets:
            known_secret_ids = set(self._known_secrets[keeper_id])
            if len(known_secret_ids) > 0 and secret.secret_id in known_secret_ids:
                known_secret_ids.remove(secret.secret_id)
                self._known_secrets[keeper_id] = known_secret_ids

    def on_death(self, sim_id:'int', is_playable_ghost:'bool'):
        if sim_id not in self._sims_secrets:
            return
        if sim_id in self._sims_secrets:
            owned_secrets_id_list = self._sims_secrets[sim_id]
            for secret_id in owned_secrets_id_list:
                secret = self._secrets[secret_id]
                if len(secret.complicit_sims) > 1:
                    if sim_id in secret.complicit_sims:
                        secret.complicit_sims.remove(sim_id)
                        secret.dead_complicit_sims.add(sim_id)
                    keeper_entries_to_remove = [entry for entry in secret.secret_keepers if sim_id in entry]
                    for secret_keeper_entry in keeper_entries_to_remove:
                        del secret.secret_keepers[secret_keeper_entry]
                        for keeper_id in secret_keeper_entry:
                            if keeper_id != sim_id:
                                self.remove_known_secret(keeper_id, secret)
                else:
                    if secret.secret_status == SecretStatus.REVEALED:
                        sim_info = services.sim_info_manager().get(sim_id)
                        self.remove_sim_scandal(sim_info, secret)
                        with telemetry_helper.begin_hook(sim_secret_service_telemetry_writer, TELEMETRY_SECRET_ENDS, sim_info=sim_info) as hook:
                            hook.write_guid(TELEMETRY_SECRET_TYPE, secret.guid64)
                            hook.write_guid(TELEMETRY_SECRET_ID, secret_id)
                            hook.write_guid(TELEMETRY_SECRET_OUTCOME, TELEMETRY_SCANDAL_REMOVAL_SOURCE_DEATH)
                    secret.secret_status = SecretStatus.EXPIRED
            self._sims_secrets.pop(sim_id)
        if not is_playable_ghost:
            if sim_id in self._known_secrets:
                known_secrets_id_list = self._known_secrets[sim_id]
                for secret_id in known_secrets_id_list:
                    secret = self._secrets[secret_id]
                    keeper_entries_to_remove = [entry for entry in secret.secret_keepers if sim_id in entry]
                    for secret_keeper_entry in keeper_entries_to_remove:
                        del secret.secret_keepers[secret_keeper_entry]
                del self._known_secrets[sim_id]

