import unittest
import dafeiyu_group_chat as mod


class GroupChatTest(unittest.TestCase):
    def test_mention_only_current_group_members(self):
        resolver = mod.MentionResolver({"10001": "阿明"})
        self.assertEqual(resolver.resolve("阿明"), ["10001"])
        self.assertEqual(resolver.resolve("别群昵称"), [])
        self.assertEqual(resolver.resolve_many(["阿明", "阿明"], 3), ["10001"])

    def test_rate_limiter(self):
        lim = mod.RateLimiter(max_per_hour=2, max_per_day=10, min_gap_seconds=10)
        self.assertTrue(lim.allow(1000.0)[0])
        lim.record(1000.0)
        self.assertEqual(lim.allow(1005.0)[1], "cooldown")
        self.assertTrue(lim.allow(1020.0)[0])
        lim.record(1020.0)
        self.assertEqual(lim.allow(1040.0)[1], "hour_limit")

    def test_turn_steps(self):
        e = mod.GroupTurnEngine()
        self.assertEqual(e.action(), "silent")
        self.assertEqual(e.on_addressed(), "normal_chat")
        self.assertEqual(e.on_ignored(), "backoff")
        self.assertEqual(e.step, 2)
        self.assertEqual(e.on_topic_change(), "reset")
        self.assertEqual(e.action(), "silent")


if __name__ == "__main__":
    unittest.main()
