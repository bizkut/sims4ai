# Decompiled with unpyc3
from sims4.tuning.tunable import TunableTuple, TunableRange, TunableList, TunableReference
from ui.ui_dialog_notification import UiDialogNotification
import services
import sims4

class TravelGroupTuning:
    VACATION_ENDING_DAYS_TNS = TunableTuple(description="""
        When the travel group's vacation is about to end, we want to show a TNS
        letting the player know in case they want to prepare to leave or extend
        their vacation.
        """, days_before_vacation_ends=TunableRange(description="""
            The number of days before the vacation ends that we should fire
            this TNS.
            """, tunable_type=float, default=1.0, minimum=1.0, maximum=7.0), notification_to_show=UiDialogNotification.TunableFactory(description="""
            A TNS that is displayed when the Sim's vacation is about to end.
            """))
    RESIDENTIAL_WELCOME_NOTIFICATION = UiDialogNotification.TunableFactory(description="""
        A TNS that will fire when a vacation for active sim starts in a residential region.
        """)
    VACATION_CONTINUE_NOTIFICATION = UiDialogNotification.TunableFactory(description="""
        A TNS that will fire on load when not simply travelling from one zone to another
        if active sim is in travel group. (e.g. loading the save)
        
        First additional token is household name, second is time remaining.
        """)
    SS3_PARK_INTERACTIONS = TunableList(description="""
        Interactions in which to park NPC travel mates during SS3.
        One of which will be randomly selected
        """, tunable=TunableReference(description="""
                The affordance to push.
                """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), class_restrictions=('SuperInteraction',), pack_safe=True))
    VACATION_ENDING_HOURS_TNS = TunableTuple(description="""
        When the travel group's vacation is about to end, we want to show a TNS
        letting the player know in case they want to prepare to leave or extend
        their vacation.
        """, hours_before_vacation_ends=TunableRange(description="""
            The number of hours before the vacation ends that we should fire
            this TNS.
            """, tunable_type=float, default=4.0, minimum=1.0, maximum=23.0), notification_to_show=UiDialogNotification.TunableFactory(description="""
            A TNS that is displayed when the Sim's vacation is about to end.
            Tokens: 0 - number of hours left before the vacation ends.
            """))
    INSTANCED_SIM_LOOT = TunableList(description="""
        Loot given to instanced sims when they join a travel group,
        or to sims in a travel group when they are instanced.
        """, tunable=TunableReference(description="""
            Loot to apply on sim.
            """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions', 'RandomWeightedLoot'), pack_safe=True))

