# Decompiled with unpyc3
import services
import sims4
from interactions.utils.tunable_icon import TunableIconAllPacks
from kingdom.kingdom_enums import DecreeType, TaxLevel
from sims4.localization import TunableLocalizedStringFactory, TunableLocalizedString, TunableLocalizedStringSnippet
from sims4.resources import get_protobuff_for_key
from sims4.tuning.tunable import Tunable, TunableList, TunableReference, TunableEnumEntry, HasTunableSingletonFactory, AutoFactoryInit, TunableMapping, TunableTuple, TunablePackSafeReference
from sims4.tuning.tunable_base import ExportModes
from ui.ui_dialog import UiDialog, UiDialogOkCancel

class TunableKingdomDecree(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'icon': TunableIconAllPacks(description='Icon for the decree.'), 'title': TunableLocalizedString(description='Title of the decree.'), 'decree_description': TunableLocalizedString(description='Description of the decree.'), 'on_enact_loots': TunableList(description="""
            Loots to run when the decree is enacted.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), pack_safe=True)), 'on_enact_region_buffs': TunableList(description="""
            Buffs to apply to the region when the decree is enacted.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.BUFF), pack_safe=True)), 'gameplay_descriptions': TunableList(description="""
            List of localized strings describing the gameplay effects of the decree.
            """, tunable=TunableLocalizedStringSnippet(pack_safe=True))}

    def set_protobuff_message(self, decree_msg) -> None:
        decree_msg.icon_key = get_protobuff_for_key(self.icon)
        decree_msg.title_key = self.title
        decree_msg.description_key = self.decree_description
        if self.gameplay_descriptions and hasattr(decree_msg, 'gameplay_descriptions'):
            for gameplay_description in self.gameplay_descriptions:
                decree_msg.gameplay_descriptions.append(gameplay_description.value())

class TunableKingdomTitlePriorityData(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'male_title': TunableLocalizedString(description="""
            Title to show when the sim is male
            """, export_modes=ExportModes.All), 'female_title': TunableLocalizedString(description="""
            Title to show when the sim is female
            """, export_modes=ExportModes.All), 'neutral_title': TunableLocalizedString(description="""
            Title to show when the sim is neutral
            """, export_modes=ExportModes.All)}

class TunableKingdomTitleLevelData(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'primary_data': TunableKingdomTitlePriorityData.TunableFactory(description="""
            Data for the primary title at this level.
            """, export_modes=ExportModes.All, export_class_name='KingdomTitlePriorityData'), 'tertiary_data': TunableKingdomTitlePriorityData.TunableFactory(description="""
            Data for the tertiary title at this level.
            """, export_modes=ExportModes.All, export_class_name='KingdomTitlePriorityData')}

class KingdomTuning:
    EXCLUSIVE_CAREER_LEVELS = TunableList(description="""
        Exclusive levels, meaning there can only be one sim with these levels in the world.
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.CAREER_LEVEL), pack_safe=True), export_modes=ExportModes.All)
    NOBLE_CAREER = TunableReference(description="""
        The career defining sim as a noble.
        """, manager=services.get_instance_manager(sims4.resources.Types.CAREER), pack_safe=True, export_modes=ExportModes.All)
    NOBLE_CAREER_TRACK = TunableReference(description="""
        The track defining sim as a noble.
        """, manager=services.get_instance_manager(sims4.resources.Types.CAREER_TRACK), pack_safe=True, export_modes=ExportModes.All)
    DECREES = TunableMapping(description="""
        Mapping of decree types to their respective TunableKingdomDecree.
        """, key_type=TunableEnumEntry(tunable_type=DecreeType, default=DecreeType.NONE), value_type=TunableKingdomDecree.TunableFactory())
    NUM_DECREES_PER_NEIGHBORHOOD = Tunable(description="""
        The number of decrees that can be enacted per neighborhood.
        """, tunable_type=int, default=3)
    TAXES_NAME = TunableMapping(description="""
        Mapping of tax types to their localized names.
        """, key_type=TunableEnumEntry(tunable_type=TaxLevel, default=TaxLevel.NONE), value_type=TunableLocalizedStringFactory(description='Localized name for the tax type.'), key_name='key', value_name='value', tuple_name='KingdomTaxLevelMapping', export_modes=ExportModes.ClientBinary)
    JOIN_CAREER_WARNING_DIALOG_DATA = TunableTuple(warning_message=TunableLocalizedStringFactory(description="""
            Warning string shown when a Sim tries to join the Noble Career while already having a career.
            """), warning_sim_line_text=TunableLocalizedStringFactory(description="""
            Warning line shown when a Sim tries to join the Noble Career while already having a career.
            """), accept_text=TunableLocalizedStringFactory(description="""
            Accept button text for the warning dialog."""), cancel_text=TunableLocalizedStringFactory(description="""
            Cancel button text for the warning dialog."""), dialog=UiDialog.TunableFactory(description="""
            Dialog to allow the player to choose what to do for the work day.
            """))
    SECONDARY_DEMOTION_DIALOG = UiDialogOkCancel.TunableFactory(description="""
        Dialog shown when a Secondary Title holder Sim is demoted from the Noble Career.
        """)
    TERTIARY_DEMOTION_DIALOG = UiDialogOkCancel.TunableFactory(description="""
        Dialog shown when a Tertiary Title holder Sim is demoted from the Noble Career.
        """)
    SECONDARY_QUIT_LOOT = TunableList(description="""
        Loots to run when a Secondary Title holder Sim quits the Noble Career.
        Secondary will be the actor and primary the target
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), pack_safe=True))
    PROMISED_SIM_INHERITING_LOOT = TunableList(description="""
        Loots to run when a Sim inherits the title of another sim.
        Actor will be the sim that died and target will be the sim that inherits the title.
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), pack_safe=True))
    REMOVED_AS_INHERITING_SIM_LOOT = TunableList(description="""
        Loots to run when a sim is removed as the inheritor of a title.
        Actor will be the sim that has lost the inheriting rights.
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), pack_safe=True))
    NON_PROMISED_SIM_CANDIDATES_LOOT = TunableList(description="""
        Loots to run on spouse and children when sim dies, there's no promised sim and they can claim the title.
        Actor will be the sim that died and target will the sim that can inherit the title.
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), pack_safe=True))
    NON_PROMISED_SIM_NON_CANDIDATES_LOOT = TunableList(description="""
        Loots to run on spouse and children when sim dies and there's no promised sim and they can't claim the title.
        Actor will be the sim that died and target will the sim that can inherit the title.
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), pack_safe=True))
    PROMISED_TRAIT = TunablePackSafeReference(description="""
        Trait given to a sim that is promised to inherit a title.
        """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), allow_none=True)
    DEFAULT_KINGDOM_TITLES = TunableMapping(description="""
            Mapping of kingdom title levels to their respective level.
            """, key_type=int, value_type=TunableKingdomTitleLevelData.TunableFactory(export_class_name='KingdomTitleLevelData'), key_name='level', value_name='level_data', tuple_name='KingdomTitlesMapping', export_modes=ExportModes.All)
    WORK_COMPANY_NAME = TunableLocalizedStringFactory(description="""
        String to use as the company name for nobles at work. Format {0.String} of {1.String}.
        i.e. Queen of Sulani
        """)
    BALLROOM_SITUATION = TunablePackSafeReference(description="""
        The situation used for the ballroom event.
        """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION), allow_none=True)
    DEFAULT_ENGLISH_PRONOUNS_STRINGS = TunableTuple(description="""
        Default strings for various pronoun options.
        In locs other than English, we can't generate the string for default pronouns so we need these strings
        to compare against.
        """, male=Tunable(description="""
            String for he/him pronouns.
            """, tunable_type=str, default=''), female=Tunable(description="""
            String for she/her pronouns.
            """, tunable_type=str, default=''), neutral=Tunable(description="""
            String for they/them pronouns.
            """, tunable_type=str, default=''), empty=Tunable(description="""
            String for no pronouns.
            """, tunable_type=str, default=''), export_modes=ExportModes.All, export_class_name='DefaultEnglishPronounsStrings')
    ON_AUTO_DEMOTE_LOOT = TunableList(description="""
        Loots to run when a demotion happens automatically when moving to another neighborhood.
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), pack_safe=True))

class FavorTuning:
    NOBLE_CAREER_TRACK = TunableReference(description="""
        The career track defining sim as a noble.
        """, manager=services.get_instance_manager(sims4.resources.Types.CAREER_TRACK), pack_safe=True, export_modes=ExportModes.ClientBinary)
    FAVOR_STATISTIC = TunableReference(description="""
        The statistic related to Sim favor (noble vs commoner).
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), pack_safe=True, export_modes=ExportModes.ClientBinary)
    FAVOR_UNKNOWN_ICON = TunableIconAllPacks(description="""
        The icon shown if a sim doesn't know the favor of another sim.
        """, export_modes=ExportModes.ClientBinary, allow_none=True)
    FAVOR_UNKNOWN_NAME = TunableLocalizedStringFactory(description="""
        The name shown if a sim doesn't know the favor of another sim.
        """, allow_none=True, export_modes=ExportModes.ClientBinary)

