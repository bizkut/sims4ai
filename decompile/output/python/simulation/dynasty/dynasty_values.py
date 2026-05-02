# Decompiled with unpyc3
from __future__ import annotations
from distributor.shared_messages import IconInfoData
from dynasty.dynasty import DynastyMemberPoses
from sims4.common import Pack
from typing import TYPE_CHECKING
from ui.ui_dialog_picker import ObjectPickerRow
if TYPE_CHECKING:
    from typing import *
import services
import sims4
import tag
from interactions.utils.tunable_icon import TunableIcon
from sims4.common import is_available_pack
from sims4.localization import TunableLocalizedString, LocalizationHelperTuning
from sims4.tuning.instances import TunedInstanceMetaclass
from sims4.tuning.tunable import Tunable, OptionalTunable, TunableSet, TunablePackSafeReference, TunableEnumEntry, TunableReference, TunableList, TunableTuple
from sims4.tuning.tunable_base import GroupNames, ExportModes
from protocolbuffers.Localization_pb2 import LocalizedString
from dynasty.dynasty_tunings import DynastyTunables

class DynastyValue(metaclass=TunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET)):
    INSTANCE_TUNABLES = {'value_type': TunableEnumEntry(description="""
            A tag to indicate the type of the dynasty value.
            """, tunable_type=tag.Tag, default=tag.Tag.INVALID, pack_safe=True), 'allowed_packs': TunableList(description="""
            If non-empty, this Dynasty Value will only be available for tuned packs.
            """, tunable=TunableEnumEntry(description="""
                Will only be allowed
                for the specified pack,
                """, tunable_type=Pack, default=Pack.BASE_GAME)), 'name': OptionalTunable(description="""
            If enabled, use this field instead of Skill name.
            """, tunable=TunableLocalizedString(description="""
                Name of Dynasty Value.
                """), tuning_group=GroupNames.UI), 'value_description': OptionalTunable(description="""
            If enabled, use this field instead of Skill description.
            """, tunable=TunableLocalizedString(description="""
                Description of Dynasty Value.
                """), tuning_group=GroupNames.UI), 'icon': OptionalTunable(description="""
            If enabled, use this field instead of Skill icon.
            """, tunable=TunableIcon(description="""
                Dynasty Value icon.
                """), tuning_group=GroupNames.UI), 'tooltip': OptionalTunable(description="""
            If enable, display the tooltip when hovering over this Value.
            """, tunable=TunableLocalizedString(description="""
                The tooltip to display.
                """, tuning_group=GroupNames.UI)), 'skill': OptionalTunable(description="""
            If enabled, we will use name, description and icons from Skill object.
            """, tunable=TunablePackSafeReference(description="""
                The skill object if the Value is of Skill type.
                """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Skill',))), 'trait_modifiers': TunableList(description="""
            Each trait has a mapping of a numerical value. The sum of all values for a Trait that a Sim has is used for
            To simulate daily Unity for NPC Members
            To Block encouragement of autonomous behavior if the sum is below 0. For example, if Vicious value has a Good
            opposing Trait, a Good Sim will not be encouraged autonomously to do Vicious interactions.
            """, tunable=TunableTuple(trait=TunableReference(description="""
                    The Trait that the Sim must have to enable these modifiers.
                    """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True), value=Tunable(description="""
                    The modifier associated with this trait.
                    """, tunable_type=float, default=0))), 'whim_set': OptionalTunable(description="""
            If enabled then this dynasty value will offer a whim set to the sims in the dynasty
            """, tunable=TunableReference(description="""
                A whim set that is active when sim is added to dynasty with this dynasty value
                """, manager=services.get_instance_manager(sims4.resources.Types.ASPIRATION), class_restrictions=('ObjectivelessWhimSet',))), 'aligned_activities': TunableList(description="""
            Aligned activities.
            """, tunable=TunableReference(description="""
                The ClubInteractionGroup that this activity applies to.
                """, manager=services.get_instance_manager(sims4.resources.Types.CLUB_INTERACTION_GROUP), pack_safe=True)), 'misaligned_activities': TunableList(description="""
            Misaligned activities
            """, tunable=TunableReference(description="""
                The ClubInteractionGroup that this activity applies to.
                """, manager=services.get_instance_manager(sims4.resources.Types.CLUB_INTERACTION_GROUP), pack_safe=True)), 'autonomy_aligned_commodity': TunableReference(description="""
            Static commodity used to advertise the aligned activities to the members of the dynasty.
            """, manager=services.get_instance_manager(sims4.resources.Types.STATIC_COMMODITY), pack_safe=True), 'autonomy_misaligned_commodity': TunableReference(description="""
            Static commodity used to advertise the misaligned activities to the members of the dynasty.
            """, manager=services.get_instance_manager(sims4.resources.Types.STATIC_COMMODITY), pack_safe=True), 'autonomy_aligned_misaligned_threshold': Tunable(description="""
            The threshold value above which the aligned activities are promoted, and below misaligned are.
            """, tunable_type=int, default=0), 'values_matching': TunableSet(description="""
            Aligned  dynasty values.
            """, tunable=TunableReference(description="""
                Dynasty Value.
                """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('DynastyValue',), pack_safe=True)), 'values_conflicting': TunableSet(description="""
            Opposing dynasty values.
            """, tunable=TunableReference(description="""
                Dynasty Value.
                """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('DynastyValue',), pack_safe=True)), 'career_tracks_aligned_visible': TunableSet(description="""
            List of aligned career tracks that will shown in UI.
            It will be used to calculate daily unity prestige effects.
            """, tunable=TunableReference(description="""
                These are the career tracks that aligned to this value.
                """, manager=services.get_instance_manager(sims4.resources.Types.CAREER_TRACK), pack_safe=True), tuning_group=GroupNames.UI), 'career_tracks_aligned_hidden': TunableSet(description="""
            List of aligned career tracks that will NOT shown in UI.
            But still affects calculation.
            It will be used to calculate daily unity prestige effects.
            """, tunable=TunableReference(description="""
                These are the career tracks that aligned to this value.
                """, manager=services.get_instance_manager(sims4.resources.Types.CAREER_TRACK), pack_safe=True)), 'career_tracks_misaligned_visible': TunableSet(description="""
            List of misaligned career tracks that will shown in UI.
            It will be used to calculate daily unity prestige effects.
            """, tunable=TunableReference(description="""
                These are the career tracks that misaligned to this value.
                """, manager=services.get_instance_manager(sims4.resources.Types.CAREER_TRACK), pack_safe=True), tuning_group=GroupNames.UI), 'career_tracks_misaligned_hidden': TunableSet(description="""
            List of misaligned career tracks that will NOT shown in UI.
            It will be used to calculate daily unity prestige effects.
            """, tunable=TunableReference(description="""
                These are the career tracks that misaligned to this value.
                """, manager=services.get_instance_manager(sims4.resources.Types.CAREER_TRACK), pack_safe=True)), 'loot_on_dynasty_value_removed': TunableList(description="""
            Loot Actions that will be applied to all members when a dynasty values is removed.
            It is applied before new one is added.
            """, tunable=TunableReference(description="""
                Loot Actions that will be applied to all members when a dynasty values is removed.
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), 'loot_on_dynasty_value_added': TunableList(description="""
            Loot Actions that will be applied to all members when a new dynasty values is added.
            It is applied after the old one is removed.
            """, tunable=TunableReference(description="""
                Loot Actions that will be applied to all members when a new dynasty values is added.
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), 'aligned_dynasty_member_pose': TunableEnumEntry(tunable_type=DynastyMemberPoses, default=DynastyMemberPoses.FORMAL_STANDING)}

    def __init__(self):
        if self.skill:
            self.name = self.skill.stat_name
            self.value_description = self.skill.skill_description(services.active_sim_info())
            self.icon = self.skill.icon

    def get_tooltip(self, is_row_enabled:'bool'=True, is_in_conflict:'bool'=False, conflict_value_name=None, is_skill:'bool'=False) -> 'List[LocalizedString]':
        encouraged_activities = [LocalizationHelperTuning.get_colored_text(DynastyTunables.DYNASTY_UI_TEXT.dynasty_activities_careers_color_text, aligned_activity.name) for aligned_activity in self.aligned_activities]
        encouraged_careers = [LocalizationHelperTuning.get_colored_text(DynastyTunables.DYNASTY_UI_TEXT.dynasty_activities_careers_color_text, aligned_career.career_name_gender_neutral) for aligned_career in self.career_tracks_aligned_visible]
        discouraged_activities = [LocalizationHelperTuning.get_colored_text(DynastyTunables.DYNASTY_UI_TEXT.dynasty_activities_careers_color_text, misaligned_activity.name) for misaligned_activity in self.misaligned_activities]
        discouraged_careers = [LocalizationHelperTuning.get_colored_text(DynastyTunables.DYNASTY_UI_TEXT.dynasty_activities_careers_color_text, misaligned_career.career_name_gender_neutral) for misaligned_career in self.career_tracks_misaligned_visible]
        tooltip_strings = []
        if is_in_conflict:
            if is_skill:
                tooltip_strings.append(DynastyTunables.DYNASTY_UI_TEXT.dynasty_value_in_conflict_with_skill_message(conflict_value_name))
            else:
                tooltip_strings.append(DynastyTunables.DYNASTY_UI_TEXT.dynasty_value_in_conflict_with_ideal_message(conflict_value_name))
            return tooltip_strings
        if not is_row_enabled:
            if self.value_type == DynastyTunables.DYNASTY_SKILL_TYPE:
                tooltip_strings.append(DynastyTunables.DYNASTY_UI_TEXT.dynasty_skill_selected_message())
            else:
                tooltip_strings.append(DynastyTunables.DYNASTY_UI_TEXT.dynasty_ideal_selected_message())
            return tooltip_strings
        tooltip_strings.append(DynastyTunables.DYNASTY_UI_TEXT.dynasty_value_name_title(self.name))
        if len(encouraged_activities) > 0:
            tooltip_strings.append(LocalizationHelperTuning.get_bulleted_list(DynastyTunables.DYNASTY_UI_TEXT.dynasty_encouraged_activities(), *encouraged_activities))
        if len(encouraged_careers) > 0:
            tooltip_strings.append(LocalizationHelperTuning.get_bulleted_list(DynastyTunables.DYNASTY_UI_TEXT.dynasty_encouraged_careers(), *encouraged_careers))
        if len(discouraged_activities) > 0:
            tooltip_strings.append(LocalizationHelperTuning.get_bulleted_list(DynastyTunables.DYNASTY_UI_TEXT.dynasty_discouraged_activities(), *discouraged_activities))
        if len(discouraged_careers) > 0:
            tooltip_strings.append(LocalizationHelperTuning.get_bulleted_list(DynastyTunables.DYNASTY_UI_TEXT.dynasty_discouraged_careers(), *discouraged_careers))
        if self.tooltip:
            tooltip_strings.append(self.tooltip)
        return tooltip_strings

    def create_row_value(self, excluded_values_ids) -> 'ObjectPickerRow':
        snippet_manager = services.get_instance_manager(sims4.resources.Types.SNIPPET)
        is_enable = self.guid64 not in excluded_values_ids
        in_conflict = False
        conflict_value_name = None
        is_skill = False
        for value_id in excluded_values_ids:
            value_selected = snippet_manager.get(value_id)
            if any(self.guid64 == value_conflicting.guid64 for value_conflicting in value_selected.values_conflicting):
                in_conflict = True
                is_skill = value_selected.value_type == DynastyTunables.DYNASTY_SKILL_TYPE
                conflict_value_name = value_selected.skill.stat_name if is_skill else value_selected.name
                break
        tooltip_strings = self.get_tooltip(is_enable, in_conflict, conflict_value_name, is_skill)
        dynasty_name = DynastyTunables.DYNASTY_UI_TEXT.dynasty_value_name(self.name)
        dynasty_description = DynastyTunables.DYNASTY_UI_TEXT.dynasty_value_name(self.value_description)
        tags = None
        if self.value_type == DynastyTunables.DYNASTY_SKILL_TYPE:
            tags = self.skill.tags
        row = ObjectPickerRow(option_id=self.guid64, name=dynasty_name, icon_info=IconInfoData(self.icon), is_enable=is_enable and not in_conflict, tag=self.guid64, row_description=dynasty_description, row_tooltip=lambda *_: LocalizationHelperTuning.get_new_line_separated_strings(*tooltip_strings), tag_list=tags)
        yield row

    def get_value_type(self) -> 'int':
        if self.value_type == DynastyTunables.DYNASTY_SKILL_TYPE:
            return 0
        else:
            return 1

    @classmethod
    def is_available(cls) -> 'bool':
        if cls.allowed_packs:
            for pack in cls.allowed_packs:
                if not is_available_pack(pack):
                    return False
        return True

