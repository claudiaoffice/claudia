# E6.33 slice A: channels, the binder, and changing a chart (2026-12-03, built 2026-12-04)

The plan slice A was built after; the specs are `specs/computes/chart-channels.feature` and `chart-editing.feature`, the
decisions D1870 to D1877. "Ran" is a probe of 2026-12-03 at `e6552fb2`; "Q…" was a question of the reviews. Built otherwise:

* The reader is `chart_reader.py`; `base`'s kinds declare `leads` (the first column) beside `accepts` and `missing`.
* `RestoreCharts` (`chart_commands.py`) is the command called `RestoreChartSources` here. The hook for `UpdateAsset` is
  `Command.moved_asset`, not one of `AssetKind`: the edit knows what it moves, a kind of asset does not.
* `NamedRange` keeps `column_purposes` by offset and moves them with the new `columns` (ids) on every edit.
* The client moves the draft itself (`web/app/lib/chart-moves.ts`); both sides are tested with one list of cases.
* Formats of cells are read for a whole source at once (`CellStyles.styles_in`); there is no `number_format_at`.

## The path of the data

```
source ──reader──▶ Columns ──binder──▶ Bound ──draw of the kind──▶ figure
 (which cells)     (typed,    (channels filled,    (traces, layout)
                    turned     split, gaps, what
                    once)      is left out)
```

Only the reader knows sheets, names, pivots and series in rows. Only the binder knows channels. A kind knows neither.

## Types and the binder's interface

```python
# chart_kinds/columns.py
type ColumnType = Literal["number", "date", "category"]
type Pointer = str | int            # a column's id (table), its name (SQL() result), or a position

@dataclass(frozen=True)
class Column:
    pointer: Pointer
    header: str | None              # None: no header; the binder makes "Series 1", the panel "Column C"
    type: ColumnType
    values: tuple[Value, ...]       # as calculated; None for an empty cell, ErrorValue for an error
    shown: tuple[str, ...]          # as the sheet shows them, in the reader's language

@dataclass(frozen=True)
class Columns:
    columns: tuple[Column, ...]

# chart_kinds/binder.py
@dataclass(frozen=True)
class Bound:
    channels: Mapping[str, tuple[Column, ...]]
    series: tuple[BoundSeries, ...]     # after split and the missing-value rule
    left_out: tuple[Pointer, ...]
    missing: tuple[MissingPointer, ...] # a channel and what it pointed to, for the words in the panel
    problems: tuple[Problem, ...]       # too many series, a required channel empty, rows that share a category
    axis_titles: Mapping[str, str]      # the automatic ones

def bind(kind: ChartKind, columns: Columns, channels: Mapping[str, tuple[Pointer, ...]]) -> Bound: ...
```

`bind` is pure and has one entry; split, gaps and inference are inside it. `ChannelDef` gets `accepts`, `missing`
("zero" or "gap") and the axis it titles. "any" is a way to accept, not a type of column.

**Inference, for today's kinds:** the first column is the category whatever it holds (D207); a many-channel takes every
other column of a type it accepts. A column's type: "date" if it has numbers and all have a date format; else "number" if
it has a number or a truth value or is empty; else "category". Mixed columns stay numbers, as the recording
`text_error_truth_and_empty_cells` needs.

**Split:** categories are the union in order of first appearance, so each trace has the same x; a combination that does not
occur goes through the missing-value rule.

**Axis titles** are stored as `null` (automatic), words, or `""` (none). The recorded cases have `""`, so the recordings
hold. `blank_chart` (redaction) must write `""`: an empty dictionary would now mean automatic and bring headers back.

**A source** points to a name by id (if Q13 is accepted), has a range, or is a range that is gone, which keeps nothing.
A deleted position in a channel stays as `null`, so the channel is empty and not automatic.

**Column ids:** `NamedRange.columns: tuple[ColumnOf, ...]` (id, purpose) and the next free number, so that an id is never
used twice. It takes the place of `column_purposes`, whose offsets do not move with inserted columns (ran: after a column
is inserted before it, offset 2 is another column). `_adjust_names` moves it with the rectangle; `RestoreNames` already
carries whole names, so undo is exact. `DefineName` takes over ids by place, since clients do not send them.

## What each module loses

| Module | Loses | Gets |
|---|---|---|
| `chart_kinds/data.py` | `read_series`, `SourceCells`, `SeriesData` (the file goes) | |
| `chart_kinds/base.py` | `ChartKind.read`, `empty` | `ChannelDef.accepts`, `missing`, `axis`; `sample` is `Columns` |
| `chart_kinds/bar.py` | knowledge of headers | `draw(bound, …)` |
| `charts.py` | `figure_of(spec, data)` over `SeriesData`; the refusal of channels; the text that says ranges are frozen | format 3; `moved(spec, edit)` |
| `model.py` | `_chart_data`, `_chart_window` | `chart_columns(source, reader)`; charts in `restructure`; `number_format_at` |
| `names.py`, `name_commands.py` | `column_purposes` by offset | `columns` with ids |
| `chart_plan.py` (files) | `plan_of` as a second reading of headers | asks the binder which cells were drawn; contiguous or loss |
| server `computes.py` | | `chart_kinds` says what a channel accepts; figures come with `left_out`, `missing`, `problems`; `update_chart` takes `was` and a name; the reader's language |
| `ChartPanel.vue` | `autofillTitles`, `headings`, `automatic` | channel dropdowns from what the server says; the changing mode |
| `SheetGrid.vue`, `SlideCanvas.vue` | | the context menu "Chart" (a slide has no chart entries at all today) |

## Structural edits and undo

`WorkbookModel.restructure` maps every chart's range with `RangeRef.adjusted`, as names do, and returns the charts that
lost something. `Structure` emits `AssetsChanged` for those that changed and puts a new `RestoreChartSources` in its
undo. That command restores only the source and the channel positions, and passes over a chart somebody gave another
source since (Q17); a plain `UpdateAsset` would refuse the whole undo.

`UpdateAsset` and `DefineAsset` hold a definition with positions, and `shifted_by` does not follow `Structure` (ran: undo
after a colleague's row insert points the chart at the old cells). `AssetKind` needs a hook: `moved(data, other)`.

`update_chart` with an older `base` overwrites what came since (ran). It needs the definition the panel knows (`was`),
compared after following structural edits, and a refusal of its own that the panel turns into "Load theirs / Keep mine".

## Order of small commits

1. `number_format_at(sheet, row, col)`, with tests; nothing uses it yet.
2. `Column`, the reader, with tests for both directions; a test that it agrees with `read_series` on the recorded cases.
3. `ChannelDef` declarations and `bind`, inferring by shape as today.
4. Bar draws from `Bound`; `read_series` goes. The recordings pass unchanged: this is the switch.
5. Dates in bars, with the new recording.
6. Text columns left out (Q1), reported beside the figure.
7. Format 3: channels, axis titles, source by id; `blank_chart`; `bar_cases` translates `""` to none.
8. Column ids in named ranges, in place of `column_purposes`.
9. Ranges follow, `RestoreChartSources`, the `AssetKind` hook; the pinned test turns round.
10. Split.
11. Pivot header rows (Q16). Files: contiguous or loss.
12. Server: `was`, the name, the language. Panel: dropdowns, split, axis titles (UX-118).
13. "Chart…" and changing; the menu workbook and its generated files; step code for both feature files.

Commits 1 to 4 change nothing a person sees. Each of 5, 6, 9 and 11 changes one thing.

## Risks

- **Recordings cover little of what inference changes:** none has a text-only or date column, or a pivot. New recordings
  are made before commit 4 for those, so that commits 5, 6 and 11 show as differences.
- **Cost of `number_format_at`:** `style_at` walks the style ranges for each cell. A column should ask for ranges
  that meet it once; a chart over a million rows otherwise gets slow. Measure in commit 1.
- **A date that changes its style:** a figure is asked again on `cells`; a change of cell styles or of a number format has
  to invalidate it too (`session.ts` does not do it today; read).
- **Figures in the reader's language:** `preview_figure` and `chart_figure` have to agree for one person (D1863); the
  change test of kept files compares figures and must use one fixed language.
- **The log replays under new rules:** a range follows when an older log is replayed. Pre-release, so accepted.
- **Two windows and one panel:** a draft's range has to follow `structure` events in the client as the server does; the
  mapping exists in Python only. Either the client asks the server to move it, or a twin is checked by shared cases.
- **An insert of a chart that was on its way** when rows were inserted lands on the old cells. `base` is checked for being
  on the branch only (read). Same as every command today; not solved here.
- **Category order in Plotly with a split** is why all series get the same x; a test draws two series that start with
  different categories.
