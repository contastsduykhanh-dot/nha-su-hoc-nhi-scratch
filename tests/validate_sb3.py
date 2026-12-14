"""Comprehensive validator for the generated Scratch 3.0 `.sb3` project."""

from collections import deque
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
import wave
import xml.etree.ElementTree as ET
import zipfile

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.assets.svg_generator import compute_maze_geometry
from src.data.levels import (
    LEVELS,
    QUIZ_ITEMS,
    cell_center_svg,
    passage_set,
)


HEX_COLOR_RE = re.compile(r"#([0-9a-fA-F]{6})\b")


def _scratch_matches_black(r: int, g: int, b: int) -> bool:
    return (r & 0xF8) == 0 and (g & 0xFC) == 0 and (b & 0xF8) == 0


def _scratch_matches_red(r: int, g: int, b: int) -> bool:
    return (r & 0xF8) == (0xFF & 0xF8) and (g & 0xFC) == 0 and (b & 0xF8) == 0


def _rects_overlap(a, b) -> bool:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax < bx + bw and ax + aw > bx and ay < by + bh and ay + ah > by


def validate_mazes_and_clearance() -> None:
    """Prove all 3 mazes are solvable with >=24x24 player clearance and zero wall collisions."""
    player_half = 12.0  # 24x24 sprite

    for level in LEVELS:
        passages = passage_set(level)
        walls, red_exit = compute_maze_geometry(level)
        assert red_exit[2] > 0 and red_exit[3] > 0, f"Level {level.level_num} missing red exit rect"

        # BFS from start cell
        q = deque([level.start_cell])
        parent = {level.start_cell: None}
        while q:
            c, r = q.popleft()
            for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nc, nr = c + dc, r + dr
                if 0 <= nc < level.cols and 0 <= nr < level.rows:
                    edge = ((c, r), (nc, nr)) if (c, r) <= (nc, nr) else ((nc, nr), (c, r))
                    if edge in passages and (nc, nr) not in parent:
                        parent[(nc, nr)] = (c, r)
                        q.append((nc, nr))

        # Check exit is reachable
        assert level.exit_cell in parent, f"Level {level.level_num} exit cell unreachable!"

        # Check all items on this level are reachable
        level_items = [it for it in QUIZ_ITEMS if it.level == level.level_num]
        assert len(level_items) == 3, f"Level {level.level_num} should have 3 items"
        for it in level_items:
            assert it.cell in parent, f"Item {it.id} unreachable in level {level.level_num}!"

        # Reconstruct path to exit and verify 24x24 player box never hits any black wall
        path = []
        cur = level.exit_cell
        while cur is not None:
            path.append(cur)
            cur = parent[cur]
        path.reverse()

        for i in range(len(path)):
            cx, cy = cell_center_svg(level, *path[i])
            pbox = (cx - player_half, cy - player_half, 2 * player_half, 2 * player_half)
            for w in walls:
                assert not _rects_overlap(pbox, w), (
                    f"Level {level.level_num} cell {path[i]} overlaps wall {w}"
                )
            if i + 1 < len(path):
                nx, ny = cell_center_svg(level, *path[i + 1])
                for step in range(1, 10):
                    t = step / 10.0
                    mx = cx + (nx - cx) * t
                    my = cy + (ny - cy) * t
                    mbox = (mx - player_half, my - player_half, 2 * player_half, 2 * player_half)
                    for w in walls:
                        assert not _rects_overlap(mbox, w), (
                            f"Level {level.level_num} corridor {path[i]}->{path[i+1]} overlaps wall {w}"
                        )

        # Verify stepping from exit cell toward exit_side touches red_exit without touching black
        ex, ey = cell_center_svg(level, *level.exit_cell)
        step_dir = {"E": (2, 0), "W": (-2, 0), "N": (0, -2), "S": (0, 2)}[level.exit_side]
        touched_red = False
        for k in range(1, 40):
            px = ex + step_dir[0] * k
            py = ey + step_dir[1] * k
            pbox = (px - player_half, py - player_half, 2 * player_half, 2 * player_half)
            for w in walls:
                assert not _rects_overlap(pbox, w), (
                    f"Level {level.level_num} exit approach hits wall {w} at ({px}, {py})"
                )
            if _rects_overlap(pbox, red_exit):
                touched_red = True
                break
        assert touched_red, f"Level {level.level_num} exit approach never reached red finish edge!"

    print("[PASS] Maze solvability & 24x24 corridor clearance verified for all 3 levels.")


def validate_svg_color_safety(svg_text: str, asset_name: str, is_maze: bool) -> None:
    """Verify XML validity and ensure no stray #000000 or #FF0000 pixels exist outside walls/exit."""
    root = ET.fromstring(svg_text)

    def strip_ns(tag: str) -> str:
        return tag.split("}", 1)[-1] if "}" in tag else tag

    def walk(elem, inside_walls: bool, inside_red: bool) -> None:
        eid = elem.attrib.get("id", "")
        in_w = inside_walls or eid == "maze-walls"
        in_r = inside_red or eid == "red-finish-edge"

        for attr in ("fill", "stroke", "stop-color"):
            val = elem.attrib.get(attr, "")
            for m in HEX_COLOR_RE.finditer(val):
                hex_str = m.group(1)
                r = int(hex_str[0:2], 16)
                g = int(hex_str[2:4], 16)
                b = int(hex_str[4:6], 16)
                if _scratch_matches_black(r, g, b):
                    assert is_maze and in_w, (
                        f"Unsafe near-black color #{hex_str} in {asset_name} <{strip_ns(elem.tag)}>"
                    )
                if _scratch_matches_red(r, g, b):
                    assert is_maze and in_r, (
                        f"Unsafe near-red color #{hex_str} in {asset_name} <{strip_ns(elem.tag)}>"
                    )

        for child in elem:
            walk(child, in_w, in_r)

    walk(root, False, False)


def validate_sb3_archive(sb3_path: Path) -> None:
    assert sb3_path.exists(), f".sb3 file does not exist: {sb3_path}"

    with zipfile.ZipFile(sb3_path, "r") as zf:
        names = set(zf.namelist())
        assert "project.json" in names, "Missing project.json in .sb3"
        project = json.loads(zf.read("project.json").decode("utf-8"))

        assert project["meta"]["semver"] == "3.0.0"
        targets = project["targets"]
        assert len(targets) == 11, f"Expected 11 targets (Stage + 9 items + Player), got {len(targets)}"
        assert targets[0]["isStage"] is True and targets[0]["name"] == "Stage"

        stage = targets[0]
        backdrop_names = {c["name"] for c in stage["costumes"]}
        assert {"man_1", "man_2", "man_3", "chien_thang", "thua_cuoc"}.issubset(backdrop_names)
        global_var_ids = set(stage["variables"].keys())
        global_list_ids = set(stage["lists"].keys())
        global_bc_ids = set(stage["broadcasts"].keys())
        sprite_names = {t["name"] for t in targets if not t["isStage"]}

        assert {"var_man_choi", "var_diem_so", "var_diem_cao", "var_man_luu", "var_diem_luu", "var_ma_luu"}.issubset(
            global_var_ids
        ), "Missing score/save persistence variables on Stage!"
        assert "list_ma_luu" in global_list_ids, "Missing save code list on Stage!"
        assert "bc_luu_tien_do" in global_bc_ids, "Missing luu_tien_do broadcast!"

        layer_orders = set()
        found_black_check = False
        found_red_check = False
        found_het_man_1 = False
        found_victory_switch = False
        found_wrong_stop_all = False
        found_save_key = False
        found_load_key = False

        for target in targets:
            lo = target["layerOrder"]
            assert lo not in layer_orders, f"Duplicate layerOrder {lo}"
            layer_orders.add(lo)

            # Verify costumes and SVG safety
            for costume in target["costumes"]:
                md5ext = costume["md5ext"]
                assert md5ext in names, f"Missing asset {md5ext} in zip"
                raw = zf.read(md5ext)
                actual_md5 = hashlib.md5(raw).hexdigest()
                assert actual_md5 == costume["assetId"], f"MD5 mismatch for {md5ext}"
                assert md5ext == f"{actual_md5}.{costume['dataFormat']}"
                if costume["dataFormat"] == "svg":
                    is_maze = target["isStage"] and costume["name"].startswith("man_")
                    validate_svg_color_safety(
                        raw.decode("utf-8"),
                        f"{target['name']}/{costume['name']}",
                        is_maze=is_maze,
                    )

            # Verify sounds and WAV headers
            target_sound_names = set()
            for sound in target["sounds"]:
                target_sound_names.add(sound["name"])
                md5ext = sound["md5ext"]
                assert md5ext in names, f"Missing sound asset {md5ext} in zip"
                raw = zf.read(md5ext)
                actual_md5 = hashlib.md5(raw).hexdigest()
                assert actual_md5 == sound["assetId"], f"MD5 mismatch for sound {md5ext}"
                with wave.open(io.BytesIO(raw), "rb") as wf:
                    assert wf.getnchannels() == 1
                    assert wf.getsampwidth() == 2
                    assert wf.getframerate() == sound["rate"]
                    assert wf.getnframes() == sound["sampleCount"]

            # Verify block graph integrity
            blocks = target["blocks"]
            for bid, blk in blocks.items():
                parent = blk["parent"]
                nxt = blk["next"]
                if blk["topLevel"]:
                    assert parent is None, f"Top-level block {bid} has parent {parent}"
                else:
                    assert parent in blocks, f"Block {bid} parent {parent} not found"
                if nxt is not None:
                    assert nxt in blocks, f"Block {bid} next {nxt} not found"
                    assert blocks[nxt]["parent"] == bid, f"Broken next/parent link {bid}->{nxt}"

                # Check inputs reference valid blocks / variables / broadcasts
                for in_name, in_val in blk["inputs"].items():
                    assert isinstance(in_val, list) and len(in_val) >= 2
                    for item in in_val[1:]:
                        if isinstance(item, str):
                            assert item in blocks, f"Input {in_name} refs missing block {item}"
                            assert blocks[item]["parent"] == bid, (
                                f"Child block {item} parent mismatch (expected {bid}, got {blocks[item]['parent']})"
                            )
                        elif isinstance(item, list) and item:
                            if item[0] == 12:
                                assert item[2] in global_var_ids, f"Unknown var {item[2]}"
                            elif item[0] == 11:
                                assert item[2] in global_bc_ids, f"Unknown broadcast {item[2]}"

                # Check list field references
                if "LIST" in blk["fields"]:
                    assert blk["fields"]["LIST"][1] in global_list_ids, (
                        f"Unknown list {blk['fields']['LIST']}"
                    )

                # Semantic checks on opcodes
                op = blk["opcode"]
                if op == "sensing_touchingcolor":
                    color = blk["inputs"]["COLOR"][1][1].upper()
                    if color == "#000000":
                        found_black_check = True
                    elif color == "#FF0000":
                        found_red_check = True
                elif op == "looks_sayforsecs":
                    msg_in = blk["inputs"]["MESSAGE"]
                    if msg_in[0] == 1 and "Hết màn 1" in str(msg_in[1][1]):
                        found_het_man_1 = True
                elif op == "looks_backdrops":
                    bd = blk["fields"]["BACKDROP"][0]
                    assert bd in backdrop_names, f"Unknown backdrop {bd}"
                    if bd == "chien_thang":
                        found_victory_switch = True
                elif op == "sound_sounds_menu":
                    sn = blk["fields"]["SOUND_MENU"][0]
                    assert sn in target_sound_names, (
                        f"Target {target['name']} references missing sound {sn}"
                    )
                elif op == "sensing_touchingobjectmenu":
                    tn = blk["fields"]["TOUCHINGOBJECTMENU"][0]
                    assert tn in sprite_names, f"Unknown sprite {tn} in touchingobjectmenu"
                elif op == "control_stop":
                    if blk["fields"]["STOP_OPTION"][0] == "all" and target["name"].startswith("VP"):
                        found_wrong_stop_all = True
                elif op == "event_whenkeypressed":
                    k = blk["fields"]["KEY_OPTION"][0]
                    if k == "l":
                        found_save_key = True
                    elif k == "n":
                        found_load_key = True

        assert layer_orders == set(range(len(targets))), "layerOrders must be contiguous 0..N-1"
        assert found_black_check, "Missing #000000 black wall detection!"
        assert found_red_check, "Missing #FF0000 red finish edge detection!"
        assert found_het_man_1, "Missing 'Hết màn 1' message!"
        assert found_victory_switch, "Missing switch to 'chien_thang' victory backdrop!"
        assert found_wrong_stop_all, "Missing stop-all on wrong quiz answer!"
        assert found_save_key and found_load_key, "Missing L (save) / N (load) key handlers!"

    print(f"[PASS] Scratch 3.0 .sb3 structure, assets, audio, color safety & logic verified: {sb3_path}")


def main() -> None:
    sb3_path = Path(
        os.environ.get("SB3_OUTPUT", str(REPO_ROOT / "dist" / "nha-su-hoc-nhi.sb3"))
    )
    validate_mazes_and_clearance()
    validate_sb3_archive(sb3_path)
    print("ALL VALIDATION CHECKS PASSED!")


if __name__ == "__main__":
    main()
