## Install

**Windows:** `VimCommander-v0.4.2-windows-x64.zip` (below, under Assets): unzip anywhere and run `VimCommander.exe`. No Python needed; settings live in `config.json` next to the exe (unzipping over an older version keeps them). The exe isn't signed, so SmartScreen may warn the first time: *More info* → *Run anyway*.

**Linux, macOS and Windows with Python 3.10 or newer:** VimCommander is on [PyPI](https://pypi.org/project/vimcommander/):

```bash
pipx install vimcommander
```

`pipx upgrade vimcommander` updates it later (`uv tool install vimcommander` works too).

![VimCommander in Catppuccin Mocha: moving through a firmware project while quick view follows](https://raw.githubusercontent.com/vim4all/VimCommander/v0.4.2/docs/demo.gif)

## Fixed

- **Firmware memory map**: `.bss` and the heap / stack block no longer count towards Flash. ST's linker scripts give them a load address there, so Flash looked fuller than it was.
- **`vimcommander --help` and `--version`** print their text and exit instead of opening the window.

Everything that came in 0.4.1 is in the [0.4.1 release notes](https://github.com/vim4all/VimCommander/releases/tag/v0.4.1).
