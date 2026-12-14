"""Build the complete Scratch 3.0 .sb3 archive for 'Nhà sử học nhí'."""

import hashlib
import json
import os
import sys
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

# Ensure repository root is on sys.path when invoked directly as a script
REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.assets.sound_generator import generate_sounds
from src.assets.svg_generator import (
    generate_gameover_backdrop_svg,
    generate_item_svg,
    generate_maze_backdrop_svg,
    generate_player_svg,
    generate_victory_backdrop_svg,
)
from src.builder.scratch_blocks import BlockBuilder
from src.data.levels import LEVELS, QUIZ_ITEMS, QuizItem, cell_center_scratch

# Global variable definitions: (id, name, initial_value)
VAR_LEVEL = ("var_man_choi", "Màn chơi", 1)
VAR_SCORE = ("var_diem_so", "Điểm số", 0)
VAR_ITEMS = ("var_vat_pham", "Vật phẩm", 0)
VAR_HIGH_SCORE = ("var_diem_cao", "Điểm cao nhất", 0)
VAR_SAVED_LEVEL = ("var_man_luu", "Màn đã lưu", 1)
VAR_SAVED_SCORE = ("var_diem_luu", "Điểm đã lưu", 0)
VAR_SAVED_ITEMS = ("var_vp_luu", "Vật phẩm đã lưu", 0)
VAR_SAVE_CODE = ("var_ma_luu", "Mã lưu", "1-000-0")
VAR_SCORE_STR = ("var_chuoi_diem", "Chuỗi điểm", "000")
VAR_ASKING = ("var_dang_hoi", "Đang hỏi", 0)

# Global list definition: (id, name, initial_items)
LIST_SAVE_CODE = ("list_ma_luu", "Mã lưu tiến độ", ["1-000-0"])

# Global broadcast definitions: (id, name)
BC_START_LEVEL = ("bc_bat_dau_man", "bat_dau_man")
BC_SAVE_PROGRESS = ("bc_luu_tien_do", "luu_tien_do")
BC_VICTORY = ("bc_chien_thang", "chien_thang")
BC_GAMEOVER = ("bc_thua_cuoc", "thua_cuoc")

PLAYER_NAME = "Nhà sử học nhí"
MOVE_SPEED = 4


def _v(var_def: Tuple[str, str, Any]) -> Tuple[str, str, str]:
    """Convert (id, name, init) tuple to BlockBuilder var reference ('var', name, id)."""
    return ("var", var_def[1], var_def[0])


class AssetRegistry:
    """Stores raw asset bytes keyed by `<md5>.<ext>` for deterministic .sb3 packaging."""

    def __init__(self) -> None:
        self.files: Dict[str, bytes] = {}

    def register_svg(
        self, name: str, svg_text: str, rot_x: float, rot_y: float
    ) -> Dict[str, Any]:
        raw = svg_text.encode("utf-8")
        md5 = hashlib.md5(raw).hexdigest()
        md5ext = f"{md5}.svg"
        self.files[md5ext] = raw
        return {
            "name": name,
            "bitmapResolution": 1,
            "dataFormat": "svg",
            "assetId": md5,
            "md5ext": md5ext,
            "rotationCenterX": rot_x,
            "rotationCenterY": rot_y,
        }

    def register_wav(
        self, name: str, wav_bytes: bytes, sample_count: int, rate: int
    ) -> Dict[str, Any]:
        md5 = hashlib.md5(wav_bytes).hexdigest()
        md5ext = f"{md5}.wav"
        self.files[md5ext] = wav_bytes
        return {
            "name": name,
            "dataFormat": "wav",
            "format": "",
            "rate": rate,
            "sampleCount": sample_count,
            "assetId": md5,
            "md5ext": md5ext,
        }


def _build_stage(assets: AssetRegistry, sound_bank: dict) -> Dict[str, Any]:
    backdrops: List[Dict[str, Any]] = []
    for level in LEVELS:
        svg = generate_maze_backdrop_svg(level)
        backdrops.append(assets.register_svg(level.backdrop_name, svg, 240, 180))

    backdrops.append(
        assets.register_svg("chien_thang", generate_victory_backdrop_svg(), 240, 180)
    )
    backdrops.append(
        assets.register_svg("thua_cuoc", generate_gameover_backdrop_svg(), 240, 180)
    )

    stage_sounds = [
        assets.register_wav(name, data, count, rate)
        for name, (data, count, rate) in sound_bank.items()
    ]

    # Stage handles centralized progress saving (`luu_tien_do`)
    b = BlockBuilder(prefix="stage")
    hat_save = b.when_broadcast_received(BC_SAVE_PROGRESS[1], BC_SAVE_PROGRESS[0], x=40, y=40)

    # Pad score to 3 digits so save code has fixed format L-SSS-I (e.g., 2-050-3)
    pad_score = b.if_else_block(
        b.lt(_v(VAR_SCORE), "10"),
        [b.set_variable(VAR_SCORE_STR[1], VAR_SCORE_STR[0], b.join("00", _v(VAR_SCORE)))],
        [
            b.if_else_block(
                b.lt(_v(VAR_SCORE), "100"),
                [b.set_variable(VAR_SCORE_STR[1], VAR_SCORE_STR[0], b.join("0", _v(VAR_SCORE)))],
                [b.set_variable(VAR_SCORE_STR[1], VAR_SCORE_STR[0], _v(VAR_SCORE))],
            )
        ],
    )

    save_code_expr = b.join(
        _v(VAR_LEVEL),
        b.join("-", b.join(_v(VAR_SCORE_STR), b.join("-", _v(VAR_ITEMS)))),
    )

    b.attach_script(
        hat_save,
        [
            b.set_variable(VAR_SAVED_LEVEL[1], VAR_SAVED_LEVEL[0], _v(VAR_LEVEL)),
            b.set_variable(VAR_SAVED_SCORE[1], VAR_SAVED_SCORE[0], _v(VAR_SCORE)),
            b.set_variable(VAR_SAVED_ITEMS[1], VAR_SAVED_ITEMS[0], _v(VAR_ITEMS)),
            b.if_block(
                b.gt(_v(VAR_SCORE), _v(VAR_HIGH_SCORE)),
                [b.set_variable(VAR_HIGH_SCORE[1], VAR_HIGH_SCORE[0], _v(VAR_SCORE))],
            ),
            pad_score,
            b.set_variable(VAR_SAVE_CODE[1], VAR_SAVE_CODE[0], save_code_expr),
            b.delete_all_of_list(LIST_SAVE_CODE[1], LIST_SAVE_CODE[0]),
            b.add_to_list(_v(VAR_SAVE_CODE), LIST_SAVE_CODE[1], LIST_SAVE_CODE[0]),
        ],
    )

    all_vars = (
        VAR_LEVEL,
        VAR_SCORE,
        VAR_ITEMS,
        VAR_HIGH_SCORE,
        VAR_SAVED_LEVEL,
        VAR_SAVED_SCORE,
        VAR_SAVED_ITEMS,
        VAR_SAVE_CODE,
        VAR_SCORE_STR,
        VAR_ASKING,
    )

    return {
        "isStage": True,
        "name": "Stage",
        "variables": {vid: [vname, vinit] for vid, vname, vinit in all_vars},
        "lists": {LIST_SAVE_CODE[0]: [LIST_SAVE_CODE[1], list(LIST_SAVE_CODE[2])]},
        "broadcasts": {
            BC_START_LEVEL[0]: BC_START_LEVEL[1],
            BC_SAVE_PROGRESS[0]: BC_SAVE_PROGRESS[1],
            BC_VICTORY[0]: BC_VICTORY[1],
            BC_GAMEOVER[0]: BC_GAMEOVER[1],
        },
        "blocks": b.blocks,
        "comments": {},
        "currentCostume": 0,
        "costumes": backdrops,
        "sounds": stage_sounds,
        "volume": 100,
        "layerOrder": 0,
        "tempo": 60,
        "videoTransparency": 50,
        "videoState": "on",
        "textToSpeechLanguage": None,
    }


def _place_player_for_current_level(
    b: BlockBuilder,
    start1: Tuple[int, int],
    start2: Tuple[int, int],
    start3: Tuple[int, int],
    switch_backdrop: bool = True,
) -> str:
    """Return an if-else block placing the player (and optionally switching backdrop) for VAR_LEVEL."""
    body1 = ([b.switch_backdrop_to("man_1")] if switch_backdrop else []) + [b.go_to_xy(*start1)]
    body2 = ([b.switch_backdrop_to("man_2")] if switch_backdrop else []) + [b.go_to_xy(*start2)]
    body3 = ([b.switch_backdrop_to("man_3")] if switch_backdrop else []) + [b.go_to_xy(*start3)]
    return b.if_else_block(
        b.equals(_v(VAR_LEVEL), "1"),
        body1,
        [b.if_else_block(b.equals(_v(VAR_LEVEL), "2"), body2, body3)],
    )


def _build_player(assets: AssetRegistry, sound_bank: dict, layer_order: int) -> Dict[str, Any]:
    starts: List[Tuple[int, int]] = [
        cell_center_scratch(lvl, *lvl.start_cell) for lvl in LEVELS
    ]
    start1, start2, start3 = starts

    b = BlockBuilder(prefix="player")

    # Movement helper branches (arrow keys + WASD)
    move_right = b.if_block(
        b.op_or(b.key_pressed("right arrow"), b.key_pressed("d")),
        [b.point_in_direction(90), b.change_x_by(MOVE_SPEED), b.next_costume()],
    )
    move_left = b.if_block(
        b.op_or(b.key_pressed("left arrow"), b.key_pressed("a")),
        [b.point_in_direction(-90), b.change_x_by(-MOVE_SPEED), b.next_costume()],
    )
    move_up = b.if_block(
        b.op_or(b.key_pressed("up arrow"), b.key_pressed("w")),
        [b.change_y_by(MOVE_SPEED), b.next_costume()],
    )
    move_down = b.if_block(
        b.op_or(b.key_pressed("down arrow"), b.key_pressed("s")),
        [b.change_y_by(-MOVE_SPEED), b.next_costume()],
    )

    # Touching black wall (#000000) -> return to current level's start position
    black_wall_check = b.if_block(
        b.touching_color("#000000"),
        [
            b.set_variable(VAR_ASKING[1], VAR_ASKING[0], "1"),
            b.play_sound("bump"),
            _place_player_for_current_level(b, start1, start2, start3, switch_backdrop=False),
            b.say_for_secs("Chạm cạnh màu đen rồi! Quay về vị trí xuất phát nhé!", 1.0),
            b.set_variable(VAR_ASKING[1], VAR_ASKING[0], "0"),
        ],
    )

    # Touching red finish edge (#FF0000) -> "Hết màn 1" / "Hết màn 2" / Victory backdrop
    victory_msg = b.join(
        "Chiến thắng! Tổng điểm: ",
        b.join(
            _v(VAR_SCORE),
            b.join(
                " (Kỷ lục: ",
                b.join(
                    _v(VAR_HIGH_SCORE),
                    b.join(") | Vật phẩm: ", b.join(_v(VAR_ITEMS), "/9!")),
                ),
            ),
        ),
    )
    red_finish_check = b.if_block(
        b.touching_color("#FF0000"),
        [
            b.set_variable(VAR_ASKING[1], VAR_ASKING[0], "1"),
            b.if_else_block(
                b.equals(_v(VAR_LEVEL), "1"),
                [
                    b.play_sound("level_up"),
                    b.change_variable(VAR_SCORE[1], VAR_SCORE[0], 20),
                    b.set_variable(VAR_LEVEL[1], VAR_LEVEL[0], "2"),
                    b.broadcast_and_wait(BC_SAVE_PROGRESS[1], BC_SAVE_PROGRESS[0]),
                    b.say_for_secs(
                        "Hết màn 1! (+20 điểm, đã tự động lưu tiến độ). Sang Màn 2: Trận Bạch Đằng 938!",
                        2.5,
                    ),
                    b.switch_backdrop_to("man_2"),
                    b.go_to_xy(*start2),
                    b.broadcast(BC_START_LEVEL[1], BC_START_LEVEL[0]),
                    b.set_variable(VAR_ASKING[1], VAR_ASKING[0], "0"),
                ],
                [
                    b.if_else_block(
                        b.equals(_v(VAR_LEVEL), "2"),
                        [
                            b.play_sound("level_up"),
                            b.change_variable(VAR_SCORE[1], VAR_SCORE[0], 20),
                            b.set_variable(VAR_LEVEL[1], VAR_LEVEL[0], "3"),
                            b.broadcast_and_wait(BC_SAVE_PROGRESS[1], BC_SAVE_PROGRESS[0]),
                            b.say_for_secs(
                                "Hết màn 2! (+20 điểm, đã tự động lưu tiến độ). Sang Màn 3: Ngô Vương lên ngôi!",
                                2.5,
                            ),
                            b.switch_backdrop_to("man_3"),
                            b.go_to_xy(*start3),
                            b.broadcast(BC_START_LEVEL[1], BC_START_LEVEL[0]),
                            b.set_variable(VAR_ASKING[1], VAR_ASKING[0], "0"),
                        ],
                        [
                            b.play_sound("victory"),
                            b.change_variable(VAR_SCORE[1], VAR_SCORE[0], 50),
                            b.broadcast_and_wait(BC_SAVE_PROGRESS[1], BC_SAVE_PROGRESS[0]),
                            b.switch_backdrop_to("chien_thang"),
                            b.broadcast(BC_VICTORY[1], BC_VICTORY[0]),
                            b.go_to_xy(-170, -110),
                            b.say_for_secs(victory_msg, 6.0),
                            b.stop("all"),
                        ],
                    )
                ],
            ),
        ],
    )

    # Auto-resume prompt on Green Flag when saved progress exists
    resume_prompt = b.join(
        "Đã nhớ tiến độ: Màn ",
        b.join(
            _v(VAR_SAVED_LEVEL),
            b.join(
                " | Điểm: ",
                b.join(
                    _v(VAR_SAVED_SCORE),
                    b.join(
                        " (Kỷ lục: ",
                        b.join(
                            _v(VAR_HIGH_SCORE),
                            "). Nhập 1 để Tiếp tục, 2 để Chơi mới từ Màn 1:",
                        ),
                    ),
                ),
            ),
        ),
    )

    has_saved_progress = b.op_or(
        b.gt(_v(VAR_SAVED_LEVEL), "1"),
        b.gt(_v(VAR_SAVED_SCORE), "0"),
    )

    startup_load = b.if_else_block(
        has_saved_progress,
        [
            b.ask_and_wait(resume_prompt),
            b.if_else_block(
                b.equals(b.answer(), "2"),
                [
                    b.set_variable(VAR_LEVEL[1], VAR_LEVEL[0], "1"),
                    b.set_variable(VAR_SCORE[1], VAR_SCORE[0], "0"),
                    b.set_variable(VAR_ITEMS[1], VAR_ITEMS[0], "0"),
                    b.broadcast_and_wait(BC_SAVE_PROGRESS[1], BC_SAVE_PROGRESS[0]),
                ],
                [
                    b.set_variable(VAR_LEVEL[1], VAR_LEVEL[0], _v(VAR_SAVED_LEVEL)),
                    b.set_variable(VAR_SCORE[1], VAR_SCORE[0], _v(VAR_SAVED_SCORE)),
                    b.set_variable(VAR_ITEMS[1], VAR_ITEMS[0], _v(VAR_SAVED_ITEMS)),
                ],
            ),
        ],
        [
            b.set_variable(VAR_LEVEL[1], VAR_LEVEL[0], "1"),
            b.set_variable(VAR_SCORE[1], VAR_SCORE[0], "0"),
            b.set_variable(VAR_ITEMS[1], VAR_ITEMS[0], "0"),
            b.broadcast_and_wait(BC_SAVE_PROGRESS[1], BC_SAVE_PROGRESS[0]),
        ],
    )

    # Main game loop on Green Flag
    hat_main = b.when_flag_clicked(x=40, y=40)
    b.attach_script(
        hat_main,
        [
            b.set_rotation_style("left-right"),
            b.set_size_to(100),
            b.show(),
            b.go_to_front(),
            b.hide_list(LIST_SAVE_CODE[1], LIST_SAVE_CODE[0]),
            b.set_variable(VAR_ASKING[1], VAR_ASKING[0], "1"),
            startup_load,
            _place_player_for_current_level(b, start1, start2, start3, switch_backdrop=True),
            b.broadcast(BC_START_LEVEL[1], BC_START_LEVEL[0]),
            b.set_variable(VAR_ASKING[1], VAR_ASKING[0], "0"),
            b.say_for_secs(
                "Dùng phím mũi tên (hoặc WASD) đi trong mê cung. Nhấn L xem mã lưu, N nhập mã lưu!",
                2.8,
            ),
            b.forever(
                [
                    b.if_block(
                        b.equals(_v(VAR_ASKING), "0"),
                        [
                            move_right,
                            move_left,
                            move_up,
                            move_down,
                            black_wall_check,
                            red_finish_check,
                        ],
                    )
                ]
            ),
        ],
    )

    # Press L -> Save progress & show copyable Save Code list
    hat_save_key = b.when_key_pressed("l", x=480, y=40)
    save_msg = b.join(
        "Mã lưu tiến độ: ",
        b.join(
            _v(VAR_SAVE_CODE),
            " (Copy ở khung 'Mã lưu tiến độ', hoặc chọn Tập tin -> Lưu về máy tính để lần sau tự nhớ!)",
        ),
    )
    b.attach_script(
        hat_save_key,
        [
            b.if_block(
                b.equals(_v(VAR_ASKING), "0"),
                [
                    b.set_variable(VAR_ASKING[1], VAR_ASKING[0], "1"),
                    b.broadcast_and_wait(BC_SAVE_PROGRESS[1], BC_SAVE_PROGRESS[0]),
                    b.show_list(LIST_SAVE_CODE[1], LIST_SAVE_CODE[0]),
                    b.say_for_secs(save_msg, 5.5),
                    b.hide_list(LIST_SAVE_CODE[1], LIST_SAVE_CODE[0]),
                    b.set_variable(VAR_ASKING[1], VAR_ASKING[0], "0"),
                ],
            )
        ],
    )

    # Press N -> Load progress from a 7-char Save Code (format: L-SSS-I, e.g. 2-050-3)
    hat_load_key = b.when_key_pressed("n", x=480, y=320)
    valid_level_char = b.op_or(
        b.equals(b.letter_of(1, b.answer()), "1"),
        b.op_or(
            b.equals(b.letter_of(1, b.answer()), "2"),
            b.equals(b.letter_of(1, b.answer()), "3"),
        ),
    )
    valid_format = b.op_and(
        b.equals(b.length_of(b.answer()), "7"),
        b.op_and(
            b.equals(b.letter_of(2, b.answer()), "-"),
            b.op_and(
                b.equals(b.letter_of(6, b.answer()), "-"),
                valid_level_char,
            ),
        ),
    )
    parsed_score = b.add(
        b.add(
            b.multiply(b.letter_of(3, b.answer()), "100"),
            b.multiply(b.letter_of(4, b.answer()), "10"),
        ),
        b.multiply(b.letter_of(5, b.answer()), "1"),
    )
    parsed_items = b.multiply(b.letter_of(7, b.answer()), "1")
    loaded_msg = b.join(
        "Đã khôi phục thành công: Màn ",
        b.join(
            _v(VAR_LEVEL),
            b.join(" | Điểm: ", b.join(_v(VAR_SCORE), b.join(" | Vật phẩm: ", _v(VAR_ITEMS)))),
        ),
    )
    b.attach_script(
        hat_load_key,
        [
            b.if_block(
                b.equals(_v(VAR_ASKING), "0"),
                [
                    b.set_variable(VAR_ASKING[1], VAR_ASKING[0], "1"),
                    b.ask_and_wait(
                        "Nhập mã lưu tiến độ (VD: 2-050-3 = Màn 2, 50 điểm, 3 vật phẩm). Để trống để hủy:"
                    ),
                    b.if_else_block(
                        valid_format,
                        [
                            b.set_variable(
                                VAR_LEVEL[1], VAR_LEVEL[0], b.letter_of(1, b.answer())
                            ),
                            b.set_variable(VAR_SCORE[1], VAR_SCORE[0], parsed_score),
                            b.set_variable(VAR_ITEMS[1], VAR_ITEMS[0], parsed_items),
                            b.broadcast_and_wait(BC_SAVE_PROGRESS[1], BC_SAVE_PROGRESS[0]),
                            _place_player_for_current_level(
                                b, start1, start2, start3, switch_backdrop=True
                            ),
                            b.broadcast(BC_START_LEVEL[1], BC_START_LEVEL[0]),
                            b.play_sound("level_up"),
                            b.say_for_secs(loaded_msg, 2.5),
                        ],
                        [
                            b.if_block(
                                b.gt(b.length_of(b.answer()), "0"),
                                [
                                    b.say_for_secs(
                                        "Mã lưu chưa đúng định dạng! Ví dụ hợp lệ: 2-050-3 (Màn-Điểm3chữsố-VậtPhẩm).",
                                        3.0,
                                    )
                                ],
                            )
                        ],
                    ),
                    b.set_variable(VAR_ASKING[1], VAR_ASKING[0], "0"),
                ],
            )
        ],
    )

    # Hide player on Game Over screen
    hat_gameover = b.when_broadcast_received(BC_GAMEOVER[1], BC_GAMEOVER[0], x=480, y=720)
    b.attach_script(hat_gameover, [b.hide()])

    costumes = [
        assets.register_svg("buoc_1", generate_player_svg(step=0), 12, 12),
        assets.register_svg("buoc_2", generate_player_svg(step=1), 12, 12),
    ]
    sounds = [
        assets.register_wav(sname, *sound_bank[sname])
        for sname in ("bump", "level_up", "victory")
    ]

    return {
        "isStage": False,
        "name": PLAYER_NAME,
        "variables": {},
        "lists": {},
        "broadcasts": {},
        "blocks": b.blocks,
        "comments": {},
        "currentCostume": 0,
        "costumes": costumes,
        "sounds": sounds,
        "volume": 100,
        "layerOrder": layer_order,
        "visible": True,
        "x": start1[0],
        "y": start1[1],
        "size": 100,
        "direction": 90,
        "draggable": False,
        "rotationStyle": "left-right",
    }


def _build_item_sprite(
    item: QuizItem,
    assets: AssetRegistry,
    sound_bank: dict,
    layer_order: int,
) -> Dict[str, Any]:
    level = LEVELS[item.level - 1]
    ix, iy = cell_center_scratch(level, *item.cell)

    b = BlockBuilder(prefix=item.id)

    # Hide on green flag until level broadcast arrives
    hat_flag = b.when_flag_clicked(x=40, y=40)
    b.attach_script(hat_flag, [b.hide()])

    # Accept both "A" and "A." (Scratch equals is already case-insensitive)
    correct_cond = b.op_or(
        b.equals(b.answer(), item.answer),
        b.equals(b.answer(), f"{item.answer}."),
    )

    quiz_flow = b.if_block(
        b.op_and(b.touching_object(PLAYER_NAME), b.equals(_v(VAR_ASKING), "0")),
        [
            b.set_variable(VAR_ASKING[1], VAR_ASKING[0], "1"),
            b.ask_and_wait(item.question),
            b.if_else_block(
                correct_cond,
                [
                    b.play_sound("correct"),
                    b.change_variable(VAR_ITEMS[1], VAR_ITEMS[0], 1),
                    b.change_variable(VAR_SCORE[1], VAR_SCORE[0], 10),
                    b.broadcast_and_wait(BC_SAVE_PROGRESS[1], BC_SAVE_PROGRESS[0]),
                    b.say_for_secs(f"+10 điểm! {item.correct_msg}", 2.5),
                    b.hide(),
                    b.set_variable(VAR_ASKING[1], VAR_ASKING[0], "0"),
                    b.stop("this script"),
                ],
                [
                    b.play_sound("wrong"),
                    b.say_for_secs(item.wrong_explanation, 5.5),
                    b.switch_backdrop_to("thua_cuoc"),
                    b.broadcast(BC_GAMEOVER[1], BC_GAMEOVER[0]),
                    b.stop("all"),
                ],
            ),
        ],
    )

    hat_level = b.when_broadcast_received(BC_START_LEVEL[1], BC_START_LEVEL[0], x=40, y=160)
    b.attach_script(
        hat_level,
        [
            b.stop("other scripts in sprite"),
            b.if_else_block(
                b.equals(_v(VAR_LEVEL), str(item.level)),
                [
                    b.go_to_xy(ix, iy),
                    b.show(),
                    b.forever([quiz_flow]),
                ],
                [b.hide()],
            ),
        ],
    )

    hat_victory = b.when_broadcast_received(BC_VICTORY[1], BC_VICTORY[0], x=440, y=40)
    b.attach_script(hat_victory, [b.hide()])

    hat_gameover = b.when_broadcast_received(BC_GAMEOVER[1], BC_GAMEOVER[0], x=440, y=160)
    b.attach_script(hat_gameover, [b.hide()])

    costume = assets.register_svg(item.icon_type, generate_item_svg(item.icon_type), 13, 13)
    sounds = [
        assets.register_wav(sname, *sound_bank[sname])
        for sname in ("correct", "wrong")
    ]

    return {
        "isStage": False,
        "name": item.sprite_name,
        "variables": {},
        "lists": {},
        "broadcasts": {},
        "blocks": b.blocks,
        "comments": {},
        "currentCostume": 0,
        "costumes": [costume],
        "sounds": sounds,
        "volume": 100,
        "layerOrder": layer_order,
        "visible": item.level == 1,
        "x": ix,
        "y": iy,
        "size": 100,
        "direction": 90,
        "draggable": False,
        "rotationStyle": "don't rotate",
    }


def _build_monitors() -> List[Dict[str, Any]]:
    def _var_mon(var_def, x, y, visible):
        return {
            "id": var_def[0],
            "mode": "default",
            "opcode": "data_variable",
            "params": {"VARIABLE": var_def[1]},
            "spriteName": None,
            "value": var_def[2],
            "width": 0,
            "height": 0,
            "x": x,
            "y": y,
            "visible": visible,
            "sliderMin": 0,
            "sliderMax": 100,
            "isDiscrete": True,
        }

    return [
        _var_mon(VAR_LEVEL, 6, 8, True),
        _var_mon(VAR_SCORE, 372, 8, True),
        _var_mon(VAR_ITEMS, 6, 40, False),
        _var_mon(VAR_HIGH_SCORE, 340, 40, False),
        _var_mon(VAR_SAVE_CODE, 6, 70, False),
        {
            "id": LIST_SAVE_CODE[0],
            "mode": "list",
            "opcode": "data_listcontents",
            "params": {"LIST": LIST_SAVE_CODE[1]},
            "spriteName": None,
            "value": list(LIST_SAVE_CODE[2]),
            "width": 170,
            "height": 80,
            "x": 155,
            "y": 255,
            "visible": False,
        },
    ]


def build_sb3(output_path: Path) -> Path:
    """Compile all assets and Scratch 3.0 targets into a valid `.sb3` archive."""
    assets = AssetRegistry()
    sound_bank = generate_sounds()

    targets: List[Dict[str, Any]] = []
    targets.append(_build_stage(assets, sound_bank))

    # Collectible items sit underneath the player sprite so player stays clearly visible
    layer = 1
    for item in QUIZ_ITEMS:
        targets.append(_build_item_sprite(item, assets, sound_bank, layer_order=layer))
        layer += 1

    # Player sprite on top
    targets.append(_build_player(assets, sound_bank, layer_order=layer))

    project_json = {
        "targets": targets,
        "monitors": _build_monitors(),
        "extensions": [],
        "meta": {
            "semver": "3.0.0",
            "vm": "0.2.0-prerelease.20200707180430",
            "agent": "Mozilla/5.0 (Scratch 3.0 Builder - Nha su hoc nhi)",
        },
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    json_bytes = json.dumps(project_json, ensure_ascii=False, indent=2).encode("utf-8")

    # Save readable project.json alongside the .sb3 for transparency & debugging
    (output_path.parent / "project.json").write_bytes(json_bytes)

    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("project.json", json_bytes)
        for filename, data in sorted(assets.files.items()):
            zf.writestr(filename, data)

    return output_path


def main() -> None:
    out = Path(os.environ.get("SB3_OUTPUT", str(REPO_ROOT / "dist" / "nha-su-hoc-nhi.sb3")))
    built = build_sb3(out)
    size_kb = built.stat().st_size / 1024.0
    print(f"Successfully built Scratch 3.0 project: {built} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
