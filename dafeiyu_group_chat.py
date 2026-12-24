"""Standalone group chat guardrails: mention resolution, rate limits and turn steps."""
from __future__ import annotations

import argparse
import time


class MentionResolver:
    """Only mention people seen in the current group; never import nicknames from other groups."""
    def __init__(self, members: dict[str, str] | None = None):
        self.members = dict(members or {})  # qq -> group nickname

    def resolve(self, display_name: str, max_mentions: int = 1) -> list[str]:
        hits = [qq for qq, name in self.members.items() if name == display_name]
        return hits[:max_mentions]

    def resolve_many(self, names: list[str], max_mentions: int = 3) -> list[str]:
        out, seen = [], set()
        for n in names:
            for qq in self.resolve(n):
                if qq not in seen:
                    seen.add(qq)
                    out.append(qq)
            if len(out) >= max_mentions:
                break
        return out[:max_mentions]


class RateLimiter:
    def __init__(self, max_per_hour: int = 120, max_per_day: int = 360, min_gap_seconds: int = 180):
        self.max_per_hour = max_per_hour
        self.max_per_day = max_per_day
        self.min_gap_seconds = min_gap_seconds
        self.sent: list[float] = []

    def allow(self, now: float | None = None) -> tuple[bool, str]:
        now = time.time() if now is None else now
        self.sent = [t for t in self.sent if now - t < 86400]
        if self.sent and now - self.sent[-1] < self.min_gap_seconds:
            return False, "cooldown"
        if sum(1 for t in self.sent if now - t < 3600) >= self.max_per_hour:
            return False, "hour_limit"
        if len(self.sent) >= self.max_per_day:
            return False, "day_limit"
        return True, "ok"

    def record(self, now: float | None = None) -> None:
        self.sent.append(time.time() if now is None else now)


class GroupTurnEngine:
    """台阶：0 旁听, 1 轻搭腔, 2 补一句, 3 正式聊."""
    NEXT = {0: "silent", 1: "light_join", 2: "add_info", 3: "normal_chat"}

    def __init__(self, initial_step: int = 0):
        if initial_step not in self.NEXT:
            raise ValueError("step must be 0..3")
        self.step = initial_step

    def on_addressed(self) -> str:
        self.step = 3
        return self.NEXT[self.step]

    def on_engaged(self) -> str:
        self.step = min(3, self.step + 1)
        return self.NEXT[self.step]

    def on_ignored(self) -> str:
        self.step = max(0, self.step - 1)
        return "backoff"

    def on_topic_change(self) -> str:
        self.step = 0
        return "reset"

    def action(self) -> str:
        return self.NEXT[self.step]


def demo() -> None:
    resolver = MentionResolver({"10001": "阿明", "10002": "小夏"})
    print("resolve 阿明:", resolver.resolve("阿明"), "unknown:", resolver.resolve("路人"))
    limiter = RateLimiter(max_per_hour=2, min_gap_seconds=10)
    t = 1000.0
    for i in range(3):
        print("allow", i, limiter.allow(t + i * 20))
        limiter.record(t + i * 20)
    eng = GroupTurnEngine(0)
    print("turn:", eng.action(), "->", eng.on_addressed(), "->", eng.on_ignored())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="dafeiyu group chat guardrails")
    ap.add_argument("command", nargs="?", default="demo", choices=["demo"])
    ap.parse_args(argv)
    demo()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
