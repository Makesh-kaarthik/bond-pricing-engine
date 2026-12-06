from pydantic import BaseModel, ConfigDict
from enum import Enum

from bond_pricing.scheduling.day_count import DayCountConvention


class StubConvention(str, Enum):
    NONE = "NONE"
    SHORT_FIRST = "SHORT_FIRST"
    LONG_FIRST = "LONG_FIRST"
    SHORT_LAST = "SHORT_LAST"
    LONG_LAST = "LONG_LAST"


class ScheduleRules(BaseModel):
    """Immutable contractual schedule rules.

    Defaults use ACT/ACT ISDA, no stub, and no end-of-month anchoring.
    """

    model_config = ConfigDict(frozen=True)

    day_count_convention: DayCountConvention = DayCountConvention.ACT_ACT_ISDA
    stub_convention: StubConvention = StubConvention.NONE
    end_of_month: bool = False
