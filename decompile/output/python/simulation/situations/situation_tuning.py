# Decompiled with unpyc3
import enum
import services
import sims4.resources
import sims4.tuning.instances
from buffs.appearance_modifier.appearance_modifier import AppearanceModifier
from interactions.utils.tunable_icon import TunableIcon
from sims.outfits.outfit_enums import OutfitCategory
from sims4.localization import TunableLocalizedString
from sims4.tuning.tunable import TunableMapping, TunableEnumWithFilter, TunableTuple, Tunable, OptionalTunable, TunableReference, TunableEnumEntry
from tag import Tag

class SituationStyleData(metaclass=sims4.tuning.instances.HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET)):
    INSTANCE_TUNABLES = {'cas_edit_job': OptionalTunable(description="""
            If enabled, shows up to two Sims from a specific job and allows taking them in to CAS.
            """, tunable=TunableTuple(description="""
                The job to show in the UI and the outfit category the Sim should be shown in.
                """, job=TunableReference(description="""
                    This is the Situation Job that can be edited in CAS. Currently, the UI only supports up to 2 Sims in
                    this job.
                    """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB)), outfit_category=TunableEnumEntry(description="""
                    The outfit the Sim will wear in the UI. This is also the outfit that will be targeted when in CAS.
                    """, tunable_type=OutfitCategory, default=OutfitCategory.EVERYDAY, invalid_enums=(OutfitCategory.CURRENT_OUTFIT,)), no_sim_selected_icon=TunableIcon(description="""
                    The icon to show in place of a Sim if no Sim has been selected for the tuned Job.
                    """), visible_on_role_page=Tunable(description="""
                    If enabled, the Outfit Selector will be visible on the
                    Guest Invite panel for the situation.
                    """, tunable_type=bool, default=False))), 'customizable_guest_attire': OptionalTunable(description="""
            If enabled, allows customizing the guest attire for a Situation.
            """, tunable=TunableTuple(description="""
                Color and Style tuning for the guest attire.
                """, color_map=TunableMapping(description="""
                    A mapping from CAS tags to LocalizedStrings representing available colors for Situation guest attire.
                    """, key_type=TunableEnumWithFilter(description="""
                        A color tag used to find matching CAS parts for the Guests.
                        """, tunable_type=Tag, default=Tag.INVALID, filter_prefixes=('color',), pack_safe=True), value_type=TunableTuple(description="""
                        The name and hex value for the color.
                        """, color_name=TunableLocalizedString(description="""
                            The name of the Color.
                            """), color_value=Tunable(description="""
                            The hex value of the color.
                            """, tunable_type=str, default='ffffffff'))), style_map=TunableMapping(description="""
                    A mapping from CAS tags to LocalizedStrings shown in the Situation Creation UI for choosing attire style.
                    """, key_type=TunableEnumWithFilter(description="""
                        The style tag of the CAS parts associated with this style.
                        """, tunable_type=Tag, default=Tag.INVALID, filter_prefixes=('style',), invalid_enums=(Tag.INVALID,)), value_type=TunableLocalizedString(description="""
                        The display name for this style. Shown in a dropdown in the Situation Creation UI.
                        """)), visible_on_role_page=Tunable(description="""
                    If enabled, the GuestAttireSelector will be visible on the
                    Guest Invite panel for the situation.
                    """, tunable_type=bool, default=False), appearance_modifier=OptionalTunable(description="""
                    If enabled, we will show a checkbox in the attire selection panel, to be able to apply an appearance modifier.
                    If selected, it applies an appearance modifier to the guests. The color picked by the player
                    is also applied to this appearance modifier.
                    """, tunable=TunableTuple(description="""
                        Options for the appearance modifier.
                        """, modifier=AppearanceModifier.TunableFactory(description="""
                            The appearance modifier to apply to the guests.
                            """), checkbox_text=TunableLocalizedString(description="""
                            The text that shows in the checkbox.
                            """)))))}

class LotPriority(enum.Int, export=False):
    DEFAULT = 0
    HIGH = 1
    TOP = 2

