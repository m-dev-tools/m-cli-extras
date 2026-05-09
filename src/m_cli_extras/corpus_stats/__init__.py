"""``m corpus-stats`` — count files / lines / labels across an M corpus.

The first plugin shipped by m-cli-extras and the worked example for
the plugin contract documented in m-cli/docs/plugin-development.md.
"""

from m_cli_extras.corpus_stats.cli import corpus_stats_command, register

__all__ = ["corpus_stats_command", "register"]
