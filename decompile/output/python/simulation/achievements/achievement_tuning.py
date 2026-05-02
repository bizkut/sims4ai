# Decompiled with unpyc3
from distributor.shared_messages import IconInfoData
from event_testing.milestone import Milestone
from event_testing.resolver import SingleSimResolver
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import OptionalTunable
from sims4.tuning.tunable_base import GroupNames
from ui.ui_dialog import UiDialogResponse
from ui.ui_dialog_notification import UiDialogNotification
import services
import sims4.localization
import sims4.log
import sims4.tuning.tunable
import ui.screen_slam
logger = sims4.log.Logger('AchievementTuning')

class Achievement(Milestone, metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.ACHIEVEMENT)):
    INSTANCE_TUNABLES = {'display_name': sims4.localization.TunableLocalizedString(description="""
            Name of this Achievement.
            """, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'descriptive_text': sims4.localization.TunableLocalizedString(description="""
            Description of this Achievement.
            """, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'point_value': sims4.tuning.tunable.Tunable(description="""
            Point value for an achievement.
            """, tunable_type=int, default=1, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.REWARDS), 'pid': sims4.tuning.tunable.TunableRange(description="""
            PID for an achievement.
            """, tunable_type=int, default=0, minimum=0, maximum=127, export_modes=sims4.tuning.tunable_base.ExportModes.ClientBinary, tuning_group=GroupNames.UI), 'xid': sims4.tuning.tunable.Tunable(description="""
            XID for an achievement.
            """, tunable_type=str, default='', allow_empty=True, export_modes=sims4.tuning.tunable_base.ExportModes.ClientBinary, tuning_group=GroupNames.UI), 'reward': sims4.tuning.tunable.TunableReference(description="""
            The reward received when this achievement is completed.
            """, manager=services.get_instance_manager(sims4.resources.Types.REWARD), allow_none=True, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.REWARDS), 'category': sims4.tuning.tunable.TunableList(description="""
            A List of all of the categories that this Achievement is a part of.
            """, tunable=sims4.tuning.tunable.TunableReference(description="""
                One of the categories that this Achievement is a part of.
                """, manager=services.get_instance_manager(sims4.resources.Types.ACHIEVEMENT_CATEGORY)), export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'is_hidden': sims4.tuning.tunable.Tunable(description="""
            If checked then this Achievement will be hidden from the
            Achievement UI until it has been completed.
            """, tunable_type=bool, default=False, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'icon': sims4.tuning.tunable.TunableResourceKey(None, resource_types=sims4.resources.CompoundTypes.IMAGE, description="""
            The icon to be displayed in the panel view.
            """, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'screen_slam': OptionalTunable(description="""
            Which screen slam to show when this achievement is completed.  
            Localization Tokens: Achievement Name = {0.String}
            """, tunable=ui.screen_slam.TunableScreenSlamSnippet(), tuning_group=GroupNames.UI), 'notification': OptionalTunable(description="""
            If enabled, this notification will show when the achievement is
            completed.
            """, tunable=UiDialogNotification.TunableFactory(locked_args={'title': None, 'text': None, 'icon': None, 'primary_icon_response': UiDialogResponse(text=None, ui_request=UiDialogResponse.UiDialogUiRequest.SHOW_ACHIEVEMENTS)}), tuning_group=GroupNames.UI)}

    @classmethod
    def handle_event(cls, sim_info, event, resolver):
        if sim_info is not None and sim_info.account is not None:
            sim_info.account.achievement_tracker.handle_event(cls, event, resolver)

    @classmethod
    def register_callbacks(cls):
        tests = [objective.objective_test for objective in cls.objectives]
        services.get_event_manager().register_tests(cls, tests)

    @classmethod
    def show_achievement_notification(cls, sim_info):
        if cls.notification is not None:
            dialog = cls.notification(sim_info, SingleSimResolver(sim_info), title=lambda *_, **__: cls.display_name, text=lambda *_, **__: cls.descriptive_text)
            dialog.show_dialog(icon_override=IconInfoData(icon_resource=cls.icon), event_id=cls.guid64)

class AchievementCat(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.ACHIEVEMENT_CATEGORY)):
    INSTANCE_TUNABLES = {'display_text': sims4.localization.TunableLocalizedString(description="""
            The name of this Achievement Category in the UI.
            """, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'sorting_order': sims4.tuning.tunable.Tunable(description="""
            The sort order of this Achievement Category in the UI.
            """, tunable_type=int, default=0, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI)}

class AchievementCollection(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.ACHIEVEMENT_COLLECTION)):
    INSTANCE_TUNABLES = {'display_text': sims4.localization.TunableLocalizedString(description="""\"
            Text used to describe the achievement reward set.
            """, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI)}

