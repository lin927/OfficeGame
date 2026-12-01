import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.logic import BuddyGame, classify_pose


def _blank():
    return {index: (0.5, 0.7, 1.0) for index in range(33)}


class ClassifyTests(unittest.TestCase):
    def test_both_hands_up(self):
        points = _blank()
        points[0] = (0.5, 0.42, 1)
        points[11] = (0.42, 0.52, 1)
        points[12] = (0.58, 0.52, 1)
        points[15] = (0.36, 0.30, 1)
        points[16] = (0.64, 0.30, 1)
        self.assertEqual(classify_pose(points), "both_up")

    def test_arms_down_are_idle(self):
        points = _blank()
        points[11] = (0.42, 0.5, 1)
        points[12] = (0.58, 0.5, 1)
        points[15] = (0.40, 0.9, 1)
        points[16] = (0.60, 0.9, 1)
        self.assertEqual(classify_pose(points), "idle")

    def test_low_visibility_is_idle(self):
        points = _blank()
        points[11] = (0.42, 0.5, 0.1)
        points[12] = (0.58, 0.5, 0.1)
        self.assertEqual(classify_pose(points), "idle")


class GameTests(unittest.TestCase):
    def test_pose_change_summons_a_different_character(self):
        game = BuddyGame(hold_seconds=2.7, cooldown_seconds=2.3)
        for _ in range(3):
            state = game.update("idle", 0.2)
        self.assertFalse(state["present"])

        state = None
        for step in range(3):
            state = game.update("both_up", 1.0 + step * 0.05)
        self.assertTrue(state["present"])
        self.assertEqual(state["character"]["id"], "cat")
        self.assertEqual(state["character"]["pose"], "wave")
        self.assertNotEqual(state["character"]["pose"], "both_up")
        self.assertIn("小猫", state["line"])

        # 冷却时间内不连着换人
        held = game.update("left_up", 1.4)
        self.assertEqual(held["character"]["id"], "cat")

        for step in range(3):
            game.update("idle", 4.0 + step * 0.05)
        nxt = None
        for step in range(3):
            nxt = game.update("both_up", 5.0 + step * 0.05)
        self.assertEqual(nxt["character"]["id"], "penguin")
        self.assertEqual(nxt["character"]["pose"], "arms_out")
        self.assertEqual(nxt["score"], 2)

    def test_shown_pose_stays_while_buddy_is_on_screen(self):
        game = BuddyGame(hold_seconds=2.7, cooldown_seconds=2.3)
        for step in range(5):
            game.update("both_up", 1.0 + step * 0.05)
        still = None
        for step in range(5):
            still = game.update("idle", 1.6 + step * 0.05)
        self.assertTrue(still["present"])
        self.assertEqual(still["user_pose_name"], "双手举起")
        gone = None
        for step in range(5):
            gone = game.update("idle", 6.0 + step * 0.05)
        self.assertFalse(gone["present"])
        self.assertEqual(gone["user_pose_name"], "自然站着")


if __name__ == "__main__":
    unittest.main()
