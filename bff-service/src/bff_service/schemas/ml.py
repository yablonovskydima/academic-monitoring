import enum


class MlJobType(str, enum.Enum):
    training = "training"
    inference = "inference"
