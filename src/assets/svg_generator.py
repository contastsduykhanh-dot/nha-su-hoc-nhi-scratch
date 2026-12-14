"""SVG artwork generators for backdrops, player sprite, and collectible historical relics."""

from typing import List, Tuple
from xml.sax.saxutils import escape

from src.data.levels import (
    MazeLevel,
    PLAY_X0,
    PLAY_Y0,
    PLAY_W,
    PLAY_H,
    cell_center_svg,
    passage_set,
)


Rect = Tuple[float, float, float, float]  # (x, y, w, h)


def compute_maze_geometry(level: MazeLevel) -> Tuple[List[Rect], Rect]:
    """Return (black_wall_rects, red_exit_rect) in 480x360 SVG coordinates."""
    cw = PLAY_W / level.cols
    ch = PLAY_H / level.rows
    t = float(level.wall_thickness)
    half_t = t / 2.0
    passages = passage_set(level)

    walls: List[Rect] = []
    red_exit: Rect = (0.0, 0.0, 0.0, 0.0)

    def has_passage(a: Tuple[int, int], b: Tuple[int, int]) -> bool:
        edge = (a, b) if a <= b else (b, a)
        return edge in passages

    # Horizontal walls (rows 0..level.rows)
    for r in range(level.rows + 1):
        y = PLAY_Y0 + r * ch - half_t
        for c in range(level.cols):
            x = PLAY_X0 + c * cw - half_t
            w = cw + t
            is_exit = (
                (r == 0 and level.exit_side == "N" and level.exit_cell == (c, 0))
                or (
                    r == level.rows
                    and level.exit_side == "S"
                    and level.exit_cell == (c, level.rows - 1)
                )
            )
            if is_exit:
                # Leave inner corridor opening as solid red finish bar
                red_exit = (PLAY_X0 + c * cw + half_t, y, cw - t, t)
                continue

            if r == 0 or r == level.rows:
                walls.append((x, y, w, t))
            else:
                if not has_passage((c, r - 1), (c, r)):
                    walls.append((x, y, w, t))

    # Vertical walls (cols 0..level.cols)
    for c in range(level.cols + 1):
        x = PLAY_X0 + c * cw - half_t
        for r in range(level.rows):
            y = PLAY_Y0 + r * ch - half_t
            h = ch + t
            is_exit = (
                (c == 0 and level.exit_side == "W" and level.exit_cell == (0, r))
                or (
                    c == level.cols
                    and level.exit_side == "E"
                    and level.exit_cell == (level.cols - 1, r)
                )
            )
            if is_exit:
                red_exit = (x, PLAY_Y0 + r * ch + half_t, t, ch - t)
                continue

            if c == 0 or c == level.cols:
                walls.append((x, y, t, h))
            else:
                if not has_passage((c - 1, r), (c, r)):
                    walls.append((x, y, t, h))

    # Add corner pillar caps at all grid intersections so wall corners are crisp
    for r in range(level.rows + 1):
        for c in range(level.cols + 1):
            # Only add corner if at least one adjacent boundary/wall touches it
            px = PLAY_X0 + c * cw - half_t
            py = PLAY_Y0 + r * ch - half_t
            if r == 0 or r == level.rows or c == 0 or c == level.cols:
                walls.append((px, py, t, t))

    return walls, red_exit


def generate_maze_backdrop_svg(level: MazeLevel) -> str:
    """Generate a 480x360 SVG maze backdrop.

    Strict color invariant:
      - #000000 is ONLY used for maze walls.
      - #FF0000 is ONLY used for the red finish edge ("cạnh màu đỏ").
    """
    walls, red_exit = compute_maze_geometry(level)
    start_sx, start_sy = cell_center_svg(level, *level.start_cell)
    exit_sx, exit_sy = cell_center_svg(level, *level.exit_cell)

    cw = PLAY_W / level.cols
    ch = PLAY_H / level.rows

    # Subtle decorative grid floor lines (soft tinted color, never black)
    grid_lines: List[str] = []
    for c in range(1, level.cols):
        gx = PLAY_X0 + c * cw
        grid_lines.append(
            f'<line x1="{gx:.1f}" y1="{PLAY_Y0}" x2="{gx:.1f}" y2="{PLAY_Y0 + PLAY_H}" '
            f'stroke="#D8CDB8" stroke-width="1" stroke-dasharray="3,4" opacity="0.55"/>'
        )
    for r in range(1, level.rows):
        gy = PLAY_Y0 + r * ch
        grid_lines.append(
            f'<line x1="{PLAY_X0}" y1="{gy:.1f}" x2="{PLAY_X0 + PLAY_W}" y2="{gy:.1f}" '
            f'stroke="#D8CDB8" stroke-width="1" stroke-dasharray="3,4" opacity="0.55"/>'
        )

    wall_rects = "\n    ".join(
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="#000000" stroke="none"/>'
        for x, y, w, h in walls
    )
    rx, ry, rw, rh = red_exit

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="480" height="360" viewBox="0 0 480 360">
  <!-- Outer parchment background -->
  <rect x="0" y="0" width="480" height="360" fill="#EFE4CC"/>

  <!-- Top HUD Banner (space on left/right for Scratch monitors, title centered) -->
  <rect x="0" y="0" width="480" height="42" fill="#3E2C23"/>
  <rect x="0" y="40" width="480" height="3" fill="#C99738"/>
  <text x="240" y="19" text-anchor="middle" font-family="Sans Serif, Arial, sans-serif"
        font-size="13" font-weight="bold" fill="#FCE9B5">{escape(level.title)}</text>
  <text x="240" y="34" text-anchor="middle" font-family="Sans Serif, Arial, sans-serif"
        font-size="9.5" fill="#E3D5BA">{escape(level.subtitle)}</text>

  <!-- Maze walkable floor -->
  <rect x="{PLAY_X0}" y="{PLAY_Y0}" width="{PLAY_W}" height="{PLAY_H}" fill="{level.floor_color}"/>
  <g id="floor-grid">
    {"".join(grid_lines)}
  </g>

  <!-- Start marker pad (soft green) -->
  <g id="start-pad">
    <circle cx="{start_sx:.1f}" cy="{start_sy:.1f}" r="18" fill="#D4EDDA" stroke="#2E7D32" stroke-width="1.5" opacity="0.85"/>
    <text x="{start_sx:.1f}" y="{start_sy + 21:.1f}" text-anchor="middle" font-family="Sans Serif, Arial, sans-serif"
          font-size="7.5" font-weight="bold" fill="#256029">XUẤT PHÁT</text>
  </g>

  <!-- Exit direction hint (soft gold, NOT pure red) -->
  <g id="exit-hint">
    <circle cx="{exit_sx:.1f}" cy="{exit_sy:.1f}" r="14" fill="#FDEBD0" stroke="#B75B2B" stroke-width="1.5" stroke-dasharray="2,2" opacity="0.85"/>
    <text x="{exit_sx:.1f}" y="{exit_sy + 3:.1f}" text-anchor="middle" font-family="Sans Serif, Arial, sans-serif"
          font-size="8" font-weight="bold" fill="#9C3D18">ĐÍCH</text>
  </g>

  <!-- Pure black (#000000) maze walls -->
  <g id="maze-walls">
    {wall_rects}
  </g>

  <!-- Pure red (#FF0000) finish edge ("cạnh màu đỏ") -->
  <g id="red-finish-edge">
    <rect x="{rx:.1f}" y="{ry:.1f}" width="{rw:.1f}" height="{rh:.1f}" fill="#FF0000" stroke="none"/>
  </g>
</svg>
'''
    return svg


def generate_victory_backdrop_svg() -> str:
    """Generate a celebratory 480x360 Victory backdrop ("Hình nền chiến thắng")."""
    return '''<svg xmlns="http://www.w3.org/2000/svg" width="480" height="360" viewBox="0 0 480 360">
  <defs>
    <linearGradient id="vbg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#FFF7DC"/>
      <stop offset="55%" stop-color="#FDE39C"/>
      <stop offset="100%" stop-color="#E8B858"/>
    </linearGradient>
    <radialGradient id="sun" cx="50%" cy="35%" r="55%">
      <stop offset="0%" stop-color="#FFFDF2" stop-opacity="0.9"/>
      <stop offset="100%" stop-color="#F5C24C" stop-opacity="0"/>
    </radialGradient>
  </defs>

  <rect x="0" y="0" width="480" height="360" fill="url(#vbg)"/>
  <rect x="0" y="0" width="480" height="360" fill="url(#sun)"/>

  <!-- Decorative border frame -->
  <rect x="14" y="14" width="452" height="332" rx="14" fill="none" stroke="#9A5B13" stroke-width="4"/>
  <rect x="22" y="22" width="436" height="316" rx="10" fill="none" stroke="#D49A2A" stroke-width="2" stroke-dasharray="6,4"/>

  <!-- Bronze drum inspired sunburst behind trophy -->
  <circle cx="240" cy="112" r="56" fill="#FCE9A8" stroke="#C6861E" stroke-width="2.5"/>
  <circle cx="240" cy="112" r="44" fill="none" stroke="#C6861E" stroke-width="1.5" stroke-dasharray="4,4"/>

  <!-- Golden Trophy -->
  <path d="M216 84 H264 L258 118 C256 130 248 136 240 136 C232 136 224 130 222 118 Z"
        fill="#E5A21B" stroke="#7D4E0B" stroke-width="2.5"/>
  <path d="M216 90 C202 90 202 112 218 114" fill="none" stroke="#7D4E0B" stroke-width="3"/>
  <path d="M264 90 C278 90 278 112 262 114" fill="none" stroke="#7D4E0B" stroke-width="3"/>
  <rect x="234" y="136" width="12" height="16" fill="#C98812" stroke="#7D4E0B" stroke-width="2"/>
  <rect x="220" y="152" width="40" height="10" rx="3" fill="#8C5311"/>
  <!-- Star on trophy -->
  <polygon points="240,94 244,104 254,104 246,110 249,120 240,114 231,120 234,110 226,104 236,104"
           fill="#FFF5C2"/>

  <!-- Festive confetti dots (safe colors, never pure red/black) -->
  <circle cx="72" cy="70" r="6" fill="#C94A29"/>
  <circle cx="96" cy="108" r="4.5" fill="#2E7D32"/>
  <circle cx="408" cy="74" r="6" fill="#1E6091"/>
  <circle cx="386" cy="112" r="4.5" fill="#C94A29"/>
  <circle cx="122" cy="54" r="4" fill="#B87314"/>
  <circle cx="358" cy="54" r="4" fill="#2E7D32"/>

  <!-- Main Victory Title -->
  <text x="240" y="198" text-anchor="middle" font-family="Sans Serif, Arial, sans-serif"
        font-size="30" font-weight="bold" fill="#8C2D19">CHIẾN THẮNG!</text>
  <text x="240" y="226" text-anchor="middle" font-family="Sans Serif, Arial, sans-serif"
        font-size="16" font-weight="bold" fill="#4A2E14">NHÀ SỬ HỌC NHÍ XUẤT SẮC</text>

  <!-- Subtitle ribbon -->
  <rect x="64" y="242" width="352" height="36" rx="18" fill="#8C2D19"/>
  <text x="240" y="264" text-anchor="middle" font-family="Sans Serif, Arial, sans-serif"
        font-size="12.5" font-weight="bold" fill="#FFF3C4">
    Hoàn thành hành trình lịch sử Ngô Quyền (938 - 944)
  </text>

  <text x="240" y="308" text-anchor="middle" font-family="Sans Serif, Arial, sans-serif"
        font-size="11" fill="#5A3E24">
    Nhấn lá cờ xanh để chinh phục lại Mê cung lịch sử!
  </text>
</svg>
'''


def generate_gameover_backdrop_svg() -> str:
    """Generate a clean 480x360 Game Over backdrop when a wrong answer stops the game."""
    return '''<svg xmlns="http://www.w3.org/2000/svg" width="480" height="360" viewBox="0 0 480 360">
  <defs>
    <linearGradient id="gbg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#F7ECE4"/>
      <stop offset="100%" stop-color="#E5D1C5"/>
    </linearGradient>
  </defs>
  <rect x="0" y="0" width="480" height="360" fill="url(#gbg)"/>
  <rect x="18" y="18" width="444" height="324" rx="14" fill="#FFFBF6" stroke="#8C4A32" stroke-width="3"/>

  <!-- Scroll / Book icon -->
  <rect x="206" y="64" width="68" height="54" rx="8" fill="#C97B4B" stroke="#6E3B20" stroke-width="2.5"/>
  <line x1="240" y1="68" x2="240" y2="114" stroke="#FFF4E6" stroke-width="2.5"/>
  <line x1="215" y1="80" x2="233" y2="80" stroke="#FFF4E6" stroke-width="2"/>
  <line x1="215" y1="90" x2="233" y2="90" stroke="#FFF4E6" stroke-width="2"/>
  <line x1="247" y1="80" x2="265" y2="80" stroke="#FFF4E6" stroke-width="2"/>
  <line x1="247" y1="90" x2="265" y2="90" stroke="#FFF4E6" stroke-width="2"/>

  <text x="240" y="158" text-anchor="middle" font-family="Sans Serif, Arial, sans-serif"
        font-size="26" font-weight="bold" fill="#8C2F1C">DỪNG CHƠI!</text>
  <text x="240" y="190" text-anchor="middle" font-family="Sans Serif, Arial, sans-serif"
        font-size="14" font-weight="bold" fill="#4A3224">
    Câu trả lời lịch sử chưa chính xác rồi!
  </text>
  <text x="240" y="220" text-anchor="middle" font-family="Sans Serif, Arial, sans-serif"
        font-size="12" fill="#5E4534">
    Em hãy đọc kỹ lời giải thích về Ngô Quyền vừa hiện ra
  </text>
  <text x="240" y="240" text-anchor="middle" font-family="Sans Serif, Arial, sans-serif"
        font-size="12" fill="#5E4534">
    để ghi nhớ kiến thức lịch sử thật chắc nhé!
  </text>

  <rect x="115" y="268" width="250" height="36" rx="18" fill="#2E6F40"/>
  <text x="240" y="291" text-anchor="middle" font-family="Sans Serif, Arial, sans-serif"
        font-size="13" font-weight="bold" fill="#FFFFFF">
    Nhấn cờ xanh để thử lại từ Màn 1
  </text>
</svg>
'''


def generate_player_svg(step: int = 0) -> str:
    """Generate a compact 24x24 SVG sprite for 'Nhà sử học nhí'."""
    foot_dx = 1.5 if step == 1 else 0.0
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24">
  <!-- Soft outer glow/shadow -->
  <circle cx="12" cy="12.5" r="10.5" fill="#FFFDF5" opacity="0.5"/>
  <!-- Scholar robe (Áo dài xanh) -->
  <path d="M6.5 14 C6.5 11.5 17.5 11.5 17.5 14 L18.5 21 H5.5 Z"
        fill="#2563EB" stroke="#1E3A8A" stroke-width="1.2"/>
  <!-- Golden collar sash -->
  <path d="M10 12.5 L12 16 L14 12.5" fill="none" stroke="#F59E0B" stroke-width="1.5"/>
  <!-- Feet -->
  <circle cx="{9.2 + foot_dx:.1f}" cy="21.5" r="1.7" fill="#5C3D2E"/>
  <circle cx="{14.8 - foot_dx:.1f}" cy="21.5" r="1.7" fill="#5C3D2E"/>
  <!-- Head -->
  <circle cx="12" cy="9.2" r="4.6" fill="#FCD5B5" stroke="#8C5A3C" stroke-width="1"/>
  <!-- Eyes & smile (dark brown, NOT #000000) -->
  <circle cx="10.5" cy="9.0" r="0.8" fill="#2E221D"/>
  <circle cx="13.5" cy="9.0" r="0.8" fill="#2E221D"/>
  <path d="M10.4 11.0 Q12 12.2 13.6 11.0" fill="none" stroke="#8C3D2B" stroke-width="1" stroke-linecap="round"/>
  <!-- Traditional Vietnamese scholar cap (Mũ trạng nguyên nhỏ) -->
  <path d="M6.5 6.8 Q12 2.2 17.5 6.8 Z" fill="#B45309" stroke="#78350F" stroke-width="1"/>
  <rect x="6.5" y="5.8" width="11" height="1.8" rx="0.8" fill="#F59E0B"/>
  <circle cx="12" cy="3.6" r="1.2" fill="#FBBF24"/>
  <!-- Little magnifying glass on right hand -->
  <circle cx="19.5" cy="15.2" r="2.3" fill="#BFDBFE" stroke="#92400E" stroke-width="1.1"/>
  <line x1="18.0" y1="16.8" x2="16.5" y2="18.5" stroke="#92400E" stroke-width="1.3" stroke-linecap="round"/>
</svg>
'''


def generate_item_svg(icon_type: str) -> str:
    """Generate a 26x26 SVG sprite for a historical collectible item."""
    icons = {
        "scroll": '''
  <rect x="6.5" y="7" width="13" height="12" rx="1.5" fill="#FEF3C7" stroke="#92400E" stroke-width="1.4"/>
  <rect x="5" y="5.5" width="16" height="2.6" rx="1.2" fill="#B45309"/>
  <rect x="5" y="17.9" width="16" height="2.6" rx="1.2" fill="#B45309"/>
  <line x1="9" y1="10.5" x2="17" y2="10.5" stroke="#92400E" stroke-width="1.2"/>
  <line x1="9" y1="13" x2="16" y2="13" stroke="#92400E" stroke-width="1.2"/>
  <line x1="9" y1="15.5" x2="14.5" y2="15.5" stroke="#92400E" stroke-width="1.2"/>
''',
        "seal": '''
  <rect x="6.5" y="13.5" width="13" height="6.5" rx="1.2" fill="#D97706" stroke="#78350F" stroke-width="1.3"/>
  <path d="M9.5 13.5 C9.5 8 16.5 8 16.5 13.5" fill="#F59E0B" stroke="#78350F" stroke-width="1.3"/>
  <circle cx="13" cy="9.5" r="2" fill="#FDE68A" stroke="#78350F" stroke-width="1"/>
  <line x1="8.5" y1="17" x2="17.5" y2="17" stroke="#FEF3C7" stroke-width="1.2"/>
''',
        "sword": '''
  <line x1="7" y1="19" x2="18.5" y2="7.5" stroke="#475569" stroke-width="2.8" stroke-linecap="round"/>
  <line x1="8.5" y1="17.5" x2="18.5" y2="7.5" stroke="#E2E8F0" stroke-width="1.4" stroke-linecap="round"/>
  <line x1="8" y1="14" x2="12" y2="18" stroke="#D97706" stroke-width="2.5" stroke-linecap="round"/>
  <circle cx="6.5" cy="19.5" r="1.8" fill="#B45309"/>
''',
        "stake": '''
  <polygon points="13,4.5 16.5,10 15.5,21 10.5,21 9.5,10" fill="#8B5A2B" stroke="#4A2E14" stroke-width="1.3"/>
  <polygon points="13,4.5 16.2,9.8 9.8,9.8" fill="#94A3B8" stroke="#334155" stroke-width="1.2"/>
  <path d="M5.5 19.5 Q9.2 17.5 13 19.5 Q16.8 21.5 20.5 19.5" fill="none" stroke="#2563EB" stroke-width="1.8"/>
''',
        "ship": '''
  <path d="M5.5 15.5 H20.5 L18.5 20 H7.5 Z" fill="#92400E" stroke="#451A03" stroke-width="1.2"/>
  <line x1="13" y1="6" x2="13" y2="15.5" stroke="#78350F" stroke-width="1.5"/>
  <path d="M13 6.5 L19.5 13.5 H13 Z" fill="#FEF3C7" stroke="#B45309" stroke-width="1.1"/>
  <path d="M12.5 8 L7.5 13.5 H12.5 Z" fill="#FDE68A" stroke="#B45309" stroke-width="1.1"/>
''',
        "flag": '''
  <line x1="8" y1="5.5" x2="8" y2="21" stroke="#78350F" stroke-width="2" stroke-linecap="round"/>
  <path d="M9 6.5 L20 9.5 L9 14 Z" fill="#C94A29" stroke="#7C2D12" stroke-width="1.2"/>
  <polygon points="13,9.2 13.7,10.7 15.3,10.7 14,11.6 14.5,13 13,12.1 11.5,13 12,11.6 10.7,10.7 12.3,10.7"
           fill="#FDE047"/>
''',
        "crown": '''
  <path d="M5.5 17.5 L7 9.5 L10.5 13 L13 7.5 L15.5 13 L19 9.5 L20.5 17.5 Z"
        fill="#F59E0B" stroke="#78350F" stroke-width="1.3" stroke-linejoin="round"/>
  <rect x="6" y="17.5" width="14" height="2.6" rx="1" fill="#B45309"/>
  <circle cx="13" cy="14.5" r="1.4" fill="#C94A29"/>
''',
        "drum": '''
  <ellipse cx="13" cy="13" rx="7.5" ry="7.5" fill="#D97706" stroke="#78350F" stroke-width="1.4"/>
  <ellipse cx="13" cy="13" rx="4.8" ry="4.8" fill="#FDE68A" stroke="#92400E" stroke-width="1"/>
  <polygon points="13,9 14,12 17,13 14,14 13,17 12,14 9,13 12,12" fill="#92400E"/>
''',
        "stele": '''
  <path d="M8 20.5 V10 C8 6.8 18 6.8 18 10 V20.5 Z" fill="#94A3B8" stroke="#334155" stroke-width="1.3"/>
  <rect x="6.5" y="19.5" width="13" height="2.4" rx="1" fill="#64748B"/>
  <line x1="10.2" y1="11.5" x2="15.8" y2="11.5" stroke="#1E293B" stroke-width="1.2"/>
  <line x1="10.2" y1="14.2" x2="15.8" y2="14.2" stroke="#1E293B" stroke-width="1.2"/>
  <line x1="10.8" y1="16.8" x2="15.2" y2="16.8" stroke="#1E293B" stroke-width="1.2"/>
''',
    }
    body = icons.get(icon_type, icons["scroll"])
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="26" height="26" viewBox="0 0 26 26">
  <circle cx="13" cy="13" r="11.8" fill="#FFFBEB" stroke="#D97706" stroke-width="1.8"/>
  {body.strip()}
</svg>
'''
