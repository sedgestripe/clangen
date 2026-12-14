from __future__ import annotations

from enum import auto

from strenum import StrEnum
from enum import Enum, auto

from scripts.game_structure import constants


class CatAge(StrEnum):
    NEWBORN = "newborn"
    KITTEN = "kitten"
    ADOLESCENT = "adolescent"
    YOUNG_ADULT = "young adult"
    ADULT = "adult"
    SENIOR_ADULT = "senior adult"
    SENIOR = "senior"

    def is_baby(self):
        return self in (CatAge.KITTEN, CatAge.NEWBORN)

    def can_have_mate(self):
        return self not in (CatAge.KITTEN, CatAge.NEWBORN, CatAge.ADOLESCENT)

    @staticmethod
    def get_from_moons(moons):
        lookup = {
            CatAge.NEWBORN: constants.CONFIG["cat_ages"]["newborn"],
            CatAge.KITTEN: constants.CONFIG["cat_ages"]["kitten"],
            CatAge.ADOLESCENT: constants.CONFIG["cat_ages"]["adolescent"],
            CatAge.YOUNG_ADULT: constants.CONFIG["cat_ages"]["young adult"],
            CatAge.ADULT: constants.CONFIG["cat_ages"]["adult"],
            CatAge.SENIOR_ADULT: constants.CONFIG["cat_ages"]["senior adult"],
            CatAge.SENIOR: constants.CONFIG["cat_ages"]["senior"],
        }
        if moons > lookup[CatAge.SENIOR][1]:
            return CatAge.SENIOR

        return next(
            (
                key
                for key, (min_age, max_age) in lookup.items()
                if min_age <= moons <= max_age
            ),
            None,
        )


class CatSocial(StrEnum):
    CLANCAT = "clancat"
    ROGUE = "rogue"
    LONER = "loner"
    KITTYPET = "kittypet"


class CatRank(StrEnum):
    # clan ranks
    NEWBORN = "newborn"
    KITTEN = "kitten"
    APPRENTICE = "apprentice"
    MEDICINE_APPRENTICE = "medicine cat apprentice"
    MEDIATOR_APPRENTICE = "mediator apprentice"
    QUEENS_APPRENTICE = "queen's apprentice"
    WARRIOR = "warrior"
    QUEEN = "queen"
    MEDICINE_CAT = "medicine cat"
    MEDIATOR = "mediator"
    DEPUTY = "deputy"
    LEADER = "leader"
    ELDER = "elder"

    # outsider ranks
    LONER = "loner"
    ROGUE = "rogue"
    KITTYPET = "kittypet"

    def is_baby(self) -> bool:
        return self in (self.NEWBORN, self.KITTEN)

    def is_any_medicine_rank(self) -> bool:
        return self in (self.MEDICINE_CAT, self.MEDICINE_APPRENTICE)

    def is_any_mediator_rank(self) -> bool:
        return self in (self.MEDIATOR, self.MEDIATOR_APPRENTICE)

    def is_any_queen_rank(self) -> bool:
        return self in (self.QUEEN, self.QUEENS_APPRENTICE)

    def is_any_apprentice_rank(self) -> bool:
        return self in (
            self.APPRENTICE,
            self.MEDIATOR_APPRENTICE,
            self.MEDICINE_APPRENTICE,
            self.QUEENS_APPRENTICE,
        )

    def is_any_adult_warrior_like_rank(self) -> bool:
        return self in (self.WARRIOR, self.DEPUTY, self.LEADER)

    def is_allowed_to_patrol(self, cat) -> bool:
        # newborn is not included in this because the constants.CONFIG["fun"] needs extra checks
        if cat.status.alive_in_your_cat_group:
            if cat.status.group.is_any_clan_group():
                if self.is_any_clancat_rank() and self not in (
                    self.ELDER,
                    self.KITTEN,
                    self.NEWBORN,
                    self.MEDIATOR,
                    self.MEDIATOR_APPRENTICE,
                    self.QUEEN,
                    self.QUEENS_APPRENTICE,
                ):
                    return True
            else:
                if cat.moons >= 6:
                    return True

        return False

    def is_active_clan_rank(self):
        if self.is_any_clancat_rank() and self not in (
            self.ELDER,
            self.KITTEN,
            self.NEWBORN,
        ):
            return True
        return False

    def is_any_clancat_rank(self) -> bool:
        return self not in (self.ROGUE, self.LONER, self.KITTYPET)

    @staticmethod
    def get_num_of_clan_ranks() -> int:
        return len([enum for enum in CatRank if enum.is_any_clancat_rank()])


class CatStanding(StrEnum):
    MEMBER = "member"
    LEFT = "left"
    LOST = "lost"
    EXILED = "exiled"
    KNOWN = "known"
    UNKNOWN = "unknown"

    # LG
    SHUNNED = "shunned"
    DAYLIGHT = "daylight"


class CatGroup(StrEnum):
    PLAYER_CLAN = "player_clan"
    OTHER_CLAN = "other_clan"

    DARK_FOREST = "dark_forest"
    STARCLAN = "starclan"
    UNKNOWN_RESIDENCE = "unknown_residence"

    NONE = ""

    PLAYER_CLAN_ID = "1"
    STARCLAN_ID = "2"
    UNKNOWN_RESIDENCE_ID = "3"
    DARK_FOREST_ID = "4"

    # LG
    ROGUE_GROUP = "rogue_group"
    LONER_GROUP = "loner_group"
    HOUSEHOLD = "household"

    ROGUE_GROUP_ID = "5"
    LONER_GROUP_ID = "6"
    HOUSEHOLD_ID = "7"

    def is_afterlife(self) -> bool:
        return self in (self.DARK_FOREST, self.STARCLAN, self.UNKNOWN_RESIDENCE)

    def is_any_clan_group(self) -> bool:
        return self in (
            self.PLAYER_CLAN,
            self.OTHER_CLAN,
        )

    # LG
    def is_any_outsider_group(self) -> bool:
        return self in (
            self.ROGUE_GROUP,
            self.LONER_GROUP,
            self.HOUSEHOLD,
        )

    def get_all_outside_groups_IDs(self):
        """
        Returns a list of groups that the specified cat is NOT a part of.
        Called from a cat's group object
        """
        return_groups = []
        all_groups = {
            CatGroup.PLAYER_CLAN: CatGroup.PLAYER_CLAN_ID,
            CatGroup.ROGUE_GROUP: CatGroup.ROGUE_GROUP_ID,
            CatGroup.LONER_GROUP: CatGroup.LONER_GROUP_ID,
            CatGroup.HOUSEHOLD: CatGroup.HOUSEHOLD_ID,
            CatGroup.NONE: None,
        }
        for i in all_groups:
            if i == self:
                continue
            else:
                return_groups.append(all_groups[i])
        return return_groups

    def is_ID(self) -> bool:
        return self in (
            self.PLAYER_CLAN_ID,
            self.STARCLAN_ID,
            self.UNKNOWN_RESIDENCE_ID,
            self.DARK_FOREST_ID,
        )


# LG: the outsider group each social category lives in
OUTSIDER_GROUP_IDS = {
    CatSocial.ROGUE: CatGroup.ROGUE_GROUP_ID,
    CatSocial.LONER: CatGroup.LONER_GROUP_ID,
    CatSocial.KITTYPET: CatGroup.HOUSEHOLD_ID,
}


class CatCompatibility(Enum):
    NEGATIVE = auto()
    POSITIVE = auto()
    NEUTRAL = auto()


class CatThought(StrEnum):
    IS_GUIDE = "is_guide"
    WHILE_DEAD = "while_dead"
    WHILE_ALIVE = "while_alive"
    ON_DEATH = "on_death"
    ON_GRIEF_TOWARD_BODY = "on_grief_toward_body"
    ON_GRIEF_NO_BODY = "on_grief_no_body"
    ON_BIRTH = "on_birth"
    ON_MEETING = "on_meeting"
    ON_JOIN = "on_join"
    ON_EXILE = "on_exile"
    ON_LOST = "on_lost"
    ON_AFTERLIFE_CHANGE = "on_afterlife_change"
    ON_RANK_CHANGE = "on_rank_change"

    # LG
    IS_DF_GUIDE = "is_df_guide"
