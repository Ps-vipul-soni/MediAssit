from enum import Enum

class NodeType(str, Enum):
    DISEASE = "Disease"
    MEDICINE = "Medicine"
    SYMPTOM = "Symptom"
    ORGAN = "Organ"
    TEST = "Test"
    PROCEDURE = "Procedure"
    SIDE_EFFECT = "SideEffect"
    CONDITION = "Condition"
    RISK_FACTOR = "RiskFactor"
    PATHOGEN = "Pathogen"
    VACCINE = "Vaccine"

class RelationType(str, Enum):
    HAS_SYMPTOM = "HAS_SYMPTOM"
    TREATED_BY = "TREATED_BY"
    DIAGNOSED_BY = "DIAGNOSED_BY"
    CAUSED_BY = "CAUSED_BY"
    AFFECTS = "AFFECTS"
    HAS_SIDE_EFFECT = "HAS_SIDE_EFFECT"
    INTERACTS_WITH = "INTERACTS_WITH"
    CONTRAINDICATED_FOR = "CONTRAINDICATED_FOR"
    HAS_RISK_FACTOR = "HAS_RISK_FACTOR"
    PREVENTED_BY = "PREVENTED_BY"
    COMPLICATION = "COMPLICATION"
