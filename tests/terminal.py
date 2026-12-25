"""Runs a program on a pseudo-terminal and keeps the 80x24 screen it draws."""
import codecs, fcntl, os, pty, re, select, struct, subprocess, tempfile, termios, time

ROWS, COLS = 24, 80
TOKEN = re.compile(r"\x1b\[([?0-9;]*)([A-Za-z])|(.)", re.S)
UNFINISHED = re.compile(r"(\x1b(\[[?0-9;]*)?)?$")


class Terminal:
    def __init__(self, command, files={}):
        self.cells = [[" "] * COLS for _ in range(ROWS)]
        self.row = self.col = self.scrolled = 0
        self.colour, self.modes, self.rest = "", {}, ""
        self.decode = codecs.getincrementaldecoder("utf-8")().decode
        self.master, self.slave = pty.openpty()
        fcntl.ioctl(self.slave, termios.TIOCSWINSZ, struct.pack("4H", ROWS, COLS, 0, 0))
        self.before = self.state()
        self.folder = tempfile.TemporaryDirectory()
        for name, text in files.items():
            with open(os.path.join(self.folder.name, name), "w") as file:
                file.write(text)
        # its own session, with this as the terminal that Ctrl-C and the size come from
        self.program = subprocess.Popen(
            command, cwd=self.folder.name, stdin=self.slave, stdout=self.slave, stderr=self.slave,
            start_new_session=True, preexec_fn=lambda: fcntl.ioctl(0, termios.TIOCSCTTY, 0))

    def state(self):
        """What the next program would notice: the settings, and whether reading blocks."""
        return termios.tcgetattr(self.slave), fcntl.fcntl(self.slave, fcntl.F_GETFL) & os.O_NONBLOCK

    def left_behind(self):
        """Everything the program changed and didn't put back."""
        changed = {
            "settings": self.state() != self.before,
            "hidden cursor": self.modes.get("?25") == "l",
            "second screen": self.modes.get("?1049") == "h",
            "colour": self.colour not in ("", "0"),
        }
        return [name for name, yes in changed.items() if yes]

    def listen(self, seconds):
        end = time.monotonic() + seconds
        while select.select([self.master], [], [], max(0, end - time.monotonic()))[0]:
            text = self.rest + self.decode(os.read(self.master, 65536))
            whole = UNFINISHED.search(text).start()
            self.rest = text[whole:]
            self.draw(text[:whole])
            if time.monotonic() > end:
                break

    def draw(self, text):
        for args, final, char in TOKEN.findall(text):
            if char == "\n":
                self.row, self.col = self.row + 1, 0
                if self.row == ROWS:
                    self.cells = self.cells[1:] + [[" "] * COLS]
                    self.row, self.scrolled = ROWS - 1, self.scrolled + 1
            elif char == "\r":
                self.col = 0
            elif char >= " ":
                self.put(char)
            elif final == "H":
                row, col = (int(n) for n in args.split(";")) if args else (1, 1)
                self.row, self.col = min(row, ROWS) - 1, min(col, COLS) - 1
            elif final == "G":
                self.col = int(args) - 1
            elif final == "J":
                self.cells = [[" "] * COLS for _ in range(ROWS)]
            elif final == "K":
                self.cells[self.row] = [" "] * COLS
            elif final == "m":
                self.colour = args
            elif final in "hl":
                self.modes[args] = final

    def put(self, char):
        self.cells[self.row][min(self.col, COLS - 1)] = char
        self.col += 1

    def type(self, keys):
        os.write(self.master, keys.encode())

    def lines(self):
        return ["".join(row).rstrip() for row in self.cells]

    def shows(self, text):
        return text in "\n".join(self.lines())

    def wait_for(self, text, seconds=15):
        end = time.monotonic() + seconds
        while not self.shows(text):
            assert time.monotonic() < end, f"{text!r} never came up:\n" + "\n".join(self.lines())
            self.listen(0.05)

    def wait_for_end(self, seconds=15):
        end = time.monotonic() + seconds
        while self.program.poll() is None:
            assert time.monotonic() < end, "still running:\n" + "\n".join(self.lines())
            self.listen(0.05)
        self.listen(0.05)
        return self.program.returncode
