"""Monday, 8:30, and everybody asks something. When is the second GPU there?"""

EACH = 4.0  # questions a second that one GPU can answer
QUIET, RUSH = 3.0, 14.0  # questions a second, before and after 8:30
RUSH_AT, END = 10 * 60, 40 * 60  # we look at the time from 8:20 until 9:00
MOST = 6  # GPUs


def morning(wants_more, loading, start=1):
    """The longest wait, and the second at which the line was gone for good."""
    ready, coming, line, longest, gone = start, [], 0.0, 0.0, RUSH_AT
    for second in range(END):
        ready += coming.count(second)
        coming = [at for at in coming if at > second]
        line += QUIET if second < RUSH_AT else RUSH
        line -= min(line, ready * EACH)
        if second % 15 == 0 and ready + len(coming) < MOST:
            more = wants_more(second, line, ready + len(coming))
            coming += [second + loading] * min(more, MOST - ready - len(coming))
        longest = max(longest, line / (ready * EACH))
        gone = second + 1 if line else gone
    return longest, gone


def by_cpu(second, line, gpus):
    """The CPU only passes text on. It's at 12%, with one question and with 1,000."""
    cpu = 0.12
    return 1 if cpu > 0.7 else 0


def by_line(second, line, gpus):
    """Is anybody waiting? Then one more GPU, and one more for every 60 people."""
    return 1 + int(line // 60) if line else 0


def by_clock(second, line, gpus):
    """It's Monday. We know what happens at 8:30."""
    early = second >= RUSH_AT - 180 and gpus < 4
    return 4 - gpus if early else by_line(second, line, gpus)


PLANS = [("watch the CPU", by_cpu, 120, 1), ("watch the line", by_line, 120, 1),
         ("the line, and one spare", by_line, 120, 2),
         ("the line, weights on the disk", by_line, 25, 1),
         ("by the clock, from 8:27", by_clock, 120, 1)]

if __name__ == "__main__":
    print("                                 longest wait   until the line is gone")
    for name, rule, loading, start in PLANS:
        longest, gone = morning(rule, loading, start)
        minutes = f"{(gone - RUSH_AT) / 60:.0f} min" if gone < END else "never"
        print(f"{name:32}{longest:10,.0f} s {minutes:>20}")
