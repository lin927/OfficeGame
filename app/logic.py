"""姿势分类和召唤规则。不依赖图像库，方便单独测试。"""

from collections import Counter

POSE_NAMES = {
    "idle": "自然站着",
    "both_up": "双手举起",
    "left_up": "单手举起",
    "right_up": "单手举起",
    "arms_out": "双手打开",
    "high_five": "向前伸手",
    "crown": "双手合十",
}

# 这些姿势才会召唤搭档。自然站着只用来重新武装下一次召唤。
ACTIVE_POSES = {"both_up", "left_up", "right_up", "arms_out", "high_five", "crown"}

# 搭档摆的姿势和玩家刚做的姿势故意错开。
CHARACTERS = [
    {
        "id": "cat",
        "name": "小猫",
        "pose": "wave",
        "pose_name": "单爪挥手",
    },
    {
        "id": "penguin",
        "name": "企鹅",
        "pose": "arms_out",
        "pose_name": "双翅打开",
    },
    {
        "id": "robot",
        "name": "机器人",
        "pose": "high_five",
        "pose_name": "伸手击掌",
    },
]


def classify_pose(points):
    """根据上半身关键点判断姿势。

    points: 序号 -> (x, y, visibility)，坐标是 0 到 1，y 越小越靠上。
    关键点序号沿用 MediaPipe Pose：0 鼻尖，11/12 肩，15/16 腕。
    """
    needed = (0, 11, 12, 15, 16)
    if any(i not in points for i in needed):
        return "idle"
    nose, left_shoulder, right_shoulder, left_wrist, right_wrist = (points[i] for i in needed)
    if left_shoulder[2] < 0.4 or right_shoulder[2] < 0.4:
        return "idle"

    shoulder_width = abs(right_shoulder[0] - left_shoulder[0]) + 1e-6

    def is_up(wrist, shoulder):
        return wrist[2] >= 0.45 and wrist[1] < shoulder[1] - 0.03

    def is_out(wrist, shoulder):
        return (
            wrist[2] >= 0.45
            and abs(wrist[0] - shoulder[0]) > shoulder_width * 0.9
            and abs(wrist[1] - shoulder[1]) < 0.2
        )

    left_up = is_up(left_wrist, left_shoulder)
    right_up = is_up(right_wrist, right_shoulder)
    left_out = is_out(left_wrist, left_shoulder)
    right_out = is_out(right_wrist, right_shoulder)

    if left_up and right_up:
        wrists_close = abs(left_wrist[0] - right_wrist[0]) < shoulder_width * 0.75
        above_head = left_wrist[1] < nose[1] - 0.02 and right_wrist[1] < nose[1] - 0.02
        if wrists_close and above_head:
            return "crown"
        return "both_up"
    if left_up or right_up:
        return "left_up" if left_up else "right_up"
    if left_out and right_out:
        return "arms_out"
    if left_out or right_out:
        return "high_five"
    return "idle"


class BuddyGame:
    """人换一个姿势，就换一个搭档站出来，并摆另一个姿势。"""

    def __init__(self, hold_seconds=2.7, cooldown_seconds=2.3):
        self.hold_seconds = hold_seconds
        self.cooldown_seconds = cooldown_seconds
        self.history = []
        self.previous = "idle"
        self.character_index = None
        self.appear_at = 0.0
        self.hide_at = 0.0
        self.react_until = 0.0
        self.cooldown_until = 0.0
        self.score = 0
        self.line = "换一个姿势，画面里会站出一个搭档"
        self._character = None
        self.summoned_pose = None

    def update(self, pose, now):
        self.history.append(pose)
        if len(self.history) > 5:
            self.history.pop(0)
        current = Counter(self.history).most_common(1)[0][0] if len(self.history) >= 3 else "idle"

        if (
            current != self.previous
            and current in ACTIVE_POSES
            and now >= self.cooldown_until
        ):
            self.character_index = self._next_character(current)
            self._character = CHARACTERS[self.character_index]
            self.appear_at = now
            self.hide_at = now + self.hold_seconds
            self.react_until = now + 1.15
            self.cooldown_until = now + self.cooldown_seconds
            self.summoned_pose = current
            self.score += 1
            self.line = (
                f"你换成「{POSE_NAMES[current]}」，"
                f"{self._character['name']}以「{self._character['pose_name']}」出现"
            )
        self.previous = current

        present = self._character is not None and now < self.hide_at
        if not present and self.score:
            self.line = "再换一个姿势，召唤下一个搭档"
        reacting = present and now < self.react_until
        # 举手只有一瞬间。搭档还在时，显示的是召唤它的那一招，避免卡片马上跳回「自然站着」。
        shown = self.summoned_pose if present and self.summoned_pose else current
        return {
            "present": present,
            "reacting": reacting,
            "character": self._character if present else None,
            "user_pose": shown,
            "user_pose_name": POSE_NAMES.get(shown, shown),
            "score": self.score,
            "line": self.line,
            "appear_at": self.appear_at if present else None,
        }

    def _next_character(self, user_pose):
        index = 0 if self.character_index is None else (self.character_index + 1) % len(CHARACTERS)
        if CHARACTERS[index]["pose"] == user_pose:
            index = (index + 1) % len(CHARACTERS)
        return index
