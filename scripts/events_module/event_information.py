from typing import Literal, TYPE_CHECKING

if TYPE_CHECKING:
    from scripts.cat.cats import Cat


class EventInformation:
    """A class to hold info regarding a single event"""

    def __init__(
        self,
        text: str,
        types: list[
            Literal[
                "relation", "ceremony", "birth_death", "health", "other_clans", "misc"
            ]
        ] = None,
        cats_involved: list | tuple = None,
        cat_dict: dict = None,
        group_ID: str = None,
    ):
        """
        :param text: The event text.
        :param types: Which types of event, in a list. Current options are:
                "relation", "ceremony", "birth_death", "health", "other_clans", "misc"
        :param cats_involved: list or tuples of the IDs of cats involved in the event
        :param cat_dict: dict suitable for event_text_adjust containing the cat's text abbreviation as the key and the
        cat object as the value
        :param group_ID: LG: the ID of the group this event happened in. If not given, it's the main cat's group
        """

        self.text = text

        if isinstance(types, str):
            self.types = [types]
        elif types:
            self.types = list(types)
        else:
            self.types = []

        self.cat_dict = cat_dict if cat_dict else {}

        if isinstance(cats_involved, str):
            self.cats_involved = []
            self.cats_involved.append(cats_involved)
        elif isinstance(cats_involved, list) or isinstance(cats_involved, tuple):
            self.cats_involved = list(cats_involved)
        else:
            self.cats_involved = []

        # if cats involved wasn't specified but cats dict was, use that as cats involved
        if self.cat_dict and self.cats_involved == []:
            self.cats_involved = [cat.ID for cat in self.cat_dict.values()]

        # LG
        self.group_ID = group_ID if group_ID else self._find_main_cat_group_ID()

    def _find_main_cat_group_ID(self):
        """
        LG: Finds the group the main cat lives in, or last lived in if they've died. The main cat is m_c if there is
        one, otherwise the first involved cat.
        """
        main_cat = self.cat_dict.get("m_c")
        if not main_cat and self.cats_involved:
            from scripts.cat.cats import Cat

            main_cat = Cat.fetch_cat(self.cats_involved[0])
        if not main_cat:
            return None
        return get_event_group_ID(main_cat)

    def to_dict(self):
        """
        Convert EventInformation to dictionary.
        """
        cat_dict = self.cat_dict.copy() if self.cat_dict else {}
        if self.cat_dict:
            for abbr, kitty in self.cat_dict.items():
                cat_dict[abbr] = kitty.ID

        return {
            "text": self.text,
            "types": self.types,
            "cats_involved": self.cats_involved,
            "cat_dict": cat_dict,
            "group_ID": self.group_ID,
        }

    @staticmethod
    def from_dict(info_dict: dict, cat_class: "Cat"):
        """
        Return new EventInformation object based on dict.
        """

        if "text" not in info_dict:
            return None

        cat_dict = info_dict.get("cat_dict", {})
        if cat_dict:
            for abbr, kitty in cat_dict.copy().items():
                kitty_exists = cat_class.fetch_cat(kitty)
                if kitty_exists:
                    cat_dict[abbr] = kitty_exists
                else:
                    del cat_dict[abbr]

        return EventInformation(
            text=info_dict["text"],
            types=info_dict.get("types", None),
            cats_involved=info_dict.get("cats_involved", None),
            cat_dict=cat_dict,
            group_ID=info_dict.get("group_ID", None),
        )

    def __eq__(self, obj):
        return self.text == obj.text


def get_event_group_ID(cat: "Cat"):
    """
    LG: Returns the ID of the group a cat's events belong to. Dead cats use the last group they lived in.
    """
    if cat.dead:
        return cat.status.get_last_living_group()
    return cat.status.group_ID
