---
description: Facts about this window's state — only what commands determined (plugin, config, role, git, marks)
---

Run the plugin's facts script and show the human its output as is:

`bash [plugin]/setup/status.sh`

The plugin path comes from the hook message `[xursa-two-windows] … loaded from the folder …` or
`Installer: …/setup/install.sh` (ru: `… загружен из папки …`, `Установщик: …`); status.sh sits next to install.sh.
The lines are printed in the language of [project] language (English when there is no translation).

Truth rule: about the window's state (whether the plugin is present, whether there is a config, whether the tree is
clean, whether there is a deploy mark) speak only by quoting this output. What the output lacks — "I don't know,
check: …".
