# Decompiled with unpyc3
import sims4.resources
from sims4.tuning.tunable import TunableMapping, Tunable
from ui.ui_dialog_notification import UiDialogNotification
logger = sims4.log.Logger('Live Event Dialogs', default_owner='dplourde')

class LiveEventDialogs:
    REWARD_NOTIFICATIONS = TunableMapping(description="""
        Mapping of LiveEvent Ids to the TNS dialog to display when a new reward has become available.
        To find Live Event Id:
            1. Check AMP.
            2. Run `liveevents.list_events` console command.
            3. Open LiveEventUI and run `ui.liveEvents.current_event_details` console command.
        """, key_type=Tunable(description="""
            LiveEventId.
            """, tunable_type=str, default=''), value_type=UiDialogNotification.TunableFactory(description="""
            TNS dialog to display when a new reward has become available.
            """), key_name='event_id', value_name='notification')

