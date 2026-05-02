# Decompiled with unpyc3
import services
import sims4
from distributor.shared_messages import IconInfoData, create_icon_info_msg
from notebook.notebook_entry import NotebookEntry, EntryData, EntrySecretScandalData, SecretScandalEntryData
from sims.secrets.sim_secret_enums import RelationshipSecretStatus, SecretSeverity, SecretStatus
from sims.secrets.sim_secret_tunables import SimSecretTunables

class NotebookEntryScandalSecretItem(NotebookEntry):
    REMOVE_INSTANCE_TUNABLES = ('entry_text', 'entry_icon', 'entry_tooltip', 'entry_sublist')

    def __init__(self, secret_scandal_data=None, entry_type=None, secret_holder_id=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.secret_scandal_data = secret_scandal_data
        self.entry_type = entry_type
        self.secret_holder_id = secret_holder_id

    @property
    def secret_object_definition_id(self):
        if self.secret_scandal_data is not None:
            return self.secret_scandal_data.guid64
        return 0

    def get_secret_definition(self):
        snippet_manager = services.get_instance_manager(sims4.resources.Types.SNIPPET)
        return snippet_manager.get(self.secret_object_definition_id)

    def is_definition_based(self):
        return True

    def get_definition_notebook_data(self, ingredient_cache=()) -> [EntryData]:
        secret_definition = self.get_secret_definition()
        if secret_definition is None:
            return
        sim_secret_service = services.sim_secrets_service()
        if sim_secret_service is None:
            return
        if self.secret_scandal_data is None:
            return
        confidantes = []
        blackmailers = []
        secret_status = None
        active_sim_info = services.active_sim_info()
        if self.secret_holder_id not in self.secret_scandal_data.complicit_sims:
            if len(self.secret_scandal_data.complicit_sims) == 1:
                secret_holder_id = next(iter(self.secret_scandal_data.complicit_sims))
                complicit_sim = 0
            else:
                (secret_holder_id, complicit_sim) = sim_secret_service.get_secret_owner_and_complicit_by_discoverer_id(self.secret_scandal_data, self.secret_holder_id)
            secret_status = self.secret_scandal_data.relationship_secret_status_display_text(secret_holder_id, self.secret_holder_id)
            secret_holder_info = services.sim_info_manager().get(secret_holder_id)
            description_text = self.secret_scandal_data.display_description(secret_holder_info)
        for (key, status) in self.secret_scandal_data.secret_keepers.items():
            secret_keeper_id = key[0] if key[1] == self.secret_holder_id else key[1]
            if status == RelationshipSecretStatus.BLACKMAILED:
                blackmailers.append(secret_keeper_id)
            if status == RelationshipSecretStatus.PROMISED_TO_KEEP:
                confidantes.append(secret_keeper_id)
        if self.secret_scandal_data.sold:
            secret_status = self.secret_scandal_data.secret_status_display_text
        secret_holder_id = 0
        description_text = self.secret_scandal_data.display_description(active_sim_info)
        complicit_sim = next((involved_sim_id for involved_sim_id in self.secret_scandal_data.complicit_sims if involved_sim_id != self.secret_holder_id), 0)
        secret_severity_text = self.secret_scandal_data.secret_severity_display_text
        if secret_severity_text is not None:
            if self.secret_scandal_data.secret_severity == SecretSeverity.MINOR:
                severity_icon_resource = SimSecretTunables.SECRET_SEVERITY_ICONS.severity_minor
                severity_name = SimSecretTunables.SECRET_PICKER_TEXT.severity_minor(secret_severity_text)
            elif self.secret_scandal_data.secret_severity == SecretSeverity.MEDIUM:
                severity_icon_resource = SimSecretTunables.SECRET_SEVERITY_ICONS.severity_medium
                severity_name = SimSecretTunables.SECRET_PICKER_TEXT.severity_medium(secret_severity_text)
            else:
                severity_icon_resource = SimSecretTunables.SECRET_SEVERITY_ICONS.severity_major
                severity_name = SimSecretTunables.SECRET_PICKER_TEXT.severity_major(secret_severity_text)
        severity_icon = create_icon_info_msg(IconInfoData(icon_resource=severity_icon_resource), name=severity_name)
        if self.secret_scandal_data.secret_status == SecretStatus.REVEALED:
            expiration_time_text = SimSecretTunables.NOTEBOOK_EXPIRATION_TEXT.scandal_expiration_text()
        else:
            expiration_time_text = SimSecretTunables.NOTEBOOK_EXPIRATION_TEXT.secret_expiration_text()
        scandal_effects = None
        if self.secret_scandal_data.scandal_effects is not None:
            scandal_effects_desc = self.secret_scandal_data.scandal_effects.scandal_effects_description
            if scandal_effects_desc is not None:
                scandal_effects = scandal_effects_desc()
        expiration_time_in_seconds = self.secret_scandal_data.remaining_expiration_time
        secret_data = EntrySecretScandalData(self.secret_scandal_data.secret_id, secret_status, expiration_time_text, expiration_time_in_seconds, complicit_sim, secret_holder_id, severity_icon, blackmailers, confidantes, scandal_effects)
        return SecretScandalEntryData(self.secret_scandal_data.display_name(), description_text, IconInfoData(icon_resource=self.secret_scandal_data.display_icon), None, None, None, self.entry_type, secret_data)

