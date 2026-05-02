# Decompiled with unpyc3
import random
import services
import sims4.log
import sims4.resources
from business.business_enums import BusinessType
from distributor.shared_messages import IconInfoData, EMPTY_ICON_INFO_DATA
from interactions import ParticipantType, ParticipantTypeSingle
from interactions.utils.interaction_liabilities import PRIVACY_LIABILITY
from sims4.localization import LocalizationHelperTuning
from sims4.log import LEVEL_ERROR
from sims4.tuning.tunable import TunableFactory, TunableResourceKey, TunableReference, TunableEnumFlags, TunableVariant, TunablePackSafeResourceKey, TunablePackSafeReference
logger = sims4.log.Logger('Icons', default_owner='rmccord')

class TunableIcon(TunableResourceKey):

    def __init__(self, *, description='The icon image to be displayed.', **kwargs):
        super().__init__(*(None,), resource_types=sims4.resources.CompoundTypes.IMAGE, description=description, **kwargs)

class TunableIconAllPacks(TunablePackSafeResourceKey):

    def __init__(self, *, description='The icon image to be displayed.', **kwargs):
        super().__init__(*(None,), resource_types=sims4.resources.CompoundTypes.IMAGE, description=description, **kwargs)

    @property
    def validate_pack_safe(self):
        return False

class TunableIconFactory(TunableFactory):

    @staticmethod
    def factory(_, key, balloon_target_override=None, **kwargs):
        if balloon_target_override is not None:
            return IconInfoData(obj_instance=balloon_target_override)
        return IconInfoData(icon_resource=key)

    FACTORY_TYPE = factory

    def __init__(self, pack_safe=False, description='The icon image to be displayed.', **kwargs):
        icon_type = TunableIcon if not pack_safe else TunableIconAllPacks
        super().__init__(key=icon_type(), description=description, **kwargs)

class TunableParticipantTypeIconFactory(TunableFactory):

    @staticmethod
    def factory(resolver, participant_type, balloon_target_override=None, **kwargs):
        if resolver is None:
            logger.callstack('Attempting to use a None resolver in an icon.', level=LEVEL_ERROR, owner='rmccord')
            return EMPTY_ICON_INFO_DATA
        if balloon_target_override is not None:
            return IconInfoData(obj_instance=balloon_target_override)
        icon_targets = resolver.get_participants(participant_type)
        if icon_targets:
            chosen_object = random.choice(icon_targets)
        else:
            chosen_object = None
        return IconInfoData(obj_instance=chosen_object)

    FACTORY_TYPE = factory

    def __init__(self, default_participant_type=None, **kwargs):
        super().__init__(participant_type=TunableEnumFlags(enum_type=ParticipantType, default=default_participant_type or ParticipantType.Actor), description="The Sim who's thumbnail will be used.", **kwargs)

class TunableHolidayIconFactory(TunableFactory):

    @staticmethod
    def factory(resolver, participant_type, balloon_target_override=None, **kwargs):
        if resolver is None:
            logger.callstack('Attempting to use a None resolver in an icon.', level=LEVEL_ERROR, owner='bosee')
            return EMPTY_ICON_INFO_DATA
        if balloon_target_override is not None:
            return IconInfoData(obj_instance=balloon_target_override)
        participant = resolver.get_participant(participant_type)
        if participant is None:
            logger.callstack('Unable to retrieve participant for holiday icon variant.', level=LEVEL_ERROR, owner='bosee')
            return EMPTY_ICON_INFO_DATA
        else:
            holiday_tracker = participant.household.holiday_tracker
            holiday_service = services.holiday_service()
            if holiday_service is not None and holiday_tracker is not None and holiday_tracker.active_holiday_id is not None:
                return IconInfoData(icon_resource=holiday_service.get_holiday_display_icon(holiday_tracker.active_holiday_id))
        return EMPTY_ICON_INFO_DATA

    def __init__(self, default_participant_type=None, **kwargs):
        super().__init__(participant_type=TunableEnumFlags(description="""
                We use this participant's holiday tracker to get the icon.
                """, enum_type=ParticipantTypeSingle, default=default_participant_type or ParticipantType.Actor), **kwargs)

    FACTORY_TYPE = factory

class TunablePrivacyIconFactory(TunableFactory):

    @staticmethod
    def factory(resolver, balloon_target_override=None, **kwargs):
        if resolver is None:
            logger.callstack('Attempting to use a None resolver in an icon.', level=LEVEL_ERROR, owner='rmccord')
            return EMPTY_ICON_INFO_DATA
        if balloon_target_override is not None:
            return IconInfoData(obj_instance=balloon_target_override)
        elif resolver.interaction is not None:
            privacy_liability = resolver.interaction.get_liability(PRIVACY_LIABILITY)
            if privacy_liability:
                violators = privacy_liability.privacy.violators
                if violators:
                    return IconInfoData(obj_instance=random.choice(list(violators)))
        return EMPTY_ICON_INFO_DATA

    FACTORY_TYPE = factory

    def __init__(self, **kwargs):
        super().__init__(description="""
            Search an interaction's privacy liability to find violating Sims
            and randomly select one to display an icon of.
            """, **kwargs)

class TunableLifestyleBrandIconFactory(TunableFactory):

    @staticmethod
    def factory(resolver, participant_type, balloon_target_override=None, **kwargs):
        if resolver is None:
            logger.callstack('Attempting to use a None resolver in an icon.', level=LEVEL_ERROR, owner='rmccord')
            return EMPTY_ICON_INFO_DATA
        if balloon_target_override is not None:
            return IconInfoData(obj_instance=balloon_target_override)
        participant = resolver.get_participant(participant_type)
        if participant is None:
            logger.callstack('Unable to retrieve participant for Lifestyle Brand.', level=LEVEL_ERROR, owner='bosee')
            return EMPTY_ICON_INFO_DATA
        lifestyle_brand_tracker = participant.lifestyle_brand_tracker
        if lifestyle_brand_tracker is None:
            logger.callstack('Unable to find a Lifestyle Brand Tracker for the participant: {}', participant, level=LEVEL_ERROR, owner='rfleig')
            return EMPTY_ICON_INFO_DATA
        lifestyle_brand_icon = lifestyle_brand_tracker.logo
        if lifestyle_brand_icon is None:
            logger.callstack('Unable to find a Lifestyle Brand Logo for the participant: {}', participant, level=LEVEL_ERROR, owner='rfleig')
            return EMPTY_ICON_INFO_DATA
        return IconInfoData(icon_resource=lifestyle_brand_icon)

    FACTORY_TYPE = factory

    def __init__(self, **kwargs):
        super().__init__(participant_type=TunableEnumFlags(description="""
                The Participant who owns the lifestyle brand we want to use.
                """, enum_type=ParticipantTypeSingle, default=ParticipantType.Actor), **kwargs)

class TunableCareerIconOverrideIconFactory(TunableFactory):

    @staticmethod
    def factory(resolver, participant_type, career_reference, balloon_target_override=None, **kwargs):
        if resolver is None:
            logger.callstack('Attempting to use a None resolver in an icon.', level=LEVEL_ERROR, owner='yecao')
            return EMPTY_ICON_INFO_DATA
        if balloon_target_override is not None:
            return IconInfoData(obj_instance=balloon_target_override)
        participant = resolver.get_participant(participant_type)
        if participant is None or not participant.is_sim:
            logger.callstack('Unable to retrieve participant for Career.', level=LEVEL_ERROR, owner='yecao')
            return EMPTY_ICON_INFO_DATA
        career_tracker = participant.career_tracker
        if career_tracker is None:
            logger.callstack('Unable to find a Career Tracker for the participant: {}', participant, level=LEVEL_ERROR, owner='yecao')
            return EMPTY_ICON_INFO_DATA
        for current_career in career_tracker.careers.values():
            if career_reference is not None and current_career.guid64 == career_reference.guid64 and current_career.icon_override is not None:
                localized_full_name = LocalizationHelperTuning.get_sim_full_name(participant)
                return IconInfoData(icon_resource=current_career.icon_override, obj_name=localized_full_name)
        icon_targets = resolver.get_participants(participant_type)
        if icon_targets:
            chosen_object = random.choice(icon_targets)
        else:
            chosen_object = None
        return IconInfoData(obj_instance=chosen_object)

    FACTORY_TYPE = factory

    def __init__(self, **kwargs):
        super().__init__(participant_type=TunableEnumFlags(description="""
                The Participant who owns the career.
                """, enum_type=ParticipantTypeSingle, default=ParticipantType.Actor), career_reference=TunablePackSafeReference(description="""
                The Career to override the icon.
                """, manager=services.get_instance_manager(sims4.resources.Types.CAREER)), **kwargs)

class TunableSmallBusinessIconFactory(TunableFactory):

    @staticmethod
    def factory(resolver, participant_type, balloon_target_override=None, **kwargs):
        if resolver is None:
            logger.callstack('Attempting to use a None resolver in an icon.', level=LEVEL_ERROR, owner='asantos')
            return EMPTY_ICON_INFO_DATA
        if balloon_target_override is not None:
            return IconInfoData(obj_instance=balloon_target_override)
        participant = resolver.get_participant(participant_type)
        if participant is None or not participant.is_sim:
            logger.callstack('Unable to retrieve participant for Small Business icon.', level=LEVEL_ERROR, owner='asantos')
            return EMPTY_ICON_INFO_DATA
        business_manager = services.business_service().get_business_manager_for_sim(sim_id=participant.sim_id)
        if business_manager is None or business_manager.business_type != BusinessType.SMALL_BUSINESS:
            logger.callstack('Unable to retrieve a small business for Small Business icon.', level=LEVEL_ERROR, owner='asantos')
            return EMPTY_ICON_INFO_DATA
        small_business_icon = business_manager.icon
        if small_business_icon is None:
            logger.callstack('Unable to find a small business icon for the participant: {}', participant, level=LEVEL_ERROR, owner='asantos')
            return EMPTY_ICON_INFO_DATA
        return IconInfoData(icon_resource=small_business_icon)

    FACTORY_TYPE = factory

    def __init__(self, **kwargs):
        super().__init__(participant_type=TunableEnumFlags(description="""
                The Participant who owns the small business we want to get the icon from.
                """, enum_type=ParticipantTypeSingle, default=ParticipantType.Actor), **kwargs)

class TunableRankedStatisticIconFactory(TunableFactory):

    @staticmethod
    def factory(resolver, participant_type, ranked_statistic, balloon_target_override=None, **kwargs):
        if resolver is None:
            logger.callstack('Attempting to use a None resolver in an icon.', level=LEVEL_ERROR, owner='mmikolajczyk')
            return EMPTY_ICON_INFO_DATA
        if balloon_target_override is not None:
            return IconInfoData(obj_instance=balloon_target_override)
        participant = resolver.get_participant(participant_type)
        if participant is None or not participant.is_sim:
            logger.callstack('Unable to retrieve participant for ranked statistic icon.', level=LEVEL_ERROR, owner='mmikolajczyk')
            return EMPTY_ICON_INFO_DATA
        statistic = participant.sim_info.get_statistic(ranked_statistic)
        if statistic is None or statistic.rank_level > len(statistic.rank_tuning):
            logger.callstack('Unable to retrieve a statistic for ranked statistic icon.', level=LEVEL_ERROR, owner='mmikolajczyk')
            return EMPTY_ICON_INFO_DATA
        ranked_statistic_icon = statistic.rank_tuning[statistic.rank_level].icon
        if ranked_statistic_icon is None:
            logger.callstack('Unable to find a ranked statistics icon for the participant: {}', participant, level=LEVEL_ERROR, owner='mmikolajczyk')
            return EMPTY_ICON_INFO_DATA
        return IconInfoData(icon_resource=ranked_statistic_icon)

    FACTORY_TYPE = factory

    def __init__(self, **kwargs):
        super().__init__(participant_type=TunableEnumFlags(description="""
                The Participant who's ranked statistic we want to get.
                """, enum_type=ParticipantTypeSingle, default=ParticipantType.Actor), ranked_statistic=TunableReference(description="""
                The statistic to find the icon of.
                """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), pack_safe=True), **kwargs)

class TunableDynastyIconFactory(TunableFactory):

    @staticmethod
    def factory(resolver, participant_type, balloon_target_override=None, **kwargs):
        if resolver is None:
            logger.callstack('Attempting to use a None resolver in an icon.', level=LEVEL_ERROR, owner='rahissamiyordi')
            return EMPTY_ICON_INFO_DATA
        if balloon_target_override is not None:
            return IconInfoData(obj_instance=balloon_target_override)
        participant = resolver.get_participant(participant_type)
        if participant is None or not participant.is_sim:
            logger.callstack('Unable to retrieve participant for Dynasty icons.', level=LEVEL_ERROR, owner='rahissamiyordi')
            return EMPTY_ICON_INFO_DATA
        dynasty_service = services.dynasty_service()
        if dynasty_service is None:
            logger.error('Unable to find a dynasty service.', owner='rahissamiyordi')
            return EMPTY_ICON_INFO_DATA
        dynasty = dynasty_service.get_sim_dynasty(participant.sim_id)
        if dynasty is None:
            logger.callstack('Unable to retrieve a dynasty for Dynasty icons.', level=LEVEL_ERROR, owner='rahissamiyordi')
            return EMPTY_ICON_INFO_DATA
        dynasty_icon = dynasty.icon
        dynasty_icon_background = dynasty.icon_background
        if dynasty_icon is None or dynasty_icon_background is None:
            logger.callstack('Unable to find a dynasty icon for the participant: {}', participant, level=LEVEL_ERROR, owner='rahissamiyordi')
            return EMPTY_ICON_INFO_DATA
        return IconInfoData(icon_resource=dynasty_icon, icon_background_resource=dynasty_icon_background)

    FACTORY_TYPE = factory

    def __init__(self, **kwargs):
        super().__init__(participant_type=TunableEnumFlags(description="""
                The Participant who owns the small business we want to get the icon from.
                """, enum_type=ParticipantTypeSingle, default=ParticipantType.Actor), **kwargs)

class TunableSecretScandalIconFactory(TunableFactory):

    @staticmethod
    def factory(resolver, participant_type, balloon_target_override=None, **kwargs):
        if resolver is None:
            logger.callstack('Attempting to use a None resolver in an icon.', level=LEVEL_ERROR, owner='bmerakanapalli')
            return EMPTY_ICON_INFO_DATA
        if balloon_target_override is not None:
            return IconInfoData(obj_instance=balloon_target_override)
        if participant_type == ParticipantType.PickedSecret or participant_type == ParticipantType.PreBlackmailedSecret:
            secret_scandals = resolver.get_participants(participant_type)
            if secret_scandals is None or len(secret_scandals) == 0:
                logger.callstack('Unable to retrieve participant for secret icon.', level=LEVEL_ERROR, owner='bmerakanapalli')
                return EMPTY_ICON_INFO_DATA
            return IconInfoData(icon_resource=secret_scandals[0].display_icon)
        logger.callstack('Invalid participant type for secret icon.', level=LEVEL_ERROR, owner='bmerakanapalli')
        return EMPTY_ICON_INFO_DATA

    FACTORY_TYPE = factory

    def __init__(self, **kwargs):
        super().__init__(participant_type=TunableEnumFlags(description="""
                The Participant is secret for which we want to get the icon from.
                """, enum_type=ParticipantType, default=ParticipantType.PickedSecret), **kwargs)

class TunableIconVariant(TunableVariant):

    def __init__(self, default_participant_type=None, icon_pack_safe=False, **kwargs):
        if default_participant_type is not None:
            default = 'participant'
        else:
            default = 'resource_key'
        super().__init__(resource_key=TunableIconFactory(pack_safe=icon_pack_safe), participant=TunableParticipantTypeIconFactory(default_participant_type=default_participant_type), privacy=TunablePrivacyIconFactory(), tradition=TunableHolidayIconFactory(), lifestyle_brand=TunableLifestyleBrandIconFactory(), career_icon_override=TunableCareerIconOverrideIconFactory(), small_business=TunableSmallBusinessIconFactory(), ranked_statistic=TunableRankedStatisticIconFactory(), dynasty=TunableDynastyIconFactory(), secret_scandal=TunableSecretScandalIconFactory(), default=default, **kwargs)

