"""Names vulture cannot see being used. Each line says who uses it.

Everything here is public API of the kernel or a registration done by a decorator. New entries need a reason.
"""

from vulture.whitelist_utils import Whitelist

used = Whitelist()

used.dash_style  # python-pptx LineFormat property that tests/test_pptx.py sets on a shape
used.failed  # Context.failed: set by Document, read by models in settle() after a rolled-back command
used.__cause__  # ReplayError chains the original exception
used._add_1_to_2  # registered as an upcaster by a decorator (tests/test_commands.py)
used.Thing  # registered with a CommandRegistry by a decorator (tests/test_commands.py)
used.Bad  # registered with a CommandRegistry by a decorator (tests/test_commands.py)

# claudia-server: routes and protocol methods are registered by decorators and called by name
used.__getattr__  # claudia_server/__init__.py: Python calls it for a name not loaded yet (PEP 562, #705)
used.__dir__  # claudia_server/__init__.py: Python calls it for dir(claudia_server) (PEP 562)
used.protocol  # FastAPI route /api/protocol in create_app
used.live  # FastAPI WebSocket route in create_app
used.app_protocol  # FastAPI route /api/{app}/protocol (D431)
used.app_documents  # FastAPI route /api/{app}/docs (D431)
used.set_security  # FastAPI route PUT /api/admin/settings/security (admin_api, D1267)
used.fonts_page  # FastAPI route GET /api/admin/fonts (admin_fonts, D1041)
used.hold_file  # FastAPI route POST /api/admin/fonts/files (admin_fonts)
used.let_go  # FastAPI route DELETE /api/admin/fonts/files (admin_fonts, CODE-49)
used.change_getting  # FastAPI route PATCH /api/admin/fonts/getting (admin_fonts, D1803)
used.app_live  # FastAPI WebSocket route /api/{app}/docs/{id}/ws (D431)
used.present  # FastAPI WebSocket route /api/presence (D434)
used.upload  # FastAPI route POST /api/uploads (D440)
used.place  # FastAPI route POST /api/uploads/{token}/place (D442)
used.landing  # FastAPI route / in create_app
used.font_file  # FastAPI route /api/fonts/{name} in font_router (fonts.py)
used.hyphenation_listing  # FastAPI route /api/hyphenation (hyphenation.py)
used.hyphenation_file  # FastAPI route /api/hyphenation/{sha256} (hyphenation.py)
# admin_api.py: the /api/admin/* routes, registered the same way
used.setup  # POST /api/admin/setup
used.check_setup_code  # POST /api/admin/setup-code (D1372)
used.dismiss_reset  # DELETE /api/admin/reset-note (D1375)
used.logout  # POST /api/admin/logout
used.add_admin  # POST /api/admin/admins
used.remove_admin  # DELETE /api/admin/admins/{name}
used.set_max_documents  # PUT /api/admin/settings/max-documents
used.set_most_open_documents  # PUT /api/admin/settings/most-open-documents (D1888)
used.set_processes  # PUT /api/admin/settings/processes (D1897)
used.held_documents  # GET /api/admin/documents/held (D1896)
used.reopen_document  # POST /api/admin/documents/held/{app}/{id}/reopen (D1896)
used.reveal_access_secret  # GET /api/admin/settings/access-secret
used.put_access_secret  # PUT /api/admin/settings/access-secret
used.rotate_access_secret  # POST /api/admin/settings/access-secret/rotate
used.set_ai  # PUT /api/admin/settings/ai
used.set_typeset  # PUT /api/admin/settings/typeset
used._ping  # core_methods.method("ping")
used._set_print_page  # computes_methods.method("set_print_page")
used._set_sheet_print  # computes_methods.method("set_sheet_print")
used._set_locale  # core_methods.method("set_locale") (D323)
used._ai_consent  # core_methods.method("ai_consent") (E7.11, D264)
used._set_ai_consent  # core_methods.method("set_ai_consent") (E7.11, D264)
used._change_role  # core_methods.method("change_role") (D1263, D1284)
used._remove_person  # core_methods.method("remove_person") (D1263, D1284)
used._snapshot  # core_methods.method("snapshot")
used._changes_since  # core_methods.method("changes_since")
used._history  # core_methods.method("history")
used._save_checkpoint  # core_methods.method("save_checkpoint")
used._presence  # core_methods.method("presence")
used._lock  # core_methods.method("lock")
used._unlock  # core_methods.method("unlock")
used._new_recovery_key  # core_methods.method("new_recovery_key")
used._chat  # core_methods.method("chat")
used._log  # core_methods.method("log")
used._chat_log  # core_methods.method("chat_log")
used._add_user  # core_methods.method("add_user")
used._roster  # core_methods.method("roster")
used._make_list  # composes_methods.method("make_list") (composes_lists.py)
used._indent_item  # composes_methods.method("indent_item")
used._continue_list  # composes_methods.method("continue_list")
used._list_start  # composes_methods.method("list_start")
used._leave  # core_methods.method("leave")
used._change_password  # core_methods.method("change_password")
used._propose_owner  # core_methods.method("propose_owner")
used._accept_owner  # core_methods.method("accept_owner")
used._delete_document  # core_methods.method("delete_document")
used._set_details  # core_methods.method("set_details")
used._export_content  # core_methods.method("export_content")
used._export_claudia  # core_methods.method("export_claudia")
used._report_output  # core_methods.method("report_output")
used._audit_log  # core_methods.method("audit_log")
used._download_claudia  # core_methods.method("download_claudia")
used._export_office  # composes/computes/creates methods.method("export_office") (D212)
used._help_search  # core_methods.method("help_search") (E13.1, E13.3)
used._help_topic  # core_methods.method("help_topic") (E13.1, E13.3)
used._sheets  # computes_methods.method("sheets")
used._tabs  # computes_methods.method("tabs") (E6.31)
used._slide  # computes_methods.method("slide") (E6.31)
used._number_formats  # computes_methods.method("number_formats") (D378)
used._cells  # computes_methods.method("cells")
used._set_cells  # computes_methods.method("set_cells")
used._random_state  # computes_methods.method("random_state")
used._resample  # computes_methods.method("resample")
used._set_random_seed  # computes_methods.method("set_random_seed")
used._outcome_table  # computes_methods.method("outcome_table")
used._trace  # computes_methods.method("trace")
used._random_preview  # computes_methods.method("random_preview")
used._add_sheet  # computes_methods.method("add_sheet")
used._structure  # computes_methods.method("structure")
used._sizes  # computes_methods.method("sizes")
used._resize_lines  # computes_methods.method("resize_lines")
used._function_help  # computes_methods.method("function_help") (E13.5, E13.6)
used._charts  # computes_methods.method("charts") (E6.6)
used._chart_figure  # computes_methods.method("chart_figure") (E6.6)
used._chart_kinds  # computes_methods.method("chart_kinds") (E6.33)
used._preview_figure  # computes_methods.method("preview_figure") (E6.33)
used.print_as  # ChartKind.print_as (D1860): how a kind is put on paper, read by tests/e2e/specs/test_charts.py
used._define_chart  # computes_methods.method("define_chart") (E6.6)
used._update_chart  # computes_methods.method("update_chart") (E6.6)
used._forget_chart  # computes_methods.method("forget_chart") (E6.6)
used._insert_chart  # computes_methods.method("insert_chart") (E6.31)
used._move_to_slide  # computes_methods.method("move_to_slide") (E6.31)
used._remove_object  # computes_methods.method("remove_object"), in place of the shared one (E6.31)
used._define_name  # computes_methods.method("define_name") (E6.5)
used._rename_name  # computes_methods.method("rename_name") (E6.5)
used._remove_name  # computes_methods.method("remove_name") (E6.5)
used._sql_preview  # computes_methods.method("sql_preview") (E6.5)
used._define_sql  # computes_methods.method("define_sql") (E6.5)
used._pivots  # computes_methods.method("pivots") (E6.30)
used._define_pivot  # computes_methods.method("define_pivot") (E6.30)
used._update_pivot  # computes_methods.method("update_pivot") (E6.30)
used._delete_pivot  # computes_methods.method("delete_pivot") (E6.30)
used._pivot_sql  # computes_methods.method("pivot_sql") (E6.30)
used._pivot_to_sql  # computes_methods.method("pivot_to_sql") (E6.30)
used._paragraphs  # composes_methods.method("paragraphs")
used._proposals  # composes_methods.method("proposals")
used._replace_text  # composes_methods.method("replace_text")
used._add_paragraph_after  # composes_methods.method("add_paragraph_after")
used._set_wrap  # composes_methods.method("set_wrap") (D1061)
used._set_style  # composes_methods.method("set_style")
used._set_page  # composes_methods.method("set_page")
used._language  # table.method("language") in printing.add_language_methods
used._set_language  # table.method("set_language") in printing.add_language_methods
used._print_setup  # table.method("print_setup") in creates_methods_with
used._set_print_setup  # table.method("set_print_setup") in creates_methods_with
used._set_slide_notes  # table.method("set_slide_notes") in creates._add_plan_methods (D342)
used._set_slide_time  # table.method("set_slide_time") in creates._add_plan_methods (D343)
used._SetLanguageAsFirstWritten  # registered by its decorator: replays logs that wrote "composes.SetLanguage" (D917)
used._change_style  # composes_methods.method("change_style")
used._deviate_style  # composes_methods.method("deviate_style")
used._rename_style  # composes_methods.method("rename_style")
used._set_heading_level  # composes_methods.method("set_heading_level")
used._check_css  # composes_methods.method("check_css")
used._style_deletion  # add_style_methods: table.method("style_deletion") (D226)
used._delete_style  # add_style_methods: table.method("delete_style") (D226)
used._hide_style  # add_style_methods: table.method("hide_style") (D226)
used._look  # composes_methods.method("look")
used._hold  # composes_methods.method("hold")
used._propose  # composes_methods.method("propose")
used._accept  # composes_methods.method("accept_proposal")
used._reject  # composes_methods.method("reject_proposal")
used._paragraph_by_id  # registered as an upcaster by a decorator (composes tests/test_text_documents_are_forever.py)
used._boom  # registered with a MethodTable by a decorator (tests/test_server_hub.py)
used._nan  # registered with a MethodTable by a decorator (tests/test_server_hub.py)
used._even  # registered as a parameter kind by a decorator (tests/test_server_protocol.py)
used._double  # registered with a MethodTable by a decorator (tests/test_server_protocol.py)
used._echo  # registered with a MethodTable by a decorator (tests/test_server_protocol.py, E5.7/D31 locale test)
used.should_exit  # uvicorn.Server reads it to stop (tests/test_client_trust.py)
used.redirect_request  # urllib calls it on a redirect (tests/test_server_redirect.py)
used._test_client_calls_the_server_by_a_name_it_answers_to  # autouse fixture of packages/claudia-server/tests
used._restore_active_translation  # autouse fixture of clients/linux/tests/test_i18n.py (D160)
used._german  # autouse fixture of clients/linux/tests/test_shell_strings_german.py (D160)
used._slides  # creates_methods_with(...).method("slides")
used._peek_branch  # core_methods.method("peek_branch")
used._restore_policy  # core_methods.method("restore_policy")
used._set_restore_policy  # core_methods.method("set_restore_policy")
used._propose_restore  # core_methods.method("propose_restore")
used._propose_restore_step  # core_methods.method("propose_restore_step") (D553)
used._propose_switch  # core_methods.method("propose_switch")
used._answer_restore  # core_methods.method("answer_restore")
used._withdraw_restore  # core_methods.method("withdraw_restore")
used._discard_side_history  # core_methods.method("discard_side_history")
used._redaction_plan  # core_methods.method("redaction_plan") (D726)
used._redact  # core_methods.method("redact") (D726)
used._slide  # creates_methods_with(...).method("slide")
used._styles  # add_style_methods(...).method("styles")
# styles.py: the style and palette methods every app shares, registered the same way (E1.10, D200)
used._palette_method  # add_style_methods(...).method("palette")
used._set_role  # add_style_methods(...).method("set_role")
used._replace_palette  # add_style_methods(...).method("replace_palette")
used._set_object_style  # add_style_methods(...).method("set_object_style")
used._deviate_object_style  # add_style_methods(...).method("deviate_object_style")
used._set_paragraph_style  # add_style_methods(...).method("set_paragraph_style")
used._style_model  # add_target_methods(...).method("style_model")
used._apply_style  # add_target_methods(...).method("apply_style")
used._deviate  # add_target_methods(...).method("deviate")
used._style_uses  # add_target_methods(...).method("style_uses")
used._cell_styles  # computes_methods.method("cell_styles")
used._cell_style_at  # computes_methods.method("cell_style_at")
used._clear_cell_style  # computes_methods.method("clear_cell_style")
used._search_find  # computes_methods.method("search_find")
used._search_preview  # computes_methods.method("search_preview")
used._search_replace  # computes_methods.method("search_replace")
used._add_slide  # creates_methods_with(...).method("add_slide")
used._add_object  # creates_methods_with(...).method("add_object")
used._set_text  # creates_methods_with(...).method("set_text")
used._set_snap  # creates_methods_with(...).method("set_snap")
used._object_gets_image_fields  # registered as an upcaster by a decorator (claudia_creates AddObject schema 1 -> 2)
used._objects  # computes_methods.method("objects")
used._object_gets_snap_field  # registered as an upcaster by a decorator (claudia_creates AddObject schema 2 -> 3)
used._objects_with_descriptions  # registered as an upcaster by a decorator (claudia_core AddObject schema 1 -> 2)

# claudia-creates-io: set-only properties of python-pptx's own objects (never read back by our code, only by
# python-pptx itself when the file is saved)
used.rgb  # RGBColor set on a run's/shape's .color or .fore_color (claudia_creates_io.pptx._style_text/_style_shape)
used.slide_width  # Presentation.slide_width, set once per deck (claudia_creates_io.pptx.slides_to_pptx)
used.slide_height  # Presentation.slide_height, set once per deck (claudia_creates_io.pptx.slides_to_pptx)

# scripts/menu_audit.py: set-only properties of openpyxl's own objects (never read back by our code, only by openpyxl
# itself when the workbook is saved)
used.font  # a cell's Font (the Diagnosis sheet's look)
used.fill  # a cell's PatternFill
used.alignment  # a cell's Alignment
used.border  # a cell's Border
used.freeze_panes  # Worksheet.freeze_panes
used.ref  # Worksheet.auto_filter.ref

# claudia-fonts: set on a fontTools table in claudia_fonts.testing, which tests use
used.macStyle  # head.macStyle is read by fontTools when the font is saved

# claudia-typeset tests: pytest reads these by name
used.pytestmark  # module variable read by pytest (skip conditions, markers such as gtk and e2e, fixtures)
used.needs_tex  # fixture requested by name with pytest.mark.usefixtures("needs_tex") in the real-engine tests

# claudia-shell-gtk (clients/linux): frameworks call these by name
used.do_activate  # Gio.Application virtual method: GLib calls it when the application is activated
used.pytest_collection_modifyitems  # pytest hook, found by name (clients/linux/tests/conftest.py)
used.do_GET  # http.server calls it by name (the stub site of clients/linux/tests/test_webpage.py)
used.log_message  # http.server calls it by name (silences the stub site's log)
used.optionxform  # configparser reads this attribute to keep the case of keys (test_identity.py)
used.protocol_version  # http.server reads it to answer HTTP/1.1 (stub server, clients/linux/tests/test_connection.py)
used.menu_file  # Gtk.Template children of window.ui: GTK fills them by id; window.py's _attach_menus reads them by name
used.menu_edit  # (same)
used.menu_insert  # (same)
used.menu_format  # (same)
used.menu_view  # (same)
used.menu_tools  # (same)
used.menu_preferences  # (same)
used.menu_help  # (same)

# claudia-odf-io
used.StartElementHandler  # expat calls the handlers assigned to these attributes (splice.py's `_spans`)
used.EndElementHandler  # (same)
used._objects_without_renderings  # registered as an upcaster by a decorator (claudia_core AddObject 2 -> 3, D390)
used._objects_with_one_pointer  # registered as an upcaster by a decorator (core AddObject 5 -> 6, D1211)
used._objects_without_names  # registered as an upcaster by a decorator (claudia_core AddObject 3 -> 4, D550)
used._names_not_yet_shared  # registered as an upcaster by a decorator (computes AddSheet, AddChart 1 -> 2, D550)
used._names_not_yet_shared_with_ranges  # upcaster by a decorator (core AddObject 4, RenameThing 1, D552)
used._quick  # autouse fixture of packages/claudia-server/tests/test_server_rendering_jobs.py
used.no_process_outlives_its_test  # autouse fixture of packages/claudia-server/tests/test_document_side.py
used.val  # python-docx: assigning `.val` of an ilvl or numId writes its ``w:val`` (claudia_composes_io._docx_lists)
used.left_indent  # python-docx: assigning it writes the ``w:ind`` of a style (claudia_composes_io._docx_styles)
used.right_indent  # python-docx: the same, for the right side
used.line_spacing_rule  # python-docx: assigning it writes the ``w:spacing`` rule of a style
used._peek_revision  # registered as a protocol method by a decorator (server test_server_peek_revision.py)
used.thing_last_seen  # registered as a protocol method by a decorator (server test_server_as_of.py)
used.as_planned  # registered as a protocol method by a decorator (server test_server_as_of.py)
used.sheet_format  # openpyxl: assigning it writes the sheet's ``sheetFormatPr`` (xlsx_write_looks, D458)
used._blob  # python-pptx: a generic Part keeps its bytes in ``_blob`` (claudia_creates_io.pptx_setup, D461)
used._new_scheme  # structure_methods: table.method("new_scheme")
used._change_scheme  # structure_methods: table.method("change_scheme")
used._reset_scheme  # structure_methods: table.method("reset_scheme")
used._remove_scheme  # structure_methods: table.method("remove_scheme")
used._set_style_numbering  # styles: table.method("set_style_numbering")
used._set_contents  # structure_methods: table.method("set_contents")
used._insert_contents  # composes_contents: table.method("insert_contents")
used._remove_contents  # composes_contents: table.method("remove_contents")
used._insert_agenda  # creates: table.method("insert_agenda")
used._fields  # structure_methods: table.method("fields")
used._targets  # structure_methods: table.method("reference_targets")
used._insert_reference  # structure_methods: table.method("insert_reference")
used._set_field  # structure_methods: table.method("set_field")
used.source_id  # TableSource.source_id: what a linked table reads (E9.33, D1209); tests/test_tables.py
used._export_choices  # composes_methods.method("export_choices"): the export dialog's tick (E1.13, A4)
used._name_and_describe_range  # computes_methods.method("name_and_describe_range") (D1317)
used.font_file  # table.method("font_file") in add_fonts_in_document_methods (E3.13, D1045)
used.fonts_in_document  # table.method("fonts_in_document") in add_fonts_in_document_methods (E3.13, D1042)
used.replace_font  # table.method("replace_font") in add_fonts_in_document_methods (E3.13, D1052)
used.use_this_version  # table.method("use_this_version") in add_fonts_in_document_methods (E3.13, D1054)
used.keep_server_fonts  # table.method("keep_server_fonts") in add_fonts_in_document_methods (E3.13, D1053)
used.check_font_file  # table.method("check_font_file") in add_fonts_in_document_methods (E3.13, D1056)
used.add_font  # table.method("add_font") in add_fonts_in_document_methods (E3.13, D1056)
used.add_font_to_server  # table.method("add_font_to_server") in add_fonts_in_document_methods (E3.13, D1057, D1058)
used.what_if_start  # table.method("what_if_start") in add_what_if_methods (D1308)
used.what_if_apply  # table.method("what_if_apply") in add_what_if_methods (D1308)
used.as_what_if  # table.method("as_what_if") in add_what_if_methods (D1308)
used.what_if_changes  # table.method("what_if_changes") in add_what_if_methods (D1308)
used.what_if_commit  # table.method("what_if_commit") in add_what_if_methods (D1308)
used.what_if_drop  # table.method("what_if_drop") in add_what_if_methods (D1308)
used._empty_cache  # autouse pytest fixture (packages/claudia-document-file/tests/test_warm_login.py)
used.do_POST  # FakeAnthropic's request handler (http.server calls it by name; E7.11)
used.daemon_threads  # FakeAnthropic's server class (http.server reads it; E7.11)
