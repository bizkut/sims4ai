# Decompiled with unpyc3
import services
import sims4
from interactions.utils.tunable_icon import TunableIconFactory, TunableIcon, TunableIconAllPacks
from sims4.localization import TunableLocalizedStringFactory
from sims4.tuning.tunable import TunableTuple, Tunable, TunableReference, TunableEnumEntry
from tag import TunableTag
from tunable_time import TunableTimeOfDay
from ui.notebook_tuning import NotebookSubCategories

class SimSecretTunables:
    SECRET_PICKER_TEXT = TunableTuple(description="""
        The notifications and dialogs that will be triggered when a secret has been created, revealed or discovered.
        """, secret_holder=TunableLocalizedStringFactory(description="<font color='#0949AB'>Secret holder: {0.SimName}</font>"), dynasty_name=TunableLocalizedStringFactory(description='{0.String}'), dynasty_name_ally=TunableLocalizedStringFactory(description="<font color='#199C2C'>{0.String}</font>"), dynasty_name_rival=TunableLocalizedStringFactory(description="<font color='#EC262E'>{0.String}</font>"), severity_major=TunableLocalizedStringFactory(description="Severity: <font color='#EC262E'>{0.String}</font>"), severity_medium=TunableLocalizedStringFactory(description="Severity: <font color='#E9790A'>{0.String}</font>"), severity_minor=TunableLocalizedStringFactory(description="Severity: <font color='#1E81E6'>{0.String}</font>"), complicit_sim=TunableLocalizedStringFactory(description='Complicit: {0.SimFirstName}'), secret_relationship_status=TunableLocalizedStringFactory(description="<font color='#666666''>{0.String}</font>"))
    SECRET_PICKER_STATUS = TunableTuple(description="""
        The available statuses displayed in the secret pickers.
        """, own_secrets=TunableTuple(description="""
            The available statuses displayed in the own secret pickers.
            """, secret=TunableLocalizedStringFactory(description='Unrevealed'), buried=TunableLocalizedStringFactory(description='Buried'), sold=TunableLocalizedStringFactory(description='Sold')), other_sims_secrets=TunableTuple(description="""
            The available statuses displayed in the other sims secret pickers.
            """, discovered=TunableLocalizedStringFactory(description='Discovered'), blackmailed=TunableLocalizedStringFactory(description='Blackmailed'), confided=TunableLocalizedStringFactory(description='Confided')))
    SECRET_PICKER_FILTER_TAGS = TunableTuple(description="""
        The notifications and dialogs that will be triggered when a secret has been created, revealed or discovered.
        """, has_complicit=TunableTag(description="""
            The object tag that allow filtering the secrets with complicit sims.
            """), severity_major=TunableTag(description="""
            The object tag that allow filtering the secrets with major severity.
            """), severity_medium=TunableTag(description="""
            The object tag that allow filtering the secrets with medium severity.
            """), severity_minor=TunableTag(description="""
            The object tag that allow filtering the secrets with minor severity.
            """), blackmailed=TunableTag(description="""
            The object tag that allow filtering the secrets that has been blackmailed.
            """), confided=TunableTag(description="""
            The object tag that allow filtering the secrets that has been confided.
            """))
    DAILY_UPDATE_TIME = TunableTimeOfDay(description="""
        The time of day the expired secrets will be removed.
        """, default_hour=7)
    NOTEBOOK_EXPIRATION_TEXT = TunableTuple(description="""
        The text that will be displayed for secrets and scandals in the notebook UI to display the remaining time.
        """, secret_expiration_text=TunableLocalizedStringFactory(description="<font color='#0949AB'>Fades into obscurity </font>"), scandal_expiration_text=TunableLocalizedStringFactory(description="<font color='#0949AB'>Remaining time: </font>"))
    NOTEBOOK_ENTRY_TYPES = TunableTuple(description="""
        All the notebook entries that can be created for the secrets and scandals feature
        """, own_secrets_entry_type=TunableReference(description="""
            Reference to the notebook entry tuning which will correspond to the 
            fishing bait notebook entry where we will get all the shared 
            tunables.
            """, manager=services.get_instance_manager(sims4.resources.Types.NOTEBOOK_ENTRY), class_restrictions='NotebookEntryScandalSecretItem', pack_safe=True), own_scandals_entry_type=TunableReference(description="""
            Reference to the notebook entry tuning which will correspond to the 
            fishing bait notebook entry where we will get all the shared 
            tunables.
            """, manager=services.get_instance_manager(sims4.resources.Types.NOTEBOOK_ENTRY), class_restrictions='NotebookEntryScandalSecretItem', pack_safe=True), other_sims_secrets_entry_type=TunableReference(description="""
            Reference to the notebook entry tuning which will correspond to the 
            fishing bait notebook entry where we will get all the shared 
            tunables.
            """, manager=services.get_instance_manager(sims4.resources.Types.NOTEBOOK_ENTRY), class_restrictions='NotebookEntryScandalSecretItem', pack_safe=True), other_sims_scandals_entry_type=TunableReference(description="""
            Reference to the notebook entry tuning which will correspond to the 
            fishing bait notebook entry where we will get all the shared 
            tunables.
            """, manager=services.get_instance_manager(sims4.resources.Types.NOTEBOOK_ENTRY), class_restrictions='NotebookEntryScandalSecretItem', pack_safe=True))
    SECRET_SEVERITY_ICONS = TunableTuple(description="""
        The icons that will be displayed for each secret severity.
        """, severity_minor=TunableIconAllPacks(description="""
            The scandal-secret minor severity icon.
            """), severity_medium=TunableIconAllPacks(description="""
            The scandal-secret medium severity icon.
            """), severity_major=TunableIconAllPacks(description="""
            The scandal-secret major severity icon.
            """))
    SECRET_SEVERITY_DISPLAY_NAME = TunableTuple(description="""
        The icons that will be displayed for each secret severity.
        """, severity_minor=TunableLocalizedStringFactory(description='Minor'), severity_medium=TunableLocalizedStringFactory(description='Medium'), severity_major=TunableLocalizedStringFactory(description='Major'))

