"""Clean Scratch 3.0 block graph builder ensuring valid parent/next/shadow wiring."""

from typing import Any, Dict, List, Optional, Tuple


class BlockBuilder:
    """Constructs a Scratch 3.0 target `blocks` dictionary with guaranteed structural integrity."""

    def __init__(self, prefix: str = "b"):
        self.prefix = prefix
        self._counter = 0
        self.blocks: Dict[str, Dict[str, Any]] = {}

    def _new_id(self) -> str:
        self._counter += 1
        return f"{self.prefix}_{self._counter}"

    def _add(
        self,
        opcode: str,
        inputs: Optional[Dict[str, Any]] = None,
        fields: Optional[Dict[str, Any]] = None,
        shadow: bool = False,
        top_level: bool = False,
        x: Optional[int] = None,
        y: Optional[int] = None,
        mutation: Optional[Dict[str, Any]] = None,
    ) -> str:
        bid = self._new_id()
        blk: Dict[str, Any] = {
            "opcode": opcode,
            "next": None,
            "parent": None,
            "inputs": inputs or {},
            "fields": fields or {},
            "shadow": shadow,
            "topLevel": top_level,
        }
        if top_level:
            blk["x"] = x if x is not None else 40
            blk["y"] = y if y is not None else 40
        if mutation is not None:
            blk["mutation"] = mutation
        self.blocks[bid] = blk
        return bid

    def _attach_child(self, parent_id: str, child_id: str) -> None:
        self.blocks[child_id]["parent"] = parent_id

    def chain(self, block_ids: List[str], parent_id: Optional[str] = None) -> Optional[str]:
        """Link a list of statement block IDs sequentially. Returns first block ID."""
        clean = [b for b in block_ids if b is not None]
        if not clean:
            return None
        for idx, bid in enumerate(clean):
            if idx == 0:
                self.blocks[bid]["parent"] = parent_id
            else:
                prev_id = clean[idx - 1]
                self.blocks[prev_id]["next"] = bid
                self.blocks[bid]["parent"] = prev_id
        self.blocks[clean[-1]]["next"] = None
        return clean[0]

    def attach_script(self, hat_id: str, body: List[str]) -> str:
        """Attach statement list `body` right beneath a hat block."""
        first = self.chain(body, parent_id=hat_id)
        self.blocks[hat_id]["next"] = first
        return hat_id

    # --- Hat blocks ---

    def when_flag_clicked(self, x: int = 40, y: int = 40) -> str:
        return self._add("event_whenflagclicked", top_level=True, x=x, y=y)

    def when_broadcast_received(
        self, broadcast_name: str, broadcast_id: str, x: int = 40, y: int = 40
    ) -> str:
        return self._add(
            "event_whenbroadcastreceived",
            fields={"BROADCAST_OPTION": [broadcast_name, broadcast_id]},
            top_level=True,
            x=x,
            y=y,
        )

    def when_key_pressed(self, key_name: str, x: int = 40, y: int = 40) -> str:
        return self._add(
            "event_whenkeypressed",
            fields={"KEY_OPTION": [key_name, None]},
            top_level=True,
            x=x,
            y=y,
        )

    # --- Motion ---

    def go_to_xy(self, x: float, y: float) -> str:
        return self._add(
            "motion_gotoxy",
            inputs={
                "X": [1, [4, str(x)]],
                "Y": [1, [4, str(y)]],
            },
        )

    def change_x_by(self, dx: float) -> str:
        return self._add("motion_changexby", inputs={"DX": [1, [4, str(dx)]]})

    def change_y_by(self, dy: float) -> str:
        return self._add("motion_changeyby", inputs={"DY": [1, [4, str(dy)]]})

    def point_in_direction(self, deg: float) -> str:
        return self._add("motion_pointindirection", inputs={"DIRECTION": [1, [8, str(deg)]]})

    def set_rotation_style(self, style: str = "left-right") -> str:
        return self._add("motion_setrotationstyle", fields={"STYLE": [style, None]})

    # --- Looks ---

    def show(self) -> str:
        return self._add("looks_show")

    def hide(self) -> str:
        return self._add("looks_hide")

    def next_costume(self) -> str:
        return self._add("looks_nextcostume")

    def set_size_to(self, pct: float) -> str:
        return self._add("looks_setsizeto", inputs={"SIZE": [1, [4, str(pct)]]})

    def go_to_front(self) -> str:
        return self._add("looks_gotofrontback", fields={"FRONT_BACK": ["front", None]})

    def switch_backdrop_to(self, backdrop_name: str) -> str:
        menu_id = self._add(
            "looks_backdrops",
            fields={"BACKDROP": [backdrop_name, None]},
            shadow=True,
        )
        bid = self._add("looks_switchbackdropto", inputs={"BACKDROP": [1, menu_id]})
        self._attach_child(bid, menu_id)
        return bid

    def say_for_secs(self, message: Any, secs: float) -> str:
        """`message` can be a str literal, var tuple, or reporter block tuple."""
        bid = self._add(
            "looks_sayforsecs",
            inputs={"SECS": [1, [4, str(secs)]]},
        )
        self.blocks[bid]["inputs"]["MESSAGE"] = self._value_input(message, bid)
        return bid

    def say(self, message: Any) -> str:
        bid = self._add("looks_say")
        self.blocks[bid]["inputs"]["MESSAGE"] = self._value_input(message, bid)
        return bid

    # --- Sound ---

    def play_sound(self, sound_name: str) -> str:
        menu_id = self._add(
            "sound_sounds_menu",
            fields={"SOUND_MENU": [sound_name, None]},
            shadow=True,
        )
        bid = self._add("sound_play", inputs={"SOUND_MENU": [1, menu_id]})
        self._attach_child(bid, menu_id)
        return bid

    # --- Events ---

    def broadcast(self, broadcast_name: str, broadcast_id: str) -> str:
        return self._add(
            "event_broadcast",
            inputs={"BROADCAST_INPUT": [1, [11, broadcast_name, broadcast_id]]},
        )

    def broadcast_and_wait(self, broadcast_name: str, broadcast_id: str) -> str:
        return self._add(
            "event_broadcastandwait",
            inputs={"BROADCAST_INPUT": [1, [11, broadcast_name, broadcast_id]]},
        )

    # --- Control ---

    def wait(self, secs: float) -> str:
        return self._add("control_wait", inputs={"DURATION": [1, [5, str(secs)]]})

    def forever(self, body: List[str]) -> str:
        bid = self._add("control_forever")
        first = self.chain(body, parent_id=bid)
        if first is not None:
            self.blocks[bid]["inputs"]["SUBSTACK"] = [2, first]
        return bid

    def if_block(self, condition_id: str, body: List[str]) -> str:
        bid = self._add("control_if", inputs={"CONDITION": [2, condition_id]})
        self._attach_child(bid, condition_id)
        first = self.chain(body, parent_id=bid)
        if first is not None:
            self.blocks[bid]["inputs"]["SUBSTACK"] = [2, first]
        return bid

    def if_else_block(
        self, condition_id: str, if_body: List[str], else_body: List[str]
    ) -> str:
        bid = self._add("control_if_else", inputs={"CONDITION": [2, condition_id]})
        self._attach_child(bid, condition_id)
        first_if = self.chain(if_body, parent_id=bid)
        if first_if is not None:
            self.blocks[bid]["inputs"]["SUBSTACK"] = [2, first_if]
        first_else = self.chain(else_body, parent_id=bid)
        if first_else is not None:
            self.blocks[bid]["inputs"]["SUBSTACK2"] = [2, first_else]
        return bid

    def stop(self, option: str = "all") -> str:
        has_next = "true" if option == "other scripts in sprite" else "false"
        return self._add(
            "control_stop",
            fields={"STOP_OPTION": [option, None]},
            mutation={"tagName": "mutation", "children": [], "hasnext": has_next},
        )

    # --- Sensing ---

    def key_pressed(self, key_name: str) -> str:
        menu_id = self._add(
            "sensing_keyoptions",
            fields={"KEY_OPTION": [key_name, None]},
            shadow=True,
        )
        bid = self._add("sensing_keypressed", inputs={"KEY_OPTION": [1, menu_id]})
        self._attach_child(bid, menu_id)
        return bid

    def touching_color(self, hex_color: str) -> str:
        return self._add("sensing_touchingcolor", inputs={"COLOR": [1, [9, hex_color]]})

    def touching_object(self, target_name: str) -> str:
        menu_id = self._add(
            "sensing_touchingobjectmenu",
            fields={"TOUCHINGOBJECTMENU": [target_name, None]},
            shadow=True,
        )
        bid = self._add(
            "sensing_touchingobject", inputs={"TOUCHINGOBJECTMENU": [1, menu_id]}
        )
        self._attach_child(bid, menu_id)
        return bid

    def ask_and_wait(self, question: Any) -> str:
        bid = self._add("sensing_askandwait")
        self.blocks[bid]["inputs"]["QUESTION"] = self._value_input(question, bid)
        return bid

    def answer(self) -> Tuple[str, str]:
        bid = self._add("sensing_answer")
        return ("block", bid)

    # --- Operators ---

    def _value_input(self, val: Any, parent_id: str, num: bool = False) -> List[Any]:
        shadow_type = 4 if num else 10
        if isinstance(val, tuple):
            kind = val[0]
            if kind == "var":
                _, var_name, var_id = val
                return [3, [12, var_name, var_id], [shadow_type, ""]]
            if kind == "block":
                child_id = val[1]
                self._attach_child(parent_id, child_id)
                return [3, child_id, [shadow_type, ""]]
        return [1, [shadow_type, str(val)]]

    def equals(self, left: Any, right: Any) -> str:
        bid = self._add("operator_equals")
        self.blocks[bid]["inputs"]["OPERAND1"] = self._value_input(left, bid)
        self.blocks[bid]["inputs"]["OPERAND2"] = self._value_input(right, bid)
        return bid

    def gt(self, left: Any, right: Any) -> str:
        bid = self._add("operator_gt")
        self.blocks[bid]["inputs"]["OPERAND1"] = self._value_input(left, bid)
        self.blocks[bid]["inputs"]["OPERAND2"] = self._value_input(right, bid)
        return bid

    def lt(self, left: Any, right: Any) -> str:
        bid = self._add("operator_lt")
        self.blocks[bid]["inputs"]["OPERAND1"] = self._value_input(left, bid)
        self.blocks[bid]["inputs"]["OPERAND2"] = self._value_input(right, bid)
        return bid

    def add(self, left: Any, right: Any) -> Tuple[str, str]:
        bid = self._add("operator_add")
        self.blocks[bid]["inputs"]["NUM1"] = self._value_input(left, bid, num=True)
        self.blocks[bid]["inputs"]["NUM2"] = self._value_input(right, bid, num=True)
        return ("block", bid)

    def multiply(self, left: Any, right: Any) -> Tuple[str, str]:
        bid = self._add("operator_multiply")
        self.blocks[bid]["inputs"]["NUM1"] = self._value_input(left, bid, num=True)
        self.blocks[bid]["inputs"]["NUM2"] = self._value_input(right, bid, num=True)
        return ("block", bid)

    def op_or(self, cond1_id: str, cond2_id: str) -> str:
        bid = self._add(
            "operator_or",
            inputs={"OPERAND1": [2, cond1_id], "OPERAND2": [2, cond2_id]},
        )
        self._attach_child(bid, cond1_id)
        self._attach_child(bid, cond2_id)
        return bid

    def op_and(self, cond1_id: str, cond2_id: str) -> str:
        bid = self._add(
            "operator_and",
            inputs={"OPERAND1": [2, cond1_id], "OPERAND2": [2, cond2_id]},
        )
        self._attach_child(bid, cond1_id)
        self._attach_child(bid, cond2_id)
        return bid

    def join(self, s1: Any, s2: Any) -> Tuple[str, str]:
        bid = self._add("operator_join")
        self.blocks[bid]["inputs"]["STRING1"] = self._value_input(s1, bid)
        self.blocks[bid]["inputs"]["STRING2"] = self._value_input(s2, bid)
        return ("block", bid)

    def letter_of(self, index: int, text: Any) -> Tuple[str, str]:
        bid = self._add("operator_letter_of")
        self.blocks[bid]["inputs"]["LETTER"] = [1, [6, str(index)]]
        self.blocks[bid]["inputs"]["STRING"] = self._value_input(text, bid)
        return ("block", bid)

    def length_of(self, text: Any) -> Tuple[str, str]:
        bid = self._add("operator_length")
        self.blocks[bid]["inputs"]["STRING"] = self._value_input(text, bid)
        return ("block", bid)

    # --- Variables & Lists ---

    def set_variable(self, var_name: str, var_id: str, value: Any) -> str:
        bid = self._add(
            "data_setvariableto",
            fields={"VARIABLE": [var_name, var_id]},
        )
        self.blocks[bid]["inputs"]["VALUE"] = self._value_input(value, bid)
        return bid

    def change_variable(self, var_name: str, var_id: str, delta: float) -> str:
        return self._add(
            "data_changevariableby",
            inputs={"VALUE": [1, [4, str(delta)]]},
            fields={"VARIABLE": [var_name, var_id]},
        )

    def delete_all_of_list(self, list_name: str, list_id: str) -> str:
        return self._add(
            "data_deletealloflist",
            fields={"LIST": [list_name, list_id]},
        )

    def add_to_list(self, item: Any, list_name: str, list_id: str) -> str:
        bid = self._add(
            "data_addtolist",
            fields={"LIST": [list_name, list_id]},
        )
        self.blocks[bid]["inputs"]["ITEM"] = self._value_input(item, bid)
        return bid

    def show_list(self, list_name: str, list_id: str) -> str:
        return self._add(
            "data_showlist",
            fields={"LIST": [list_name, list_id]},
        )

    def hide_list(self, list_name: str, list_id: str) -> str:
        return self._add(
            "data_hidelist",
            fields={"LIST": [list_name, list_id]},
        )
