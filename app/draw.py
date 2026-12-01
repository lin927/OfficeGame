"""把搭档画进画面。角色是原创的，不使用电影形象。"""

import math

from PIL import Image, ImageDraw, ImageFont

FONT_PATH = "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"


def load_font(size):
    return ImageFont.truetype(FONT_PATH, size)


def _ellipse(draw, box, fill, outline=None, width=1):
    draw.ellipse(box, fill=fill, outline=outline, width=width)


def _pop_scale(age, reacting):
    if age < 0.28:
        progress = age / 0.28
        scale = 0.35 + 0.85 * progress
    else:
        scale = 1.0 + 0.045 * math.sin(age * 5.5)
    if reacting:
        scale += 0.06
    return scale


def _character_anchor(width, height, shoulders):
    """人在画面哪一侧，搭档就站到另一侧的空白里。"""
    if shoulders is None:
        return int(width * 0.83), int(height * 0.56), 1
    center = (shoulders[0][0] + shoulders[1][0]) / 2
    if center < 0.58:
        return int(width * 0.83), int(height * 0.56), 1
    return int(width * 0.17), int(height * 0.56), -1


def _raised_wrist(points, width, height, facing):
    """找朝向搭档的那只抬起的手，用来画互动火花。"""
    if not points:
        return None
    wrists = []
    for index in (15, 16):
        if index not in points:
            continue
        x, y, visibility = points[index]
        if visibility < 0.45:
            continue
        wrists.append((x * width, y * height, y))
    if not wrists:
        return None
    raised = [item for item in wrists if item[2] < 0.62]
    pool = raised or wrists
    pool.sort(key=lambda item: item[0], reverse=(facing > 0))
    return pool[0][0], pool[0][1]


def _draw_cat(draw, cx, cy, scale, facing, age, reacting):
    s = 118 * scale
    paw_wave = math.sin(age * 14) * 0.55 if reacting else math.sin(age * 7) * 0.35
    body = (cx - s * 0.42, cy - s * 0.15, cx + s * 0.42, cy + s * 0.72)
    _ellipse(draw, body, "#ff8c42", "#c45c26", 3)
    # 尾巴朝身体外侧翘
    tail_dir = -facing
    x0, x1 = cx + tail_dir * s * 0.05, cx + tail_dir * s * 0.78
    draw.arc(
        [min(x0, x1), cy + s * 0.02, max(x0, x1), cy + s * 0.62],
        start=210 if tail_dir > 0 else 30,
        end=340 if tail_dir > 0 else 160,
        fill="#c45c26",
        width=max(3, int(6 * scale)),
    )
    head_box = (cx - s * 0.46, cy - s * 0.95, cx + s * 0.46, cy - s * 0.05)
    _ellipse(draw, head_box, "#ff9f1c", "#c45c26", 3)
    # 耳朵
    ear_h = s * 0.38
    draw.polygon(
        [(cx - s * 0.34, cy - s * 0.72), (cx - s * 0.12, cy - s * 0.72), (cx - s * 0.28, cy - s * 0.72 - ear_h)],
        fill="#ff8c42",
        outline="#c45c26",
    )
    draw.polygon(
        [(cx + s * 0.12, cy - s * 0.72), (cx + s * 0.34, cy - s * 0.72), (cx + s * 0.22, cy - s * 0.72 - ear_h)],
        fill="#ff8c42",
        outline="#c45c26",
    )
    draw.polygon(
        [(cx - s * 0.28, cy - s * 0.7), (cx - s * 0.16, cy - s * 0.7), (cx - s * 0.24, cy - s * 0.7 - ear_h * 0.45)],
        fill="#ffd6a5",
    )
    draw.polygon(
        [(cx + s * 0.16, cy - s * 0.7), (cx + s * 0.28, cy - s * 0.7), (cx + s * 0.2, cy - s * 0.7 - ear_h * 0.45)],
        fill="#ffd6a5",
    )
    eye_y = cy - s * 0.5
    look = -facing * s * 0.06
    _ellipse(draw, (cx - s * 0.22 + look, eye_y, cx - s * 0.08 + look, eye_y + s * 0.14), "#2b2118")
    _ellipse(draw, (cx + s * 0.08 + look, eye_y, cx + s * 0.22 + look, eye_y + s * 0.14), "#2b2118")
    _ellipse(draw, (cx - s * 0.06, cy - s * 0.34, cx + s * 0.06, cy - s * 0.24), "#e85d4c")
    # 朝向人的那只爪子在挥
    hand_x = cx - facing * s * 0.62
    hand_y = cy - s * 0.55 + paw_wave * s * 0.18
    draw.line([(cx - facing * s * 0.2, cy - s * 0.05), (hand_x, hand_y)], fill="#c45c26", width=max(4, int(7 * scale)))
    _ellipse(draw, (hand_x - s * 0.12, hand_y - s * 0.1, hand_x + s * 0.12, hand_y + s * 0.12), "#ffd6a5", "#c45c26", 2)
    other_x = cx + facing * s * 0.48
    other_y = cy + s * 0.18
    draw.line([(cx + facing * s * 0.15, cy + s * 0.05), (other_x, other_y)], fill="#c45c26", width=max(4, int(7 * scale)))
    _ellipse(draw, (other_x - s * 0.1, other_y - s * 0.08, other_x + s * 0.1, other_y + s * 0.1), "#ffd6a5", "#c45c26", 2)
    return hand_x, hand_y


def _draw_penguin(draw, cx, cy, scale, facing, age, reacting):
    s = 124 * scale
    flap = math.sin(age * 10) * (0.35 if reacting else 0.12)
    _ellipse(draw, (cx - s * 0.4, cy - s * 0.15, cx + s * 0.4, cy + s * 0.78), "#1b2838")
    _ellipse(draw, (cx - s * 0.24, cy + s * 0.02, cx + s * 0.24, cy + s * 0.62), "#f7f3ea")
    _ellipse(draw, (cx - s * 0.34, cy - s * 0.78, cx + s * 0.34, cy - s * 0.08), "#1b2838")
    _ellipse(draw, (cx - s * 0.2, cy - s * 0.58, cx + s * 0.2, cy - s * 0.16), "#f7f3ea")
    _ellipse(draw, (cx - s * 0.08, cy - s * 0.42, cx + s * 0.1, cy - s * 0.28), "#f4a261")
    eye_y = cy - s * 0.55
    _ellipse(draw, (cx - s * 0.16, eye_y, cx - s * 0.04, eye_y + s * 0.12), "#f7f3ea")
    _ellipse(draw, (cx + s * 0.04, eye_y, cx + s * 0.16, eye_y + s * 0.12), "#f7f3ea")
    _ellipse(draw, (cx - s * 0.13, eye_y + s * 0.03, cx - s * 0.07, eye_y + s * 0.09), "#1b2838")
    _ellipse(draw, (cx + s * 0.07, eye_y + s * 0.03, cx + s * 0.13, eye_y + s * 0.09), "#1b2838")
    # 双翅打开，朝人的一侧抬高一点，表示在接招
    near = -facing
    wing_lift = s * (0.28 + flap)
    near_tip = (cx + near * s * 0.78, cy - wing_lift)
    far_tip = (cx - near * s * 0.7, cy - s * 0.02 + flap * s)
    draw.polygon(
        [(cx + near * s * 0.12, cy), (cx + near * s * 0.18, cy + s * 0.28), near_tip],
        fill="#243447",
    )
    draw.polygon(
        [(cx - near * s * 0.12, cy + s * 0.05), (cx - near * s * 0.16, cy + s * 0.32), far_tip],
        fill="#243447",
    )
    _ellipse(draw, (cx - s * 0.22, cy + s * 0.68, cx - s * 0.02, cy + s * 0.84), "#e76f51")
    _ellipse(draw, (cx + s * 0.02, cy + s * 0.68, cx + s * 0.22, cy + s * 0.84), "#e76f51")
    return near_tip


def _draw_robot(draw, cx, cy, scale, facing, age, reacting):
    s = 112 * scale
    reach = s * (0.95 if reacting else 0.72)
    bob = math.sin(age * 8) * s * 0.04
    cy = cy + bob
    draw.rounded_rectangle(
        [cx - s * 0.4, cy - s * 0.05, cx + s * 0.4, cy + s * 0.7],
        radius=s * 0.12,
        fill="#d7e3ea",
        outline="#3d5a80",
        width=3,
    )
    draw.rounded_rectangle(
        [cx - s * 0.36, cy - s * 0.95, cx + s * 0.36, cy - s * 0.12],
        radius=s * 0.14,
        fill="#102033",
        outline="#3d5a80",
        width=3,
    )
    antenna_top = cy - s * 1.15 - (s * 0.08 if reacting else 0)
    draw.line([(cx, cy - s * 0.95), (cx, antenna_top)], fill="#3d5a80", width=3)
    _ellipse(draw, (cx - s * 0.07, antenna_top - s * 0.08, cx + s * 0.07, antenna_top + s * 0.06), "#ee6c4d")
    eye_color = "#7bdff2" if not reacting else "#ffe66d"
    _ellipse(draw, (cx - s * 0.2, cy - s * 0.68, cx - s * 0.05, cy - s * 0.52), eye_color)
    _ellipse(draw, (cx + s * 0.05, cy - s * 0.68, cx + s * 0.2, cy - s * 0.52), eye_color)
    # 朝人伸出的手臂
    hand_x = cx - facing * reach
    hand_y = cy - s * 0.02
    draw.line([(cx - facing * s * 0.28, cy + s * 0.05), (hand_x, hand_y)], fill="#3d5a80", width=max(5, int(8 * scale)))
    _ellipse(draw, (hand_x - s * 0.12, hand_y - s * 0.12, hand_x + s * 0.12, hand_y + s * 0.12), "#ee6c4d", "#3d5a80", 2)
    other_x = cx + facing * s * 0.48
    other_y = cy + s * 0.28
    draw.line([(cx + facing * s * 0.2, cy + s * 0.12), (other_x, other_y)], fill="#3d5a80", width=max(5, int(8 * scale)))
    _ellipse(draw, (other_x - s * 0.08, other_y - s * 0.08, other_x + s * 0.08, other_y + s * 0.08), "#d7e3ea", "#3d5a80", 2)
    return hand_x, hand_y


DRAWERS = {
    "cat": _draw_cat,
    "penguin": _draw_penguin,
    "robot": _draw_robot,
}


def _draw_spark(draw, origin, target, age):
    if origin is None or target is None:
        return
    x1, y1 = origin
    x2, y2 = target
    draw.line([(x1, y1), (x2, y2)], fill="#ffe08a", width=3)
    for step in range(5):
        t = (step + 1) / 6
        wobble = math.sin(age * 18 + step) * 8
        x = x1 + (x2 - x1) * t
        y = y1 + (y2 - y1) * t + wobble
        r = 4 + (step % 2) * 2
        _ellipse(draw, (x - r, y - r, x + r, y + r), "#ffb703")


def _draw_badge(draw, font, cx, top, name, pose_name):
    label = f"{name} · {pose_name}"
    box = draw.textbbox((0, 0), label, font=font)
    width = box[2] - box[0] + 22
    height = box[3] - box[1] + 12
    left = cx - width / 2
    draw.rounded_rectangle([left, top, left + width, top + height], radius=12, fill="#1a1c16")
    draw.text((left + 11, top + 4), label, font=font, fill="#fff7e8")


def render_frame(frame_bgr, read, game_state, source_label):
    """在一帧 BGR 画面上叠搭档、火花和字幕。返回 RGB 图像。"""
    import cv2

    rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
    image = Image.fromarray(rgb).convert("RGBA")
    width, height = image.size
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    title_font = load_font(28)
    small_font = load_font(20)
    badge_font = load_font(18)

    if source_label:
        tag = source_label
        box = draw.textbbox((0, 0), tag, font=small_font)
        tag_w = box[2] - box[0] + 20
        draw.rounded_rectangle([16, 14, 16 + tag_w, 46], radius=12, fill=(26, 28, 22, 220))
        draw.text((26, 18), tag, font=small_font, fill="#fff7e8")

    points = read.get("points") if read else None
    shoulders = None
    if points and 11 in points and 12 in points:
        shoulders = (points[11], points[12])

    character = game_state.get("character")
    hand = None
    if character and game_state.get("present"):
        cx, cy, facing = _character_anchor(width, height, shoulders)
        age = 0.0
        if game_state.get("appear_at") is not None and read.get("now") is not None:
            age = max(0.0, read["now"] - game_state["appear_at"])
        reacting = bool(game_state.get("reacting"))
        scale = _pop_scale(age, reacting)
        hop = int(10 * abs(math.sin(age * 13))) if reacting else 0
        # 脚下的圆，让角色从白墙上分离出来
        shadow = (cx - 78 * scale, cy + 78 * scale - hop, cx + 78 * scale, cy + 104 * scale - hop)
        _ellipse(draw, shadow, (26, 28, 22, 60))
        hand = DRAWERS[character["id"]](draw, cx, cy - hop, scale, facing, age, reacting)
        _draw_badge(draw, badge_font, cx, cy + 120 * scale - hop, character["name"], character["pose_name"])
        if reacting:
            wrist = _raised_wrist(points, width, height, facing)
            _draw_spark(draw, hand, wrist, age)
            burst = "对上了"
            box = draw.textbbox((0, 0), burst, font=title_font)
            bw = box[2] - box[0] + 28
            bx = cx - bw / 2
            by = cy - 205 * scale - hop
            draw.rounded_rectangle([bx, by, bx + bw, by + 42], radius=14, fill="#e85d04")
            draw.text((bx + 14, by + 4), burst, font=title_font, fill="#fff7e8")

    line = game_state.get("line") or ""
    bar_top = height - 64
    draw.rectangle([0, bar_top, width, height], fill=(26, 28, 22, 214))
    draw.text((20, bar_top + 16), line, font=title_font, fill="#fff7e8")
    score = f"互动 {game_state.get('score', 0)}"
    box = draw.textbbox((0, 0), score, font=small_font)
    draw.text((width - (box[2] - box[0]) - 20, bar_top + 20), score, font=small_font, fill="#ffb703")

    composed = Image.alpha_composite(image, overlay).convert("RGB")
    return composed
