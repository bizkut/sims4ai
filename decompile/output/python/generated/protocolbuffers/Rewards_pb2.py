# Decompiled with unpyc3
from google.protobuf import descriptor
from google.protobuf import message
from google.protobuf import reflection
from google.protobuf import descriptor_pb2
import protocolbuffers.ResourceKey_pb2 as ResourceKey_pb2
DESCRIPTOR = descriptor.FileDescriptor(name='Rewards.proto', package='EA.Sims4.Persistence', serialized_pb='\n\rRewards.proto\x12\x14EA.Sims4.Persistence\x1a\x11ResourceKey.proto"\\\n\x07Rewards\x125\n\x07rewards\x18\x01 \x03(\x0b2$.EA.Sims4.Persistence.Rewards.Reward\x1a\x1a\n\x06Reward\x12\x10\n\x08instance\x18\x01 \x02(\x04')
_REWARDS_REWARD = descriptor.Descriptor(name='Reward', full_name='EA.Sims4.Persistence.Rewards.Reward', filename=None, file=DESCRIPTOR, containing_type=None, fields=[descriptor.FieldDescriptor(name='instance', full_name='EA.Sims4.Persistence.Rewards.Reward.instance', index=0, number=1, type=4, cpp_type=4, label=2, has_default_value=False, default_value=0, message_type=None, enum_type=None, containing_type=None, is_extension=False, extension_scope=None, options=None)], extensions=[], nested_types=[], enum_types=[], options=None, is_extendable=False, extension_ranges=[], serialized_start=124, serialized_end=150)
_REWARDS = descriptor.Descriptor(name='Rewards', full_name='EA.Sims4.Persistence.Rewards', filename=None, file=DESCRIPTOR, containing_type=None, fields=[descriptor.FieldDescriptor(name='rewards', full_name='EA.Sims4.Persistence.Rewards.rewards', index=0, number=1, type=11, cpp_type=10, label=3, has_default_value=False, default_value=[], message_type=None, enum_type=None, containing_type=None, is_extension=False, extension_scope=None, options=None)], extensions=[], nested_types=[_REWARDS_REWARD], enum_types=[], options=None, is_extendable=False, extension_ranges=[], serialized_start=58, serialized_end=150)
_REWARDS_REWARD.containing_type = _REWARDS
_REWARDS.fields_by_name['rewards'].message_type = _REWARDS_REWARD
DESCRIPTOR.message_types_by_name['Rewards'] = _REWARDS

class Rewards(message.Message, metaclass=reflection.GeneratedProtocolMessageType):

    class Reward(message.Message, metaclass=reflection.GeneratedProtocolMessageType):
        DESCRIPTOR = _REWARDS_REWARD

    DESCRIPTOR = _REWARDS

