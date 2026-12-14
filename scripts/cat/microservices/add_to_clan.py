from typing import List

from scripts.cat.cats import Cat
from scripts.cat.enums import CatGroup, CatSocial, CatRank
from scripts.cat.skills import SOCIAL_HIDDEN_SKILLS
from scripts.game_structure import game


def add_to_clan(cat):
    """Makes an "outside cat" a Clan cat. Returns a list of IDs for any additional cats that
    are coming with them.
    """
    if cat.status.alive_in_player_clan:
        # already in clan
        return

    # LG: the MC keeps their original beginning if they're returning to the Clan
    returning_your_cat = (
        game.clan
        and game.clan.your_cat
        and cat.ID == game.clan.your_cat.ID
        and CatGroup.PLAYER_CLAN_ID in cat.status.all_groups
    )
    if not cat.status.is_exiled(CatGroup.PLAYER_CLAN_ID) and not returning_your_cat:
        cat.history.add_beginning()

    cat.status.add_to_group(new_group_ID=CatGroup.PLAYER_CLAN_ID, age=cat.age)

    if game.clan:
        game.clan.add_cat(cat)


def add_dependents_to_clan(cat: "Cat") -> List[str]:
    """
    :param cat: the cat whose dependents are being added to the clan
    :return ids: list of IDs of additional dependents that are coming with this one
    """
    # check if there are kits under 12 moons with this cat and also add them to the clan
    children = cat.get_children()
    ids = []
    for child_id in children:
        child = Cat.all_cats[child_id]
        if (
            not child.dead
            and not child.status.is_exiled(CatGroup.PLAYER_CLAN_ID)
            and child.moons < 12
            and not child.status.alive_in_player_clan
        ):
            child.history.add_beginning()
            child.status.add_to_group(
                new_group_ID=CatGroup.PLAYER_CLAN_ID, age=child.age
            )
            if game.clan:
                game.clan.add_cat(child)
            ids.append(child_id)

    return ids


def move_to_group(cat: "Cat", new_group_ID: str):
    """
    LG: Moves a cat into the given group
    """
    outsider_socials = {
        CatGroup.ROGUE_GROUP_ID: CatSocial.ROGUE,
        CatGroup.LONER_GROUP_ID: CatSocial.LONER,
        CatGroup.HOUSEHOLD_ID: CatSocial.KITTYPET,
    }
    if new_group_ID in outsider_socials:
        cat.leave_clan(outsider_socials[new_group_ID], new_group_ID, cat_age=cat.age)
        if cat.skills and not cat.skills.hidden:
            cat.skills.hidden = SOCIAL_HIDDEN_SKILLS[outsider_socials[new_group_ID]]
    elif new_group_ID == CatGroup.PLAYER_CLAN_ID:
        add_to_clan(cat)
        add_dependents_to_clan(cat)
    else:
        # TODO: populate clan?
        cat.status.add_to_group(str(new_group_ID))


def get_your_cat_dependents() -> List["Cat"]:
    """
    LG: Returns the cats who go wherever your cat goes
    """
    your_cat = game.clan.your_cat
    dependents = []
    for cat_ID in list(your_cat.mate) + list(your_cat.get_children()):
        cat = Cat.fetch_cat(cat_ID)
        if (
            not cat
            or cat in dependents
            or not cat.status.lives_with(your_cat.status)
            or cat.status.rank in (CatRank.LEADER, CatRank.DEPUTY)
        ):
            continue
        if cat_ID in your_cat.mate or cat.moons < 12:
            dependents.append(cat)
    return dependents


def move_your_cat_to_group(new_group_ID: str):
    """
    LG: Moves your cat into a new group
    """ 

    your_cat = game.clan.your_cat
    dependents = get_your_cat_dependents()

    group = game.clan.outside_groups.get(new_group_ID)
    if group:
        if (
            new_group_ID == CatGroup.HOUSEHOLD_ID
            and new_group_ID not in your_cat.status.all_groups
        ):
            group.disband()
        if not group.members:
            group.start(
                leader=your_cat if new_group_ID == CatGroup.ROGUE_GROUP_ID else None
            )

    move_to_group(your_cat, new_group_ID)
    for cat in dependents:
        move_to_group(cat, new_group_ID)


def join_your_cat_group(cat: "Cat"):
    """
    LG: Takes a cat into your cat's group
    """
    your_cat = game.clan.your_cat
    if your_cat.status.group_ID == CatGroup.LONER_GROUP_ID:
        move_your_cat_to_group(CatGroup.ROGUE_GROUP_ID)
    move_to_group(cat, your_cat.status.group_ID)


def disband_your_cat_group():
    """
    LG: Breaks up your cat's group
    """
    your_cat = game.clan.your_cat
    group = game.clan.outside_groups.get(your_cat.status.group_ID)
    if not group:
        return

    loners = game.clan.outside_groups[CatGroup.LONER_GROUP_ID]
    if not loners.members:
        loners.start()

    for cat in get_your_cat_dependents():
        move_to_group(cat, CatGroup.LONER_GROUP_ID)
    group.disband()
