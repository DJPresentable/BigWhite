"""Human-readable unlock and mission hints for Silent Line (SLUS-20644) spoiler logs."""

from __future__ import annotations

from typing import Dict, Tuple


UNLOCK_3030_HINTS: Dict[int, str] = {
    31: "Arena: Defeat Rank A-1 (Ace)",
    32: "Arena: Defeat 2 opponents",
    33: "Arena: Defeat 6 opponents",
    34: "Arena: Defeat 13 opponents",
    35: "Arena: Defeat 20 opponents",
    36: "Arena: Defeat Rank E-8 (Little Bear)",
    38: "Arena: Defeat Rank E-21 (Nameless)",
    39: "EX Arena: Reach Rank 1",
    40: "EX Arena: Complete all matches",
    47: "Corporate: Clear 13 Mirage missions",
    48: "Corporate: Clear 10 Crest missions",
    49: "Corporate: Clear 7 Kisaragi missions",
    51: "Raven Rank: Reach Rank D",
    52: "Raven Rank: Reach Rank C",
    53: "Raven Rank: Reach Rank B",
    54: "Raven Rank: Reach Rank A",
    55: "Raven Rank: Reach Rank S",
    56: "Missions: Clear all regular missions",
    57: "Missions: S-Rank all missions",
    59: "Story: Clear Final Mission",
    60: "Leg Mastery: Clear 11 missions with Light Biped legs",
    61: "Leg Mastery: Clear 11 missions with Mid Biped legs",
    62: "Leg Mastery: Clear 11 missions with Heavy Biped legs",
    63: "Leg Mastery: Clear 11 missions with Reverse Joint legs",
    64: "Leg Mastery: Clear 11 missions with Quad legs",
    65: "Leg Mastery: Clear 11 missions with Tank legs",
    66: "Leg Mastery: Clear 11 missions with Hover legs",
}


HIDDEN_PART_HINTS: Dict[Tuple[int, int], str] = {
    (0, 14): "Secure Fortress NK-432 (Hidden Pickup)",
    (0, 15): "Secure Unexplored Region (Performance)",
    (1, 9): "Attack Unexplored Region Pt.2 (Performance)",
    (1, 11): "Destroy AI Prototype (Defeat 2 ACs)",
    (1, 12): "Accompany Air Transports (Performance)",
    (2, 26): "Escort Transport (Performance)",
    (2, 32): "Qualification Exam (Performance)",
    (2, 36): "Distract Security Team (Performance)",
    (2, 37): "Secure Fortress NK-432 (Performance)",
    (3, 38): "Archive Area Ambush (Performance)",
    (5, 12): "Takeover New Fortress (Hidden Pickup)",
    (8, 18): "Destroy Cargo Transport (Hidden Pickup)",
    (8, 22): "Eliminate Rioters (Hidden Pickup)",
    (8, 24): "Protect Power Plant (Performance)",
    (9, 22): "Defend Solar Power Plant (Hidden Pickup)",
    (9, 25): "Infiltrate New Fortress (Hidden Pickup)",
    (9, 27): "Defend Lawdas Factory (Hidden Pickup)",
    (10, 42): "Destroy AI Prototype (Defeat 3 ACs)",
    (10, 44): "Investigate Satellite (Performance)",
    (10, 46): "Defend Mirage HQ (Hidden Pickup)",
    (10, 47): "Secure Fortress NK-432 (Performance)",
    (10, 50): "Disable Satellite Cannon (Performance)",
    (10, 51): "Eliminate Bio Weapon (Performance)",
    (10, 55): "Destroy AI Prototype (Defeat 1 AC)",
    (10, 56): "Defend Solar Power Plant (Performance)",
    (10, 58): "Defend Lawdas Factory (Performance)",
    (10, 63): "Secure Unexplored Region (Hidden Pickup)",
    (10, 68): "Destroy Power Core Pt.2 (Performance)",
    (10, 72): "Defend Mirage HQ (Performance)",
    (10, 74): "Test New Technology (Performance)",
    (10, 75): "Repel Assault (Performance)",
    (10, 77): "Attack Unexplored Region (Performance)",
    (10, 80): "Hold Defense Line (Performance)",
    (11, 32): "Protect Part Transport (Performance)",
    (11, 35): "Defend New Fortress (Performance)",
    (11, 37): "Eliminate Rogue Engineer (Performance)",
    (11, 45): "Qualification Exam (Performance)",
    (11, 51): "Data Retrieval (Performance)",
    (11, 53): "Disperse Gathering (Performance)",
    (11, 58): "Secure Fortress NK-432 (Hidden Pickup)",
    (11, 59): "Protect Power Plant (Performance)",
    (11, 61): "Infiltrate New Fortress (Performance)",
    (11, 69): "Destroy AI Prototype (Performance)",
    (11, 72): "Takeover New Fortress (Performance)",
    (11, 77): "Protect Part Transport (Performance)",
    (11, 79): "Destroy Elite Unit (Performance)",
    (11, 81): "Power Plant Emergency (Performance)",
    (11, 85): "Defend Lawdas Factory (Performance)",
    (11, 86): "Hold Defense Line (Performance)",
    (11, 90): "Defend Vargas Airport (Performance)",
    (11, 95): "Eliminate Bio Weapon (Hidden Pickup)",
    (12, 13): "Eliminate Rioters (Performance)",
    (12, 16): "Defend New Fortress (Performance)",
    (12, 17): "Recapture Sector 513 (Performance)",
    (12, 20): "Protect Part Transport (Performance)",
    (12, 22): "Destroy Cargo Transport (Performance)",
    (12, 24): "Power Plant Emergency (Performance)",
    (12, 25): "Data Retrieval (Performance)",
    (12, 26): "Protect Part Transport (Hidden Pickup)",
    (12, 27): "Search Vilius Laboratory (Performance)",
    (12, 30): "Search Vilius Laboratory (Hidden Pickup)",
    (12, 32): "Defend Solar Power Plant (Performance)",
    (12, 35): "Investigate Satellite (Performance)",
    (12, 37): "Takeover New Fortress (Performance)",
    (12, 41): "Destroy AI Prototype (Hidden Pickup)",
    (13, 20): "Investigate Satellite (Performance)",
    (13, 21): "Power Plant Emergency (Hidden Pickup)",
}


def get_unlock_3030_hint(record_index: int) -> str:
    """Return human-readable unlock condition for an ID=3030 slot."""
    return UNLOCK_3030_HINTS.get(record_index, "Unknown unlock")


def get_hidden_part_hint(part_key: Tuple[int, int]) -> str:
    """Return human-readable mission/location hint for a vanilla hidden part."""
    return HIDDEN_PART_HINTS.get(part_key, "Unknown mission")
