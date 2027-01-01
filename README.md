 Cyberpunk Terminal

<img width="5120" height="1239" alt="image" src="https://github.com/user-attachments/assets/aa9a54c1-52b5-499d-9be0-3c56a5d9f78a" />


A fake terminal in a cyberpunk style. It's meant to be used as a prop for a game: players poke around in someone else's computer, read their chats, open files, browse a few "websites", play music and, if they're lucky, get into the console.

<img width="1780" height="1166" alt="image" src="https://github.com/user-attachments/assets/bf3d2cac-0428-4c00-9541-a21a661a7988" />


Everything you see in the terminal comes from plain JSON, HTML and media files, so you can fill it with your own story without touching the code (well, almost: see the notes about paths below).

---

## Installation

You'll need **Python 3.10+**

```bash
cd Cyberpunk_Terminal
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
python main.py
```

---

## Telegram Bot Setup

The terminal can be controlled via Telegram bot:

1. Create a bot with [@BotFather](https://t.me/BotFather) in Telegram
2. Copy your bot token
3. Create `config_tg.json` in the root directory:

```json
{
    "telegram_token": "YOUR_BOT_TOKEN_HERE"


}
```

4. Restart the application — the bot will start automatically

---

## General Settings

The main config lives in `data/config.json`:

- **enable_console**: Shows or hides the CONSOLE tab
- **current_date**: In-game "today" (DD.MM.YYYY format)

---

## Messages

The MESSAGES tab shows chat conversations between characters.

### Adding a chat group

1. Go to `data/messages/`
2. Create a folder: `data/messages/MyGroup/`
3. Add JSON files inside: `msg_001.json`, `msg_002.json`, etc.
4. Update `MSG_DIR` in `datapools.py`

### Message file format

**Fields:**
- **id**: Conversation ID (used for sorting: msg_001 above msg_002)
- **subject**: Title shown in chat list
- **participants**: Who's in the chat
- **date**: When conversation started
- **thread**: Messages array with:
  - **sender**: Who wrote it
  - **timestamp**: When sent
  - **text**: Message content
  - **image / video** (optional): Media files

To attach media, drop the file in the same folder and reference it by name.

### Character colors

Each participant can have their own color. Set them in `ui.py`:
---

## Files

The FILES tab shows the victim's documents: notes, photos, videos, audio recordings.

### Adding a collection

1. Go to `data/files/`
2. Create a folder: `data/files/MyCollection/`
3. Add JSON files: `file_001.json`, `file_002.json`, etc.
4. Update file path in `datapools.py`

**Fields:**
- **name**: File name shown in list
- **type**: File type
- **size**: Cosmetic (write what looks believable)
- **date**: "Modified" date
- **content**: Text shown when opened

For media files (images, videos, audio), add:

```json
"image": "photo.jpg",
"video": "clip.mp4",
"audio": "voice_note.mp3"
```

---

## Music

The music player sits on the right side of the terminal.

1. Go to `data/music/`
2. Create a folder: `data/music/MyPlaylist/`
3. Drop MP3 or WAV files directly into it
4. Update `MUSIC_DIR` in `right_panel.py`

---

## Websites

Each site is a separate HTML file. When a player clicks one, it opens in an overlay.

1. Create HTML file: `data/sites/my_website.html`
2. Edit it like any regular HTML
3. It appears as a clickable icon in the NETWORK tab

*Note: The included sites were AI-generated.*

---

## Console

Turn it off in `data/config.json` if needed.

### Authentication stages





The console opens in stages via Telegram bot commands:

| Stage | Description |
|-------|-------------|
| **LOCKED** | Starting state. Control via `/success` or `/fail` |
| **ANIMATING** | Password "cracks" on screen |
| **AWAITING_CONFIRMATION** | Waiting for `>` button press |
| **AUTHORIZED** | Console open, can run commands |
| **DENIED** | Wrong password, console stays locked |

### Console settings

Everything is in `data/console_config.json`:
**Fields:**
- **correct_password**: Password shown at end of successful animation
- **sudo_password**: For sudo command (hide in story)
- **username** / **hostname**: Shown in prompt as `username@hostname:path$`
- **startup_message**: First line after getting in
- **network_interfaces**: What `ip a` shows. Each has: `id`, `name`, `ip`, `mask`, `status` (UP/DOWN), `mac`
- **protected_files**: Files with their own password
- **sudo_files**: Files requiring sudo

---

##  Telegram Bot Commands
### Authentication

- **`/success`** — Shows correct password animation (from `correct_password`)
- **`/fail`** — Shows wrong password animation (random digits)
- 
### Interface management

**`/interface`** — Manage network interfaces

Flow:
1. Bot shows all interfaces with current status
2. You enter interface ID
3. Bot shows details with `/up` or `/down` buttons
4. Status changes **temporarily** (in memory only)
5. Changes show immediately in `ip a` command

---

## Locked Files

Two ways to lock files:

### Password-protected files

Add to `protected_files` in config:

```json
"protected_files": {
  "/home/pablo/secret.txt": "mypassword"
}
```

When player runs `cat secret.txt`, console asks for password. Right password shows file, wrong gives "access denied".

### Sudo files

Add to `sudo_files` in config:

```json
"sudo_files": [
  "/home/pablo/cameras.feed"
]
```

Plain `cat` returns "sudo required". Must use `sudo cat /path/to/file` and enter `sudo_password`.
