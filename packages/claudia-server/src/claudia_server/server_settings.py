"""The server's own settings: its name, the access secret, the document cap, the AI model, the LaTeX installation and
getting open fonts from font sources.

These belong to the server, never to a document (``admin.py`` explains why that is a different thing from D20 and
D35). They are kept in memory while the server runs and written to ``settings.json`` under the server's state
folder (``state.py``, next to ``admins.json`` and the TLS certificate) whenever something changes, so a restart
comes back the way it was left.

**Precedence.** An operator who gives a setting on the command line (``--access-secret-file``, ``--ai-model-dir``, ...)
always wins at start-up over whatever an administrator saved through the settings pages — the command line is
how a headless deployment is pinned to one configuration on purpose. Leave the option out, and whatever was last
saved through the settings pages applies; leave both out, and the built-in default applies. ``cli.py`` resolves
this once, at start-up; nothing here decides it.

The access secret is kept here in the clear (not hashed, unlike a password): the settings page can "Reveal" it,
so it has to be possible to get back. The file it is written to is private to the server's own account
(``write_private``), the same as the TLS private key."""

from __future__ import annotations

import contextlib
import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from claudia_core.clock import utc_now

from .i18n import msg
from .state import private_dir, write_private

ADMIN_SUBDIR = "admin"
SETTINGS_FILE = "settings.json"
ADMINS_FILE = "admins.json"


@dataclass(frozen=True)
class Changed:
    """Who last changed one setting, and when — the "Last changed by ... " line of its page."""

    by: str
    at: str  # ISO 8601 UTC


STAND_IN = "stand-in"
LOCAL = "local"
CLAUDE = "claude"
PROVIDERS = (STAND_IN, LOCAL, CLAUDE)
"""The providers of the ai the administrator may choose; the one name of each, used by every module."""
DEFAULT_CLAUDE_MODEL = "claude-sonnet-5-5"


@dataclass
class ClaudeSettings:
    """Claude as the AI provider (E7.11, D266): the model id the administrator typed, the provider key, and who
    confirmed that document content is sent to Anthropic, and when (D264: the administrator's half of the two opt-ins).

    The key is kept here, in the private settings file like the access secret, and is never sent to a page
    (``AiSettings.public``): a page gets its last four characters."""

    model: str = DEFAULT_CLAUDE_MODEL
    key: str | None = field(default=None, repr=False)  # a repr is in logs and test output: never the key
    confirmed: Changed | None = None
    max_tokens: int = 4096  # the longest answer Claude may give; the local model's is ``AiSettings.max_tokens``


@dataclass
class AiSettings:
    """Who answers ``@ai`` (``provider``: the scripted stand-in, a local model, or Claude), and how.

    ``model_dir`` is a folder converted for OpenVINO and ``device`` where to run it; ``max_tokens`` is the longest
    answer of the local model (Claude's is ``claude.max_tokens``) and ``timeout`` the longest an answer may take. The
    settings of a provider that is not chosen are kept, so choosing it again needs no typing. Settings saved before
    there were providers (no ``provider``) mean the local model when there is a ``model_dir``, else the stand-in; the
    document gets no ai at all only with ``--no-ai``."""

    provider: str = STAND_IN
    model_dir: str | None = None
    device: str = "GPU"
    max_tokens: int = 512
    timeout: float = 180.0
    claude: ClaudeSettings = field(default_factory=ClaudeSettings)

    @classmethod
    def load(cls, data: dict) -> AiSettings:
        """The settings of :meth:`ServerSettings.dump`, or an older file's."""
        fields = dict(data)
        claude = dict(fields.pop("claude", {}))
        if claude.get("confirmed"):
            claude["confirmed"] = Changed(**claude["confirmed"])
        fields.setdefault("provider", LOCAL if fields.get("model_dir") else STAND_IN)
        return cls(**fields, claude=ClaudeSettings(**claude))

    def public(self) -> dict:
        """What a page may see: never the key, only whether there is one and its last four characters."""
        shown = asdict(self)
        key = shown["claude"].pop("key")
        shown["claude"] |= {"key_set": key is not None, "key_tail": key[-4:] if key else None}
        return shown


@dataclass
class TypesetSettings:
    """Where this server's LaTeX installation is. Each may be a full path, the folder it lives in, or a bare
    program name to look up on the PATH (``claudia_typeset.programs.resolve_program``); ``None`` looks for the
    usual name (``xelatex``, ``pdftocairo``) on the PATH."""

    xelatex: str | None = None
    pdftocairo: str | None = None


@dataclass
class RenderSettings:
    """The tools behind containers (D392): a logical name (``typst``, ``mmdc``) to a program, given as a path
    or as a mapping with a ``path`` and the options of that tool (``mmdc`` takes the ``chrome`` to drive and
    ``browser_args``). A tool not named here is looked for on the PATH. ``plugins_dir`` is a folder of manifests (data
    only) that add container types; ``None`` means ``STATE_DIR/plugins``. The LaTeX programs are not here: they are
    ``TypesetSettings``."""

    tools: dict[str, Any] = field(default_factory=dict)
    plugins_dir: str | None = None


@dataclass
class SecuritySettings:
    """How slow password hashing should be for new documents, in seconds on this machine (D1267). The server measures
    what that means for it (``kdf_policy.py``); documents made before keep the cost they were made with."""

    kdf_target_seconds: float = 0.75


GOT_FONTS_LIMIT = 2 * 1024**3
"""The space fonts got from font sources may take on a server, 2 GB, unless an administrator changes it (D1803)."""
LEAST_GOT_FONTS_LIMIT = 100 * 1024**2
"""The smallest limit an administrator may set, 100 MB (a few families)."""


@dataclass
class FontSettings:
    """Server settings ▸ Fonts (D1803): whether an editor of a document may get an open font it asks for from a font
    source (on by default, also on a public server), and how many bytes the fonts got that way may take together."""

    get_open_fonts: bool = True
    got_fonts_limit: int = GOT_FONTS_LIMIT


def checked_got_fonts_limit(value: object) -> int:
    """``value`` as the limit for fonts got from font sources, in bytes; ``ValueError`` with a sentence for anything
    that is not a whole number of at least :data:`LEAST_GOT_FONTS_LIMIT`."""
    if isinstance(value, bool) or not isinstance(value, int) or value < LEAST_GOT_FONTS_LIMIT:
        raise ValueError(msg("the limit for fonts got from font sources must be at least 100 MB"))
    return value


DEFAULT_MOST_OPEN_DOCUMENTS = 50
"""The most documents open at once by default (D1888): about 60 MB each when idle (D1880)."""


LEAST_MEMORY_MIB = 512
"""The least memory a document process may be held to, in MiB: what a large document needs to open."""


@dataclass
class ProcessSettings:
    """How the supervisor watches the document processes of a server that has them (D1886). A document whose loop has
    not answered for ``stall_log_seconds`` is logged, with where it is stuck; after ``stall_kill_seconds`` its process
    is killed and the document starts again when its windows come back. ``memory_mib`` is the most address space a
    document process may take, in MiB (``0``: no limit); it holds on Linux only (D1894) and for processes started
    after a change."""

    stall_log_seconds: float = 5.0
    stall_kill_seconds: float = 120.0
    memory_mib: int = 4096

    def checked(self) -> ProcessSettings:
        """These settings, or ``ValueError`` with a sentence for the first that is out of bounds."""
        if not (_number(self.stall_log_seconds) and self.stall_log_seconds >= 1):
            raise ValueError(msg("the time before a stalled document is logged must be at least 1 second"))
        if not (_number(self.stall_kill_seconds) and self.stall_kill_seconds > self.stall_log_seconds):
            raise ValueError(
                msg("the time before a stalled document is stopped must be longer than the time before it is logged")
            )
        memory = self.memory_mib
        if not (
            isinstance(memory, int) and not isinstance(memory, bool) and (memory == 0 or memory >= LEAST_MEMORY_MIB)
        ):
            raise ValueError(msg("the memory of a document process must be 0 (no limit) or at least 512 MiB"))
        return self


def default_heavy_jobs() -> int:
    """How many heavy jobs may run at once on a server by default: one for each CPU, at least 2 (#709, round 1 Q3)."""
    return max(2, os.cpu_count() or 2)


DEFAULT_JOB_LIMITS: dict[str, float] = {
    "formula": 30.0,
    "import": 120.0,
    "export": 120.0,
    "outcomes": 60.0,
    "render": 120.0,
}
"""The longest one heavy job of each kind may run, in seconds (#709, round 1 Q7; what-if outcomes: #616, D1967;
the render of a container, whose every tool also stops itself after a minute: #614, D1968): past it
its worker is stopped."""


@dataclass
class JobSettings:
    """How the heavy jobs of a server's documents run (E3.15 S5, D1882, D1883; #739). Each document has a worker of its
    own for them, which ends after ``idle_seconds`` without work; at most ``heavy_jobs`` run at once on the whole
    server, and a job that finds none of them free is refused at once. A job of a kind in ``limits`` that runs longer
    than its limit stops its worker and fails. A request for a view (a heavy formula) waits ``wait_seconds`` for further
    changes first, and only the newest request of each kind runs."""

    heavy_jobs: int = field(default_factory=default_heavy_jobs)
    wait_seconds: float = 0.3
    idle_seconds: float = 60.0
    limits: dict[str, float] = field(default_factory=lambda: dict(DEFAULT_JOB_LIMITS))

    def limit(self, kind: str) -> float | None:
        """The longest a job of ``kind`` may run, if it has a limit: its default when these settings were saved before
        the kind had one."""
        return self.limits.get(kind, DEFAULT_JOB_LIMITS.get(kind))

    def checked(self) -> JobSettings:
        """These settings, or ``ValueError`` with a sentence for the first that is out of bounds."""
        jobs = self.heavy_jobs
        if not (isinstance(jobs, int) and not isinstance(jobs, bool) and jobs >= 1):
            raise ValueError(msg("at least one heavy job must be able to run at once"))
        if not (_number(self.wait_seconds) and self.wait_seconds >= 0):
            raise ValueError(msg("the wait before a computation starts cannot be negative"))
        if not (_number(self.idle_seconds) and self.idle_seconds > 0):
            raise ValueError(msg("a document's worker must be kept for some time without work"))
        if not all(_number(seconds) and seconds > 0 for seconds in self.limits.values()):
            raise ValueError(msg("the time limit of a heavy job must be more than 0 seconds"))
        return self


def _number(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool)


@dataclass
class WritingSettings:
    """Server settings ▸ Writing tools (E17.2, D1856): the language detector the glasses read words with, by name
    (``claudia``, or one from the server's detectors folder). A name the server does not have means ``claudia``."""

    detector: str = "claudia"


@dataclass
class ServerSettings:
    """The mutable part of a server's configuration, plus who last changed each part of it. Nothing here is a
    document, and nothing here is kept per document."""

    max_documents: int
    most_open_documents: int = DEFAULT_MOST_OPEN_DOCUMENTS
    """The most documents open at once on a server whose documents run in processes of their own (D1888). Past it the
    idle document unused longest is unloaded first. A limit of memory, apart from ``max_documents``, which counts the
    stored ones."""
    processes: ProcessSettings = field(default_factory=ProcessSettings)
    """How the supervisor watches the document processes (D1886)."""
    jobs: JobSettings = field(default_factory=JobSettings)
    """How the heavy jobs of the server's documents run (D1882, E3.15 S5)."""
    name: str | None = None
    """The server's own name, which an administrator gives it (D1060). A document's history names the server by it,
    and says "this server" while it has none; the pages' label prefers it (D168). Never made from an account's name
    (D151)."""
    access_secret: str | None = None
    ai: AiSettings = field(default_factory=AiSettings)
    typeset: TypesetSettings = field(default_factory=TypesetSettings)
    render: RenderSettings = field(default_factory=RenderSettings)
    security: SecuritySettings = field(default_factory=SecuritySettings)
    fonts: FontSettings = field(default_factory=FontSettings)
    writing: WritingSettings = field(default_factory=WritingSettings)
    changed: dict[str, Changed] = field(default_factory=dict)

    def note_changed(self, key: str, by: str) -> None:
        """Record that ``by`` (an administrator's name) just changed the setting named ``key``."""
        self.changed[key] = Changed(by, utc_now())

    def to_public_dict(self) -> dict:
        """Everything a settings page may see: never the access secret itself, only whether one is set."""
        return {
            "max_documents": self.max_documents,
            "most_open_documents": self.most_open_documents,
            "processes": asdict(self.processes),
            "jobs": asdict(self.jobs),
            "name": self.name,
            "access_secret_set": self.access_secret is not None,
            "ai": self.ai.public(),
            "typeset": asdict(self.typeset),
            "render": asdict(self.render),
            "security": asdict(self.security),
            "fonts": asdict(self.fonts),
            "writing": asdict(self.writing),
            "changed": {key: asdict(value) for key, value in self.changed.items()},
        }

    def dump(self) -> dict:
        """Everything, including the access secret in the clear. Only ever written to the private settings
        file (see module docstring); never sent to a client as this."""
        return {
            "max_documents": self.max_documents,
            "most_open_documents": self.most_open_documents,
            "processes": asdict(self.processes),
            "jobs": asdict(self.jobs),
            "name": self.name,
            "access_secret": self.access_secret,
            "ai": asdict(self.ai),
            "typeset": asdict(self.typeset),
            "render": asdict(self.render),
            "security": asdict(self.security),
            "fonts": asdict(self.fonts),
            "writing": asdict(self.writing),
            "changed": {key: asdict(value) for key, value in self.changed.items()},
        }

    @classmethod
    def load(cls, data: dict) -> ServerSettings:
        """The settings of :meth:`dump`."""
        settings = cls(
            max_documents=int(data["max_documents"]),
            most_open_documents=int(data.get("most_open_documents", DEFAULT_MOST_OPEN_DOCUMENTS)),
            processes=ProcessSettings(**data.get("processes", {})),
            jobs=JobSettings(**data.get("jobs", {})),
            name=data.get("name"),
            access_secret=data.get("access_secret"),
            ai=AiSettings.load(data.get("ai", {})),
            typeset=TypesetSettings(**data.get("typeset", {})),
            render=RenderSettings(**data.get("render", {})),
            security=SecuritySettings(**data.get("security", {})),
            fonts=FontSettings(**data.get("fonts", {})),
            writing=WritingSettings(**data.get("writing", {})),
        )
        settings.changed = {key: Changed(**value) for key, value in data.get("changed", {}).items()}
        return settings


def admin_dir(state_dir: Path) -> Path:
    """The folder the administrator state lives in, under the server's state folder."""
    return state_dir / ADMIN_SUBDIR


def load_settings(state_dir: Path, *, default_max_documents: int) -> ServerSettings:
    """The settings last saved under ``state_dir``, or freshly made ones if there are none yet (or the file is
    damaged: a server must still start)."""
    path = admin_dir(state_dir) / SETTINGS_FILE
    if path.is_file():
        try:
            return ServerSettings.load(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError, KeyError, TypeError):
            pass
    return ServerSettings(max_documents=default_max_documents)


def save_settings(state_dir: Path, settings: ServerSettings) -> None:
    """Write ``settings`` to ``state_dir``, replacing it atomically (the same guarantee the TLS key gets)."""
    folder = private_dir(admin_dir(state_dir))
    write_private(folder / SETTINGS_FILE, json.dumps(settings.dump()).encode("utf-8"))


def load_admins(state_dir: Path, directory) -> None:
    """Load the administrators last saved under ``state_dir`` into ``directory`` (an :class:`AdminDirectory`), if
    there are any. A damaged file leaves ``directory`` empty rather than stopping the server."""
    path = admin_dir(state_dir) / ADMINS_FILE
    if path.is_file():
        with contextlib.suppress(OSError, ValueError, KeyError, TypeError):
            directory.load(json.loads(path.read_text(encoding="utf-8")))


def save_admins(state_dir: Path, directory) -> None:
    """Write the administrators of ``directory`` to ``state_dir``, replacing the file atomically."""
    folder = private_dir(admin_dir(state_dir))
    write_private(folder / ADMINS_FILE, json.dumps(directory.dump()).encode("utf-8"))
