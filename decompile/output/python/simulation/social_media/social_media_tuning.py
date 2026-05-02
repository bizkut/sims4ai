# Decompiled with unpyc3
from buffs.buff import Buff
from event_testing.tests import TunableTestSet
from interactions.utils.tunable_icon import TunableIcon, TunableIconVariant
from tunable_time import TunableTimeOfDay
from sims4.localization import TunableLocalizedString
from sims4.tuning.tunable import TunableTuple, TunableEnumEntry, TunableReference, TunableList, TunableRange, OptionalTunable, TunablePackSafeReference
from sims4.tuning.tunable_base import ExportModes
from social_media import SocialMediaPostType, SocialMediaNarrative, SocialMediaPolarity
import services
import sims4
logger = sims4.log.Logger('Social Media', default_owner='mbilello')

class SocialMediaTunables:
    SOCIAL_MEDIA_POST_REACTIONS = TunableList(description="""
        A set of Reactions for Social Media Posts.
        """, tunable=TunableTuple(export_class_name='SocialMediaPostReactionsList', name=TunableLocalizedString(description="""
                The name to associate with this reaction.
                """), icon=TunableIcon(description="""
                The icon to associate with this reaction.
                """), narrative=TunableEnumEntry(description="""
                A SocialMediaNarrative enum entry.
                """, tunable_type=SocialMediaNarrative, default=SocialMediaNarrative.FRIENDLY), polarity=TunableEnumEntry(description="""
                A SocialMediaPolarity enum entry.
                """, tunable_type=SocialMediaPolarity, default=SocialMediaPolarity.POSITIVE)), export_modes=(ExportModes.ClientBinary,))
    SOCIAL_MEDIA_REACTIONS_OUTCOMES = TunableList(description="""
        A set of Reactions for Social Media Posts.
        """, tunable=TunableTuple(reaction_narrative=TunableEnumEntry(description="""
                The SocialMediaNarrative to match in the reaction.
                """, tunable_type=SocialMediaNarrative, default=SocialMediaNarrative.FRIENDLY), post_polarity=TunableEnumEntry(description="""
                The SocialMediaPolarity to match in the post.
                """, tunable_type=SocialMediaPolarity, default=SocialMediaPolarity.POSITIVE), loots_on_reaction=TunableList(description="""
                Loots applied when the reaction is made.
                """, tunable=TunableReference(description="""
                    A loot applied when the reaction is made.
                    """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',)))))
    SOCIAL_MEDIA_REL_BIT = TunableReference(description="""
        The relationship bit that will be used to track Social Media friends.
        """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), class_restrictions=('RelationshipBit',))
    FEED_POSTS_NUMBER_CAP = TunableRange(description="""
        Cap for how many posts the Feed will show and the service will save.
        """, tunable_type=int, default=30, minimum=0)
    SOCIAL_MEDIA_FRIENDS_NUMBER_CAP = TunableRange(description="""
        Cap for how many Social Media Friends a sim can have.
        """, tunable_type=int, default=30, minimum=0)
    REACTIONS_PER_POST_NUMBER_CAP = TunableRange(description="""
        Cap for how many reactions each post can have.
        """, tunable_type=int, default=10, minimum=0)
    NPC_POSTING_COMMODITY = TunableReference(description="""
        Commodity to assign to NPC friends for Social Media posting.
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions='Commodity')
    FOLLOWERS_RECOUNT_TIME_OF_DAY = TunableTimeOfDay(description="""
        The time of day in hours to calculate current followers.
        """, default_hour=6)
    FOLLOWERS_NPC_REACTION_GAIN = TunableRange(description="""
        Number of followers that will be gained by an NPC reaction to a 
        player's post.
        """, tunable_type=int, default=10, minimum=0)
    FOLLOWERS_PERCENTAGE_LOST_PER_DAY = TunableRange(description="""
        Percentage of followers lost per day from current follower count.
        """, tunable_type=int, default=1, minimum=0, maximum=100)
    FOLLOWERS_REGULAR_POST_BASE_STAT = TunableRange(description="""
        How many followers will be gained by making a regular post.
        """, tunable_type=int, default=50, minimum=0)
    FOLLOWERS_CONTEXTUAL_POST_BASE_STAT = TunableRange(description="""
        How many followers will be gained by making a contextual post.
        """, tunable_type=int, default=50, minimum=0)
    FOLLOWERS_TRACKING_COMMODITY = TunableReference(description="""
        Commodity to assign for tracking Social Media followers.
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions='Commodity')
    FOLLOWERS_POSTING_MODIFIER = TunableList(description="""
        Modifiers for followers calculation.
        """, tunable=TunableTuple(modifier=TunableRange(description="""
                Modifier to be applied for followers calculation.
                """, tunable_type=float, default=1.0), min=TunableRange(description="""
                Min of the post range for this modifier.
                """, tunable_type=int, default=0, minimum=0), max=TunableRange(description="""
                Max of the post range for this modifier.
                """, tunable_type=int, default=0, minimum=0)))
    NEW_POST_PICKER_INTERACTION = TunableReference(description="""
        The interaction to bring a new post picker up.
        """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), export_modes=(ExportModes.ClientBinary,))
    NEW_FRIEND_PICKER_INTERACTION = TunableReference(description="""
        The interaction to bring a new Sim friend picker up.
        """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), export_modes=(ExportModes.ClientBinary,))
    NEW_MESSAGE_TYPE_PICKER_INTERACTION = TunableReference(description="""
        The interaction to bring a new type of message picker up.
        """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), export_modes=(ExportModes.ClientBinary,))
    NEW_DIRECT_MESSAGE_PICKER_INTERACTION = TunableReference(description="""
        The interaction to bring a new direct message picker up.
        """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), export_modes=(ExportModes.ClientBinary,))
    NEW_EVENT_POST_PICKER_INTERACTION = TunableReference(description="""
        The interaction to bring a new post picker up.
        """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), export_modes=(ExportModes.ClientBinary,))
    OPEN_SOCIAL_MEDIA_PHONE_INTERACTION = TunableReference(description="""
        The phone interaction to open the social media dialog.
        Used to infer which interaction to badge.
        """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), pack_safe=True)
    SOCIAL_MEDIA_NARRATIVE_TUNING = TunableList(description="""
        Tuning to show the narratives in a picker.
        """, tunable=TunableTuple(narrative=TunableEnumEntry(description="""
                A SocialMediaNarrative enum entry.
                """, tunable_type=SocialMediaNarrative, default=SocialMediaNarrative.FRIENDLY), picker_name=TunableLocalizedString(description="""
                The name used in the picker for this narrative.
                """), picker_description=TunableLocalizedString(description="""
                The description used in the picker for this narrative.
                """), picker_icon=TunableIconVariant(description="""
                The icon used in the picker for this narrative.
                """, icon_pack_safe=True), picker_tooltip=TunableLocalizedString(description="""
                The tooltip used in the picker for this narrative.
                """), blacklist_rel_bit=TunableList(description="""
                The relationship bits that will be blacklisted for this narrative.
                """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), class_restrictions=('RelationshipBit',))), targeted_availability_tests=TunableTestSet(description="""
                A set of tests that must pass in order for this narrative to be available. These 
                tests will only be run when there is an Actor and a Target Sim.
                """)))
    TYPES_OF_POSTS = TunableList(description="""
        A set of the different Posts that can be made in Social Media.
        """, tunable=TunableTuple(post_type=TunableEnumEntry(description="""
                A SocialMediaPostType enum entry.
                """, tunable_type=SocialMediaPostType, default=SocialMediaPostType.DEFAULT), narrative=TunableEnumEntry(description="""
                A SocialMediaNarrative enum entry.
                """, tunable_type=SocialMediaNarrative, default=SocialMediaNarrative.FRIENDLY), polarity=TunableEnumEntry(description="""
                A SocialMediaPolarity enum entry.
                """, tunable_type=SocialMediaPolarity, default=SocialMediaPolarity.POSITIVE), content=TunableList(description="""
                The list of strings that can be randomly used for this post.
                """, tunable=TunableLocalizedString()), context_post=OptionalTunable(description="""
                The Buff that will allow for this contextual post to be made.
                """, tunable=TunablePackSafeReference(manager=services.get_instance_manager(sims4.resources.Types.BUFF), class_restrictions=('Buff',))), loots_on_post=TunableList(description="""
                Loots applied to the actor when the post is made.
                """, tunable=TunableReference(description="""
                    A loot applied to the actor when the post is made.
                    """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), target_loots_on_post=TunableList(description="""
                Loots applied to the target when the post is made.
                """, tunable=TunableReference(description="""
                    A loot applied to the target when the post is made.
                    """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))))

