# Decompiled with unpyc3
import enum

class UnityStates(enum.Int, export=False):
    CRISIS = 1
    NORMAL = 2
    STABILITY = 3

class RemoveMemberReason(enum.Int, export=False):
    LEFT_DYNASTY = 0
    KICKED_OUT = 1
    DEATH = 2
    DYNASTY_REMOVED = 3

