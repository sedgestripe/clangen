from typing import Optional

from scripts.cat.enums import CatGroup, CatSocial
from scripts.clan_package.settings import get_clan_setting
from scripts.config import get_config
from scripts.game_structure import game

OUTSIDE_GROUP_IDS = (
    CatGroup.ROGUE_GROUP_ID,
    CatGroup.LONER_GROUP_ID,
    CatGroup.HOUSEHOLD_ID,
)

# start out neutral
DEFAULT_RELATION = 15

YOUR_CAT_GOALS = (
    "find_clan",
    "join_other_clan",
    "become_rogue",
    "stay_loner",
    "wander",
)


def get_nearby_strays() -> list:
    from scripts.cat.cats import Cat

    return [
        c
        for c in Cat.all_cats_list
        if not c.dead
        and not c.faded
        and c != game.clan.your_cat
        and not c.status.group
        and c.status.is_outsider
        and c.status.is_near(CatGroup.PLAYER_CLAN_ID)
    ]


def is_your_cat_at_camp() -> bool:
    """
    Returns True if your cat is a daylight warrior
    """
    your_cat = game.clan.your_cat if game.clan else None
    return bool(
        your_cat
        and not your_cat.dead
        and your_cat.status.is_daylight_warrior(CatGroup.PLAYER_CLAN_ID)
        and get_clan_setting("daylight_at_camp")
    )


def lives_with_your_cat_outside(cat) -> bool:
    """
    Returns True if the given cat lives with your cat
    """
    your_cat = game.clan.your_cat if game.clan else None
    return bool(
        cat
        and your_cat
        and not your_cat.dead
        and your_cat.status.is_outsider
        and cat.status.lives_with(your_cat.status)
    )


class OutsideGroup:

    def __init__(
        self,
        group_ID: str,
        name: Optional[str] = None,
        leader: Optional[str] = None,
        bg: str = "camp1",
        moon_formed: Optional[int] = None,
        relations: dict = None,
    ):
        self.group_ID = group_ID
        self.name = name
        self.leader = leader
        self.bg = bg if bg else "camp1"
        self.moon_formed = moon_formed
        self.relations = relations if relations else {}

    @property
    def members(self) -> list:
        """
        Returns the living cats in this group
        """
        from scripts.cat.cats import Cat

        return [
            c
            for c in Cat.all_cats_list
            if not c.dead and c.status.group_ID == self.group_ID
        ]

    def get_relation(self, clan_ID: str) -> int:
        """
        Returns the group's relation with the given Clan
        """
        return self.relations.get(clan_ID, DEFAULT_RELATION)

    def change_relation(self, clan_ID: str, amount: int):
        """
        Changes the group's relation with the given Clan
        """
        cap = get_config("reputation.other_clans.relation_cap")
        self.relations[clan_ID] = max(0, min(cap, self.get_relation(clan_ID) + amount))

    def start(self, leader=None):
        """
        Marks the group as newly formed on this moon
        """
        self.name = None
        self.leader = leader.ID if leader else None
        self.moon_formed = game.clan.age if game.clan else 0
        self.relations = {}

    # TODO: maybe should
    def disband(self):
        """
        Moves every member out of the group and clears the record
        """
        for cat in self.members:
            if cat.status.is_your_cat():
                cat.status.leave_group(CatSocial.LONER)
            else:
                cat.status.leave_group(cat.status.social)

        self.name = None
        self.leader = None
        self.moon_formed = None
        self.relations = {}

    def save_info(self) -> dict:
        return {
            "name": self.name,
            "leader": self.leader,
            "bg": self.bg,
            "moon_formed": self.moon_formed,
            "relations": self.relations,
        }

    @staticmethod
    def from_dict(group_ID: str, info: dict) -> "OutsideGroup":
        return OutsideGroup(
            group_ID,
            name=info.get("name"),
            leader=info.get("leader"),
            bg=info.get("bg"),
            moon_formed=info.get("moon_formed"),
            relations=info.get("relations"),
        )
