# Decompiled with unpyc3
from protocolbuffers import GameplaySaveData_pb2
import tag
from bucks.bucks_enums import BucksType
from event_testing.tests import TunableTestSet
import services
import sims4
from interactions.utils.tunable_icon import TunableIconAllPacks, TunableIcon
from sims4.localization import TunableLocalizedStringFactory, TunableLocalizedString
from sims4.tuning.instances import TunedInstanceMetaclass
from sims4.tuning.tunable import TunableReference, Tunable, TunableEnumEntry, TunableTuple, TunableSet, TunableSimMinute, TunablePackSafeReference, TunableMapping, TunableList, TunableRange, OptionalTunable, TunableColor
from sims4.tuning.tunable_base import ExportModes, GroupNames
from tunable_time import TunableTimeOfDay
from ui.ui_dialog_notification import UiDialogNotification
from ui.ui_dialog_picker import UiObjectPicker, UiSimPicker
from world.premade_dynasty_info import PremadeDynastyInfo
logger = sims4.log.Logger('Dynasty')
MAX_DYNASTY_IDEALS = 3
MAX_DYNASTY_SKILLS = 3

class DynastyTunables:
    DYNASTY_TOTAL_UNITY_STATISTIC = TunablePackSafeReference(description="""
        The statistic that represents the Total Dynasty Unity.
        It is combination of unity contribution from all members.
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('RankedStatistic',), export_modes=ExportModes.ClientBinary, allow_none=True)
    DYNASTY_TOTAL_PRESTIGE_STATISTIC = TunablePackSafeReference(description="""
        The statistic that represents the Total Dynasty Prestige.
        It is combination of prestige contribution from all members.
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('RankedStatistic',), export_modes=ExportModes.ClientBinary, allow_none=True)
    DAYS_UNITY_AND_PRESTIGE_ACCUMULATED_INDIVIDUAL = Tunable(description="""
        The accumulated unity and prestige will be total of unity/prestige of number of days.
        ex: if this is set to 7, on day 8th we will remove the contribution from day 1.
        """, tunable_type=int, default=7)
    DAYS_SIMULATION_PRESTIGE_ON_FOUND_DYNASTY = Tunable(description="""
        The number of days that we will store individual prestige contribution prior to dynasty creation.
        This is for having meaningful dynasty rank on time of creation. Based on sims' career and traits.
        """, tunable_type=int, default=3)
    DYNASTY_ICONS_SYMBOL = TunableSet(description="""
        A set of symbols available for create the crest of the dynasty.
        Consumed by UI when populating icon symbol options in the Dynasty Configurator.
        """, tunable=TunableIconAllPacks(), export_modes=ExportModes.ClientBinary)
    DYNASTY_ICONS_BACKGROUND = TunableSet(description="""
        A set of backgrounds available for create the crest of the dynasty.
        Consumed by UI when populating icon background options in the Dynasty Configurator.
        """, tunable=TunableIconAllPacks(), export_modes=ExportModes.ClientBinary)
    DYNASTY_PRESTIGE_ACCUMULATED_TO_DISPLAY_ARROWS = Tunable(description="""
        Amount of prestige accumulated (positively or negatively) that must be accumulated to display 
        the increase or decrease arrows on the UI prestige bar.
        """, tunable_type=int, default=10, export_modes=ExportModes.ClientBinary)
    NEW_DYNASTY_START_PRESTIGE_PERCENTAGE_FROM_EXISTING = Tunable(description="""
        The prestige percentage to use as starter prestige when new dynasty's head is leaving another dynasty.
        """, tunable_type=float, default=0)
    NEW_DYNASTY_START_PRESTIGE_PERCENTAGE_FROM_MARRIAGE = Tunable(description="""
        The prestige percentage to use as starter prestige when we create dynasty from marriage.
        """, tunable_type=float, default=0)
    HEAD_TRAIT = TunableReference(description="""
        The trait for dynasty head sim.
        """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True)
    FOUNDER_TRAIT = TunableReference(description="""
        The trait for dynasty head sim.
        """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True)
    MEMBER_TRAIT = TunableReference(description="""
        The trait for dynasty member sims.
        """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True)
    HEIR_TRAIT = TunableReference(description="""
        The trait for dynasty heir sim.
        """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True)
    BLACK_SHEEP_TRAIT = TunableReference(description="""
        The trait for dynasty black sheep sims.
        """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True, export_modes=ExportModes.ClientBinary)
    BLACK_SHEEP_REPENTFUL_TRAIT = TunableReference(description="""
        The trait for dynasty hidden black sheep repentful.
        """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True)
    BLACK_SHEEP_RESENTFUL_TRAIT = TunableReference(description="""
        The trait for dynasty hidden black sheep resentful.
        """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True)
    ALLIGNED_ACTIVITIES_MULTIPLIER = Tunable(description="""
        The multiplier to apply to the amount of unity a dynasty member
        receives if they perform related activities.
        """, tunable_type=float, default=0)
    MISALLIGNED_ACTIVITIES_MULTIPLIER = Tunable(description="""
        The multiplier to apply to the amount of unity a dynasty member
        receives if they perform related activities.
        """, tunable_type=float, default=0)
    PRESTIGE_BALANCE_MULTIPLIER = Tunable(description="""
        The multiplier to apply to every amount of prestige change for balancing.
        """, tunable_type=float, default=1)
    DYNASTY_SKILL_PICKER = UiObjectPicker.TunableFactory(description="""
        The picker dialog to show when adding skills to a dynasty.
        """)
    DYNASTY_IDEAL_PICKER = UiObjectPicker.TunableFactory(description="""
        The picker dialog to show when adding ideals to a dynasty.
        """)
    DYNASTY_SKILL_TYPE = TunableEnumEntry(description="""
        A tag to indicate the skill type of the value.
        """, tunable_type=tag.Tag, default=tag.Tag.INVALID, pack_safe=True)
    DYNASTY_IDEAL_TYPE = TunableEnumEntry(description="""
        A tag to indicate the ideal type of the value.
        """, tunable_type=tag.Tag, default=tag.Tag.INVALID, pack_safe=True)
    DYNASTY_UI_TEXT = TunableTuple(description="""
        Values to use when setting up the text UI for dynasty.
        """, dynasty_value_name=TunableLocalizedStringFactory(description='{0.String}'), dynasty_encouraged_activities=TunableLocalizedStringFactory(description='Encouraged Activities:'), dynasty_encouraged_careers=TunableLocalizedStringFactory(description='Encouraged Careers:'), dynasty_discouraged_activities=TunableLocalizedStringFactory(description='Discouraged Activities:'), dynasty_discouraged_careers=TunableLocalizedStringFactory(description='Discouraged Careers:'), dynasty_select_heir_title=TunableLocalizedStringFactory(description='Select Heir:'), dynasty_select_head_title=TunableLocalizedStringFactory(description='Select Head:'), dynasty_breakdown_ideal_description=TunableLocalizedStringFactory(description='Ideal Alignment:'), dynasty_breakdown_skill_description=TunableLocalizedStringFactory(description='Skill Alignment:'), dynasty_ideal_selected_message=TunableLocalizedStringFactory(description='This ideal is already selected'), dynasty_skill_selected_message=TunableLocalizedStringFactory(description='This skill is already selected'), dynasty_value_in_conflict_with_ideal_message=TunableLocalizedStringFactory(description='This value is in conflict with the {0.String} ideal selected'), dynasty_value_in_conflict_with_skill_message=TunableLocalizedStringFactory(description='This value is in conflict with the {0.String} skill selected'), dynasty_value_name_title=TunableLocalizedStringFactory(description='<font size="12">{0.String}</font>'), dynasty_activities_careers_color_text=TunableColor(description='Color of discouraged and encouraged activities in the tooltip'))
    MEMBER_PICKER_DIALOG = UiSimPicker.TunableFactory(description="""
        The picker dialog to show when adding Sims to a Dynasty.
        """)
    MEMBER_PICKER_SIM_FILTER = TunablePackSafeReference(description="""
        The filter to use when adding Sims to a dynasty, relative to the active Sim.
        """, manager=services.get_instance_manager(sims4.resources.Types.SIM_FILTER), allow_none=True)
    MEMBER_PICKER_MEMBER_TESTS = TunableTestSet(description="""
        The set of tests to use when adding Sims to a dynasty, relative to the member Sims that are in the dynasty
        except the head of the dynasty.
        If the tests fails, the sim will not be displayed in the picker.
        """)
    MEMBER_PICKER_HEAD_TESTS = TunableTestSet(description="""
        The set of tests to use when adding Sims to a dynasty, relative to the active Sim.
        If the tests fails, the sim will not be displayed in the picker.
        """)
    MEMBER_PICKER_CELL_ENABLED_TESTS = TunableTestSet(description="""
        The set of tests to use when adding Sims to a dynasty, relative to the active Sim.
        If the tests fails, the sim will be displayed in the picker but t will be grayed out.
        The tooltip with reason of failure will be displayed.
        """)
    VALID_HEIR_TESTS = TunableTestSet(description="""
        The set of tests to use when checking if a sim can become heir, relative to the active Sim.
        If the tests fails, the sim will not be displayed in the picker.
        """)
    VALID_BLACK_SHEEP_TESTS = TunableTestSet(description="""
        The set of tests to use when if a sim can become black sheep, relative to the active Sim.
        If the tests fails, the sim will not be displayed in the picker.
        """)
    VALID_HEAD_STEP_DOWN_TESTS = TunableTestSet(description="""
        The set of tests to use when if a dynasty head can step down, relative to the active Sim.
        If the tests fails, the sim will not be displayed in the picker.
        """)
    ON_SIM_LEFT_DYNASTY_LOOT = TunablePackSafeReference(description="""
        Loot to apply when member leaves.
        """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), allow_none=True)
    ON_SIM_REMOVED_DYNASTY_LOOT = TunablePackSafeReference(description="""
        Loot to apply when member is removed.
        It is called just before the removal from dynasty.
        """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), allow_none=True)
    AFTER_SIM_LEFT_OR_REMOVED_LOOT = TunablePackSafeReference(description="""
        Loot to apply when member is removed. It is applied in any case 
        whether sim choose to leave or was kicked out.
        It is called after the removal from dynasty.
        """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), allow_none=True)
    MEMBERS_LOOT_PRE_DAILY_UPDATE = TunablePackSafeReference(description="""
        Loot to apply to all dynasty members. It is applied before the daily dynasty update.
        """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), allow_none=True)
    MEMBERS_LOOT_POST_DAILY_UPDATE = TunablePackSafeReference(description="""
        Loot to apply to all dynasty members. It is applied before the daily dynasty update.
        """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), allow_none=True)
    MEMBERS_LOOT_DYNASTY_REMOVED = TunableList(description="""
        Loot to apply to all remaining dynasty members. It is applied before the dynasty is removed.
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))
    MEMBERS_LOOT_DYNASTY_FOUNDED = TunableList(description="""
        Loot to apply to initial dynasty members. It is applied before the initial daily update.
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))
    AFTER_FOUNDING_BECAME_MEMBER_LOOT = TunableList(description="""
        Loot to apply when a sim becomes member of a dynasty. Not called when dynasty is being founded.
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))
    AFTER_FOUNDING_BECAME_HEAD_LOOT = TunableList(description="""
        Loot to apply when a sim becomes head of a dynasty. Not called when dynasty is being founded.
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))
    AFTER_FOUNDING_BECAME_HEIR_LOOT = TunableList(description="""
        Loot to apply when a sim becomes heir of a dynasty. Not called when dynasty is being founded.
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))
    ON_SIM_REMOVED_AS_HEIR_LOOT = TunableList(description="""
        Loot to apply when a heir of dynasty is removed. Runs on following conditions.
        Remove Heir operation in the Dynasty loot.
        Remove heir button in UI.
        It also should trigger if someone else is made heir.
        It should not trigger if the trait is removed because the Sim leaves the Dynasty.
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))
    MEMBERS_AUTOPOPULATED_RELBITS = TunableSet(description="""
        Any Sim that shares one of these RelBits with the head Sim will be prepopulated in the dynasty.
        """, tunable=TunableReference(description="""
            Any Sim that shares this RelBit with the Sim that create the dynasty
            """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), class_restrictions=('RelationshipBit',), pack_safe=True))
    DAILY_UPDATE_TIME = TunableTimeOfDay(description="""
        The time of day the dynasty unity, prestige, rankings etc calculations are done.
        """, default_hour=7)
    HEAD_PRESTIGE_UNITY_MULTIPLIER = Tunable(description="""
        The multiplier for head of the dynasty while gaining prestige and unity.
        """, tunable_type=float, default=4)
    HEIR_PRESTIGE_UNITY_MULTIPLIER = Tunable(description="""
        The multiplier for heir of the dynasty while gaining prestige and unity.
        """, tunable_type=float, default=2)
    BLACK_SHEEP_PRESTIGE_UNITY_MULTIPLIER = Tunable(description="""
        The multiplier for black sheep sims in the dynasty while gaining prestige and unity.
        """, tunable_type=float, default=0.5)
    DAILY_PRESTIGE_UNITY_CAREER_LEVEL_MAP = TunableMapping(description="""
        A mapping from career level to prestige/unity modifiers.
        Unity the modifier will ONLY be applied if a member has a career that is defined in aligned/misaligned career in selected dynasty values.
        Prestige modifier is applied for every career.        
        Different levels of careers of the member of dynasty will have different prestige/unity effects.
        Used for regular careers that have levels.             
        """, key_type=int, value_type=float, key_name='career_level', value_name='prestige_unity_modifier')
    SKILL_LEVEL_PRESTIGE_MULTIPLIER_MAP_MAJOR = TunableMapping(description="""
        A mapping from skill level to prestige multiplier.            
        """, key_type=int, value_type=float, key_name='skill_level', value_name='prestige_multiplier')
    SKILL_LEVEL_PRESTIGE_MULTIPLIER_MAP_MINOR = TunableMapping(description="""
        A mapping from skill level to prestige multiplier.            
        """, key_type=int, value_type=float, key_name='skill_level', value_name='prestige_multiplier')
    DYNASTY_MARKET_FUND_STATISTIC = TunablePackSafeReference(description="""
        The statistic that represents the Sim Market funds.
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Statistic',))
    DAILY_PRESTIGE_ALIGNED_CAREER_MULTIPLIER = Tunable(description="""
        The multiplier for unity modifier from aligned careers.
        """, tunable_type=float, default=1)
    DAILY_PRESTIGE_MISALIGNED_CAREER_MULTIPLIER = Tunable(description="""
        The multiplier for unity modifier from misaligned careers.
        """, tunable_type=float, default=-1)
    DYNASTY_BUCKS_TYPE = TunableEnumEntry(description="""
        A reference to the bucks type used for Dynasty Perks.
        """, tunable_type=BucksType, default=BucksType.INVALID, pack_safe=True)
    RANK_LOW_CONTRIBUTION_THRESHOLD_ACTIVE_SIM = Tunable(description="""
        If member's contribution is lower than this threshold it will be displayed as low contributor in UI.
        This threshold is used for the active sims.
        """, tunable_type=float, default=50)
    RANK_LOW_CONTRIBUTION_THRESHOLD_NPC = Tunable(description="""
        If member's contribution is lower than this threshold it will be displayed as low contributor in UI.
        This threshold is used for the npc sims.
        """, tunable_type=float, default=50)
    DYNASTY_ENCOURAGEMENT_MULTIPLIER = TunableRange(description="""
        The multiplier to apply to an interaction's final autonomy score in the
        case that a dynasty value encourages that action. This tunable has the
        responsibility of making sure Sims will not run encouraged interactions
        100% of the time with no chance of normal things like solving motives,
        even if those actions are not encouraged.
        """, tunable_type=float, default=1.25, minimum=0)
    DYNASTY_ENCOURAGEMENT_SUBACTION_MULTIPLIER = TunableRange(description="""
        The multiplier to apply to a mixer interaction's final subaction
        autonomy score in the case that it is encouraged by a dynasty value.
        """, tunable_type=float, default=100, minimum=1)
    DYNASTY_PRESTIGE_ENCOURAGED_REWARDS_TIMER_START = TunableSimMinute(description="""
        This is the initial amount of time, in Sim minutes, to wait when a Sim runs an 
        encouraged interaction before rewarding the Sim's dynasty with reward prestige for the interaction. 
        """, default=10)
    DYNASTY_PRESTIGE_ENCOURAGED_REWARDS_TIMER_REPEATING = TunableSimMinute(description="""
        This is the repeating amount of time, in Sim minutes, to wait before awarding more
        prestige to the Sim's dynasty for doing an encouraged interaction.
        """, default=10)
    PIE_MENU_INTERACTION_ALIGNED_ICON = TunableIconAllPacks(description="""
        The Icon to display in the pie menu if an interaction is aligned with dynasty values.
        """)
    PIE_MENU_INTERACTION_MISALIGNED_ICON = TunableIconAllPacks(description="""
        The Icon to display in the pie menu if an interaction is misaligned with dynasty values.
        """)
    DYNASTY_PRESTIGE_ACTIVITY_POINT_CHANGE_HEADLINE = TunableReference(description="""
        The headline that we want to send down.
        """, manager=services.get_instance_manager(sims4.resources.Types.HEADLINE), pack_safe=True)
    DYNASTY_ENDED_HEAD_DEATH_TNS = UiDialogNotification.TunableFactory(description="""
        TNS that is displayed when the last member of dynasty dies and dynasty ends.
        """)
    UNITY_ONE_PERSON_DYNASTY_VALUE = Tunable(description="""
        If there is only one person in the dynasty there is no relationships.
        We will use this value in that case
        """, tunable_type=int, default=65)

class DynastySeed(metaclass=TunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.DYNASTY_SEED)):
    INSTANCE_TUNABLES = {'name': TunableLocalizedString(description="""
            This Dynasty's display name.
            """, tuning_group=GroupNames.UI, export_modes=ExportModes.All), 'icon': TunableIcon(tuning_group=GroupNames.UI), 'icon_background': TunableIcon(tuning_group=GroupNames.UI), 'dynasty_description': TunableLocalizedString(description="""
            This Dynasty's description.
            """, tuning_group=GroupNames.UI, export_modes=ExportModes.All), 'dynasty_ideals': TunableSet(description="""
            A set of values for the dynasty.
            """, tunable=TunableReference(description="""
                Dynasty Value.
                """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('DynastyValue',), pack_safe=True), maxlength=MAX_DYNASTY_IDEALS), 'dynasty_skills': TunableSet(description="""
            A set of values for the dynasty.
            """, tunable=TunableReference(description="""
                Dynasty Value.
                """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('DynastyValue',), pack_safe=True), maxlength=MAX_DYNASTY_SKILLS), 'initial_unity': Tunable(description="""
            The initial unity for the dynasty.
            """, tunable_type=float, default=150), 'initial_prestige': Tunable(description="""
            The initial prestige for the dynasty.
            """, tunable_type=float, default=100), 'unlocked_perks': TunableSet(description="""
            A set of perks that should be unlocked for the dynasty.
            """, tunable=TunableReference(description="""
                The Dynasty Buck Perk.
                """, manager=services.get_instance_manager(sims4.resources.Types.BUCKS_PERK), pack_safe=True)), 'allies': TunableSet(description="""
            A set of allied dynasties.
            """, tunable=TunableReference(description="""
                The allied dynasty seed.
                """, manager=services.get_instance_manager(sims4.resources.Types.DYNASTY_SEED), pack_safe=True)), 'rivals': TunableSet(description="""
            A set of rival dynasties.
            """, tunable=TunableReference(description="""
                The rival dynasty seed.
                """, manager=services.get_instance_manager(sims4.resources.Types.DYNASTY_SEED), pack_safe=True))}

    @classmethod
    def create_dynasty(cls, dynasty_info:PremadeDynastyInfo):
        dynasty_service = services.dynasty_service()
        if dynasty_service is None:
            logger.error('Attempting to create a dyansty {} when there is no Dynasty Service.', cls)
            return
        proto = GameplaySaveData_pb2.SetDynastyData()
        if dynasty_info.head:
            proto.head_sim_id = dynasty_info.head.id
            proto.heir_sim_id = dynasty_info.heir.id if dynasty_info.heir is not None else 0
        elif dynasty_info.heir:
            proto.head_sim_id = dynasty_info.heir.id
        elif len(dynasty_info.members) != 0:
            proto.head_sim_id = dynasty_info.members[0].id
        else:
            return
        dynasty_value_ids = []
        for dynasty_ideal in cls.dynasty_ideals:
            dynasty_value_ids.append(dynasty_ideal.guid64)
        for dynasty_skill in cls.dynasty_skills:
            dynasty_value_ids.append(dynasty_skill.guid64)
        proto.values.extend(dynasty_value_ids)
        dynasty_member_ids = []
        for sim_info in dynasty_info.members:
            dynasty_member_ids.append(sim_info.id)
        proto.members.extend(dynasty_member_ids)
        dynasty = services.dynasty_service().add_dynasty(dynasty_data=proto, pre_made_dynasty=True)
        dynasty._icon = cls.icon
        dynasty._icon_background = cls.icon_background
        head_sim_info = dynasty.get_head_sim_info()
        if head_sim_info:
            total_unity_stat = head_sim_info.get_statistic(DynastyTunables.DYNASTY_TOTAL_UNITY_STATISTIC, add=False)
            if total_unity_stat:
                total_unity_stat.set_value(cls.initial_unity)
        total_prestige_stat = dynasty.get_total_prestige_stat()
        if total_prestige_stat:
            total_prestige_stat.set_value(cls.initial_prestige)
        if DynastyTunables.BLACK_SHEEP_TRAIT is not None:
            for sim_info in dynasty_info.black_sheep:
                dynasty.set_black_sheep(sim_info)
        dynasty.run_dynasty_prestige_pre_founding_simulation()
        dynasty.set_dynasty_unity()
        dynasty.update_rankings(update_client=True)
        for perk in cls.unlocked_perks:
            dynasty.bucks_tracker.pay_for_and_unlock_perk(perk)
        dynasty.set_name_and_description_key(cls.name, cls.dynasty_description)
        return dynasty

