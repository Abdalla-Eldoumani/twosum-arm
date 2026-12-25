#!/usr/bin/env python3
"""Checks the real program: its answers against plain Python, and its screens on an 80x24 terminal.

usage: check.py [qemu-aarch64] ./two_sum_viz
"""
import itertools, multiprocessing, os, random, re, signal, subprocess, sys
from terminal import Terminal

PROGRAM = sys.argv[1:-1] + [os.path.abspath(sys.argv[-1])]
LISTS = 300
PRESETS = [([2, 7, 11, 15], 9), ([-3, 4, 1, -1], 0), ([5, 5], 10),
           ([1, 2, 3, 4, 5], 100), ([3, 3, 4, 7, 1, 8], 10), ([0, 16, 32, 48, 33], 49)]


def console(numbers, target):
    """For each solver, the two places it names and how many looks that took."""
    typed = "\n".join(str(n) for n in [len(numbers), *numbers, target])
    run = subprocess.run(PROGRAM + ["console"], input=typed, capture_output=True, text=True)
    lines = re.findall(r"(?:brute force|hash set): (.*)(?:comparisons|probes): (\d+)", run.stdout)
    return [([int(place) for place in re.findall(r"arr\[(\d+)\]", text)], int(count)) for text, count in lines]


def random_list(seed):
    pick = random.Random(seed)
    low, high, step = pick.choice([(-4, 4, 1), (-99, 999, 1), (0, 9, 16)])     # sixteens all want slot 0
    numbers = [pick.randint(low, high) * step for _ in range(pick.randint(1, 10))]
    return numbers, sum(pick.choices(numbers, k=2)) if pick.random() < 0.7 else pick.randint(-9999, 9999)


def solves(seed):
    numbers, target = random_list(seed)
    pairs = [(i, j) for i, j in itertools.combinations(range(len(numbers)), 2)]
    right = [pair for pair in pairs if numbers[pair[0]] + numbers[pair[1]] == target]
    (brute, tries), (hashed, _) = console(numbers, target)
    if not right:
        ok = brute == hashed == [] and tries == len(pairs)
    else:
        ok = (tuple(brute) == right[0] and tries == pairs.index(right[0]) + 1
              and tuple(hashed) in right and numbers.index(numbers[hashed[0]]) == hashed[0])
    return "" if ok else f"{numbers} for {target}: brute force says {brute} after {tries}, hash set says {hashed}"


class Visualizer(Terminal):
    def __init__(self, preset, speed):
        super().__init__(PROGRAM)
        self.wait_for("press enter to begin")
        self.type("\n")
        for menu, value in ("1", preset), ("4", speed):
            self.wait_for("choose")
            self.type(f"{menu}\n")
            self.wait_for("cancel" if menu == "1" else "animation delay")
            self.type(f"{value}\n")
            self.wait_for("press enter to continue")
            self.type("\n")
        self.wait_for("choose")

    def result(self):
        """Waits out one run and reads its last line, checking the frame on the way."""
        self.wait_for("press enter to continue", 60)
        lines = self.lines()
        assert not self.scrolled and lines[0][0] + lines[23][0] == "╭╰", "\n".join(lines)
        return "\n".join(lines)


def same_as_console(preset):
    """the visualizer draws the console's answers in 24 rows, one enter per pause"""
    numbers, target = PRESETS[preset - 1]
    (brute, tries), (hashed, probes) = console(numbers, target)
    screen = Visualizer(preset, 100)
    screen.type("7\n")
    for places, label, count in (brute, "comparisons", tries), (hashed, "probes", probes):
        shown = screen.result()
        found = re.search(r"result: arr\[(\d+)\] .* arr\[(\d+)\] ", shown)
        assert ([int(n) for n in found.groups()] if found else []) == places, shown
        assert int(re.search(label + r" +(\d+)", shown)[1]) == count, f"{label} should be {count}\n{shown}"
        screen.type("what is typed here goes nowhere\n")
        screen.wait_for("probes" if label == "comparisons" else "choose")
    screen.listen(0.3)
    assert not screen.shows("not a whole number"), "\n".join(screen.lines())


def gives_back(leave):
    """0, Ctrl-C, a kill and a crash all give the terminal back"""
    screen = Visualizer(6, 700)
    if leave == "0":
        screen.type("0\n")
        status = 0
    else:
        screen.type("6\n")
        screen.wait_for("look up")
        status = -leave
        if leave == signal.SIGINT:
            screen.type("\x03")
        else:
            screen.program.send_signal(leave)
    assert screen.wait_for_end() == status, f"{leave!r} ended with {screen.program.returncode}"
    assert not screen.left_behind(), f"{leave!r} left behind {screen.left_behind()}"


def run(check):
    function, argument = check
    try:
        function(argument)
        return ""
    except AssertionError as why:
        return f"\n{why}"


if __name__ == "__main__":
    with multiprocessing.Pool(8) as pool:
        results = {
            f"{LISTS} random lists, both solvers against plain Python": pool.map(solves, range(LISTS)),
            same_as_console.__doc__: pool.map(run, [(same_as_console, preset) for preset in range(1, 7)], 1),
            gives_back.__doc__: pool.map(run, [(gives_back, leave) for leave in ("0", signal.SIGINT, signal.SIGTERM, signal.SIGSEGV)], 1),
        }
    for name, wrong in results.items():
        print("FAIL" if any(wrong) else "ok  ", name, *[why for why in wrong if why][:3])
    sys.exit(any(why for wrong in results.values() for why in wrong))
