from abc import ABC, abstractmethod
from enum import Enum
from typing import Any


class DataTrustLevel(str, Enum):
    LIVE = 'live'
    PROVIDER_REPORTED = 'provider_reported'
    SCHEDULED = 'scheduled'
    ESTIMATED = 'estimated'
    SIMULATED = 'simulated'
    UNAVAILABLE = 'unavailable'


class RailwayDataProvider(ABC):
    """Base contract for fetching train schedules & metadata."""
    @abstractmethod
    def list_trains(self) -> list[dict[str, Any]]:
        raise NotImplementedError

    @abstractmethod
    def get_train(self, train_number: str) -> dict[str, Any] | None:
        raise NotImplementedError


class TrainStatusProvider(ABC):
    """Contract for live train running status."""
    @abstractmethod
    def get_live_status(self, train_number: str) -> dict[str, Any]:
        raise NotImplementedError


class PNRProvider(ABC):
    """Contract for authorized PNR status lookup."""
    @abstractmethod
    def get_pnr_status(self, pnr_number: str) -> dict[str, Any]:
        raise NotImplementedError


class StationDataProvider(ABC):
    """Contract for station intelligence metadata."""
    @abstractmethod
    def list_stations(self, query: str = '') -> list[dict[str, Any]]:
        raise NotImplementedError

    @abstractmethod
    def get_station(self, code: str) -> dict[str, Any] | None:
        raise NotImplementedError
