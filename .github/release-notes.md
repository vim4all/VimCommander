## Install

**Windows:** `VimCommander-v0.4.1-windows-x64.zip` (below, under Assets): unzip anywhere and run `VimCommander.exe`. No Python needed; settings live in `config.json` next to the exe (unzipping over an older version keeps them). The exe isn't signed, so SmartScreen may warn the first time: *More info* → *Run anyway*.

**Linux, macOS and Windows with Python 3.10 or newer:** VimCommander is now on [PyPI](https://pypi.org/project/vimcommander/):

```bash
pipx install vimcommander
```

`pipx upgrade vimcommander` updates it later (`uv tool install vimcommander` works too).

![VimCommander in Catppuccin Mocha: moving through a firmware project while quick view follows](https://raw.githubusercontent.com/vim4all/VimCommander/v0.4.1/docs/demo.gif)

## New

- **On PyPI**, so one `pipx install vimcommander` installs it on Linux and macOS.
- **Status line like vim's lualine**: the mode in a coloured pill (NORMAL, VISUAL, COMMAND, SEARCH, JUMP), keys typed so far, the register, tagged items and their size, free space, and the cursor position in a second pill.
- **`s` to jump**: type part of a name on screen, then press the letter shown next to it (like flash.nvim).
- **Clickable path header**: click a folder in the path to go there. It starts with a home or drive glyph and ends with the git branch; tabs and the drive button get icons.
- **`:colorscheme`** switches the Catppuccin flavour and saves it.
- **Spectrum bars in the music player**, like cava (they need numpy): `v` in the playlist turns them on and off.
- The playlist's rows line up with the other pane's.

Everything that came in 0.4.0 is in the [0.4.0 release notes](https://github.com/vim4all/VimCommander/releases/tag/v0.4.0).
