from datetime import date
from typing import Protocol

from investor_update.models import ARRSnapshot, DealMovement, Hire, Win


class ARRConnector(Protocol):
    """Pulls revenue from billing/CRM (Stripe, HubSpot, Salesforce, etc.)."""

    def fetch(self, period_start: date, period_end: date) -> ARRSnapshot: ...


class DealConnector(Protocol):
    """Pulls deal movement from CRM (HubSpot, Salesforce, Attio, etc.)."""

    def fetch(self, period_start: date, period_end: date) -> DealMovement: ...


class HireConnector(Protocol):
    """Pulls new hires from HRIS (BambooHR, Rippling, Gusto, etc.)."""

    def fetch(self, period_start: date, period_end: date) -> list[Hire]: ...


class WinConnector(Protocol):
    """Pulls key wins from a #wins channel, manual notes, or similar."""

    def fetch(self, period_start: date, period_end: date) -> list[Win]: ...
