# Decompiled with unpyc3
import services
import sims4
from event_testing.tests import TunableTestSet
from sims4.tuning.tunable import TunablePackSafeReference
from ui.ui_dialog_notification import TunableUiDialogNotificationSnippet

class LandlordTuning:
    LANDLORD_FILTER = TunablePackSafeReference(description="""
        The Sim Filter used to find/create a Landlord for the game.
        """, manager=services.get_instance_manager(sims4.resources.Types.SIM_FILTER), class_restrictions=('TunableSimFilter',))
    LANDLORD_REL_BIT = TunablePackSafeReference(description="""
        The rel bit to add between a landlord and apartment tenants. This will
        be removed if a tenant moves out of an apartment.
        """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), class_restrictions=('RelationshipBit',))
    TENANT_REL_BIT = TunablePackSafeReference(description="""
        The rel bit to add between an apartment Tenant and their Landlord. This
        will be removed if a tenant moves out of an apartment.
        """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), class_restrictions=('RelationshipBit',))
    LANDLORD_TRAIT = TunablePackSafeReference(description="""
        The Landlord Trait used in testing and Sim Filters.
        """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), class_restrictions=('Trait',))
    LANDLORD_FIRST_PLAY_RENT_REMINDER_NOTIFICATION = TunableUiDialogNotificationSnippet(description="""
        The notification to show a household if they are played on a new
        apartment home.
        """)
    HOUSEHOLD_LANDLORD_EXCEPTION_TESTS = TunableTestSet(description="""
        Tests to run when determining if a household requires a landlord.
        """)

