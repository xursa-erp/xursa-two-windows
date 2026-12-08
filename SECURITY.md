# Security

## What the hooks are and are not

The hooks of this plugin protect against mistakes of an AI window, not against a break-in. They are not a sandbox
and not a security boundary: a window that sets out to get around them is not what they are built to stop. This is
said in the [README](README.md#what-it-does-not-do) and is not treated as a secret.

So there are two kinds of reports.

## Report privately

Use **Security → Report a vulnerability** on the repository page (GitHub private vulnerability reporting). Do not
open a public issue for these:

- the plugin's files make Claude Code run code that the user did not put there or did not ask for;
- a hook, the installer or a script writes or deletes outside the window's folder and the project named in
  `project.config`, or sends anything over the network (the plugin is meant to use no network at all);
- a hook or a script exposes the content of a conversation or of the project to someone else;
- a crafted file in a project (a config, a file name, a message from the other window) makes a hook execute it.

## Report as an ordinary bug

A way in which a window gets around the guard — writes outside its role, deploys without the human's word, gets
a "done" past the truth hook — is an ordinary bug: open an issue with the bug report template. Remove paths, names
and other people's data from what you paste. If you are not sure which kind it is, report it privately.

## Versions

Only the latest released version is fixed. There is no backporting.

## What to expect

The project has one maintainer. No response time is promised. A confirmed problem is fixed in the next version
and named in [CHANGELOG.md](CHANGELOG.md).
