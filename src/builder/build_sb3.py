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
VAR_ITEMS = ("var_vat_pham", "Vật phẩm", 0)
VAR_ASKING = ("var_dang_hoi", "Đang hỏi", 0)

# Global broadcast definitions: (id, name)
BC_START_LEVEL = ("bc_bat_dau_man", "bat_dau_man")
BC_VICTORY = ("bc_chien_thang", "chien_thang")
BC_GAMEOVER = ("bc_thua_cuoc", "thua_cuoc")

PLAYER_NAME = "Nhà sử học nhí"
MOVE_SPEED = 4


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

    return {
        "isStage": True,
        "name": "Stage",
        "variables": {
            VAR_LEVEL[0]: [VAR_LEVEL[1], VAR_LEVEL[2]],
            VAR_ITEMS[0]: [VAR_ITEMS[1], VAR_ITEMS[2]],
            VAR_ASKING[0]: [VAR_ASKING[1], VAR_ASKING[2]],
        },
        "lists": {},
        "broadcasts": {
            BC_START_LEVEL[0]: BC_START_LEVEL[1],
            BC_VICTORY[0]: BC_VICTORY[1],
            BC_GAMEOVER[0]: BC_GAMEOVER[1],
        },
        "blocks": {},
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


def _build_player(assets: AssetRegistry, sound_bank: dict, layer_order: int) -> Dict[str, Any]:
    starts: List[Tuple[int, int]] = [
        cell_center_scratch(lvl, *lvl.start_cell) for lvl in LEVELS
    ]
    start1, start2, start3 = starts

    b = BlockBuilder(prefix="player")

    var_level = ("var", VAR_LEVEL[1], VAR_LEVEL[0])
    var_items = ("var", VAR_ITEMS[1], VAR_ITEMS[0])
    var_asking = ("var", VAR_ASKING[1], VAR_ASKING[0])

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
    return_to_start = b.if_else_block(
        b.equals(var_level, "1"),
        [b.go_to_xy(*start1)],
        [
            b.if_else_block(
                b.equals(var_level, "2"),
                [b.go_to_xy(*start2)],
                [b.go_to_xy(*start3)],
            )
        ],
    )
    black_wall_check = b.if_block(
        b.touching_color("#000000"),
        [
            b.set_variable(VAR_ASKING[1], VAR_ASKING[0], "1"),
            b.play_sound("bump"),
            return_to_start,
            b.say_for_secs("Chạm cạnh màu đen rồi! Quay về vị trí xuất phát nhé!", 1.0),
            b.set_variable(VAR_ASKING[1], VAR_ASKING[0], "0"),
        ],
    )

    # Touching red finish edge (#FF0000) -> "Hết màn 1" / "Hết màn 2" / Victory backdrop
    victory_msg = b.join(
        "Chiến thắng! Em đã hoàn thành 3 màn và thu thập ",
        b.join(var_items, "/9 vật phẩm lịch sử Ngô Quyền!"),
    )
    red_finish_check = b.if_block(
        b.touching_color("#FF0000"),
        [
            b.set_variable(VAR_ASKING[1], VAR_ASKING[0], "1"),
            b.if_else_block(
                b.equals(var_level, "1"),
                [
                    b.play_sound("level_up"),
                    b.say_for_secs(
                        "Hết màn 1! Chuẩn bị sang Màn 2: Trận Bạch Đằng năm 938!", 2.5
                    ),
                    b.set_variable(VAR_LEVEL[1], VAR_LEVEL[0], "2"),
                    b.switch_backdrop_to("man_2"),
                    b.go_to_xy(*start2),
                    b.broadcast(BC_START_LEVEL[1], BC_START_LEVEL[0]),
                    b.set_variable(VAR_ASKING[1], VAR_ASKING[0], "0"),
                ],
                [
                    b.if_else_block(
                        b.equals(var_level, "2"),
                        [
                            b.play_sound("level_up"),
                            b.say_for_secs(
                                "Hết màn 2! Chuẩn bị sang Màn 3: Ngô Vương lên ngôi!", 2.5
                            ),
                            b.set_variable(VAR_LEVEL[1], VAR_LEVEL[0], "3"),
                            b.switch_backdrop_to("man_3"),
                            b.go_to_xy(*start3),
                            b.broadcast(BC_START_LEVEL[1], BC_START_LEVEL[0]),
                            b.set_variable(VAR_ASKING[1], VAR_ASKING[0], "0"),
                        ],
                        [
                            b.play_sound("victory"),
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

    # Main game loop
    hat_main = b.when_flag_clicked(x=40, y=40)
    b.attach_script(
        hat_main,
        [
            b.set_rotation_style("left-right"),
            b.set_size_to(100),
            b.show(),
            b.go_to_front(),
            b.set_variable(VAR_LEVEL[1], VAR_LEVEL[0], "1"),
            b.set_variable(VAR_ITEMS[1], VAR_ITEMS[0], "0"),
            b.set_variable(VAR_ASKING[1], VAR_ASKING[0], "0"),
            b.switch_backdrop_to("man_1"),
            b.go_to_xy(*start1),
            b.broadcast(BC_START_LEVEL[1], BC_START_LEVEL[0]),
            b.forever(
                [
                    b.if_block(
                        b.equals(var_asking, "0"),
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

    # Parallel welcome message so player can start moving immediately
    hat_welcome = b.when_flag_clicked(x=460, y=40)
    b.attach_script(
        hat_welcome,
        [
            b.wait(0.1),
            b.say_for_secs(
                "Nhà sử học nhí sẵn sàng! Dùng phím mũi tên (hoặc WASD) thu thập vật phẩm về Ngô Quyền nhé!",
                3.0,
            ),
        ],
    )

    # Hide player on Game Over screen
    hat_gameover = b.when_broadcast_received(BC_GAMEOVER[1], BC_GAMEOVER[0], x=460, y=220)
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
    var_level = ("var", VAR_LEVEL[1], VAR_LEVEL[0])
    var_asking = ("var", VAR_ASKING[1], VAR_ASKING[0])

    # Hide on green flag until level broadcast arrives
    hat_flag = b.when_flag_clicked(x=40, y=40)
    b.attach_script(hat_flag, [b.hide()])

    # Accept both "A" and "A." (Scratch equals is already case-insensitive)
    correct_cond = b.op_or(
        b.equals(b.answer(), item.answer),
        b.equals(b.answer(), f"{item.answer}."),
    )

    quiz_flow = b.if_block(
        b.op_and(b.touching_object(PLAYER_NAME), b.equals(var_asking, "0")),
        [
            b.set_variable(VAR_ASKING[1], VAR_ASKING[0], "1"),
            b.ask_and_wait(item.question),
            b.if_else_block(
                correct_cond,
                [
                    b.play_sound("correct"),
                    b.change_variable(VAR_ITEMS[1], VAR_ITEMS[0], 1),
                    b.say_for_secs(item.correct_msg, 2.5),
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
                b.equals(var_level, str(item.level)),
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
    return [
        {
            "id": VAR_LEVEL[0],
            "mode": "default",
            "opcode": "data_variable",
            "params": {"VARIABLE": VAR_LEVEL[1]},
            "spriteName": None,
            "value": VAR_LEVEL[2],
            "width": 0,
            "height": 0,
            "x": 6,
            "y": 6,
            "visible": True,
            "sliderMin": 0,
            "sliderMax": 100,
            "isDiscrete": True,
        },
        {
            "id": VAR_ITEMS[0],
            "mode": "default",
            "opcode": "data_variable",
            "params": {"VARIABLE": VAR_ITEMS[1]},
            "spriteName": None,
            "value": VAR_ITEMS[2],
            "width": 0,
            "height": 0,
            "x": 374,
            "y": 6,
            "visible": True,
            "sliderMin": 0,
            "sliderMax": 100,
            "isDiscrete": True,
        },
        {
            "id": VAR_ASKING[0],
            "mode": "default",
            "opcode": "data_variable",
            "params": {"VARIABLE": VAR_ASKING[1]},
            "spriteName": None,
            "value": VAR_ASKING[2],
            "width": 0,
            "height": 0,
            "x": 6,
            "y": 36,
            "visible": False,
            "sliderMin": 0,
            "sliderMax": 100,
            "isDiscrete": True,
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
