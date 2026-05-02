# Decompiled with unpyc3
import services
import sims4
from interactions.utils.tunable_icon import TunableIcon
from sims4.common import Pack
from sims4.localization import TunableLocalizedStringFactory
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import TunableList, TunableEnumEntry, TunableReference
from sims4.tuning.tunable_base import ExportModes, GroupNames

class CasStoriesQuestion(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.CAS_STORIES_QUESTION)):
    INSTANCE_TUNABLES = {'text': TunableLocalizedStringFactory(description="""
            The text of this question.
            """, export_modes=ExportModes.ClientBinary, tuning_group=GroupNames.UI), 'icon': TunableIcon(description="""
            The icon for this question.
            """, export_modes=ExportModes.ClientBinary, tuning_group=GroupNames.UI), 'possible_answers': TunableList(description="""
            Answers to this question.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.CAS_STORIES_ANSWER), class_restrictions=('CasStoriesAnswer',)), export_modes=ExportModes.ClientBinary), 'pack': TunableEnumEntry(description="""
            The pack with which this question is associated. Will affect when
            and how frequently this answer is selected by CAS Stories.
            """, tunable_type=Pack, default=Pack.BASE_GAME, export_modes=ExportModes.ClientBinary)}

