# Decompiled with unpyc3
from _collections import defaultdict
import random
from interactions.utils.tunable_icon import TunableIcon
from sims4.localization import TunableLocalizedString, TunableLocalizedStringFactory, TunableLocalizedStringVariant
from sims4.tuning.geometric import TunableCurve
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import Tunable, TunableList, TunableTuple, TunableResourceKey, TunableReference, AutoFactoryInit, HasTunableSingletonFactory, TunableVariant, OptionalTunable, TunableEnumEntry, TunableEnumFlags, TunableRange, TunableMapping, TunableSet, TunablePackSafeResourceKey, TunablePackSafeReference
from sims4.tuning.tunable_base import ExportModes, GroupNames
from sims4.utils import classproperty
import sims4.log
import sims4.resources
import sims4.tuning
from buffs.tunable import TunableBuffReference
from clubs.club_enums import ClubHangoutSetting
from event_testing.resolver import SingleSimResolver
from objects.doors.door_enums import VenueFrontdoorRequirement
from scheduler import SituationWeeklySchedule, WeeklySchedule
from sims.sim_info_types import Species
from situations.situation_guest_list import SituationGuestList, SituationInvitationPurpose, SituationGuestInfo
from situations.situation_types import GreetedStatus
from ui.ui_tuning import TunableUiMessage
from venues.civic_policies.venue_civic_policy_provider import VenueCivicPolicyProvider
from venues.npc_summoning import ResidentialLotArrivalBehavior, CreateAndAddToSituation, AddToBackgroundSituation, NotfifyZoneDirector
from venues.venue_enums import TierBannerAppearanceState, VenueTypes, VenueFlags
from venues.venue_object_test import TunableVenueObjectWithPair
import date_and_time
import services
import tag
import venues
logger = sims4.log.Logger('Venues')

class ResidentialZoneFixupForNPC(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'description': """
            Specify what to do with a non resident NPC on a residential lot
            when the zone has to be fixed up on load. 
            This fix up will occur if sim time or the
            active household has changed since the zone was last saved.
            """, 'player_lot_greeted': CreateAndAddToSituation.TunableFactory(), 'npc_lot_greeted': CreateAndAddToSituation.TunableFactory(), 'npc_lot_ungreeted': CreateAndAddToSituation.TunableFactory()}

    def __call__(self, npc_infos, purpose=None):
        situation_manager = services.get_zone_situation_manager()
        is_active_household_residence = False
        active_household = services.active_household()
        if active_household is not None:
            is_active_household_residence = active_household.considers_current_zone_its_residence()
        for sim_info in npc_infos:
            npc = sim_info.get_sim_instance()
            if npc is None:
                continue
            greeted_status = situation_manager.get_npc_greeted_status_during_zone_fixup(sim_info)
            if is_active_household_residence:
                if greeted_status == GreetedStatus.GREETED:
                    logger.debug('Player lot greeted {} during zone fixup', sim_info, owner='sscholl')
                    self.player_lot_greeted((sim_info,))
                    if greeted_status == GreetedStatus.WAITING_TO_BE_GREETED:
                        logger.debug('NPC lot waiting to be greeted {} during zone fixup', sim_info, owner='sscholl')
                        self.npc_lot_ungreeted((sim_info,))
                    elif greeted_status == GreetedStatus.GREETED:
                        logger.debug('NPC lot greeted {} during zone fixup', sim_info, owner='sscholl')
                        self.npc_lot_greeted((sim_info,))
                    else:
                        logger.debug('No option for {} during zone fixup', sim_info, owner='sscholl')
            elif greeted_status == GreetedStatus.WAITING_TO_BE_GREETED:
                logger.debug('NPC lot waiting to be greeted {} during zone fixup', sim_info, owner='sscholl')
                self.npc_lot_ungreeted((sim_info,))
            elif greeted_status == GreetedStatus.GREETED:
                logger.debug('NPC lot greeted {} during zone fixup', sim_info, owner='sscholl')
                self.npc_lot_greeted((sim_info,))
            else:
                logger.debug('No option for {} during zone fixup', sim_info, owner='sscholl')

class ResidentialTravelDisplayName(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'description': """
        Specify the contextual string for when a user clicks to travel to an
        adjacent lot in the street.
        """, 'ring_doorbell_name': TunableLocalizedStringFactory(description="""
            The interaction name for when the actor doesn't know any Sims that live on the
            destination lot.
            
            Tokens: 0:ActorSim
            Example: \"Ring Doorbell\"
            """), 'visit_sim_name': TunableLocalizedStringFactory(description="""
            The interaction name for when the actor knows exactly one Sim that lives on the
            destination lot.
            
            Tokens: 0:ActorSim, 1:Sim known
            Example: \"Visit {1.SimName}\"
            """), 'visit_household_name': TunableLocalizedStringFactory(description="""
            The interaction name for when the actor knows more than one Sim
            that lives on the destination lot, or the Sim they know is not at
            home.
            
            Tokens: 0:ActorSim, 1:Household Name
            Example: \"Visit The {1.String} Household\"
            """), 'visit_the_household_plural_name': TunableLocalizedStringFactory(description="""
            The interaction name for when the actor knows more than one Sim
            that lives on the destination lot, or the Sim they know is not at
            home, and everyone who lives there has the same household name as
            their last name.
            
            Tokens: 0:ActorSim, 1:Household Name
            Example: \"Visit The {1.String|enHouseholdNamePlural}\"
            """), 'no_one_home_encapsulation': TunableLocalizedStringFactory(description="""
            The string that gets appended on the end of our interaction string
            if none of the household Sims at the destination lot are home.
            
            Tokens: 0:Interaction Name
            Example: \"{0.String} (No One At Home)\"
            """), 'go_here_name': TunableLocalizedStringFactory(description="""
            The interaction name for when no household lives on the destination
            lot.
            
            Tokens: 0:ActorSim
            Example: \"Go Here\"
            """), 'go_home_name': TunableLocalizedStringFactory(description="""
            The interaction name for when the actor's home lot is the
            destination lot.
            
            Tokens: 0:ActorSim
            Example: \"Go Home\"
            """)}

    def __call__(self, target, context):
        sim = context.sim
        lot_id = context.pick.lot_id
        if lot_id is None:
            return
        persistence_service = services.get_persistence_service()
        to_zone_id = context.pick.get_zone_id_from_pick_location()
        if to_zone_id is None:
            return
        if sim.sim_info.vacation_or_home_zone_id == to_zone_id:
            return self.go_home_name(sim)
        household_id = None
        zone_data = persistence_service.get_zone_proto_buff(to_zone_id)
        if zone_data is not None:
            household_id = zone_data.household_id
        if household_id:
            household = services.household_manager().get(household_id)
        else:
            household = None
        if household is None:
            return self.go_here_name(sim)
        sim_infos_known = False
        sim_infos_known_at_home = []
        sim_infos_at_home = False
        same_last_name = True
        for sim_info in household.sim_info_gen():
            if sim_info.relationship_tracker.get_all_bits(sim.id):
                sim_infos_known = True
                if sim_info.zone_id == to_zone_id:
                    sim_infos_known_at_home.append(sim_info)
            if sim_info.zone_id == to_zone_id:
                sim_infos_at_home = True
            if not sim_info.last_name == household.name:
                same_last_name = False
        if not sim_infos_known:
            travel_name = self.ring_doorbell_name(sim)
        elif len(sim_infos_known_at_home) == 1:
            return self.visit_sim_name(sim, sim_infos_known_at_home[0])
        else:
            if same_last_name:
                travel_name = self.visit_the_household_plural_name(sim, household.name)
            else:
                travel_name = self.visit_household_name(sim, household.name)
            if not sim_infos_at_home:
                return self.no_one_home_encapsulation(travel_name)
            else:
                return travel_name
        if not sim_infos_at_home:
            return self.no_one_home_encapsulation(travel_name)
        else:
            return travel_name

class CommercialTravelDisplayName(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'visit_venue_name': TunableLocalizedStringFactory(description="""
            The interaction name for when the actor visit this venue
            
            Tokens: 0:ActorSim
            """)}

    def __call__(self, target, context):
        if context is None:
            return
        return self.visit_venue_name(context.sim)

class Venue(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.VENUE)):
    NEW_VENUE_TUNING_GROUP = 'New Venue Dialog'
    NEW_VENUE_DIALOG_SPECIAL_CASES = TunableList(description="""
        A list of venues that will always be eligible for the new venue dialog, even if they aren't
        compatible with the region, or displayed in the UI. Currently both of those things need to
        be true in order to see the New Venue Dialog for a venue. Additions to this list will show
        up without meeting those requirements.
        
        Example: High School isn't compatible with any regions and doesn't show up in the UI because
        we don't want players creating their own high school lots. You need to edit the existing 
        high school lot instead. Adding the High School venue to this list will allow the New Venue
        Dialog to be displayed from any region.
        """, tunable=TunableReference(description="""
            A reference to the venue that you would like to be able to see the New Venue Dialog for
            from any region, regardless of visibility in the UI or compatability with the current 
            region.
            """, manager=services.get_instance_manager(sims4.resources.Types.VENUE), pack_safe=True), export_modes=ExportModes.ClientBinary)
    DEFAULT_FALLBACK_SMALL_BUSINESS_SEED = TunablePackSafeReference(description="""
        The default pre-made small business that will be applied if venue tuning has no specific one and auto generate 
        was checked in the venue purchase dialog..
        """, manager=services.get_instance_manager(sims4.resources.Types.SMALL_BUSINESS_SEED), allow_none=True)
    INSTANCE_TUNABLES = {'display_name': TunableLocalizedString(description="""
            Name that will be displayed for the venue
            """, export_modes=ExportModes.All), 'display_name_with_tier': TunableLocalizedString(description="""
            Name that will be displayed in contexts where we also want to show
            the current venue tier. If this venue has no venue tiers, this
            name will be ignored and display_name will be used.
            """, allow_none=True, export_modes=ExportModes.All), 'display_name_incomplete': TunableLocalizedString(description="""
            Name that will be displayed for the incomplete venue
            """, allow_none=True, export_modes=ExportModes.All), 'venue_description': TunableLocalizedString(description="""
            Description of Venue that will be displayed
            """, export_modes=ExportModes.All), 'venue_icon': TunableResourceKey(description="""
            Venue Icon for UI
            """, resource_types=sims4.resources.CompoundTypes.IMAGE, export_modes=ExportModes.All), 'venue_thumbnail': TunableResourceKey(description="""
            Image of Venue that will be displayed""", resource_types=sims4.resources.CompoundTypes.IMAGE, allow_none=True, export_modes=ExportModes.All), 'venue_buffs': TunableList(description="""
            A list of buffs that are added on Sims while they are instanced in
            this venue.
            """, tunable=TunableBuffReference(description="""
                A buff that exists on Sims while they are instanced in this
                venue.
                """, pack_safe=True)), 'venue_type': TunableEnumEntry(description="""
            The venue's functional type. Used to distinguish venues that function differently.
            """, tunable_type=VenueTypes, default=VenueTypes.STANDARD, export_modes=ExportModes.All), 'venue_flags': TunableEnumFlags(description="""
            Venue flags used to mark a venue with specific properties.
            """, enum_type=VenueFlags, allow_no_flags=True, default=VenueFlags.NONE, export_modes=ExportModes.All), 'allow_game_triggered_events': Tunable(description="""
            Whether this venue can have game triggered events. ex for careers
            """, tunable_type=bool, default=False), 'background_event_schedule': SituationWeeklySchedule.TunableFactory(description="""
            The Background Events that run on this venue. They run underneath
            any user facing Situations and there can only be one at a time. The
            schedule times and durations are windows in which background events
            can start.
            """), 'special_event_schedule': SituationWeeklySchedule.TunableFactory(description="""
            The Special Events that run on this venue. These run on top of
            Background Events. We run only one user facing event at a time, so
            if the player started something then this may run in the
            background, otherwise the player will be invited to join in on this
            Venue Special Event.
            """), 'required_objects': TunableList(description="""
            A list of objects that are required to be on a lot before
            that lot can be labeled as this venue.
            """, tunable=TunableVenueObjectWithPair(description="""
                Specify object tag(s) that must be on this venue. Allows you to
                group objects, i.e. weight bench, treadmill, and basketball
                goals are tagged as 'exercise objects.'
                
                This is not the same as automatic objects tuning. 
                Please read comments for both the fields.
                """), export_modes=ExportModes.All), 'venue_tiers': TunableList(description="""
            A list of requirements where each requirement corresponds to a tier 
            that will be shown in the buildbuy tier UI. Tiers should be tuned
            in order from worst (tier n) to best (tier 1), where worst is the
            element of this list.
            """, tunable=TunableTuple(required_object=TunableVenueObjectWithPair(description="""
                    Specify object tag(s) that must be on this venue. Allows you to
                    group objects, i.e. weight bench, treadmill, and basketball
                    goals are tagged as 'exercise objects.'
                    
                    This is not the same as automatic objects tuning. 
                    Please read comments for both the fields.
                    """), icon=TunableIcon(description="""
                    If tuned, an icon to associate with this requirement in the UI.
                    Currently only supported for venue tier requirements.
                    """, export_modes=ExportModes.All, allow_none=True), tier_banner_text=TunableLocalizedString(description="""
                    If tuned, text which will be displayed on the tier banner if
                    this requirement is the current active tier requirement.
                    """, export_modes=ExportModes.All, allow_none=True), tier_banner_state=TunableEnumEntry(description="""
                    The state to set on the tier banner in the UI if this
                    requirement is the current active tier requirement.
                    """, tunable_type=TierBannerAppearanceState, default=TierBannerAppearanceState.INVALID, export_modes=ExportModes.All), tier_name=TunableLocalizedString(description="""
                    If tuned, the name of this tier. This will be used in places 
                    where we want to display a tier, but will not be used in the
                    requirements panel (that will still be object_display_name).
                    """, export_modes=ExportModes.All, allow_none=True), tier_name_two_lines=TunableLocalizedString(description="""
                    If tuned, the name of this tier. This will be used in places
                    like the tier cell view where we need to format the tier
                    name as Tier x
Tier Name.
                    """, export_modes=ExportModes.All, allow_none=True), zone_modifiers=TunableSet(description="""
                    A set of zone modifiers to apply if this requirement is met.
                    These zone modifiers will be \"hidden\" from the UI and will not
                    appear as lot traits in the lot trait molecule or manage worlds.
                    """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ZONE_MODIFIER), pack_safe=True), export_modes=ExportModes.All), export_class_name='TunableVenueTier'), export_modes=ExportModes.All), 'forbidden_objects': TunableList(description="""
            A list of objects that are not allowed on the lot.  If they are 
            placed, the lot cannot be labeled as this venue.
            """, tunable=TunableVenueObjectWithPair(description="""
                Specify object tag(s) that can't be on this venue. Allows you to
                group objects, i.e. weight bench, treadmill, and basketball
                goals are tagged as 'exercise objects.'
                
                This is not the same as automatic objects tuning. 
                Please read comments for both the fields.
                """), export_modes=ExportModes.All), 'tier_banner_max_fail_text': TunableLocalizedString(description="""
            If tuned, a message that will be displayed in the tier
            banner if the venue fails to satisfy the lowest tier due to
            being over the maximum for that tier requirement.
            """, export_modes=ExportModes.All, allow_none=True), 'tier_banner_min_fail_text': TunableLocalizedString(description="""
            If tuned, a message that will be displayed in the tier
            banner if the venue fails to satisfy the lowest tier due to
            being under the minimum for that tier requirement.
            """, export_modes=ExportModes.All, allow_none=True), 'npc_summoning_behavior': TunableMapping(description="""
            Whenever an NPC is summoned to a lot by the player, determine
            which action to take based on the summoning purpose. The purpose
            is a dynamic enum: venues.venue_constants.NPCSummoningPurpose.
            
            The action will generally involve either adding a sim to an existing
            situation or creating a situation then adding them to it.
            
            \\depot\\Sims4Projects\\Docs\\Design\\Open Streets\\Open Street Invite Matrix.xlsx
            
            residential: This is behavior pushed on the NPC if this venue was a residential lot.
            create_situation: Place the NPC in the specified situation/job pair.
            add_to_background_situation: Add the NPC the currently running background 
            situation in the venue.
            notify_zone_director: notifies the current zones zone director that
            a sim needs to be spawned and lets the zone director handle it.
            """, key_type=sims4.tuning.tunable.TunableEnumEntry(description="""
                The different reasons that we have for summoning an NPC. Every
                time an NPC is summoned they are given one of these reasons
                as a key to how we want to handle that Sim.
                """, tunable_type=venues.venue_constants.NPCSummoningPurpose, default=venues.venue_constants.NPCSummoningPurpose.DEFAULT), value_type=TunableMapping(description="""
                A mapping between species and the action we want to take.  If
                a species doesn't have specific tuning then the Human species
                tuning will be used instead.
                """, key_type=TunableEnumEntry(description="""
                    The species that we want to use to perform this behavior.
                    """, tunable_type=Species, default=Species.HUMAN, invalid_enums=(Species.INVALID,)), value_type=TunableVariant(description="""
                    The behavior that we want to accomplish based on the summoning
                    type.
                    """, locked_args={'disabled': None}, residential=ResidentialLotArrivalBehavior.TunableFactory(), create_situation=CreateAndAddToSituation.TunableFactory(), add_to_background_situation=AddToBackgroundSituation.TunableFactory(), notify_zone_director=NotfifyZoneDirector.TunableFactory(), default='disabled')), tuning_group=GroupNames.TRIGGERS), 'store_travel_group_placed_objects': Tunable(description="""
            If checked, any placed objects while in a travel group will be returned to household inventory once
            travel group is disbanded.
            """, tunable_type=bool, default=False), 'player_requires_visitation_rights': OptionalTunable(description="""
            If enabled, then lots of this venue type will require player Sims that
            are not on their home lot to go through the process of being greeted
            before they are given full rights to using the lot.
            """, tunable=TunableTuple(ungreeted=TunableReference(description="""
                    The situation to create for ungreeted player sims on this lot.
                    """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION), display_name='Player Ungreeted Situation'), greeted=TunableReference(description="""
                    The situation to create for greeted player sims on this lot.
                    """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION), display_name='Player Greeted Situation'))), 'zone_fixup': TunableVariant(description="""
            Specify what to do with a non resident NPC
            when the zone has to be fixed up on load. 
            This fix up will occur if sim time or the
            active household has changed since the zone was last saved.
            """, residential=ResidentialZoneFixupForNPC.TunableFactory(), create_situation=CreateAndAddToSituation.TunableFactory(), add_to_background_situation=AddToBackgroundSituation.TunableFactory(), default='residential', tuning_group=GroupNames.SPECIAL_CASES), 'travel_group_limit': OptionalTunable(description="""
            Maximum number of travel groups allowed in this venue.
            """, disabled_name='no_limit', enabled_by_default=True, tunable=TunableRange(description="""
                The maximum number of travel groups allowed in this venue.
                """, tunable_type=int, default=1, minimum=1), tuning_group=GroupNames.SPECIAL_CASES), 'travel_interaction_name': TunableVariant(description="""
            Specify what name a travel interaction gets when this Venue is an
            adjacent lot.
            """, visit_residential=ResidentialTravelDisplayName.TunableFactory(description="""
                The interaction name for when the destination lot is a
                residence.
                """), visit_venue=CommercialTravelDisplayName.TunableFactory(description="""
                The interaction name for when the destination lot is a
                commercial venue.
                Example: \"Visit The Bar\"
                """), tuning_group=GroupNames.SPECIAL_CASES), 'travel_with_interaction_name': TunableVariant(description="""
            Specify what name a travel interaction gets when this Venue is an
            adjacent lot.
            """, visit_residential=ResidentialTravelDisplayName.TunableFactory(description="""
                The interaction name for when the destination lot is a
                residence and the actor Sim is traveling with someone.
                """), visit_venue=CommercialTravelDisplayName.TunableFactory(description="""
                The interaction name for when the destination lot is a
                commercial venue and the actor is traveling with someone.
                Example: \"Visit The Bar With...\"
                """), tuning_group=GroupNames.SPECIAL_CASES), 'venue_requires_front_door': TunableEnumEntry(description="""
            Set to NEVER if this venue should never run the front door
            generation code. Set to ALWAYS if this venue should always 
            run the front door generation code (like Residential lots).
            Set to OWNED_OR_RENTED if it should only run if the lot is
            owned by a household or rented by one. 
            If it runs, venue will have the ring doorbell interaction and 
            additional behavior like backup logic for broom teleports.
            """, tunable_type=VenueFrontdoorRequirement, default=VenueFrontdoorRequirement.NEVER), 'automatic_objects': TunableList(description="""
            A list of objects that is required to exist on this venue (e.g. the
            mailbox). If any of these objects are missing from this venue, they
            will be auto-placed on zone load.""", tunable=TunableTuple(description="""
                An item that is required to be present on this venue. The object's tag 
                will be used to determine if any similar objects are present. If no 
                similar objects are present, then the object's actual definition is used to 
                create an object of this type.
                
                This is not the same as required objects tuning. Please read comments 
                for both the fields.
                
                E.g. To require a mailbox to be present on a lot, tune a hypothetical basicMailbox 
                here. The code will not trigger as long as a basicMailbox, fancyMailbox, or 
                cheapMailbox are present on the lot. If none of them are, then a basicMailbox 
                will be automatically created.
                """, default_value=TunableReference(description="""
                    The default object to use if no suitably tagged object is
                    present on the lot.
                    """, manager=services.definition_manager()), tag=TunableEnumEntry(description="""
                    The tag to search for
                    """, tunable_type=tag.Tag, default=tag.Tag.INVALID))), 'hide_from_buildbuy_ui': Tunable(description="""
            If True, this venue type will not be available in the venue picker in
            build/buy.
            """, tunable_type=bool, default=False, export_modes=ExportModes.All), 'exclude_owned_objects_in_lot_value_calculation': Tunable(description="""
            Whether or not owned objects should be excluded when computing the lot
            value for this venue type. 
            Example: Residential should include the value but Rentable should not.
            """, tunable_type=bool, default=False, export_modes=ExportModes.All), 'gallery_upload_venue_type': TunableReference(description="""
            The venue type that this venue gets uploaded as to the gallery. In
            each region's tuning, make sure the upload type is downloaded as
            the appropriate venue type. 
            Example: Rentable venues should be uploaded as Residential.
            """, manager=services.get_instance_manager(sims4.resources.Types.VENUE), allow_none=True, export_modes=ExportModes.All), 'allows_fire': Tunable(description="""
            If True a fire can happen on this venue, 
            otherwise fires will not spawn on this venue.
            """, tunable_type=bool, default=False), 'allow_rolestate_routing_on_navmesh': Tunable(description="""
            Allow all RoleStates routing permission on lot navmeshes of this
            venue type. This is particularly useful for outdoor venue types
            (lots with no walls), where it is awkward to have to \"invite a sim
            in\" before they may route on the lot, be called over, etc.
            
            This tunable overrides the \"Allow Npc Routing On Active Lot\"
            tunable of individual RoleStates.
            """, tunable_type=bool, default=False), 'category_tags': TunableList(description="""
            A list of tags to associate with this venue type.
            """, tunable=TunableEnumEntry(description="""
                A category tag for this venue.
                """, tunable_type=tag.Tag, default=tag.Tag.INVALID), export_modes=ExportModes.All), 'zone_director': TunableReference(description="""
            The ZoneDirector type to request for this Venue Type. This will be the
            default type for this Venue Type. It may be overridden by a system such
            as Active Careers (e.g. your house is a crime scene now).
            """, manager=services.get_instance_manager(sims4.resources.Types.ZONE_DIRECTOR), class_restrictions=('ZoneDirectorBase',)), 'zone_modifiers': TunableSet(description="""
            A set of default zone modifiers to apply in this Venue Type. These zone 
            modifiers will be \"hidden\" from the UI and will not appear as lot traits 
            in the lot trait molecule or manage worlds.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ZONE_MODIFIER), pack_safe=True)), 'new_venue_type_dialog_description': TunableLocalizedString(description="""
            When the venue type is 'new' to the player, the Venue Celebration
            dialog is shown.  This is the localized string ID for the description
            text.
            """, allow_none=True, export_modes=ExportModes.All, tuning_group=NEW_VENUE_TUNING_GROUP), 'new_venue_type_dialog_image': TunableResourceKey(description="""
            When the venue type is 'new' to the player, the Venue Celebration
            dialog is shown.  This is the main image ID shown in the dialog.
            """, resource_types=sims4.resources.CompoundTypes.IMAGE, allow_none=True, export_modes=ExportModes.All, tuning_group=NEW_VENUE_TUNING_GROUP), 'new_venue_type_dialog_example_item': TunableResourceKey(description="""
            When the venue type is 'new' to the player, the Venue Celebration
            dialog is shown.  This is the example lot ID to apply should the
            user respond positively to the dialog.
            """, resource_types=(sims4.resources.Types.TRAY_METADATA,), allow_none=True, export_modes=ExportModes.All, tuning_group=NEW_VENUE_TUNING_GROUP), 'new_venue_type_buttons': TunableList(description="""
            A list of button data to be used to create buttons on the New Venue Dialog. If nothing is tuned here then
            we will default to the original format of the dialog which contains just the single button.
            """, tunable=TunableTuple(description="""
                Tuning data for buttons to show when this dialog pops up. Consists of the text to show as the button
                text as well as the UiMessage to send (along with parameters) when the button is clicked.
                """, button_string=TunableLocalizedStringFactory(description="""
                    The string to be displayed as button text.
                    """, export_modes=ExportModes.All), ui_message=TunableUiMessage(description="""
                    The UI message to send when the button is clicked along with any parameters needed.
                    """, export_modes=ExportModes.All), export_modes=ExportModes.All, export_class_name='NewVenueTypeButtons'), export_modes=ExportModes.All, tuning_group=NEW_VENUE_TUNING_GROUP), 'new_venue_type_headline_text': TunableLocalizedString(description="""
            When the venue type is 'new' to the player, the Venue Celebration
            dialog is shown.  This is the localized string ID for the headline text. 
            If nothing is tuned it will show the default string as specified in ui
            code. 
            
            {0.String} will get you the name of the venue for the string.
            """, allow_none=True, export_modes=ExportModes.All, tuning_group=NEW_VENUE_TUNING_GROUP), 'new_venue_type_button_headline_text': TunableLocalizedString(description="""
            When the venue type is 'new' to the player, the Venue Celebration
            dialog is shown.  This is the localized string ID for the text that appears
            just above the messages, but below the image.
             
            If nothing is tuned it will show the default string as specified in ui
            code. Unless there are buttons tuned, then it will be hidden.
            """, allow_none=True, export_modes=ExportModes.All, tuning_group=NEW_VENUE_TUNING_GROUP), 'allow_super_speed_three': Tunable(description="""
            If set to True, game is allowed to get into super speed 3.
            """, tunable_type=bool, default=True), 'allowed_for_clubs': Tunable(description="""
            If checked, this Venue can be associated with Clubs and will be
            available for Club Gatherings.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.CLUBS, export_modes=ExportModes.All), 'club_gathering_text': OptionalTunable(description="""
            Specify text included in an NPC's invite to join a gathering at this
            venue. This must be enabled if allowed_for_clubs is checked. If
            allowed_for_clubs is unchecked, setting this field has no effect.
            """, tunable=TunableLocalizedStringVariant(), tuning_group=GroupNames.CLUBS), 'club_gathering_auto_spawn_schedule': OptionalTunable(description="""
            If enabled, this schedule will specify the times when we will attempt to
            spawn associated Club Gatherings on this venue.
            """, tunable=WeeklySchedule.TunableFactory(description="""
                This schedule will specify the times when we will attempt to spawn
                associated Club Gatherings on this venue.
                """, schedule_entry_data={'tuning_name': 'club_gathering_data', 'tuning_type': TunableTuple(description="""
                        Specify gathering behavior at these days and time.
                        """, maximum_club_gatherings=TunableRange(description="""
                            Define the maximum number of gatherings that can be auto-
                            started.
                            """, tunable_type=int, minimum=0, default=3), ideal_club_gatherings=TunableCurve(description="""
                            Define the ideal number of gatherings that should be
                            auto-started.
                            """, x_axis_name='clubs_using_this_as_preferred_venue', y_axis_name='ideal_number_of_club_gatherings'))}), tuning_group=GroupNames.CLUBS), 'whim_set': OptionalTunable(description="""
            If enabled then this venue type will offer a whim set to the Sim
            when it is the active lot.
            """, tunable=TunableReference(description="""
                A whim set that is active when this venue is the active lot.
                """, manager=services.get_instance_manager(sims4.resources.Types.ASPIRATION), class_restrictions=('ObjectivelessWhimSet',))), 'drama_node_events': TunableList(description="""
            A list of drama nodes that provide special events to the venues
            that they are a part of.
            """, tunable=TunableReference(description="""
                A drama node that will contain a special even on a venue.
                """, manager=services.get_instance_manager(sims4.resources.Types.DRAMA_NODE), class_restrictions=('VenueEventDramaNode',), pack_safe=True)), 'drama_node_events_to_schedule': TunableRange(description="""
            The number of drama node events that will be scheduled if events
            are specified.
            """, tunable_type=int, default=1, minimum=1), 'supports_welcome_wagon': Tunable(description="""
            Whether or not welcome wagons will appear on this venue type.
            """, tunable_type=bool, default=True), 'included_venues_for_club_gathering': TunableList(description="""
            Venue types that will also be considered valid for club gatherings
            for a club with this venue type as its club hangout.
            """, tunable=TunableReference(description="""
                Venue type to be included for club gatherings.
                """, manager=services.get_instance_manager(sims4.resources.Types.VENUE), pack_safe=True), tuning_group=GroupNames.CLUBS), 'variable_venues': OptionalTunable(description="""
            Enable for variable venues, where the venue can change automatically.  
            Either this venue or one of the provided sub-venues can be
            the active venue type.  Most venues do not enable this feature.
            """, tunable=TunableTuple(description="""
                Variable venue tuning.
                """, civic_policy=VenueCivicPolicyProvider.TunableFactory(description="""
                    Tuning to control the civic policy voting and enactment process for
                    a venue.
                    """, export_modes=ExportModes.All), variable_venue_display_name=TunableLocalizedStringFactory(description="""
                    Alternative name used when the parent venue is the active venue.
                    Replaces Display Name.
                    """, export_modes=ExportModes.All), variable_venue_description=TunableLocalizedStringFactory(description="""
                    Alternative description used when the parent venue is the active venue.
                    Replaces Venue Description.
                    """, export_modes=ExportModes.All), enable_civic_policy_support=Tunable(description="""
                    Whether or not Civic policies will control which venue is active.
                    """, tunable_type=bool, default=True), export_class_name='VariableVenueTuning'), export_modes=ExportModes.All), 'display_venue_features': TunableList(description="""
            Features to be displayed on this venue's build buy configuration panel.
            Currently this has no gameplay effect, only for UI purpose.
            """, tunable=TunableTuple(venue_feature_name=TunableLocalizedStringFactory(description="""
                    Name of the venue feature.
                    """, export_modes=ExportModes.All), venue_feature_description=TunableLocalizedStringFactory(description="""
                    Description of the venue feature.
                    """, export_modes=ExportModes.All), venue_feature_icon=TunableIcon(description="""
                    Icon of the venue feature.
                    """, export_modes=ExportModes.All), export_class_name='TunableDisplayVenueFeature'), export_modes=ExportModes.All), 'small_business_seed': OptionalTunable(description="""
            When venue is purchased, if user selects to auto create business, it will use this reference to create 
            that small business.
            """, tunable=TunablePackSafeReference(manager=services.get_instance_manager(sims4.resources.Types.SMALL_BUSINESS_SEED)))}

    @classmethod
    def _verify_tuning_callback(cls):
        if cls.special_event_schedule is not None:
            for entry in cls.special_event_schedule.schedule_entries:
                if entry.situation.venue_situation_player_job is None:
                    logger.error('Venue Situation Player Job {} tuned in Situation: {}', entry.situation.venue_situation_player_job, entry.situation)
        if cls.allowed_for_clubs and not cls.club_gathering_text:
            logger.error('Venue {} is marked as allowed_for_clubs but has no club_gathering_text specified.', cls, owner='epanero')

    @classmethod
    def _tuning_loaded_callback(cls):
        cls.sub_venue_types = []
        if cls.variable_venues is None:
            return
        for policy in cls.variable_venues.civic_policy.civic_policies:
            if hasattr(policy, 'sub_venue') and policy.sub_venue is not None:
                cls.sub_venue_types.append(policy.sub_venue)
        if cls not in cls.sub_venue_types:
            cls.sub_venue_types.append(cls)

    def __init__(self, source_venue_type=None, **kwargs):
        self._active_background_event_id = None
        self._active_special_event_id = None
        self._background_event_schedule = None
        self._special_event_schedule = None
        self._club_gathering_schedule = None
        venue_game_service = services.venue_game_service()
        if venue_game_service is None:
            self._civic_policy_provider = None
            return
        venue_service = services.venue_service()
        existing_provider = venue_game_service.get_provider(services.current_zone_id())
        venue_tuning = type(self)
        if source_venue_type is None:
            source_venue_type = venue_service.get_variable_venue_source_venue(venue_tuning)
        if source_venue_type is None or not (source_venue_type.variable_venues is None or not source_venue_type.variable_venues.enable_civic_policy_support):
            self._civic_policy_provider = None
            if existing_provider is not None:
                venue_game_service.set_provider(services.current_zone_id(), None)
        elif existing_provider is not None and existing_provider.source_venue_type is source_venue_type:
            self._civic_policy_provider = existing_provider
            self._civic_policy_provider.active_venue_type = self
        else:
            self._civic_policy_provider = source_venue_type.variable_venues.civic_policy(source_venue_type, self)
            if not self._civic_policy_provider.civic_policies:
                self._civic_policy_provider = None
            venue_game_service.set_provider(services.current_zone_id(), self._civic_policy_provider)

    def create_zone_director_instance(self):
        return self.zone_director()

    @classmethod
    def valid_active_venue_type(cls, venue_type):
        return venue_type is cls or venue_type in cls.sub_venue_types

    @property
    def civic_policy_provider(self):
        return self._civic_policy_provider

    def set_active_event_ids(self, background_event_id=None, special_event_id=None):
        self._active_background_event_id = background_event_id
        self._active_special_event_id = special_event_id

    @property
    def active_background_event_id(self):
        return self._active_background_event_id

    @property
    def active_special_event_id(self):
        return self._active_special_event_id

    def _start_schedule(self, schedule, schedule_callback, *, schedule_immediate):
        if schedule is None:
            return
        schedule_instance = schedule(start_callback=schedule_callback, schedule_immediate=False)
        if schedule_immediate:
            (best_time_span, best_data_list) = schedule_instance.time_until_next_scheduled_event(services.time_service().sim_now, schedule_immediate=True)
            if best_time_span is not None and best_time_span == date_and_time.TimeSpan.ZERO:
                for best_data in best_data_list:
                    schedule_callback(schedule_instance, best_data)
        return schedule_instance

    def schedule_background_events(self, schedule_immediate=True):
        self._background_event_schedule = self._start_schedule(self.background_event_schedule, self._start_background_event, schedule_immediate=schedule_immediate)

    def schedule_special_events(self, schedule_immediate=True):
        self._special_event_schedule = self.special_event_schedule(start_callback=self._try_start_special_event, schedule_immediate=schedule_immediate)

    def schedule_club_gatherings(self, schedule_immediate=False):
        self._club_gathering_schedule = self._start_schedule(self.club_gathering_auto_spawn_schedule, self._try_balance_club_gatherings, schedule_immediate=schedule_immediate)

    def _start_background_event(self, scheduler, alarm_data, extra_data=None):
        entry = alarm_data.entry
        situation = entry.situation
        situation_manager = services.get_zone_situation_manager()
        if self._active_background_event_id is not None and self._active_background_event_id in situation_manager:
            situation_manager.destroy_situation_by_id(self._active_background_event_id)
        situation_id = services.get_zone_situation_manager().create_situation(situation, user_facing=False, spawn_sims_during_zone_spin_up=True)
        self._active_background_event_id = situation_id

    def _try_start_special_event(self, scheduler, alarm_data, extra_data):
        entry = alarm_data.entry
        situation = entry.situation
        situation_manager = services.get_zone_situation_manager()
        if self._active_special_event_id is None:
            client_manager = services.client_manager()
            client = next(iter(client_manager.values()))
            invited_sim = client.active_sim
            active_sim_available = situation.is_situation_available(invited_sim)

            def _start_special_event(dialog):
                guest_list = None
                if dialog.accepted:
                    start_user_facing = True
                    guest_list = SituationGuestList()
                    guest_info = SituationGuestInfo.construct_from_purpose(invited_sim.id, situation.venue_situation_player_job, SituationInvitationPurpose.INVITED)
                    guest_list.add_guest_info(guest_info)
                else:
                    start_user_facing = False
                situation_id = situation_manager.create_situation(situation, guest_list=guest_list, user_facing=start_user_facing)
                self._active_special_event_id = situation_id

            if situation.venue_invitation_message is not None and not situation_manager.is_incompatible_user_facing_situation_running() and active_sim_available:
                dialog = situation.venue_invitation_message(invited_sim, SingleSimResolver(invited_sim))
                dialog.show_dialog(on_response=_start_special_event, additional_tokens=(situation.display_name, situation.venue_situation_player_job.display_name))
            else:
                situation_id = situation_manager.create_situation(situation, user_facing=False)
                self._active_special_event_id = situation_id

    def _try_balance_club_gatherings(self, scheduler, alarm_data, extra_data=None):
        club_service = services.get_club_service()
        if club_service is None:
            return
        club_gathering_data = alarm_data.entry.club_gathering_data

        def is_club_valid_for_venue(club):
            if club.hangout_setting == ClubHangoutSetting.HANGOUT_VENUE:
                return club.hangout_venue is type(self)
            elif club.hangout_setting == ClubHangoutSetting.HANGOUT_LOT:
                return club.hangout_zone_id == services.current_zone_id()
            return False

        clubs = tuple(club for club in club_service.clubs if is_club_valid_for_venue(club))
        if not clubs:
            return
        ideal_club_gatherings = club_gathering_data.ideal_club_gatherings.get(len(clubs))
        ideal_club_gatherings = int(random.triangular(0, club_gathering_data.maximum_club_gatherings, ideal_club_gatherings))
        lot_household = services.active_lot().get_household()
        for club in clubs:
            if len(club_service.clubs_to_gatherings_map) >= ideal_club_gatherings:
                break
            if club in club_service.clubs_to_gatherings_map:
                continue
            if not club.is_gathering_auto_spawning_available():
                continue
            if lot_household is not None and not any(member.household is lot_household for member in club.members):
                continue
            if not club.is_gathering_auto_start_available():
                continue
            club_service.start_gathering(club)

    def shut_down(self):
        if self._background_event_schedule is not None:
            self._background_event_schedule.destroy()
        if self._special_event_schedule is not None:
            self._special_event_schedule.destroy()
        situation_manager = services.get_zone_situation_manager()
        if self._active_background_event_id is not None:
            situation_manager.destroy_situation_by_id(self._active_background_event_id)
            self._active_background_event_id = None
        if self._active_special_event_id is not None:
            situation_manager.destroy_situation_by_id(self._active_special_event_id)
            self._active_special_event_id = None

    @classmethod
    def lot_has_required_venue_objects(cls, lot):
        failure_reasons = []
        for required_object_tuning in cls.required_objects:
            object_test = required_object_tuning.object
            object_list = object_test()
            num_objects = len(object_list)
            if num_objects < required_object_tuning.number:
                continue
        failure_message = None
        failure = len(failure_reasons) > 0
        if failure:
            failure_message = ''
            for message in failure_reasons:
                failure_message += message + '\n'
        return (not failure, failure_message)

    def summon_npcs(self, npc_infos, purpose, host_sim_info=None):
        summoned = False
        open_street_director = services.venue_service().get_zone_director().open_street_director
        if open_street_director is not None:
            summoned = open_street_director.summon_npcs(npc_infos, purpose, host_sim_info=host_sim_info)
        if summoned or self.npc_summoning_behavior is None:
            return
        summon_behaviors = self.npc_summoning_behavior.get(purpose)
        if summon_behaviors is None:
            summon_behaviors = self.npc_summoning_behavior.get(venues.venue_constants.NPCSummoningPurpose.DEFAULT)
            if summon_behaviors is None:
                return
        species_sim_info_map = defaultdict(list)
        for sim_info in npc_infos:
            species_sim_info_map[sim_info.species].append(sim_info)
        for (species, sim_infos) in species_sim_info_map.items():
            summon_behavior = summon_behaviors.get(species)
            if summon_behavior is None:
                summon_behavior = summon_behaviors.get(Species.HUMAN)
                if summon_behavior is None:
                    continue
            else:
                summon_behavior(sim_infos, host_sim_info=host_sim_info)

    @classproperty
    def is_residential(cls):
        return cls.venue_type == VenueTypes.RESIDENTIAL or cls.venue_type == VenueTypes.MULTI_UNIT

    @classproperty
    def is_multi_unit(cls):
        return cls.venue_type == VenueTypes.MULTI_UNIT

    @classproperty
    def is_rental(cls):
        return cls.venue_type == VenueTypes.RENTAL

    @classproperty
    def is_university_housing(cls):
        return cls.venue_type == VenueTypes.UNIVERSITY_HOUSING

    @classproperty
    def is_small_business(cls) -> bool:
        return cls.venue_type == VenueTypes.SMALL_BUSINESS

    @classproperty
    def requires_front_door(cls):
        return cls.venue_requires_front_door != VenueFrontdoorRequirement.NEVER

    @classproperty
    def requires_visitation_rights(cls):
        return cls.player_requires_visitation_rights is not None

    @classproperty
    def player_ungreeted_situation_type(cls):
        if cls.player_requires_visitation_rights is None:
            return
        return cls.player_requires_visitation_rights.ungreeted

    @classproperty
    def player_greeted_situation_type(cls):
        if cls.player_requires_visitation_rights is None:
            return
        return cls.player_requires_visitation_rights.greeted

    @classproperty
    def is_vacation_venue(cls):
        return cls.venue_flags & VenueFlags.VACATION_TARGET

    @classproperty
    def is_custom_venue(cls):
        return cls.venue_type == VenueTypes.CUSTOM_VENUE

