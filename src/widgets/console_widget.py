import random
from pathlib import Path
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QPushButton, QApplication
from PyQt6.QtCore import Qt, QTimer, QSize, pyqtSlot, QEvent
from PyQt6.QtGui import QFont, QColor, QPainter, QPen, QKeyEvent

from core.console_system import ConsoleSystem
from core.theme import BG_DARK, ACCENT_CYAN, BORDER

ROOT = Path(__file__).parent.parent.parent

MATRIX_GREEN = "#00ff6a"
MATRIX_DARK_GREEN = "#00aa44"

TERMINAL_MARGIN = 40
TERMINAL_LINE_HEIGHT = 22
TERMINAL_CHAR_WIDTH = 10


class ConsoleWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.console_system = ConsoleSystem()
        self.state = "locked"
        self.input_password = ""
        self.password_success = False
        self.current_input = ""
        self.cursor_pos = 0
        self.history_index = -1

        self._init_ui()
        self._setup_styles()

        self.blink_timer = QTimer()
        self.blink_timer.timeout.connect(self._blink_cursor)
        self.blink_timer.start(500)
        self.blink_state = True
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        # tab completion state
        self._tab_completions = []
        self._tab_index = 0
        self._tab_prefix_start = 0
        self._tab_original_prefix = ""

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        self.screen = ScreenWidget(self)
        main_layout.addWidget(self.screen, 1)

        self.setLayout(main_layout)
        self._show_locked_screen()

    def _setup_styles(self):
        self.setStyleSheet("""
            QWidget {
                background-color: #000000;
            }
        """)

    def _blink_cursor(self):
        self.blink_state = not self.blink_state
        self.screen.update()

    def _show_locked_screen(self):
        self.state = "locked"
        self.input_password = ""
        self.screen.input_text = ""
        self.screen.update()

    @pyqtSlot(str)
    def process_telegram_command(self, command: str):
        if self.state == "denied":
            return
        if self.state != "locked":
            return
        if command == "/success":
            self._animate_success()
        elif command == "/false":
            self._animate_failure()

    def _animate_success(self):
        self.state = "typing"
        self.password_success = True
        correct_pwd = self.console_system.config.get("correct_password", "1234")
        self._animate_password(correct_pwd)

    def _animate_failure(self):
        self.state = "typing"
        self.password_success = False
        wrong_pwd = self._generate_wrong_password()
        self._animate_password(wrong_pwd)

    def _generate_wrong_password(self) -> str:
        chars = "0123456789"
        return "".join(random.choice(chars) for _ in range(6))

    def _animate_password(self, target_password: str):
        self.input_password = ""
        self.screen.input_text = ""

        def type_char(index):
            if index < len(target_password):
                self.input_password += target_password[index]
                self.screen.input_text = self.input_password
                self.screen.update()
                QTimer.singleShot(150, lambda: type_char(index + 1))
            else:
                # Анимация закончена
                self.state = "wait_confirm"
                self.screen.update()

        type_char(0)

    def on_submit_clicked(self):
        if self.state == "wait_confirm":
            if self.password_success:
                self._on_password_success()
            else:
                self._on_password_failure()

    def _on_password_success(self):
        self.state = "terminal"
        self.screen.terminal_history = []
        startup_msg = self.console_system.config.get("startup_message", "")
        if startup_msg:
            self.screen.terminal_history.append(("", "", startup_msg))
        self.current_input = ""
        self.setFocus()
        self.screen.update()

    def _on_password_failure(self):
        self.state = "denied"
        self.screen.update()

    def event(self, event):
        # intercept TAB before Qt uses it for focus
        if event.type() == QEvent.Type.KeyPress and event.key() == Qt.Key.Key_Tab:
            if self.state == "terminal":
                self._handle_tab_complete()
                return True
        return super().event(event)

    def keyPressEvent(self, event: QKeyEvent):
        if self.state != "terminal":
            return

        key = event.key()
        modifiers = event.modifiers()

        if modifiers == Qt.KeyboardModifier.ControlModifier:
            if key == Qt.Key.Key_V:
                clipboard = QApplication.clipboard()
                text = clipboard.text()
                if text:
                    before = self.current_input[:self.cursor_pos]
                    after = self.current_input[self.cursor_pos:]
                    paste_text = text.replace('\n', ' ')
                    self.current_input = before + paste_text + after
                    self.cursor_pos += len(paste_text)
                    self.screen.update()
                return
            elif key == Qt.Key.Key_C:
                clipboard = QApplication.clipboard()
                selected = self.screen.get_selected_text()
                if selected:
                    clipboard.setText(selected)
                else:
                    clipboard.setText(self.current_input)
                return

        if key == Qt.Key.Key_Return or key == Qt.Key.Key_Enter:
            self._execute_command()
        elif key == Qt.Key.Key_Backspace:
            if self.cursor_pos > 0:
                before = self.current_input[:self.cursor_pos - 1]
                after = self.current_input[self.cursor_pos:]
                self.current_input = before + after
                self.cursor_pos -= 1
            self._tab_completions = []
            self.screen.update()
        elif key == Qt.Key.Key_Delete:
            if self.cursor_pos < len(self.current_input):
                before = self.current_input[:self.cursor_pos]
                after = self.current_input[self.cursor_pos + 1:]
                self.current_input = before + after
            self._tab_completions = []
            self.screen.update()
        elif key == Qt.Key.Key_Left:
            if self.cursor_pos > 0:
                self.cursor_pos -= 1
                self.screen.update()
        elif key == Qt.Key.Key_Right:
            if self.cursor_pos < len(self.current_input):
                self.cursor_pos += 1
                self.screen.update()
        elif key == Qt.Key.Key_Home:
            self.cursor_pos = 0
            self.screen.update()
        elif key == Qt.Key.Key_End:
            self.cursor_pos = len(self.current_input)
            self.screen.update()
        elif key == Qt.Key.Key_Up:
            self._history_up()
        elif key == Qt.Key.Key_Down:
            self._history_down()
        elif key == Qt.Key.Key_Tab:
            self._handle_tab_complete()
            return
        else:
            text = event.text()
            if text and text.isprintable() and text != '\t':
                before = self.current_input[:self.cursor_pos]
                after = self.current_input[self.cursor_pos:]
                self.current_input = before + text + after
                self.cursor_pos += len(text)
                # reset tab state on any typing
                self._tab_completions = []
                self.screen.update()

    def _execute_command(self):
        cmd = self.current_input
        self.current_input = ""
        self.cursor_pos = 0
        self.history_index = -1
        prompt = self.console_system.get_prompt()

        if cmd.strip():
            output = self.console_system.execute_command(cmd)
            if output == "__CLEAR__":
                self.screen.terminal_history = []
                self.screen.scroll_offset = 0
            else:
                self.screen.add_command(prompt, cmd, output)
        else:
            self.screen.add_command(prompt, "", "")

        self.screen.update()

    def _history_up(self):
        history = self.console_system.command_history
        if not history:
            return

        if self.history_index < len(history) - 1:
            self.history_index += 1
            self.current_input = history[-(self.history_index + 1)]
            self.cursor_pos = len(self.current_input)
            self.screen.update()

    def _history_down(self):
        if self.history_index > 0:
            self.history_index -= 1
            self.current_input = self.console_system.command_history[-(self.history_index + 1)]
            self.cursor_pos = len(self.current_input)
            self.screen.update()
        elif self.history_index == 0:
            self.history_index = -1
            self.current_input = ""
            self.cursor_pos = 0
            self.screen.update()

    def _handle_tab_complete(self):
        before_cursor = self.current_input[:self.cursor_pos]

        # check if we're continuing prev tab cycle
        # (same prefix position and we have completions)
        if (self._tab_completions and
            self._tab_prefix_start < len(before_cursor)):

            # check if current text matches one of our completions
            current_word = before_cursor[self._tab_prefix_start:]
            if current_word in self._tab_completions:
                # cycle to next
                self._tab_index = (self._tab_index + 1) % len(self._tab_completions)
                completion = self._tab_completions[self._tab_index]

                after_cursor = self.current_input[self.cursor_pos:]
                self.current_input = before_cursor[:self._tab_prefix_start] + completion + after_cursor
                self.cursor_pos = self._tab_prefix_start + len(completion)
                self.screen.update()
                return

        # new tab completion - find completions
        parts = before_cursor.split()

        last_space = before_cursor.rfind(' ')
        if last_space == -1:
            # no space = completing command
            prefix = before_cursor
            prefix_start = 0
            completions = self._get_command_completions(prefix)
        else:
            # after space = completing argument
            prefix = before_cursor[last_space + 1:]
            prefix_start = last_space + 1

            cmd = parts[0] if parts else ""
            completions = self._get_argument_completions(cmd, prefix)

        if not completions:
            self._tab_completions = []
            return

        # save state for cycling
        self._tab_completions = completions
        self._tab_index = 0
        self._tab_prefix_start = prefix_start
        self._tab_original_prefix = prefix

        completion = completions[0]

        after_cursor = self.current_input[self.cursor_pos:]
        self.current_input = before_cursor[:prefix_start] + completion + after_cursor
        self.cursor_pos = prefix_start + len(completion)
        self.screen.update()

    def _get_command_completions(self, prefix: str) -> list:
        # only commands when at start of line
        commands = [
            "help", "pwd", "ls", "cd", "cat", "decode", "sudo",
            "clear", "cowsay", "ip"
        ]
        return sorted([c for c in commands if c.startswith(prefix)])

    def _get_argument_completions(self, cmd: str, prefix: str) -> list:
        # commands that take file/dir arguments
        path_commands = ["cd", "ls", "cat", "sudo"]

        if cmd in path_commands:
            return self._get_path_completions(prefix)
        elif cmd == "decode":
            # decode takes type as first arg
            types = ["base64", "hex", "rot13"]
            return sorted([t for t in types if t.startswith(prefix)])
        elif cmd == "ip":
            # ip takes 'a' as argument
            args = ["a"]
            return [a for a in args if a.startswith(prefix)]

        # for other commands, try paths anyway
        return self._get_path_completions(prefix)

    def _get_path_completions(self, prefix: str) -> list:
        try:
            current_path = self.console_system.filesystem.current_path

            # figure out dir to list and what prefix to match
            if '/' in prefix:
                dir_part = prefix.rsplit('/', 1)[0]
                name_prefix = prefix.rsplit('/', 1)[1]
                if dir_part == '':
                    dir_part = '/'
            else:
                dir_part = '.'
                name_prefix = prefix

            # resolve the directory path
            if dir_part == '.':
                resolved_dir = current_path
            elif dir_part == '..':
                resolved_dir = self.console_system.filesystem.resolve_path('..')
            elif dir_part.startswith('/'):
                resolved_dir = dir_part
            elif dir_part.startswith('~'):
                resolved_dir = dir_part.replace('~', '/home/pablo', 1)
            else:
                resolved_dir = current_path + '/' + dir_part

            # never show hidden files in autocomplete
            items = self.console_system.filesystem.list_dir(resolved_dir, show_hidden=False)

            completions = []
            for item in items:
                if item['name'].startswith(name_prefix):
                    name = item['name']
                    if item['type'] == 'dir':
                        name += '/'
                    # rebuild full path if needed
                    if '/' in prefix:
                        completions.append(dir_part + '/' + name)
                    else:
                        completions.append(name)

            return sorted(completions)
        except:
            pass

        return []

        return []

    def mousePressEvent(self, event):
        if self.state == "terminal":
            self.setFocus()
        super().mousePressEvent(event)


class ScreenWidget(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent_console = parent
        self.input_text = ""
        self.terminal_history = []  # [(prompt, cmd, output), ...]
        self.scroll_offset = 0

        self.selection_start = None
        self.selection_end = None
        self.is_selecting = False
        self.all_lines_cache = []
        self.setMouseTracking(True)

        self.submit_btn = QPushButton(">", self)
        self.submit_btn.setFont(QFont("Courier New", 20, QFont.Weight.Bold))
        self.submit_btn.setFixedSize(50, 40)
        self.submit_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {MATRIX_GREEN};
                color: #000000;
                border: none;
                font-size: 24px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: #00ff99;
            }}
            QPushButton:pressed {{
                background-color: #00cc55;
            }}
        """)
        self.submit_btn.clicked.connect(self._on_submit)
        self.submit_btn.hide()

        self.code_lines = []
        self.asm_opcodes = ["MOV", "JMP", "NOP", "XOR", "AND", "OR", "SUB", "ADD", "PUSH", "POP", "CALL", "RET", "CMP", "JNE", "JEQ", "LEA", "INC", "DEC", "SHL", "SHR", "TEST", "INT"]
        self.hex_regs = ["EAX", "EBX", "ECX", "EDX", "ESP", "EBP", "ESI", "EDI", "RAX", "RBX", "RCX", "RDX", "R8", "R9", "R10", "R11"]

        self.matrix_timer = QTimer()
        self.matrix_timer.timeout.connect(self._update_matrix)
        self.matrix_timer.start(100)

        self._init_code_lines()

    def _on_submit(self):
        self.parent_console.on_submit_clicked()

    def _init_code_lines(self):
        self.code_lines = []
        num_lines = 40
        for i in range(num_lines):
            line = {
                'y': random.randint(-800, self.height() if self.height() > 0 else 600),
                'speed': random.uniform(0.3, 1.2),
                'text': self._generate_code_line(),
                'opacity': random.uniform(0.06, 0.18)
            }
            self.code_lines.append(line)

    def _generate_code_line(self) -> str:
        line_type = random.choice(['asm', 'asm', 'hex', 'hex', 'binary', 'multi_asm', 'dump', 'comment'])
        if line_type == 'asm':
            op = random.choice(self.asm_opcodes)
            reg1 = random.choice(self.hex_regs)
            if random.random() > 0.5:
                reg2 = random.choice(self.hex_regs)
                offset = hex(random.randint(0, 0xFFFF))
                return f"{op} {reg1}, {reg2}    ; offset {offset}"
            else:
                val = hex(random.randint(0, 0xFFFFFF))
                return f"{op} {reg1}, {val}           ; immediate"
        elif line_type == 'hex':
            addr = ''.join(random.choices('0123456789ABCDEF', k=8))
            data = ' '.join(''.join(random.choices('0123456789ABCDEF', k=2)) for _ in range(random.randint(8, 16)))
            return f"0x{addr}: {data}"
        elif line_type == 'binary':
            return ''.join(random.choices('01', k=random.randint(32, 64)))
        elif line_type == 'multi_asm':
            ops = random.sample(self.asm_opcodes, 3)
            regs = random.sample(self.hex_regs, 4)
            return f"{ops[0]} {regs[0]}, {regs[1]} | {ops[1]} {regs[2]} | {ops[2]} {regs[3]}, 0x{random.randint(0,255):02X}"
        elif line_type == 'dump':
            addr = ''.join(random.choices('0123456789ABCDEF', k=8))
            ascii_chars = ''.join(random.choices('._@#$%ABCDEFabcdef0123', k=16))
            hex_part = ' '.join(''.join(random.choices('0123456789ABCDEF', k=2)) for _ in range(8))
            return f"{addr}  {hex_part}  |{ascii_chars}|"
        elif line_type == 'comment':
            comments = [
                "; === INIT STACK FRAME === decrypt payload buffer",
                "; CHECK ACCESS LEVEL >> verify signature hash",
                "; LOAD MODULE 0x7FFE >> inject shellcode routine",
                "; BYPASS SECURITY CHECK >> escalate privileges",
                "; MEMORY SCAN COMPLETE >> found 3 targets",
                "; DECRYPTING STREAM >> AES-256-CBC mode active"
            ]
            return random.choice(comments)
        else:
            addr = ''.join(random.choices('0123456789ABCDEF', k=8))
            return f"syscall 0x{random.randint(0, 255):02X} @ 0x{addr} >> RET={random.randint(0,1)}"

    def _update_matrix(self):
        for line in self.code_lines:
            line['y'] += line['speed']
            if line['y'] > self.height() + 50:
                line['y'] = random.randint(-100, -20)
                line['text'] = self._generate_code_line()
                line['speed'] = random.uniform(0.3, 1.2)
                line['opacity'] = random.uniform(0.06, 0.18)
        self.update()

    def add_command(self, prompt: str, cmd: str, output: str):
        self.terminal_history.append((prompt, cmd, output))
        self.scroll_offset = 0

    def wheelEvent(self, event):
        if self.parent_console.state != "terminal":
            return
        delta = event.angleDelta().y()
        if delta > 0:
            self.scroll_offset += 3
        else:
            self.scroll_offset -= 3
            if self.scroll_offset < 0:
                self.scroll_offset = 0

        self.update()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._position_submit_btn()

    def _position_submit_btn(self):
        box_width = 500
        box_x = (self.width() - box_width) // 2 - 100
        box_y = (self.height() - 280) // 2
        input_y = box_y + 140

        btn_x = box_x + box_width - 20 - 50
        btn_y = input_y
        self.submit_btn.move(btn_x, btn_y)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        state = self.parent_console.state
        if state == "denied":
            painter.fillRect(self.rect(), QColor(40, 5, 5))
        else:
            painter.fillRect(self.rect(), QColor(0, 0, 0))

        #matrix-код справа
        self._draw_matrix_rain(painter)

        if state in ["locked", "typing", "wait_confirm"]:
            self._draw_locked_screen(painter)
            self._position_submit_btn()
            if state == "wait_confirm":
                self.submit_btn.show()
            else:
                self.submit_btn.hide()
        elif state == "terminal":
            self.submit_btn.hide()
            self._draw_terminal(painter)
        elif state == "denied":
            self.submit_btn.hide()
            self._draw_denied_screen(painter)

    def _draw_matrix_rain(self, painter):
        font = QFont("Courier New", 9)
        painter.setFont(font)

        start_x = int(self.width() * 0.68)

        for line in self.code_lines:
            painter.setOpacity(line['opacity'])

            green_val = random.randint(150, 255)
            painter.setPen(QColor(0, green_val, int(green_val * 0.3)))

            y = int(line['y'])
            painter.drawText(start_x, y, line['text'])

        painter.setOpacity(1.0)

    def _draw_locked_screen(self, painter):
        box_width = 500
        box_height = 280
        box_x = (self.width() - box_width) // 2 - 100
        box_y = (self.height() - box_height) // 2

        painter.fillRect(box_x, box_y, box_width, box_height, QColor(5, 5, 5))

        pen = QPen(QColor(MATRIX_GREEN), 2)
        painter.setPen(pen)
        painter.drawRect(box_x, box_y, box_width, box_height)
        header_height = 50
        painter.fillRect(box_x, box_y, box_width, header_height, QColor(180, 20, 30))
        painter.setPen(QColor(255, 255, 255))
        font = QFont("Courier New", 18)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(box_x, box_y, box_width, header_height,
                        Qt.AlignmentFlag.AlignCenter, "PASSWORD REQUIRED")
        painter.setPen(QColor(MATRIX_GREEN))
        font = QFont("Courier New", 12)
        painter.setFont(font)
        painter.drawText(box_x + 20, box_y + 70, box_width - 40, 40,
                        Qt.TextFlag.TextWordWrap, "Enter password to access system")
        input_y = box_y + 140
        input_width = box_width - 40 - 60
        painter.fillRect(box_x + 20, input_y, input_width, 40, QColor(0, 0, 0))
        painter.setPen(QPen(QColor(MATRIX_GREEN), 1))
        painter.drawRect(box_x + 20, input_y, input_width, 40)
        painter.setPen(QColor(MATRIX_GREEN))
        arrow = ">> " if self.parent_console.blink_state else "   "
        painter.drawText(box_x + 30, input_y, input_width - 20, 40,
                        Qt.AlignmentFlag.AlignVCenter,
                        f"{arrow}{self.input_text}")

        painter.setPen(QColor(MATRIX_DARK_GREEN))
        font.setPointSize(10)
        painter.setFont(font)

        state = self.parent_console.state
        if state == "wait_confirm":
            msg = "Press > to submit"
        elif state == "typing":
            msg = "Receiving access code..."
        else:
            msg = "Waiting for access code..."

        painter.drawText(box_x, box_y + 220, box_width, 40,
                        Qt.AlignmentFlag.AlignCenter, msg)

    def _draw_denied_screen(self, painter):
        box_width = 500
        box_height = 280
        box_x = (self.width() - box_width) // 2 - 100
        box_y = (self.height() - box_height) // 2

        painter.fillRect(box_x, box_y, box_width, box_height, QColor(15, 5, 5))

        pen = QPen(QColor(255, 30, 30), 3)
        painter.setPen(pen)
        painter.drawRect(box_x, box_y, box_width, box_height)

        header_height = 50
        painter.fillRect(box_x, box_y, box_width, header_height, QColor(200, 0, 0))
        painter.setPen(QColor(255, 255, 255))
        font = QFont("Courier New", 18)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(box_x, box_y, box_width, header_height,
                        Qt.AlignmentFlag.AlignCenter, "ACCESS DENIED")

        painter.setPen(QColor(255, 80, 80))
        font.setPointSize(12)
        painter.setFont(font)
        painter.drawText(box_x + 20, box_y + 80, box_width - 40, 100,
                        Qt.TextFlag.TextWordWrap,
                        "Unauthorized access attempt detected.\n\nSystem locked indefinitely.\n\nIncident has been logged.")

        if self.parent_console.blink_state:
            painter.setPen(QColor(255, 50, 50))
            painter.drawText(box_x, box_y + 220, box_width, 40,
                           Qt.AlignmentFlag.AlignCenter, "[SYSTEM LOCKED]")

    def _draw_terminal(self, painter):
        font = QFont("Courier New", 13)
        painter.setFont(font)

        all_lines = self._build_terminal_lines()
        self.all_lines_cache = all_lines

        visible_lines, self.visible_start_idx = self._get_visible_lines(all_lines)

        y = TERMINAL_MARGIN + 20
        for idx, (line_type, text) in enumerate(visible_lines):
            global_idx = self.visible_start_idx + idx
            self._draw_selection_highlight(painter, global_idx, text, y)

            if line_type in ('cmd', 'input'):
                painter.setPen(QColor(MATRIX_GREEN))
            else:
                painter.setPen(QColor(MATRIX_DARK_GREEN))
            painter.drawText(TERMINAL_MARGIN, y, text)
            y += TERMINAL_LINE_HEIGHT

        if self.scroll_offset > 0:
            painter.setPen(QColor(MATRIX_DARK_GREEN))
            painter.drawText(self.width() - 150, TERMINAL_MARGIN + 10, f"[scroll: -{self.scroll_offset}]")

    def _build_terminal_lines(self):
        lines = []
        for prompt, cmd, output in self.terminal_history:
            lines.append(('cmd', f"{prompt}{cmd}"))
            if output:
                for line in output.split('\n'):
                    lines.append(('output', line))

        current_prompt = self.parent_console.console_system.get_prompt()
        cursor_char = "█" if self.parent_console.blink_state else " "
        input_text = self.parent_console.current_input
        cursor_pos = self.parent_console.cursor_pos
        current_line = f"{current_prompt}{input_text[:cursor_pos]}{cursor_char}{input_text[cursor_pos:]}"
        lines.append(('input', current_line))
        return lines

    def _get_visible_lines(self, all_lines):
        available_height = self.height() - TERMINAL_MARGIN - 50
        max_visible = available_height // TERMINAL_LINE_HEIGHT
        max_scroll = max(0, len(all_lines) - max_visible)
        if self.scroll_offset > max_scroll:
            self.scroll_offset = max_scroll
        if len(all_lines) <= max_visible:
            return all_lines, 0

        end_idx = len(all_lines) - self.scroll_offset
        start_idx = max(0, end_idx - max_visible)
        return all_lines[start_idx:end_idx], start_idx

    def _draw_selection_highlight(self, painter, global_idx, text, y):
        if not self._is_line_selected(global_idx):
            return
        sel_start, sel_end = self._get_selection_range()
        if sel_start is None:
            return

        start_line, start_char = sel_start
        end_line, end_char = sel_end

        if not (start_line <= global_idx <= end_line):
            return

        if global_idx == start_line == end_line:
            sel_x = TERMINAL_MARGIN + start_char * TERMINAL_CHAR_WIDTH
            sel_w = (end_char - start_char) * TERMINAL_CHAR_WIDTH
        elif global_idx == start_line:
            sel_x = TERMINAL_MARGIN + start_char * TERMINAL_CHAR_WIDTH
            sel_w = (len(text) - start_char) * TERMINAL_CHAR_WIDTH
        elif global_idx == end_line:
            sel_x = TERMINAL_MARGIN
            sel_w = end_char * TERMINAL_CHAR_WIDTH
        else:
            sel_x = TERMINAL_MARGIN
            sel_w = len(text) * TERMINAL_CHAR_WIDTH

        painter.fillRect(int(sel_x), y - 16, int(sel_w), TERMINAL_LINE_HEIGHT, QColor(0, 100, 50, 150))

    def _is_line_selected(self, line_idx):
        if self.selection_start is None or self.selection_end is None:
            return False
        sel_start, sel_end = self._get_selection_range()
        if sel_start is None:
            return False
        return sel_start[0] <= line_idx <= sel_end[0]

    def _get_selection_range(self):
        if self.selection_start is None or self.selection_end is None:
            return None, None
        start = self.selection_start
        end = self.selection_end
        if start[0] > end[0] or (start[0] == end[0] and start[1] > end[1]):
            start, end = end, start
        return start, end

    def _pos_to_line_char(self, pos):
        line_idx = (pos.y() - TERMINAL_MARGIN - 4) // TERMINAL_LINE_HEIGHT
        line_idx = max(0, line_idx)

        if hasattr(self, 'visible_start_idx'):
            line_idx += self.visible_start_idx

        char_idx = max(0, (pos.x() - TERMINAL_MARGIN) // TERMINAL_CHAR_WIDTH)

        if hasattr(self, 'all_lines_cache') and line_idx < len(self.all_lines_cache):
            char_idx = min(char_idx, len(self.all_lines_cache[line_idx][1]))

        return (line_idx, char_idx)

    def mousePressEvent(self, event):
        if self.parent_console.state == "terminal" and event.button() == Qt.MouseButton.LeftButton:
            self.is_selecting = True
            self.selection_start = self._pos_to_line_char(event.pos())
            self.selection_end = self.selection_start
            self.update()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.is_selecting:
            self.selection_end = self._pos_to_line_char(event.pos())
            self.update()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.is_selecting = False
        super().mouseReleaseEvent(event)

    def get_selected_text(self):
        sel_start, sel_end = self._get_selection_range()
        if sel_start is None or not hasattr(self, 'all_lines_cache'):
            return ""

        start_line, start_char = sel_start
        end_line, end_char = sel_end

        lines = []
        for i in range(start_line, min(end_line + 1, len(self.all_lines_cache))):
            _, text = self.all_lines_cache[i]
            if i == start_line and i == end_line:
                lines.append(text[start_char:end_char])
            elif i == start_line:
                lines.append(text[start_char:])
            elif i == end_line:
                lines.append(text[:end_char])
            else:
                lines.append(text)

        return '\n'.join(lines)

    def sizeHint(self) -> QSize:
        return QSize(1000, 600)
