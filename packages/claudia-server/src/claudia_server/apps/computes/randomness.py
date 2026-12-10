"""Random numbers (E6.22, D291): the state of the workbook's draws, drawing again, the seed, and a preview of a
distribution."""

from __future__ import annotations

from claudia_computes import (
    Resample,
    SetRandomSeed,
)
from claudia_computes.distributions import DISTRIBUTIONS, check_parameters, quantile
from claudia_computes.names import PURPOSES, key_of  # noqa: F401
from claudia_computes.values import FormulaError

from ...i18n import msg
from ...protocol import Effect, MethodTable, RequestError
from ...wire import current_revision, done
from .workbook import workbook_of

MAX_RESAMPLE = 1_000  # draws one ``resample`` may skip


MAX_SEED = 2**53  # a seed a JSON number holds exactly


def _whole(value, low: int, high: int, what: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise RequestError(
            "bad_request", msg("{what} must be a whole number from {low} to {high}", what=what, low=low, high=high)
        )
    return value


MAX_PREVIEW_DRAWS = 1_000  # draws in one ``random_preview``


def _number_text(value: float) -> str:
    """A number as a formula writes it: ``1000`` and not ``1000.0``."""
    return str(int(value)) if float(value).is_integer() else repr(float(value))


def _limit(value, what: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise RequestError("bad_request", msg("random_preview: {what} must be a number or null", what=what))
    return value


def add_random_methods(table: MethodTable) -> None:
    """Register the methods of random numbers on computes' method table."""

    @table.method("random_state", effect=Effect.VIEW)
    def _random_state(ctx):
        """What every random number in the workbook is a function of (E6.22, D291): `{revision, seed, draw}`. All
        users see the same numbers because they share both."""
        book = workbook_of(ctx)
        return {"revision": current_revision(ctx), "seed": book.random_seed, "draw": book.random_draw}

    @table.method("resample", "steps:int=1 base:revision?", write=True, effect=Effect.COMMAND)
    def _resample(ctx, *, steps, base):
        """Draw fresh random numbers for everyone (Tools > Resample, F9): the draw number goes up by `steps` (1 to
        1000). Relative, so resampling by two people at once counts both, and one undo step. Returns the revision and
        the new `draw`."""
        steps = _whole(steps, 1, MAX_RESAMPLE, "resample: steps")
        applied = ctx.document.execute(Resample(steps), author=ctx.user, base=base)
        return {"revision": applied.revision.to_data(), "draw": workbook_of(ctx).random_draw}

    @table.method("set_random_seed", "seed:int base:revision?", write=True, effect=Effect.COMMAND)
    def _set_random_seed(ctx, *, seed, base):
        """Give the workbook's random numbers a seed (0 to 2^53): the same seed and draw number give the same numbers
        on every computer, so a model can be reproduced. One undo step."""
        seed = _whole(seed, 0, MAX_SEED, "set_random_seed: seed")
        return done(ctx, SetRandomSeed(seed), base)

    @table.method(
        "random_preview", "distribution:str params:list low:number? high:number? draws:int=200", effect=Effect.READ
    )
    def _random_preview(ctx, *, distribution, params, low, high, draws):
        """What a distribution would give, for the Random generator (E6.22): `{formula, excel, continuous, draws}`.
        `params` are the numbers after the distribution's name (`discrete`: value, weight, value, weight…), `low` and
        `high` cut a continuous one. `formula` is what to type, `excel` what a file would hold instead (null when Excel
        has no formula for it and the file gets the value, D292), `draws` the distribution's own quantiles at `draws`
        evenly spread points (1 to 1000), sorted: the same function every `RANDOM` uses, so the preview is not an
        approximation. Nothing in the document is read or changed."""
        draws = _whole(draws, 1, MAX_PREVIEW_DRAWS, "random_preview: draws")
        if any(isinstance(p, bool) or not isinstance(p, (int, float)) for p in params):
            raise RequestError("bad_request", msg("random_preview: params must be numbers"))
        low, high = _limit(low, "low"), _limit(high, "high")
        known = DISTRIBUTIONS.get(distribution.casefold()) if isinstance(distribution, str) else None
        if known is None:
            raise RequestError(
                "bad_request",
                msg("random_preview: there is no distribution {distribution!r}", distribution=distribution),
            )
        try:
            check_parameters(known, params)
            points = [quantile(known.name, (i + 0.5) / draws, params, low=low, high=high) for i in range(draws)]
        except FormulaError as exc:
            raise RequestError(
                "command_error", msg("random_preview: {problem}", problem=exc.detail or exc.code)
            ) from None
        arguments = [_number_text(p) for p in params]
        if low is not None or high is not None:
            arguments += ["" if low is None else _number_text(low), "" if high is None else _number_text(high)]
        formula = f'=RANDOM("{known.name}",{",".join(arguments)})'
        from claudia_computes_io import Untranslatable  # the workbook formats: loaded when asked for only (#705)
        from claudia_computes_io.extensions import to_excel

        try:
            excel = to_excel(formula)
        except Untranslatable:
            excel = None
        return {"formula": formula, "excel": excel, "continuous": known.continuous, "draws": points}
