import i18n
import pygame
import pygame_gui
from pygame_gui.core import UIContainer

from scripts.cat.cats import Cat
from scripts.cat.enums import CatGroup
from scripts.clan_package.outside_groups import get_nearby_strays
from scripts.clan_package.settings import get_clan_setting, set_clan_setting
from scripts.events_module.text_adjust import shorten_text_to_fit
from scripts.game_structure import game
from scripts.game_structure.game.switches import (
    switch_get_value,
    switch_set_value,
    Switch,
)
from scripts.game_structure.screen_settings import MANAGER
from scripts.screens.Screens import Screens
from scripts.screens.enums import GameScreen
from scripts.ui.elements.image_button import UIImageButton
from scripts.ui.elements.sprite_button import UISpriteButton
from scripts.ui.elements.surface_image_button import UISurfaceImageButton
from scripts.ui.generate_box import get_box, BoxStyles
from scripts.ui.generate_button import get_button_dict, ButtonStyles
from scripts.ui.icon import Icon
from scripts.ui.scale import ui_scale, ui_scale_dimensions
from scripts.ui.theme import get_text_box_theme


class YourDenScreen(Screens):
    """
    LG: Your cat's den while they live outside the Clan. Like the leader's den, it holds one decision each moon, which
    happens at the next moonskip: either something about your cat's group, or something about a nearby stray.
    """

    def __init__(self, name=None):
        super().__init__(name)

        self.back_button = None
        self.help_button = None

        self.current_tab = "group"
        self.current_page = 1
        self.focus_cat = None

        self.screen_elements = {}

        self.focus_frame_container = None
        self.focus_frame_elements = {}
        self.focus_container = None
        self.focus_elements = {}
        self.focus_buttons = {}

        self.selection_container = None
        self.selection_elements = {}
        self.cat_list_container = None
        self.cat_buttons = {}

    def handle_event(self, event):
        if event.type != pygame_gui.UI_BUTTON_START_PRESS:
            return

        if event.ui_element == self.back_button:
            self.change_screen(game.last_screen_forupdate)
        elif event.ui_element == self.focus_frame_elements["group_tab"]:
            self.open_tab("group")
        elif event.ui_element == self.focus_frame_elements["recruit_tab"]:
            self.open_tab("recruit")
        elif event.ui_element == self.selection_elements["page_right"]:
            self.current_page += 1
            self.update_cat_list()
        elif event.ui_element == self.selection_elements["page_left"]:
            self.current_page -= 1
            self.update_cat_list()
        elif event.ui_element in self.cat_buttons.values():
            clicked_cat = event.ui_element.return_cat_object()
            if self.current_tab == "group":
                switch_set_value(Switch.cat, clicked_cat.ID)
                game.last_screen_forProfile = GameScreen.YOUR_DEN
                self.change_screen(GameScreen.PROFILE)
            else:
                self.focus_cat = clicked_cat
                self.update_recruit_focus()
        elif event.ui_element in self.focus_buttons.values():
            action = next(
                name
                for name, button in self.focus_buttons.items()
                if button == event.ui_element
            )
            self.choose_action(action)

    def screen_switches(self):
        super().screen_switches()

        # no menu header allowed
        self.hide_menu_buttons()

        self.back_button = UISurfaceImageButton(
            ui_scale(pygame.Rect((25, 25), (105, 30))),
            "buttons.back",
            get_button_dict(ButtonStyles.SQUOVAL, (105, 30)),
            object_id="@buttonstyles_squoval",
            manager=MANAGER,
        )
        self.help_button = UIImageButton(
            ui_scale(pygame.Rect((725, 25), (34, 34))),
            "",
            object_id="#help_button",
            manager=MANAGER,
            tool_tip_text="screens.your_den.help_tooltip",
        )

        your_cat = game.clan.your_cat
        group = game.clan.outside_groups.get(your_cat.status.group_ID)

        # YOUR CAT AND THEIR GROUP
        self.screen_elements["group_name"] = pygame_gui.elements.UITextBox(
            your_cat.status.get_group_heading_text(),
            ui_scale(pygame.Rect((40, 80), (440, -1))),
            object_id=get_text_box_theme("#text_box_34_horizcenter"),
            manager=MANAGER,
        )
        group_info = [
            i18n.t("screens.your_den.members", count=len(group.members) if group else 1)
        ]
        if group and group.moon_formed is not None:
            group_info.append(
                i18n.t(
                    "screens.your_den.formed",
                    count=max(game.clan.age - group.moon_formed, 0),
                )
            )
        leader = Cat.fetch_cat(group.leader) if group and group.leader else None
        if leader == your_cat:
            group_info.append(i18n.t("screens.your_den.led_by_you"))
        elif leader and not leader.dead:
            group_info.append(i18n.t("screens.your_den.led_by", name=leader.name))
        self.screen_elements["group_info"] = pygame_gui.elements.UITextBox(
            "  |  ".join(group_info),
            ui_scale(pygame.Rect((40, 120), (440, -1))),
            object_id=get_text_box_theme("#text_box_26_horizcenter"),
            manager=MANAGER,
        )
        self.screen_elements["your_cat_image"] = pygame_gui.elements.UIImage(
            ui_scale(pygame.Rect((185, 160), (150, 150))),
            pygame.transform.scale(your_cat.sprite, ui_scale_dimensions((150, 150))),
            manager=MANAGER,
        )
        self.screen_elements["notice_text"] = pygame_gui.elements.UITextBox(
            "screens.your_den.notice_default",
            ui_scale(pygame.Rect((40, 330), (440, -1))),
            object_id=get_text_box_theme("#text_box_30_horizcenter_spacing_95"),
            manager=MANAGER,
        )

        self.create_focus_frame()
        self.create_selection_box()

        # show whatever your cat already decided on this moon
        outsider_event = get_clan_setting("your_den_outsider_event")
        if outsider_event and Cat.fetch_cat(outsider_event["cat_ID"]):
            self.open_tab("recruit")
            self.focus_cat = Cat.fetch_cat(outsider_event["cat_ID"])
            self.update_recruit_focus()
        else:
            self.open_tab("group")

    def exit_screen(self):
        self.back_button.kill()
        self.help_button.kill()

        for ele in self.screen_elements.values():
            ele.kill()
        self.screen_elements = {}

        # killing containers kills all inner elements as well
        self.focus_frame_container.kill()
        self.selection_container.kill()
        self.focus_frame_elements = {}
        self.focus_elements = {}
        self.focus_buttons = {}
        self.selection_elements = {}
        self.cat_buttons = {}
        self.focus_cat = None

    def create_focus_frame(self):
        self.focus_frame_container = UIContainer(
            ui_scale(pygame.Rect((509, 61), (240, 454))),
            object_id="#focus_frame_container",
            starting_height=3,
            manager=MANAGER,
        )
        self.focus_frame_elements["frame"] = pygame_gui.elements.UIImage(
            ui_scale(pygame.Rect((0, 30), (240, 401))),
            pygame.image.load(
                "resources/images/lead_den_focus_frame.png"
            ).convert_alpha(),
            object_id="#lead_den_focus_frame",
            container=self.focus_frame_container,
            starting_height=1,
            manager=MANAGER,
        )
        tabs = (
            ("group_tab", "screens.your_den.group", (8, 0), 66),
            ("recruit_tab", "screens.your_den.recruit", (76, 0), 74),
            ("activities_tab", "screens.your_den.activities", (152, 0), 84),
        )
        for name, text, position, width in tabs:
            self.focus_frame_elements[name] = UISurfaceImageButton(
                ui_scale(pygame.Rect(position, (width, 34))),
                text,
                get_button_dict(ButtonStyles.HORIZONTAL_TAB, (width, 34)),
                object_id="@buttonstyles_horizontal_tab",
                container=self.focus_frame_container,
                starting_height=2,
                manager=MANAGER,
            )
        # outsider activities come later
        self.focus_frame_elements["activities_tab"].disable()
        self.focus_frame_elements["activities_tab"].set_tooltip(
            "screens.your_den.activities_tooltip"
        )

    def create_selection_box(self):
        self.selection_container = pygame_gui.elements.UIAutoResizingContainer(
            ui_scale(pygame.Rect((59, 495), (0, 0))),
            starting_height=1,
            manager=MANAGER,
        )
        self.selection_elements["page_left"] = UISurfaceImageButton(
            ui_scale(pygame.Rect((0, 70), (34, 34))),
            Icon.ARROW_LEFT,
            get_button_dict(ButtonStyles.ICON, (34, 34)),
            object_id="@buttonstyles_icon",
            container=self.selection_container,
            starting_height=1,
            manager=MANAGER,
        )
        self.selection_elements["page_right"] = UISurfaceImageButton(
            ui_scale(pygame.Rect((646, 70), (34, 34))),
            Icon.ARROW_RIGHT,
            get_button_dict(ButtonStyles.ICON, (34, 34)),
            object_id="@buttonstyles_icon",
            container=self.selection_container,
            starting_height=1,
            manager=MANAGER,
        )
        self.selection_elements["frame"] = pygame_gui.elements.UIImage(
            ui_scale(pygame.Rect((28, 0), (624, 174))),
            get_box(BoxStyles.ROUNDED_BOX, (624, 174)),
            container=self.selection_container,
            starting_height=2,
            manager=MANAGER,
        )
        self.selection_elements["empty_text"] = pygame_gui.elements.UITextBox(
            "",
            ui_scale(pygame.Rect((28, 70), (624, -1))),
            object_id=get_text_box_theme("#text_box_30_horizcenter"),
            container=self.selection_container,
            starting_height=3,
            manager=MANAGER,
            visible=False,
        )

    def open_tab(self, tab: str):
        self.current_tab = tab
        self.current_page = 1
        self.focus_cat = None

        if tab == "group":
            self.focus_frame_elements["group_tab"].disable()
            self.focus_frame_elements["recruit_tab"].enable()
            self.update_group_focus()
        else:
            self.focus_frame_elements["recruit_tab"].disable()
            self.focus_frame_elements["group_tab"].enable()
            self.update_recruit_focus()

        self.update_cat_list()
        self.update_notice()

    def _clear_focus(self):
        if self.focus_container:
            self.focus_container.kill()
        self.focus_elements = {}
        self.focus_buttons = {}
        self.focus_container = UIContainer(
            ui_scale(pygame.Rect((0, 30), (240, 401))),
            container=self.focus_frame_container,
            starting_height=2,
            manager=MANAGER,
        )

    def _add_focus_buttons(self, actions: list, top: int, kwargs: dict = None):
        for i, action in enumerate(actions):
            self.focus_buttons[action] = UISurfaceImageButton(
                ui_scale(pygame.Rect((30, top + i * 40), (180, 30))),
                f"screens.your_den.{action}",
                get_button_dict(ButtonStyles.SQUOVAL, (180, 30)),
                object_id="@buttonstyles_squoval",
                tool_tip_text=(
                    None if action == "cancel" else f"screens.your_den.{action}_tooltip"
                ),
                tool_tip_text_kwargs=kwargs,
                container=self.focus_container,
                starting_height=3,
                manager=MANAGER,
            )
            if game.clan.your_cat.age.is_baby():
                self.focus_buttons[action].disable()

    def update_group_focus(self):
        """
        Shows what your cat can do about their group
        """
        self._clear_focus()
        your_group_ID = game.clan.your_cat.status.group_ID
        rogues = game.clan.outside_groups[CatGroup.ROGUE_GROUP_ID]
        household = game.clan.outside_groups[CatGroup.HOUSEHOLD_ID]

        actions = []
        if your_group_ID != CatGroup.LONER_GROUP_ID:
            actions.append("leave")
        if your_group_ID == CatGroup.ROGUE_GROUP_ID:
            actions.append("disband")
        if your_group_ID != CatGroup.ROGUE_GROUP_ID and rogues.members:
            actions.append("join_rogue_group")
        if your_group_ID != CatGroup.HOUSEHOLD_ID and household.members:
            actions.append("join_household")
        # a daylight warrior picks where they spend their days
        if game.clan.your_cat.status.is_daylight_warrior(CatGroup.PLAYER_CLAN_ID):
            actions.append(
                "stay_home" if get_clan_setting("daylight_at_camp") else "go_to_camp"
            )
        if self.has_decision():
            actions.append("cancel")

        self._add_focus_buttons(actions, top=60)

    def update_recruit_focus(self):
        """
        Shows the stray your cat is thinking about, and what they could do about them
        """
        self._clear_focus()
        if not self.focus_cat:
            if self.has_decision():
                self._add_focus_buttons(["cancel"], top=60)
            return

        self.focus_elements["cat_sprite"] = pygame_gui.elements.UIImage(
            ui_scale(pygame.Rect((70, 30), (100, 100))),
            pygame.transform.scale(
                self.focus_cat.sprite, ui_scale_dimensions((100, 100))
            ),
            container=self.focus_container,
            starting_height=3,
            manager=MANAGER,
        )
        self.focus_elements["cat_name"] = pygame_gui.elements.UILabel(
            ui_scale(pygame.Rect((10, 135), (220, -1))),
            text=shorten_text_to_fit(str(self.focus_cat.name), 220, 15),
            object_id="#text_box_30_horizcenter",
            container=self.focus_container,
            manager=MANAGER,
        )
        self.focus_elements["cat_status"] = pygame_gui.elements.UILabel(
            ui_scale(pygame.Rect((10, 165), (220, -1))),
            text=f"general.{self.focus_cat.status.rank}",
            object_id="#text_box_22_horizcenter",
            container=self.focus_container,
            manager=MANAGER,
            text_kwargs={"count": 1},
        )
        self.focus_elements["cat_trait"] = pygame_gui.elements.UILabel(
            ui_scale(pygame.Rect((10, 185), (220, -1))),
            text=f"cat.personality.{self.focus_cat.personality.trait}",
            object_id="#text_box_22_horizcenter",
            container=self.focus_container,
            manager=MANAGER,
        )

        actions = ["hunt", "drive", "invite"]
        if self.has_decision():
            actions.append("cancel")
        self._add_focus_buttons(actions, top=220, kwargs={"r_c": self.focus_cat})

        # not allowed to do things to newborns
        if self.focus_cat.age.is_baby():
            for action in ("hunt", "drive", "invite"):
                self.focus_buttons[action].disable()

    def update_cat_list(self):
        """
        Shows your cat's group-mates on the group tab, or nearby strays on the recruit tab
        """
        for button in self.cat_buttons.values():
            button.kill()
        self.cat_buttons = {}
        if self.cat_list_container:
            self.cat_list_container.kill()

        empty_text = ""
        if self.current_tab == "group":
            group = game.clan.outside_groups.get(game.clan.your_cat.status.group_ID)
            cats = [c for c in group.members if c != game.clan.your_cat] if group else []
        elif game.clan.your_cat.status.group_ID == CatGroup.HOUSEHOLD_ID:
            cats = []
            empty_text = "screens.your_den.no_recruiting_household"
        else:
            cats = get_nearby_strays()
            empty_text = "screens.your_den.no_strays"

        if not cats and empty_text:
            self.selection_elements["empty_text"].set_text(empty_text)
            self.selection_elements["empty_text"].show()
        else:
            self.selection_elements["empty_text"].hide()

        cat_chunks = self.get_list_chunks(cats, 20)
        self.current_page = max(1, min(self.current_page, len(cat_chunks)))
        if self.current_page < len(cat_chunks):
            self.selection_elements["page_right"].enable()
        else:
            self.selection_elements["page_right"].disable()
        if self.current_page > 1:
            self.selection_elements["page_left"].enable()
        else:
            self.selection_elements["page_left"].disable()

        self.cat_list_container = pygame_gui.elements.UIAutoResizingContainer(
            ui_scale(pygame.Rect((40, 27), (0, 0))),
            container=self.selection_container,
            starting_height=3,
            manager=MANAGER,
        )
        display_cats = cat_chunks[self.current_page - 1] if cat_chunks else []
        for i, cat in enumerate(display_cats):
            self.cat_buttons[f"sprite{i}"] = UISpriteButton(
                ui_scale(pygame.Rect((5 + (i % 10) * 60, (i // 10) * 60), (50, 50))),
                cat.sprite,
                cat_object=cat,
                container=self.cat_list_container,
                tool_tip_text=str(cat.name),
                starting_height=2,
                manager=MANAGER,
            )

    # DECISIONS
    @staticmethod
    def has_decision() -> bool:
        return bool(
            switch_get_value(Switch.change_group)
            or get_clan_setting("your_den_disband")
            or get_clan_setting("your_den_outsider_event")
        )

    @staticmethod
    def clear_decision():
        switch_set_value(Switch.change_group, None)
        set_clan_setting("your_den_disband", False)
        set_clan_setting("your_den_outsider_event", {})

    def choose_action(self, action: str):
        """
        Stores your cat's decision for this moon, replacing any decision they'd already made
        """
        # where a daylight warrior spends their days isn't a decision for the moon, it just changes
        if action in ("go_to_camp", "stay_home"):
            set_clan_setting("daylight_at_camp", action == "go_to_camp")
            self.update_group_focus()
            return

        self.clear_decision()
        if action == "leave":
            switch_set_value(Switch.change_group, CatGroup.LONER_GROUP_ID)
        elif action == "disband":
            set_clan_setting("your_den_disband", True)
        elif action == "join_rogue_group":
            switch_set_value(Switch.change_group, CatGroup.ROGUE_GROUP_ID)
        elif action == "join_household":
            switch_set_value(Switch.change_group, CatGroup.HOUSEHOLD_ID)
        elif action in ("hunt", "drive", "invite"):
            set_clan_setting(
                "your_den_outsider_event",
                {"cat_ID": self.focus_cat.ID, "interaction_type": action},
            )

        if self.current_tab == "group":
            self.update_group_focus()
        else:
            self.update_recruit_focus()
        self.update_notice()

    def update_notice(self):
        """
        Updates the text saying what your cat plans to do this moon
        """
        notice = "screens.your_den.notice_default"
        kwargs = {}
        new_group_ID = switch_get_value(Switch.change_group)
        outsider_event = get_clan_setting("your_den_outsider_event")
        if new_group_ID == CatGroup.LONER_GROUP_ID:
            notice = "screens.your_den.notice_leave"
        elif new_group_ID == CatGroup.ROGUE_GROUP_ID:
            notice = "screens.your_den.notice_join_rogue_group"
        elif new_group_ID == CatGroup.HOUSEHOLD_ID:
            notice = "screens.your_den.notice_join_household"
        elif get_clan_setting("your_den_disband"):
            notice = "screens.your_den.notice_disband"
        elif outsider_event and Cat.fetch_cat(outsider_event["cat_ID"]):
            notice = f"screens.your_den.notice_{outsider_event['interaction_type']}"
            kwargs = {"r_c": Cat.fetch_cat(outsider_event["cat_ID"])}

        self.screen_elements["notice_text"].set_text(notice, text_kwargs=kwargs)
