#!/usr/bin/env bash
# The installer lives in the plugin (plugin/setup/install.sh), so that those who install through a marketplace have it too.
# This file is the short path from the repository root. Options — see plugin/setup/install.sh --help.
exec bash "$(cd "$(dirname "$0")" && pwd)/plugin/setup/install.sh" "$@"
