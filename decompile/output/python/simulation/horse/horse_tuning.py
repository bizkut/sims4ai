# Decompiled with unpyc3
import enum
import services
import sims4.resources
from sims4.tuning.tunable import Tunable, TunablePackSafeReference
from ui.ui_dialog_notification import TunableUiDialogNotificationSnippet

class HorseTuning:
    PAIRED_HORSE_MINIMUM_ROUTE_NEARBY_DISTANCE = Tunable(description="""
        The minimum distance we require for the horse to try to route nearby.
        If the carried sim wants to dismount the horse, we will evaluate whether
        their path is sufficiently far, and try to have the horse route near their
        final destination before retrying on the rider.
        """, tunable_type=float, default=5.0)
    ROUTE_NEARBY_DISMOUNT_RADIUS = Tunable(description="""
        Tuned radius for the fallback dismount during Route Rider Nearby. This is 
        used to generate a circle constraint when the rider is unable to use the 
        original interaction's constraint, and should accommodate the size of the horse.
        
        i.e. when a horse is blocked from routing a rider to their original
        destination by a portal, we will generate a constraint from this radius.
        """, tunable_type=float, default=5.0)
    HORSE_FIRST_PLAY_NOTIFICATION = TunableUiDialogNotificationSnippet(description="""
        The notification to show a household if they have a horse 
        a part of their family.
        """)
    REINS_DOWN_TRAIT = TunablePackSafeReference(description="""
        Trait that gets added to the rider when the reins are down.
        """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT))

