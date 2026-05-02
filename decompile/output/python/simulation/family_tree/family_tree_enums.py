# Decompiled with unpyc3
import enum

class FamilyRelationBitShift(enum.Int):
    BITSHIFT_PARENT = 0
    BITSHIFT_CHILD = 1
    BITSHIFT_SPOUSE = 2
    BITSHIFT_FIANCE = 3
    BITSHIFT_STEADY = 4
    BITSHIFT_ADOPTED = 5
    BITSHIFT_FORGED = 6
    BITSHIFT_SECRET_PARENT = 7
    BITSHIFT_SECRET_CHILD = 8
    BITSHIFT_MAX = 8

class FamilyRelationBitFlags(enum.IntFlags):
    NONE = 0
    PARENT = 1 << FamilyRelationBitShift.BITSHIFT_PARENT
    CHILD = 1 << FamilyRelationBitShift.BITSHIFT_CHILD
    SPOUSE = 1 << FamilyRelationBitShift.BITSHIFT_SPOUSE
    FIANCE = 1 << FamilyRelationBitShift.BITSHIFT_FIANCE
    STEADY = 1 << FamilyRelationBitShift.BITSHIFT_STEADY
    ADOPTED = 1 << FamilyRelationBitShift.BITSHIFT_ADOPTED
    FORGED = 1 << FamilyRelationBitShift.BITSHIFT_FORGED
    SECRET_PARENT = 1 << FamilyRelationBitShift.BITSHIFT_SECRET_PARENT
    SECRET_CHILD = 1 << FamilyRelationBitShift.BITSHIFT_SECRET_CHILD
    PARTNER = SPOUSE | FIANCE | STEADY
    ALL = CHILD | PARENT | SPOUSE | FIANCE | STEADY | ADOPTED | FORGED | SECRET_PARENT | SECRET_CHILD

class FamilyTreeTraversalMode(enum.Int):
    TRAVERSAL_BREADTH_FIRST = 0
    TRAVERSAL_DEPTH_FIRST = 1

