# Decompiled with unpyc3
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import Tuple
import services
import sims4
from distributor.shared_messages import IconInfoData, create_icon_info_msg
from interactions import ParticipantTypeSingleSim, ParticipantType, ParticipantTypeSim
from interactions.base.picker_interaction import AutonomousPickerSuperInteraction, ObjectPickerInteraction
from objects.definition import Definition
from sims.secrets.sim_secret_enums import RelationshipSecretStatus, SecretSeverity, SecretStatus
from sims.secrets.sim_secret_tunables import SimSecretTunables
from sims.secrets.tunable_sim_secret import SimSecret
from sims.sim_info import SimInfo
from sims4.localization import LocalizationHelperTuning
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import Tunable, TunableEnumEntry, OptionalTunable, TunableVariant, HasTunableSingletonFactory, AutoFactoryInit
from sims4.tuning.tunable_base import GroupNames
from sims4.utils import flexmethod
from ui.ui_dialog_picker import ObjectPickerRow
logger = sims4.log.Logger('SimSecretInteractions', default_owner='mlopezsierra')

class PickExistingSimSecretAutonomouslySuperInteraction(AutonomousPickerSuperInteraction):
    INSTANCE_TUNABLES = {'secret_keeper_status': OptionalTunable(description="""
            If set we filter all the existing secrets with the selected secret_keeper_status (DISCOVERED, BURIED, REVEALED...)
            """, tunable=TunableEnumEntry(description="""
                The status of the secret to indicate if it is still an undiscovered secret, if it has been revealed, buried 
                """, tunable_type=RelationshipSecretStatus, default=RelationshipSecretStatus.DISCOVERED)), 'secret_severity': OptionalTunable(description="""
            If set we sort all the existing secrets, giving priority to those secrets with the selected severity.
            """, tunable=TunableEnumEntry(description="""
                The severity of the secret that will determine the impact of the scandal effects when the secret is revealed.
                """, tunable_type=SecretSeverity, default=SecretSeverity.MAJOR)), 'secret_owner_participant': TunableEnumEntry(description="""
            The sim from whom we will get the secret.
            """, tunable_type=ParticipantTypeSim, default=ParticipantTypeSim.TargetSim), 'secret_keeper_participants': OptionalTunable(description="""
            If set, it will check if there are any secrets that the chosen participant knows.
            """, tunable=TunableEnumEntry(tunable_type=ParticipantTypeSingleSim, default=ParticipantTypeSingleSim.Actor)), 'check_if_safe_for_tuned_participant': OptionalTunable(description="""
            If enabled and the tuned participant is a child or a teen, the picker should only include child-teen-safe secrets.
            """, tunable=TunableEnumEntry(tunable_type=ParticipantTypeSingleSim, default=ParticipantTypeSingleSim.Actor))}

    def _run_interaction_gen(self, timeline):
        sim_secret_service = services.sim_secrets_service()
        if sim_secret_service is not None:
            secret_owners = self.get_participants(self.secret_owner_participant)
            check_child_teen_participant = self.get_participant(self.check_if_safe_for_tuned_participant) if self.check_if_safe_for_tuned_participant is not None else None
            if len(secret_owners) > 0:
                weighted_filtered_secrets = []
                for secret_owner in secret_owners:
                    secret_owner_id = secret_owner.sim_id
                    if self.secret_keeper_participants is None:
                        secret_keeper_id = 0
                    else:
                        secret_keeper = self.get_participant(self.secret_keeper_participants)
                        if secret_keeper is not None:
                            secret_keeper_id = secret_keeper.sim_id
                        else:
                            logger.error('The selected secret_keeper_participants is either invalid or does not exist in this context.')
                            return False
                    weighted_filtered_secrets.extend(sim_secret_service.get_weighted_sim_secrets(secret_owner_id, secret_keeper_id, self.secret_severity, self.secret_keeper_status, check_child_teen_participant))
                if len(weighted_filtered_secrets) > 0:
                    chosen_secret = sims4.random.pop_weighted(weighted_filtered_secrets)
                    if chosen_secret is not None:
                        self.interaction_parameters['picked_secret'] = {chosen_secret}
                        return True
                    else:
                        logger.warn('No available secrets found for the selected participants and filters.')
                        return False
                else:
                    logger.warn('No available secrets found for the selected participants and filters.')
                    return False
            else:
                logger.warn('No available secrets found for the selected participants and filters.')
                return False

class SecretItemPickerInteraction(ObjectPickerInteraction):

    class _SecretPickerVariant(HasTunableSingletonFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'show_only_unsold': Tunable(description="""
                Decides if only secrets that were not previously sold should be shown in the picker.
                """, tunable_type=bool, default=True)}

        def create_rows_gen(self, items:[SimSecret], sim_info:SimInfo=None, **kwargs) -> [HashedTunedInstanceMetaclass]:
            for secret in items:
                if not (self.show_only_unsold and secret.sold):
                    rows = list(self.create_row_gen(secret, sim_info, **kwargs))
                    yield from rows

        def create_row_gen(self, definition:Definition, sim_info:SimInfo=None, **kwargs) -> ObjectPickerRow:
            name = LocalizationHelperTuning.get_object_name(definition)
            item_id = definition.id
            icon = IconInfoData(obj_def_id=definition.id)
            row = ObjectPickerRow(def_id=item_id, name=name, icon_info=icon, is_enable=True, row_description=self.get_description_string(definition), tag=item_id)
            yield row

        def get_picked_object_definition(self, definition_id:int, items:[Definition]) -> Definition:
            for item in items:
                if item.id == definition_id:
                    return item

    class _OtherSimsSecrets(_SecretPickerVariant):
        FACTORY_TUNABLES = {'secret_status_filter': OptionalTunable(description="""
                If set it will only display the secrets with the selected status.
                """, tunable=TunableEnumEntry(tunable_type=SecretStatus, default=SecretStatus.SECRET, invalid_enums=(SecretStatus.INVALID,))), 'relationship_secret_status_filter': OptionalTunable(description="""
                If set it will only display the secrets with the selected status.
                """, tunable=TunableEnumEntry(tunable_type=RelationshipSecretStatus, default=RelationshipSecretStatus.INVALID, invalid_enums=(RelationshipSecretStatus.INVALID,))), 'relationship_status_participant': OptionalTunable(description="""
                If set, it will check if the secret is known by the chosen participant.
                Otherwise, defaults to active sim.
                """, tunable=TunableEnumEntry(description="""
                    The sim that should already know the secrets.
                    """, tunable_type=ParticipantTypeSim, default=ParticipantTypeSim.Actor)), 'secret_owner_filter': OptionalTunable(description="""
                If set it will only display the secrets of the selected participant type.
                """, tunable=TunableEnumEntry(tunable_type=ParticipantType, default=ParticipantType.TargetSim)), 'include_target_secrets': Tunable(description="""
                If checked the secrets of Target sim will be included.
                """, tunable_type=bool, default=False), 'check_if_safe_for_tuned_participant': OptionalTunable(description="""
                If enabled and the tuned participant is a child or a teen, the picker should only include child-teen-safe secrets.
                """, tunable=TunableEnumEntry(tunable_type=ParticipantTypeSingleSim, default=ParticipantTypeSingleSim.Actor))}

        def get_secret_info(self, secret:SimSecret, secret_keeper_info, secret_owner_info):
            secret_info = [SimSecretTunables.SECRET_PICKER_TEXT.secret_holder(secret_owner_info)]
            tag_list = []
            dynasty_service = services.dynasty_service()
            dynasty_target = dynasty_service.get_sim_dynasty(secret_owner_info.id)
            if dynasty_target is not None:
                dynasty_source = dynasty_service.get_sim_dynasty(secret_keeper_info.id)
                if dynasty_source is None:
                    secret_info.append(SimSecretTunables.SECRET_PICKER_TEXT.dynasty_name(dynasty_target.name))
                elif dynasty_source.is_ally(dynasty_target):
                    secret_info.append(SimSecretTunables.SECRET_PICKER_TEXT.dynasty_name_ally(dynasty_target.name))
                elif dynasty_source.is_rival(dynasty_target):
                    secret_info.append(SimSecretTunables.SECRET_PICKER_TEXT.dynasty_name_rival(dynasty_target.name))
            if secret.secret_severity is not None:
                severity = secret.secret_severity_display_text
                if secret.secret_severity == SecretSeverity.MINOR:
                    secret_info.append(SimSecretTunables.SECRET_PICKER_TEXT.severity_minor(severity))
                    tag_list.append(SimSecretTunables.SECRET_PICKER_FILTER_TAGS.severity_minor)
                elif secret.secret_severity == SecretSeverity.MEDIUM:
                    secret_info.append(SimSecretTunables.SECRET_PICKER_TEXT.severity_medium(severity))
                    tag_list.append(SimSecretTunables.SECRET_PICKER_FILTER_TAGS.severity_medium)
                elif secret.secret_severity == SecretSeverity.MAJOR:
                    secret_info.append(SimSecretTunables.SECRET_PICKER_TEXT.severity_major(severity))
                    tag_list.append(SimSecretTunables.SECRET_PICKER_FILTER_TAGS.severity_major)
            if len(secret.complicit_sims) > 1:
                tag_list.append(SimSecretTunables.SECRET_PICKER_FILTER_TAGS.has_complicit)
                complicit_sim = next((involved_sim_id for involved_sim_id in secret.complicit_sims if involved_sim_id != secret_owner_info.id), None)
                complicit_sim_info = services.sim_info_manager().get(complicit_sim)
                secret_info.append(SimSecretTunables.SECRET_PICKER_TEXT.complicit_sim(complicit_sim_info))
            sim_secret_service = services.sim_secrets_service()
            if sim_secret_service is not None:
                sim_secret_relationship_key = sim_secret_service.get_secret_keeper_key_tuple(secret_owner_info.id, secret_keeper_info.id)
                if sim_secret_relationship_key in secret.secret_keepers:
                    status_display_name = secret.relationship_secret_status_display_text(secret_owner_info.id, secret_keeper_info.id)
                    if status_display_name is not None:
                        secret_info.append(SimSecretTunables.SECRET_PICKER_TEXT.secret_relationship_status(status_display_name))
                    if secret.secret_keepers[sim_secret_relationship_key] == RelationshipSecretStatus.BLACKMAILED:
                        tag_list.append(SimSecretTunables.SECRET_PICKER_FILTER_TAGS.blackmailed)
                    if secret.secret_keepers[sim_secret_relationship_key] == RelationshipSecretStatus.PROMISED_TO_KEEP:
                        tag_list.append(SimSecretTunables.SECRET_PICKER_FILTER_TAGS.confided)
            return (secret_info, tag_list)

        def picker_rows_gen(self, sim_info:SimInfo=None, target:SimInfo=None, resolver=None, **kwargs):
            sim_secret_service = services.sim_secrets_service()
            if sim_secret_service is None:
                yield None
            target_sim_info_id = resolver.get_participant(self.secret_owner_filter).sim_id if self.secret_owner_filter is not None else None
            secret_list = sim_secret_service.get_sim_known_secrets(sim_info.sim_id, target_sim_info_id)
            if self.secret_status_filter is not None or self.relationship_secret_status_filter is not None:
                filtered_secret_list = []
                target_secrets_set = set()
                if not self.include_target_secrets:
                    if target is not None and target.is_sim:
                        target_secrets_set = set(sim_secret_service.get_sim_secrets_scandals(target.sim_id))
                for secret in secret_list:
                    if secret in target_secrets_set:
                        continue
                    if self.check_if_safe_for_tuned_participant is not None:
                        check_child_teen_participant = resolver.get_participant(self.check_if_safe_for_tuned_participant)
                        if not secret.is_child_teen_safe(check_child_teen_participant):
                            continue
                    else:
                        if self.secret_status_filter is not None and secret.secret_status != self.secret_status_filter:
                            continue
                        if self.relationship_secret_status_filter is not None:
                            sim_secret_service = services.sim_secrets_service()
                            (secret_owner_id, complicit_sim_id) = sim_secret_service.get_secret_owner_and_complicit_by_discoverer_id(secret, sim_info.sim_id)
                            relationship_sim_id = sim_info.id
                            if self.relationship_status_participant is not None:
                                relationship_sim_id = resolver.get_participant(self.relationship_status_participant).sim_id
                            sim_secret_relationship_key = sim_secret_service.get_secret_keeper_key_tuple(secret_owner_id, relationship_sim_id)
                            complicit_secret_relationship_key = None
                            if complicit_sim_id is not None:
                                complicit_secret_relationship_key = sim_secret_service.get_secret_keeper_key_tuple(complicit_sim_id, relationship_sim_id)
                            if self.relationship_secret_status_filter == RelationshipSecretStatus.UNDISCOVERED:
                                if not sim_secret_relationship_key in secret.secret_keepers:
                                    if complicit_secret_relationship_key is not None and complicit_secret_relationship_key in secret.secret_keepers:
                                        continue
                                    filtered_secret_list.append(secret)
                            elif not (sim_secret_relationship_key in secret.secret_keepers and secret.secret_keepers[sim_secret_relationship_key] != self.relationship_secret_status_filter):
                                if complicit_secret_relationship_key is not None and complicit_secret_relationship_key in secret.secret_keepers and secret.secret_keepers[complicit_secret_relationship_key] != self.relationship_secret_status_filter:
                                    continue
                                filtered_secret_list.append(secret)
                        else:
                            filtered_secret_list.append(secret)
                secret_list = filtered_secret_list
            sorted_secret_list = sorted(secret_list, key=lambda secret: secret.secret_severity.value)
            for row in self.create_rows_gen(sorted_secret_list, sim_info, **kwargs):
                yield row

        def create_row_gen(self, secret, sim_info:SimInfo=None, **kwargs) -> ObjectPickerRow:
            is_enabled = True
            sim_secret_service = services.sim_secrets_service()
            (secret_owner_id, complicit_sim_id) = sim_secret_service.get_secret_owner_and_complicit_by_discoverer_id(secret, sim_info.sim_id)
            secret_owner_info = services.sim_info_manager().get(secret_owner_id)
            secret_owner_icon = secret_owner_info.get_icon_info_data()
            (secret_info, tag_list) = self.get_secret_info(secret, sim_info, secret_owner_info)
            sim_dynasty = services.dynasty_service().get_sim_dynasty(secret_owner_info.sim_id)
            if sim_dynasty is not None:
                dynasty_icon = create_icon_info_msg(IconInfoData(icon_resource=sim_dynasty.icon, icon_background_resource=sim_dynasty.icon_background))
            else:
                dynasty_icon = None
            row = ObjectPickerRow(name=secret.display_name(), icon_info=secret_owner_icon, is_enable=is_enabled, row_description=LocalizationHelperTuning.get_new_line_separated_strings(*secret_info), tag_list=tag_list, dynasty_icon=dynasty_icon, tag=secret)
            yield row

    class _OwnSecrets(_SecretPickerVariant):
        FACTORY_TUNABLES = {'secret_status_filter': OptionalTunable(description='\n                ', tunable=TunableEnumEntry(tunable_type=SecretStatus, default=SecretStatus.SECRET, invalid_enums=(SecretStatus.INVALID,))), 'relationship_secret_status_filter': OptionalTunable(description="""
                If set it will only display the secrets with the selected status.
                """, tunable=TunableEnumEntry(tunable_type=RelationshipSecretStatus, default=RelationshipSecretStatus.INVALID, invalid_enums=(RelationshipSecretStatus.INVALID,))), 'relationship_status_participant': OptionalTunable(description="""
                If set, it will check if there are any secrets that the chosen participant knows.
                """, tunable=TunableEnumEntry(description="""
                The sim that should already know the secrets.
                """, tunable_type=ParticipantTypeSim, default=ParticipantTypeSim.TargetSim)), 'check_if_safe_for_tuned_participant': OptionalTunable(description="""
                If enabled and the tuned participant is a child or a teen, the picker should only include child-teen-safe secrets.
                """, tunable=TunableEnumEntry(tunable_type=ParticipantTypeSingleSim, default=ParticipantTypeSingleSim.Actor))}

        def get_secret_info(self, secret:SimSecret, secret_keeper_info, secret_owner_info):
            secret_info = []
            tag_list = []
            status_display_name = secret.secret_status_display_text
            if status_display_name is not None:
                secret_info.append(SimSecretTunables.SECRET_PICKER_TEXT.secret_relationship_status(status_display_name))
            if secret.secret_severity is not None:
                severity = secret.secret_severity_display_text
                if secret.secret_severity == SecretSeverity.MINOR:
                    secret_info.append(SimSecretTunables.SECRET_PICKER_TEXT.severity_minor(severity))
                    tag_list.append(SimSecretTunables.SECRET_PICKER_FILTER_TAGS.severity_minor)
                elif secret.secret_severity == SecretSeverity.MEDIUM:
                    secret_info.append(SimSecretTunables.SECRET_PICKER_TEXT.severity_medium(severity))
                    tag_list.append(SimSecretTunables.SECRET_PICKER_FILTER_TAGS.severity_medium)
                elif secret.secret_severity == SecretSeverity.MAJOR:
                    secret_info.append(SimSecretTunables.SECRET_PICKER_TEXT.severity_major(severity))
                    tag_list.append(SimSecretTunables.SECRET_PICKER_FILTER_TAGS.severity_major)
            if len(secret.complicit_sims) > 1:
                tag_list.append(SimSecretTunables.SECRET_PICKER_FILTER_TAGS.has_complicit)
                complicit_sim = next((involved_sim_id for involved_sim_id in secret.complicit_sims if involved_sim_id != secret_owner_info.id), None)
                complicit_sim_info = services.sim_info_manager().get(complicit_sim)
                secret_info.append(SimSecretTunables.SECRET_PICKER_TEXT.complicit_sim(complicit_sim_info))
            return (secret_info, tag_list)

        def picker_rows_gen(self, sim_info:SimInfo=None, target:SimInfo=None, resolver=None, **kwargs):
            sim_secret_service = services.sim_secrets_service()
            if sim_secret_service is None:
                yield None
            secret_list = sim_secret_service.get_sim_secrets_scandals(sim_info.sim_id)
            if self.secret_status_filter is not None:
                secret_list = [secret for secret in secret_list if secret.secret_status == self.secret_status_filter]
            if self.relationship_secret_status_filter is not None and self.relationship_status_participant is not None:
                filtered_secret_list = []
                participant_sim_id = resolver.get_participant(self.relationship_status_participant).sim_id
                sim_secret_relationship_key = sim_secret_service.get_secret_keeper_key_tuple(sim_info.sim_id, participant_sim_id)
                for secret in secret_list:
                    has_complicit_sim = len(secret.complicit_sims) > 1
                    complicit_secret_relationship_key = sim_secret_relationship_key
                    if self.check_if_safe_for_tuned_participant is not None:
                        check_child_teen_participant = resolver.get_participant(self.check_if_safe_for_tuned_participant)
                        if not secret.is_child_teen_safe(check_child_teen_participant):
                            continue
                    else:
                        if has_complicit_sim:
                            involved_sims = list(secret.complicit_sims)
                            if participant_sim_id in involved_sims:
                                continue
                            complicit_secret_relationship_key = sim_secret_service.get_secret_keeper_key_tuple(services.sim_info_manager().get(involved_sims[1]).id, participant_sim_id)
                        if self.relationship_secret_status_filter == RelationshipSecretStatus.UNDISCOVERED:
                            if not sim_secret_relationship_key in secret.secret_keepers:
                                if has_complicit_sim and complicit_secret_relationship_key in secret.secret_keepers:
                                    continue
                                filtered_secret_list.append(secret)
                        elif not sim_secret_relationship_key not in secret.secret_keepers:
                            if secret.secret_keepers[sim_secret_relationship_key] != self.relationship_secret_status_filter:
                                continue
                            if not (has_complicit_sim and complicit_secret_relationship_key not in secret.secret_keepers):
                                if secret.secret_keepers[complicit_secret_relationship_key] != self.relationship_secret_status_filter:
                                    continue
                                filtered_secret_list.append(secret)
                        filtered_secret_list.append(secret)
                secret_list = filtered_secret_list
            sorted_secret_list = sorted(secret_list, key=lambda secret: secret.secret_severity.value)
            for row in self.create_rows_gen(sorted_secret_list, sim_info, **kwargs):
                yield row

        def create_row_gen(self, secret, sim_info:SimInfo=None, **kwargs) -> ObjectPickerRow:
            is_enabled = True
            involved_sims = list(secret.complicit_sims)
            secret_owner_info = services.sim_info_manager().get(involved_sims[0])
            icon_info_data = IconInfoData(icon_resource=secret.display_icon)
            (secret_info, tag_list) = self.get_secret_info(secret, sim_info, secret_owner_info)
            row = ObjectPickerRow(name=secret.display_name(), icon_info=icon_info_data, is_enable=is_enabled, row_description=LocalizationHelperTuning.get_new_line_separated_strings(*secret_info), tag_list=tag_list, tag=secret)
            yield row

    INSTANCE_TUNABLES = {'secret_picker_type': TunableVariant(description="""
            Item to be used in the picker
            """, own_secrets=_OwnSecrets.TunableFactory(), other_sims_secrets=_OtherSimsSecrets.TunableFactory(), tuning_group=GroupNames.PICKERTUNING)}

    @flexmethod
    def picker_rows_gen(cls, inst, target, context, **kwargs):
        sim_info = context.sim.sim_info
        inst_or_cls = cls if inst is None else inst
        resolver = inst_or_cls.get_resolver(target=target, context=context, **kwargs)
        for row in cls.secret_picker_type.picker_rows_gen(sim_info, target, resolver, **kwargs):
            yield row

    @classmethod
    def has_valid_choice(cls, target, context, **kwargs):
        for _ in cls.picker_rows_gen(target, context, **kwargs):
            return True
        return False

    def _on_picker_selected(self, dialog):
        if dialog.accepted and dialog.picked_results is not None:
            picked_secret = dialog.get_single_result_tag()
            if picked_secret is not None:
                self.interaction_parameters['picked_secret'] = {picked_secret}
            super(ObjectPickerInteraction, self)._on_picker_selected(dialog)

    def _push_continuation(self, obj):
        if obj is not None and self.continuation is not None:
            picked_item_set = set()
            if isinstance(obj, int):
                picked_item_set.add(obj)
            else:
                picked_item_set.add(obj.secret_id)
            self._push_picked_continuation(picked_item_set)

    def _push_continuations(self, objs):
        if objs is not None and self.continuation is not None:
            picked_item_set = set()
            for obj in objs:
                picked_item_set.add(obj.id)
            self._push_picked_continuation(picked_item_set)

