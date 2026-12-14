"""Level definitions, maze layouts, and Ngô Quyền historical quiz bank."""

from dataclasses import dataclass
from typing import List, Tuple, Set


@dataclass(frozen=True)
class QuizItem:
    id: str
    sprite_name: str
    icon_type: str
    level: int
    cell: Tuple[int, int]  # (col, row) 0-indexed from top-left
    question: str
    answer: str  # "A", "B", or "C"
    correct_msg: str
    wrong_explanation: str


@dataclass(frozen=True)
class MazeLevel:
    level_num: int
    backdrop_name: str
    title: str
    subtitle: str
    floor_color: str
    accent_color: str
    cols: int
    rows: int
    wall_thickness: int
    start_cell: Tuple[int, int]
    exit_cell: Tuple[int, int]
    exit_side: str  # "E", "W", "N", "S"
    # List of open passages between adjacent cells ((c1, r1), (c2, r2))
    passages: Tuple[Tuple[Tuple[int, int], Tuple[int, int]], ...]


# Playfield bounds in SVG coordinates (480x360 stage):
# Top HUD banner occupies y = 0..46
PLAY_X0 = 16
PLAY_Y0 = 50
PLAY_W = 448
PLAY_H = 300


def cell_center_svg(level: MazeLevel, col: int, row: int) -> Tuple[float, float]:
    cw = PLAY_W / level.cols
    ch = PLAY_H / level.rows
    return (PLAY_X0 + (col + 0.5) * cw, PLAY_Y0 + (row + 0.5) * ch)


def svg_to_scratch(svg_x: float, svg_y: float) -> Tuple[int, int]:
    return (round(svg_x - 240), round(180 - svg_y))


def cell_center_scratch(level: MazeLevel, col: int, row: int) -> Tuple[int, int]:
    sx, sy = cell_center_svg(level, col, row)
    return svg_to_scratch(sx, sy)


def _norm_edge(a: Tuple[int, int], b: Tuple[int, int]) -> Tuple[Tuple[int, int], Tuple[int, int]]:
    return (a, b) if a <= b else (b, a)


def passage_set(level: MazeLevel) -> Set[Tuple[Tuple[int, int], Tuple[int, int]]]:
    return {_norm_edge(a, b) for a, b in level.passages}


# ---------------------------------------------------------------------------
# Handcrafted, tested maze layouts (all spanning trees with fun branches)
# ---------------------------------------------------------------------------

# Level 1: 7 cols x 5 rows (cell = 64x60 px, wall = 10 px -> 54x50 inner corridor)
# Main route: (0,0)->(1,0)->(1,1)->(0,1)->(0,2)->(1,2)->(2,2)[Item1]->(2,1)->(2,0)
#   ->(3,0)->(4,0)->(4,1)[Item2]->(3,1)->(3,2)->(3,3)->(4,3)->(4,2)->(5,2)->(5,1)
#   ->(5,0)->(6,0)->(6,1)->(6,2)->(6,3)[Item3]->(5,3)->(5,4)->(6,4)[Exit East]
LEVEL_1 = MazeLevel(
    level_num=1,
    backdrop_name="man_1",
    title="MÀN 1: TUỔI TRẺ NGÔ QUYỀN",
    subtitle="Quê hương Đường Lâm & Ý chí diệt giặc",
    floor_color="#FDF6E3",
    accent_color="#8B5A2B",
    cols=7,
    rows=5,
    wall_thickness=10,
    start_cell=(0, 0),
    exit_cell=(6, 4),
    exit_side="E",
    passages=(
        # Main path
        ((0, 0), (1, 0)),
        ((1, 0), (1, 1)),
        ((1, 1), (0, 1)),
        ((0, 1), (0, 2)),
        ((0, 2), (1, 2)),
        ((1, 2), (2, 2)),
        ((2, 2), (2, 1)),
        ((2, 1), (2, 0)),
        ((2, 0), (3, 0)),
        ((3, 0), (4, 0)),
        ((4, 0), (4, 1)),
        ((4, 1), (3, 1)),
        ((3, 1), (3, 2)),
        ((3, 2), (3, 3)),
        ((3, 3), (4, 3)),
        ((4, 3), (4, 2)),
        ((4, 2), (5, 2)),
        ((5, 2), (5, 1)),
        ((5, 1), (5, 0)),
        ((5, 0), (6, 0)),
        ((6, 0), (6, 1)),
        ((6, 1), (6, 2)),
        ((6, 2), (6, 3)),
        ((6, 3), (5, 3)),
        ((5, 3), (5, 4)),
        ((5, 4), (6, 4)),
        # Dead-end branches to fill remaining cells nicely
        ((0, 2), (0, 3)),
        ((0, 3), (0, 4)),
        ((0, 4), (1, 4)),
        ((1, 4), (1, 3)),
        ((1, 3), (2, 3)),
        ((2, 3), (2, 4)),
        ((2, 4), (3, 4)),
        ((3, 4), (4, 4)),
    ),
)

# Level 2: 8 cols x 5 rows (cell = 56x60 px, wall = 10 px -> 46x50 inner corridor)
LEVEL_2 = MazeLevel(
    level_num=2,
    backdrop_name="man_2",
    title="MÀN 2: TRẬN BẠCH ĐẰNG 938",
    subtitle="Trận địa cọc ngầm đánh tan quân Nam Hán",
    floor_color="#EAF4F8",
    accent_color="#1D5B79",
    cols=8,
    rows=5,
    wall_thickness=10,
    start_cell=(0, 4),
    exit_cell=(7, 0),
    exit_side="E",
    passages=(
        # Main winding river path from bottom-left (0,4) to top-right (7,0)
        ((0, 4), (0, 3)),
        ((0, 3), (1, 3)),
        ((1, 3), (1, 4)),
        ((1, 4), (2, 4)),
        ((2, 4), (2, 3)),
        ((2, 3), (2, 2)),
        ((2, 2), (1, 2)),
        ((1, 2), (0, 2)),
        ((0, 2), (0, 1)),
        ((0, 1), (0, 0)),
        ((0, 0), (1, 0)),
        ((1, 0), (1, 1)),
        ((1, 1), (2, 1)),
        ((2, 1), (2, 0)),
        ((2, 0), (3, 0)),
        ((3, 0), (3, 1)),
        ((3, 1), (3, 2)),
        ((3, 2), (4, 2)),
        ((4, 2), (4, 3)),
        ((4, 3), (3, 3)),
        ((3, 3), (3, 4)),
        ((3, 4), (4, 4)),
        ((4, 4), (5, 4)),
        ((5, 4), (5, 3)),
        ((5, 3), (5, 2)),
        ((5, 2), (5, 1)),
        ((5, 1), (4, 1)),
        ((4, 1), (4, 0)),
        ((4, 0), (5, 0)),
        ((5, 0), (6, 0)),
        ((6, 0), (6, 1)),
        ((6, 1), (6, 2)),
        ((6, 2), (7, 2)),
        ((7, 2), (7, 1)),
        ((7, 1), (7, 0)),
        # Dead-end branches
        ((5, 4), (6, 4)),
        ((6, 4), (7, 4)),
        ((7, 4), (7, 3)),
        ((7, 3), (6, 3)),
    ),
)

# Level 3: 8 cols x 6 rows (cell = 56x50 px, wall = 8 px -> 48x42 inner corridor)
LEVEL_3 = MazeLevel(
    level_num=3,
    backdrop_name="man_3",
    title="MÀN 3: NGÔ VƯƠNG LÊN NGÔI",
    subtitle="Định đô Cổ Loa & Kỷ nguyên độc lập tự chủ",
    floor_color="#FBF3E4",
    accent_color="#8C4A19",
    cols=8,
    rows=6,
    wall_thickness=8,
    start_cell=(0, 0),
    exit_cell=(7, 5),
    exit_side="E",
    passages=(
        # Winding citadel maze from (0,0) to (7,5)
        ((0, 0), (0, 1)),
        ((0, 1), (1, 1)),
        ((1, 1), (1, 0)),
        ((1, 0), (2, 0)),
        ((2, 0), (2, 1)),
        ((2, 1), (2, 2)),
        ((2, 2), (1, 2)),
        ((1, 2), (0, 2)),
        ((0, 2), (0, 3)),
        ((0, 3), (0, 4)),
        ((0, 4), (1, 4)),
        ((1, 4), (1, 3)),
        ((1, 3), (2, 3)),
        ((2, 3), (3, 3)),
        ((3, 3), (3, 2)),
        ((3, 2), (3, 1)),
        ((3, 1), (3, 0)),
        ((3, 0), (4, 0)),
        ((4, 0), (5, 0)),
        ((5, 0), (5, 1)),
        ((5, 1), (4, 1)),
        ((4, 1), (4, 2)),
        ((4, 2), (4, 3)),
        ((4, 3), (4, 4)),
        ((4, 4), (3, 4)),
        ((3, 4), (2, 4)),
        ((2, 4), (2, 5)),
        ((2, 5), (3, 5)),
        ((3, 5), (4, 5)),
        ((4, 5), (5, 5)),
        ((5, 5), (5, 4)),
        ((5, 4), (5, 3)),
        ((5, 3), (5, 2)),
        ((5, 2), (6, 2)),
        ((6, 2), (6, 1)),
        ((6, 1), (6, 0)),
        ((6, 0), (7, 0)),
        ((7, 0), (7, 1)),
        ((7, 1), (7, 2)),
        ((7, 2), (7, 3)),
        ((7, 3), (6, 3)),
        ((6, 3), (6, 4)),
        ((6, 4), (7, 4)),
        ((7, 4), (7, 5)),
        # Branches
        ((0, 4), (0, 5)),
        ((0, 5), (1, 5)),
        ((6, 4), (6, 5)),
    ),
)

LEVELS: Tuple[MazeLevel, ...] = (LEVEL_1, LEVEL_2, LEVEL_3)


# ---------------------------------------------------------------------------
# 9 Historical Collectible Items (3 per level) about Ngô Quyền
# ---------------------------------------------------------------------------
QUIZ_ITEMS: Tuple[QuizItem, ...] = (
    # --- LEVEL 1 ---
    QuizItem(
        id="item_1",
        sprite_name="VP1 - Cuộn sử Đường Lâm",
        icon_type="scroll",
        level=1,
        cell=(2, 2),
        question=(
            "Câu 1 (Màn 1): Ngô Quyền quê ở đâu? "
            "A. Đường Lâm (Sơn Tây, Hà Nội) | B. Hoa Lư (Ninh Bình) | C. Cổ Loa (Đông Anh). "
            "Hãy nhập A, B hoặc C:"
        ),
        answer="A",
        correct_msg="Chính xác! Ngô Quyền sinh năm 898 tại châu Đường Lâm. Em thu thập được Cuộn sử Đường Lâm!",
        wrong_explanation=(
            "Sai rồi! Đáp án đúng là A (Đường Lâm). Vì Ngô Quyền sinh năm 898 tại châu Đường Lâm "
            "(nay thuộc Sơn Tây, Hà Nội) – vùng đất 'hai vua' nổi tiếng. Trò chơi dừng tại đây!"
        ),
    ),
    QuizItem(
        id="item_2",
        sprite_name="VP2 - Ấn tướng quân",
        icon_type="seal",
        level=1,
        cell=(4, 1),
        question=(
            "Câu 2 (Màn 1): Ngô Quyền là bộ tướng tài giỏi và con rể của vị anh hùng nào? "
            "A. Khúc Thừa Dụ | B. Dương Đình Nghệ | C. Đinh Bộ Lĩnh. "
            "Hãy nhập A, B hoặc C:"
        ),
        answer="B",
        correct_msg="Tuyệt vời! Ngô Quyền là con rể và tướng tin cậy của Dương Đình Nghệ. Nhận Ấn tướng quân!",
        wrong_explanation=(
            "Sai rồi! Đáp án đúng là B (Dương Đình Nghệ). Vì Ngô Quyền được Dương Đình Nghệ gả con gái "
            "và giao trọng trách trấn giữ Ái Châu (Thanh Hóa). Trò chơi dừng tại đây!"
        ),
    ),
    QuizItem(
        id="item_3",
        sprite_name="VP3 - Thanh kiếm lệnh",
        icon_type="sword",
        level=1,
        cell=(6, 3),
        question=(
            "Câu 3 (Màn 1): Năm 938, Ngô Quyền kéo quân ra Bắc để trừng trị kẻ phản bội nào đã sát hại Dương Đình Nghệ? "
            "A. Kiều Công Tiễn | B. Lưu Hoằng Tháo | C. Tô Định. "
            "Hãy nhập A, B hoặc C:"
        ),
        answer="A",
        correct_msg="Xuất sắc! Ngô Quyền đã trừng trị Kiều Công Tiễn và chuẩn bị đón đánh quân Nam Hán!",
        wrong_explanation=(
            "Sai rồi! Đáp án đúng là A (Kiều Công Tiễn). Vì Kiều Công Tiễn đã sát hại Dương Đình Nghệ "
            "để đoạt chức Tiết độ sứ rồi cầu cứu quân Nam Hán xâm lược nước ta. Trò chơi dừng tại đây!"
        ),
    ),
    # --- LEVEL 2 ---
    QuizItem(
        id="item_4",
        sprite_name="VP4 - Cọc gỗ bịt sắt",
        icon_type="stake",
        level=2,
        cell=(1, 1),
        question=(
            "Câu 4 (Màn 2): Ngô Quyền đã dùng kế sách độc đáo gì để đánh bại thủy quân Nam Hán trên sông Bạch Đằng? "
            "A. Đánh hỏa công | B. Đóng cọc gỗ đầu bịt sắt nhọn lợi dụng thủy triều | C. Đào hầm địa đạo. "
            "Hãy nhập A, B hoặc C:"
        ),
        answer="B",
        correct_msg="Chính xác! Trận địa cọc ngầm lợi dụng thủy triều là thiên tài quân sự của Ngô Quyền!",
        wrong_explanation=(
            "Sai rồi! Đáp án đúng là B. Vì Ngô Quyền cho đóng cọc gỗ đầu bịt sắt nhọn dưới lòng sông Bạch Đằng, "
            "nhử thuyền giặc vào lúc nước triều lên và phản công khi nước rút. Trò chơi dừng tại đây!"
        ),
    ),
    QuizItem(
        id="item_5",
        sprite_name="VP5 - Chiến thuyền Bạch Đằng",
        icon_type="ship",
        level=2,
        cell=(4, 3),
        question=(
            "Câu 5 (Màn 2): Chiến thắng sông Bạch Đằng lừng lẫy của Ngô Quyền diễn ra vào năm nào? "
            "A. Năm 905 | B. Năm 938 | C. Năm 968. "
            "Hãy nhập A, B hoặc C:"
        ),
        answer="B",
        correct_msg="Quá giỏi! Năm 938 là mốc son chói lọi trên dòng sông Bạch Đằng lịch sử!",
        wrong_explanation=(
            "Sai rồi! Đáp án đúng là B (Năm 938). Vì cuối năm 938, quân dân ta dưới sự chỉ huy của Ngô Quyền "
            "đã đại thắng quân Nam Hán trên sông Bạch Đằng. Trò chơi dừng tại đây!"
        ),
    ),
    QuizItem(
        id="item_6",
        sprite_name="VP6 - Cờ chiến thắng",
        icon_type="flag",
        level=2,
        cell=(6, 1),
        question=(
            "Câu 6 (Màn 2): Viên tướng chỉ huy thủy quân Nam Hán đã tử trận trên sông Bạch Đằng năm 938 là ai? "
            "A. Lưu Hoằng Tháo | B. Thoát Hoan | C. Mã Viện. "
            "Hãy nhập A, B hoặc C:"
        ),
        answer="A",
        correct_msg="Đúng rồi! Lưu Hoằng Tháo tử trận, vua Nam Hán đành phải bãi binh rút quân!",
        wrong_explanation=(
            "Sai rồi! Đáp án đúng là A (Lưu Hoằng Tháo). Vì Thái tử Nam Hán là Lưu Hoằng Tháo cầm quân xâm lược "
            "đã bị mắc bẫy cọc ngầm và tử trận trên sông Bạch Đằng. Trò chơi dừng tại đây!"
        ),
    ),
    # --- LEVEL 3 ---
    QuizItem(
        id="item_7",
        sprite_name="VP7 - Vương miện nhà Ngô",
        icon_type="crown",
        level=3,
        cell=(1, 3),
        question=(
            "Câu 7 (Màn 3): Sau chiến thắng Bạch Đằng, Ngô Quyền xưng vương vào năm nào và đóng đô ở đâu? "
            "A. Năm 939 ở Cổ Loa | B. Năm 938 ở Thăng Long | C. Năm 944 ở Hoa Lư. "
            "Hãy nhập A, B hoặc C:"
        ),
        answer="A",
        correct_msg="Chính xác! Mùa xuân năm 939, Ngô Quyền xưng Vương và chọn Cổ Loa làm kinh đô!",
        wrong_explanation=(
            "Sai rồi! Đáp án đúng là A (Năm 939 ở Cổ Loa). Vì mùa xuân năm 939, Ngô Quyền bỏ chức Tiết độ sứ, "
            "xưng Ngô Vương và đóng đô ở Cổ Loa (Đông Anh, Hà Nội). Trò chơi dừng tại đây!"
        ),
    ),
    QuizItem(
        id="item_8",
        sprite_name="VP8 - Trống đồng độc lập",
        icon_type="drum",
        level=3,
        cell=(4, 1),
        question=(
            "Câu 8 (Màn 3): Ý nghĩa lịch sử vĩ đại nhất của chiến thắng Bạch Đằng năm 938 là gì? "
            "A. Mở rộng bờ cõi về phương Nam | B. Chấm dứt hơn 1000 năm Bắc thuộc, mở ra kỷ nguyên độc lập lâu dài | C. Lập ra nhà Lý. "
            "Hãy nhập A, B hoặc C:"
        ),
        answer="B",
        correct_msg="Tuyệt vời! Chiến thắng Bạch Đằng 938 mở ra kỷ nguyên độc lập tự chủ lâu dài cho dân tộc!",
        wrong_explanation=(
            "Sai rồi! Đáp án đúng là B. Vì chiến thắng Bạch Đằng năm 938 đã chấm dứt hoàn toàn hơn 1000 năm "
            "Bắc thuộc, khẳng định nền độc lập tự chủ lâu dài của nước ta. Trò chơi dừng tại đây!"
        ),
    ),
    QuizItem(
        id="item_9",
        sprite_name="VP9 - Bia sử Ngô Vương",
        icon_type="stele",
        level=3,
        cell=(6, 2),
        question=(
            "Câu 9 (Màn 3): Nhân dân và sử sách tôn vinh Ngô Quyền với danh hiệu cao quý nào? "
            "A. Quốc công Tiết chế | B. Tiền Ngô Vương - Vị tổ trung hưng của dân tộc | C. Vạn Thắng Vương. "
            "Hãy nhập A, B hoặc C:"
        ),
        answer="B",
        correct_msg="Xuất sắc! Ngô Quyền được tôn vinh là Tiền Ngô Vương – Vị tổ trung hưng của dân tộc Việt Nam!",
        wrong_explanation=(
            "Sai rồi! Đáp án đúng là B (Tiền Ngô Vương - Vị tổ trung hưng). Sử gia Lê Văn Hưu và Phan Bội Châu "
            "đều ca ngợi Ngô Quyền là vị tổ trung hưng của dân tộc ta. Trò chơi dừng tại đây!"
        ),
    ),
)
