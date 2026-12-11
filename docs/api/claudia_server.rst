claudia-server API reference
============================

.. module:: claudia_server

The public API is exactly what ``claudia_server.__all__`` lists (see :doc:`../versioning`). The network protocol itself
is described on :doc:`../server`.

Application
-----------

.. autofunction:: claudia_server.create_app
.. autoclass:: claudia_server.Gateway
.. autoclass:: claudia_server.IdleWatch
.. autoclass:: claudia_server.LoginThrottle
   :members:
.. autoclass:: claudia_server.KdfPolicy
   :members:

Apps on one server
------------------

.. autoclass:: claudia_server.Suite
.. autoclass:: claudia_server.Module
.. autodata:: claudia_server.suite.APP_MODELS
.. autoclass:: claudia_server.FolderLock
.. autoclass:: claudia_server.FolderLocked

Document processes (E3.15)
--------------------------

The seam between the main process and an app's documents (S2, D1887): what the gateway and the settings pages may ask
of an app, answered by :class:`claudia_server.Module` in the server's own process and by
:class:`~claudia_server.document_host.ProcessHost` with a process per document.

.. autoclass:: claudia_server.app_host.AppHost
   :members: app, exists, find, listing, place, enter, tell_open_documents, open_documents_asking_for
.. autoclass:: claudia_server.app_host.Session
   :members:
.. autoclass:: claudia_server.app_host.Hello(doc_id, params, locale, may_create=False, upload=None, details=("", ()))
   :no-members:
.. autoclass:: claudia_server.app_host.Entered(account, created, imported, connect)
   :no-members:
.. autoclass:: claudia_server.app_host.Guards(hashing, creating, take_upload)
   :no-members:

A server that keeps its documents in a folder runs each open document in a process of its own (D1880, D1898); see
:doc:`../server`. Where the systems part ways (D1894):

.. autofunction:: claudia_server.document_process.start_method
.. autodata:: claudia_server.document_process.FORKSERVER
.. autodata:: claudia_server.document_process.SPAWN
.. autofunction:: claudia_server.document_process.context_for
.. autofunction:: claudia_server.document_process.document_processes
.. autofunction:: claudia_server.document_process.preload_for

The main process's side:

.. autoclass:: claudia_server.document_host.ProcessHost(hub, directory, *, processes, plan, kdf, desk, tools)
   :no-members:

   .. automethod:: shared
   .. automethod:: exists
   .. automethod:: listing
   .. automethod:: enter
   .. automethod:: stop
.. autoclass:: claudia_server.document_host.DocumentProcesses(models, *, method=None, most_open=50, clock=time.monotonic, spare=None, supervisor=None, watch=None)
   :members: process_for, running, of, count, start, refuse_if_held, stop
.. autoclass:: claudia_server.document_host.RunningDocument(processes, app, doc_id, process, connection)
   :no-members:

   .. automethod:: enter
   .. automethod:: tell
   .. automethod:: touch
   .. automethod:: watch
   .. automethod:: kill
   .. automethod:: how
.. autoclass:: claudia_server.document_host.RemoteSession(running, sid, ticket, user, locale, send, hang_up)
   :members: greet, handle, close

The supervisor (S4, D1886, D1895-D1897): which documents died, and which it holds closed. A document whose process
ended unasked comes back when its windows connect again; after three deaths in five minutes it is held closed, also
across a restart of the server, until an administrator opens it again.

.. autoclass:: claudia_server.supervisor.Supervisor
   :members: died, deaths, is_held, held, reopen
.. autoclass:: claudia_server.supervisor.Held
   :no-members:
.. autodata:: claudia_server.protocol.RESTARTED_CLOSE
.. autodata:: claudia_server.protocol.HELD_CLOSE
.. autoclass:: claudia_server.server_settings.ProcessSettings
   :members: checked
.. autofunction:: claudia_server.memory_cap.cap_process

What the Documents page of the server settings shows (S8): what the server keeps, and what runs now.

.. autofunction:: claudia_server.documents_view.kept
.. autofunction:: claudia_server.documents_view.in_use
.. autofunction:: claudia_server.process_memory.resident_bytes

What a document process starts from, and the link:

.. autoclass:: claudia_server.document_plan.DocumentPlan(app, model, store, folder, **options)
   :no-members:

   .. automethod:: storage
.. autodata:: claudia_server.document_plan.SEALED
.. autodata:: claudia_server.document_plan.PLAIN
.. autoclass:: claudia_server.document_plan.RenderPlan(state_dir, plugins_dir, tools)
   :no-members:
.. autoclass:: claudia_server.document_plan.Shared()
   :no-members:
.. autoclass:: claudia_server.document_link.Link(connection, *, trusted_peer, **callbacks)
   :members: send_frame, send, call, call_blocking, close
.. autoclass:: claudia_server.document_link.Frame(sid, data)
   :no-members:
.. autoclass:: claudia_server.document_link.LinkClosed
.. autoclass:: claudia_server.document_link.CallFailed
.. autoclass:: claudia_server.document_side.DocumentSide(connection)

Fonts got from font sources
---------------------------

.. autoclass:: claudia_server.font_getting.FontGetter(fonts, settings, *, sources, download)
   :no-members:

Hub
---

.. autoclass:: claudia_server.Hub
.. autoclass:: claudia_server.HostedDocument
.. autoclass:: claudia_server.Connection
.. autoclass:: claudia_server.DocumentProvider
.. autoclass:: claudia_server.MemoryProvider
.. autoclass:: claudia_server.StoredInfo
.. autoclass:: claudia_server.FileProvider
.. autoclass:: claudia_server.FileDirectory
.. autoclass:: claudia_server.SealedDocuments
.. autoclass:: claudia_server.HubError
.. autoclass:: claudia_server.Room

Heavy jobs
----------

Every document runs its heavy jobs (an export, an import, a heavy formula) in a worker of its own, through its
executor; tokens bound how many run at once on the whole server (E3.15 S5, D1882, D1883).

.. autoclass:: claudia_server.DocumentExecutor
   :members: snapshot, view, changed, worker_pids, stop
.. autoclass:: claudia_server.Tokens
   :members:
.. autoclass:: claudia_server.LocalTokens
   :members: take, take_now, give_back
.. autoexception:: claudia_server.Stale
.. autoclass:: claudia_server.server_settings.JobSettings
   :members: limit, checked

The worker pool each executor runs its jobs in:

.. autoclass:: claudia_server.WorkerPool
.. autodata:: claudia_server.DEFAULT_WORKERS
.. autodata:: claudia_server.DEFAULT_MAX_WAITING
.. autoexception:: claudia_server.PoolBusy
.. autoexception:: claudia_server.JobFailed

Administrators
--------------

Not in ``__all__`` (the admin API is reached over HTTP, see :doc:`../server`, *The first administrator*); documented
for the setup code and the start options ``--reset-administrators`` and ``--admin`` (SEC-12, D1370–D1376).

.. automodule:: claudia_server.setup_code
   :members: SetupCode, normalize, code_path, write_code, read_code, remove_code

.. automodule:: claudia_server.admin_start
   :members: AdminOptions, AdminStart, ResetNote, prepare_administrators, read_password_file, load_reset_note,
      dismiss_reset_note

Heavy formulas
--------------

Computes a document's deferred heavy formulas (``Calculator.pending_heavy``), whole, in the document's worker above
(decisions D37, D1314, D1884).

.. autoclass:: claudia_server.HeavyDispatcher
.. autoclass:: claudia_server.Viewing
   :members:

Protocol
--------

.. autodata:: claudia_server.PROTOCOL_VERSION
.. autoclass:: claudia_server.MethodTable
.. autoclass:: claudia_server.Method
.. autoclass:: claudia_server.protocol.Effect
   :members:
   :undoc-members:
.. autoclass:: claudia_server.Limits
.. autoclass:: claudia_server.protocol.Context
.. autoclass:: claudia_server.audience.Reader
.. autoclass:: claudia_server.protocol.Param
.. autoclass:: claudia_server.RequestError
.. autofunction:: claudia_server.parse_request
.. autofunction:: claudia_server.methods_for
.. autodata:: claudia_server.computes_methods
   :no-value:
.. autodata:: claudia_server.creates_methods
   :no-value:
.. autofunction:: claudia_server.creates_methods_with

Restore
-------

.. autoclass:: claudia_server.RestoreCoordinator
.. autoclass:: claudia_server.RestoreProposal
.. autoclass:: claudia_server.Resolution
.. autoclass:: claudia_server.RestoreError

Help
----

.. autoclass:: claudia_server.HelpLibrary
.. autoclass:: claudia_server.Topic
.. autofunction:: claudia_server.parse_topic
.. autofunction:: claudia_server.default_library
.. autoclass:: claudia_server.HelpContentError

Ai
---------

.. autoclass:: claudia_server.Ai
.. autoclass:: claudia_server.Engine
.. autoclass:: claudia_server.Task
.. autoclass:: claudia_server.Say
.. autoclass:: claudia_server.Call
.. autoclass:: claudia_server.AsyncEngine
.. autoclass:: claudia_server.ScriptedEngine
.. autofunction:: claudia_server.stand_in_ai_for
.. autoclass:: claudia_server.ModelEngine
.. autofunction:: claudia_server.model_ai_for

What ``ModelEngine`` is given (not in ``__all__``; documented so its signature resolves): one question's limits, the
app's view of its documents for the model, and what the app teaches the ai about working in it (E7.2).

.. autoclass:: claudia_server.model_engine.Budget
.. autoclass:: claudia_server.model_engine.ConversationMemory
.. autoclass:: claudia_server.lens.Lens
.. autoclass:: claudia_server.lens.Recorder
.. autoclass:: claudia_server.ai_guidance.Guidance
.. autoclass:: claudia_server.ai_guidance.Skill
.. autofunction:: claudia_server.ai_guidance.load_guidance
.. autofunction:: claudia_server.ai_guidance.parse_skills

Printing
--------

What the apps that print share (D917): the ``language`` and ``set_language`` methods, and the rule that only people
(not the ai) change how a document prints.

.. autofunction:: claudia_server.printing.add_language_methods
.. autofunction:: claudia_server.printing.people_only

Fonts
-----

What ``create_app`` is given to serve fonts to clients (not in ``__all__``; documented so its signature resolves):
``GET /api/fonts``, ``/api/fonts/{sha256}`` and ``/api/fonts/{sha256}.woff2`` (D905). Fonts for this server only go to
its own people (D1041).

.. autoclass:: claudia_server.fonts.FontService
   :members:
.. autofunction:: claudia_server.fonts.font_router
.. autodata:: claudia_server.fonts.FONTS_FORMAT
.. autodata:: claudia_server.fonts.Origin

Hyphenation patterns for the clients' layout, the same way (D913): ``GET /api/hyphenation`` and
``/api/hyphenation/{sha256}``, and ``python -m claudia_server.hyphenation fetch DIR``.

.. autoclass:: claudia_server.hyphenation.HyphenationService
   :members:
.. autoclass:: claudia_server.hyphenation.Language
   :members:
.. autoclass:: claudia_server.hyphenation.PatternFile
   :members:
.. autofunction:: claudia_server.hyphenation.hyphenation_router
.. autofunction:: claudia_server.hyphenation.read_lock
.. autofunction:: claudia_server.hyphenation.fetch
.. autodata:: claudia_server.hyphenation.HYPHENATION_FORMAT

The language packages of the writing tools (E17.9, D1852, D1855): from ``--languages DIR``, else
``$CLAUDIA_LANGUAGES_DIR`` (set by the installers, which bring German and English), else ``STATE_DIR/languages``;
checked at start and named in the banner, their data read when first asked, and listed with the sources of their data at ``GET /api/languages`` for Help ▸ About ▸ Data and licences. Built with
``python -m claudia_language build DIR`` (:mod:`claudia_language`). Which language each word of a text is in is
:meth:`~claudia_server.languages.LanguageService.read_words` (E17.2, D1856): the detector Server settings ▸ Writing
tools names, among Claudia's own and those of ``STATE_DIR/detectors``.

.. autoclass:: claudia_server.languages.LanguageService
   :members:
.. autodata:: claudia_server.languages.DEFAULT_DETECTOR
.. autofunction:: claudia_server.languages.languages_router
.. autodata:: claudia_server.languages.LANGUAGES_FORMAT

Containers
------------------------

What makes the picture of a container (D395; not in ``__all__``, documented so the signatures that name
it resolve): the methods that put one in a document, and the job that renders it as an ordinary edit.

.. autoclass:: claudia_server.containers.RenderDesk
   :members:

.. autoclass:: claudia_server.containers.RenderRecipe

Users
-----

.. autoclass:: claudia_server.Account
.. autoclass:: claudia_server.Credentials
.. autoclass:: claudia_server.UserDirectory
.. autoclass:: claudia_server.WarmableDirectory
.. autoclass:: claudia_server.ScryptDirectory
.. autoclass:: claudia_server.AuthRefused

Server settings
----------------

Who may configure the server — a separate identity from any document's own users, above — and what they have
configured it to do.

.. autoclass:: claudia_server.AdminAccount
.. autoclass:: claudia_server.AdminDirectory
.. autofunction:: claudia_server.needs_administrator
.. autoclass:: claudia_server.AdminSession
.. autoclass:: claudia_server.AdminSessions
.. autoclass:: claudia_server.AdminContext
.. autoclass:: claudia_server.AiRuntime
.. autoclass:: claudia_server.ai_desk.ProviderDesk
.. autoclass:: claudia_server.ai_desk.Decision
.. autoclass:: claudia_server.ai_desk.Runner

The local model in an AI server of its own (E3.15 S7, D1970, D1973):

.. automodule:: claudia_server.ai_server_runner
   :no-index:
.. autoclass:: claudia_server.ai_server_runner.AiServerRunner
   :members: start, loaded, status, start_again, answer, close
.. autoclass:: claudia_server.ai_server_runner.AiServerStart
.. autoclass:: claudia_server.ai_consent.AiConsent
.. autoclass:: claudia_server.ai_consent.ConsentBook
.. autofunction:: claudia_server.admin_router

Server settings ▸ Fonts (E3.13 f, D1041): ``/api/admin/fonts``, its ``files``, ``check`` and ``collections`` routes.

.. automodule:: claudia_server.admin_fonts
   :no-index:
.. autofunction:: claudia_server.admin_fonts.font_admin_routes
.. autoclass:: claudia_server.admin_fonts.FontsPageServer
.. autoclass:: claudia_server.admin_fonts.FontUploads
   :members:
.. autodata:: claudia_server.admin_fonts.ADMIN_FONTS_FORMAT
.. autodata:: claudia_server.admin_fonts.HOLD_SECONDS
.. autoclass:: claudia_server.admin_fonts.ServerFonts

The server's fonts and a document's kept fonts, for one open document (E3.13, D1042): ``Context.document_fonts``.

.. autoclass:: claudia_server.document_fonts.DocumentFonts
.. autoclass:: claudia_server.document_fonts.FontStatus
.. autoclass:: claudia_server.document_fonts.Problem
.. autoclass:: claudia_server.document_fonts.fonts.FoundFile
.. autoclass:: claudia_server.document_fonts.adding.ToServer
.. autoclass:: claudia_server.ServerSettings
.. autoclass:: claudia_server.AiSettings
.. autoclass:: claudia_server.SecuritySettings
.. autoclass:: claudia_server.TypesetSettings
.. autoclass:: claudia_server.server_settings.RenderSettings
.. autoclass:: claudia_server.server_settings.ClaudeSettings
.. autoclass:: claudia_server.server_settings.WritingSettings
   :members:
.. autoclass:: claudia_server.server_settings.FontSettings
.. autofunction:: claudia_server.server_settings.checked_got_fonts_limit
.. autodata:: claudia_server.server_settings.GOT_FONTS_LIMIT
.. autodata:: claudia_server.server_settings.LEAST_GOT_FONTS_LIMIT
.. autoclass:: claudia_server.Changed
.. autofunction:: claudia_server.load_settings
.. autofunction:: claudia_server.save_settings
.. autofunction:: claudia_server.load_admins
.. autofunction:: claudia_server.save_admins

Encryption
----------

.. autoclass:: claudia_server.Certificate
.. autofunction:: claudia_server.ensure_certificate
.. autoclass:: claudia_server.CertificateError

Further names
-------------

The rest of what ``claudia_server.__all__`` lists, by the module that defines it.

.. rubric:: ``claudia_server.ai``

.. autodata:: claudia_server.AiTurn

.. rubric:: ``claudia_server.auth``

.. autodata:: claudia_server.AI_USER

.. rubric:: ``claudia_server.apps.composes.methods``

.. autodata:: claudia_server.composes_methods

.. rubric:: ``claudia_server.apps.computes.methods``

.. autofunction:: claudia_server.computes_methods_with

.. rubric:: ``claudia_server.protocol``

.. py:data:: claudia_server.ERROR_CODES
   :type: dict[str, str]

   Every error code a request can fail with, each with what it means: the ``code`` of a ``RequestError`` and of an
   error frame. ``GET /api/protocol`` serves it as ``errors``.
.. py:data:: claudia_server.EVENTS
   :type: dict[str, str]

   The events the server sends that have a description of their own, each with what it carries; the state events of the apps are not in it. ``GET /api/protocol`` serves it, with them, as ``events``.
.. autodata:: claudia_server.core_methods

.. rubric:: ``claudia_server.apps.composes.standin``

.. autoclass:: claudia_server.TextEngine

Templates
---------

What is not in ``__all__``, documented because the routes and methods name it (E10.4, E10.22, D1537, D1538).

.. autoclass:: claudia_server.apps.creates.template_library.Listed
.. autoclass:: claudia_server.apps.creates.template_library.TemplateLibrary
   :members:
.. autofunction:: claudia_server.apps.creates.template_library.template_file
.. autofunction:: claudia_server.apps.creates.template_library.read_template_file
