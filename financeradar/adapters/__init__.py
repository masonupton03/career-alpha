"""One adapter per supported ATS or custom JSON feed."""

from .amazon import Amazon
from .ashby import Ashby
from .base import Adapter, Page, Posting, SchemaError
from .bofa import BankOfAmerica
from .eightfold import Eightfold
from .greenhouse import Greenhouse
from .lever import Lever
from .oracle import Oracle
from .workday import Workday

ADAPTERS = {
    "greenhouse": Greenhouse(),
    "ashby": Ashby(),
    "lever": Lever(),
    "oracle": Oracle(),
    "eightfold": Eightfold(),
    "workday": Workday(),
    "bofa": BankOfAmerica(),
    "amazon": Amazon(),
}

__all__ = ["ADAPTERS", "Adapter", "Page", "Posting", "SchemaError"]
