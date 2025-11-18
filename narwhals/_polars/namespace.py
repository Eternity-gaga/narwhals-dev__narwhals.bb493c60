from __future__ import annotations

from typing import TYPE_CHECKING
from typing import Any
from typing import Iterable
from typing import Literal
from typing import Sequence

from narwhals._expression_parsing import parse_into_exprs
from narwhals._polars.utils import extract_args_kwargs
from narwhals._polars.utils import narwhals_to_native_dtype
from narwhals.utils import Implementation

if TYPE_CHECKING:
    from narwhals._polars.dataframe import PolarsDataFrame
    from narwhals._polars.dataframe import PolarsLazyFrame
    from narwhals._polars.expr import PolarsExpr
    from narwhals._polars.typing import IntoPolarsExpr
    from narwhals.dtypes import DType
    from narwhals.typing import DTypes


class PolarsNamespace:

    def __init__(self, *, backend_version: tuple[int, ...], dtypes: DTypes
        ) ->None:
        """Initialize the Polars namespace with backend version and dtype information."""
        self._backend_version = backend_version
        self._dtypes = dtypes

    def __getattr__(self, attr: str) ->Any:
        """Forward attribute access to the underlying Polars implementation."""
        import polars as pl
        return getattr(pl, attr)

    def nth(self, *indices: int) ->PolarsExpr:
        """Return an expression to select the nth value(s) in each group."""
        import polars as pl
        from narwhals._polars.expr import PolarsExpr
        return PolarsExpr(pl.first().nth(*indices), dtypes=self._dtypes)

    def len(self) ->PolarsExpr:
        """Return an expression to compute the length."""
        import polars as pl
        from narwhals._polars.expr import PolarsExpr
        return PolarsExpr(pl.len(), dtypes=self._dtypes)

    def concat(self, items: Sequence[PolarsDataFrame | PolarsLazyFrame], *,
        how: Literal['vertical', 'horizontal']) ->(PolarsDataFrame |
        PolarsLazyFrame):
        """Concatenate DataFrames either vertically or horizontally."""
        import polars as pl
        from narwhals._polars.dataframe import PolarsDataFrame, PolarsLazyFrame
        native_items = [item._dataframe for item in items]
        if how == 'vertical':
            result = pl.concat(native_items, how='vertical')
        else:
            result = pl.concat(native_items, how='horizontal')
        if isinstance(result, pl.DataFrame):
            return PolarsDataFrame(result, dtypes=self._dtypes)
        return PolarsLazyFrame(result, dtypes=self._dtypes)

    def lit(self, value: Any, dtype: (DType | None)=None) ->PolarsExpr:
        """Return an expression representing a literal value."""
        import polars as pl
        from narwhals._polars.expr import PolarsExpr
        if dtype is not None:
            dtype = narwhals_to_native_dtype(dtype, self._dtypes)
        return PolarsExpr(pl.lit(value, dtype=dtype), dtypes=self._dtypes)

    def mean(self, *column_names: str) ->PolarsExpr:
        """Return an expression to compute the mean of column(s)."""
        import polars as pl
        from narwhals._polars.expr import PolarsExpr
        if not column_names:
            return PolarsExpr(pl.mean(), dtypes=self._dtypes)
        return PolarsExpr(pl.col(*column_names).mean(), dtypes=self._dtypes)

    def mean_horizontal(self, *exprs: IntoPolarsExpr) ->PolarsExpr:
        """Return an expression to compute the horizontal mean."""
        import polars as pl
        from narwhals._polars.expr import PolarsExpr
        parsed_exprs = parse_into_exprs(*exprs, dtypes=self._dtypes)
        return PolarsExpr(pl.mean_horizontal(*[x._expr for x in parsed_exprs]), dtypes=self._dtypes)

    @property
    def selectors(self) ->PolarsSelectors:
        """Return the selectors namespace."""
        return PolarsSelectors(dtypes=self._dtypes)


class PolarsSelectors:
    def __init__(self, dtypes: DTypes) -> None:
        self._dtypes = dtypes

    def by_dtype(self, dtypes: Iterable[DType]) -> PolarsExpr:
        import polars as pl  # ignore-banned-import()

        from narwhals._polars.expr import PolarsExpr

        return PolarsExpr(
            pl.selectors.by_dtype(
                [narwhals_to_native_dtype(dtype, self._dtypes) for dtype in dtypes]
            ),
            dtypes=self._dtypes,
        )

    def numeric(self) -> PolarsExpr:
        import polars as pl  # ignore-banned-import()

        from narwhals._polars.expr import PolarsExpr

        return PolarsExpr(pl.selectors.numeric(), dtypes=self._dtypes)

    def boolean(self) -> PolarsExpr:
        import polars as pl  # ignore-banned-import()

        from narwhals._polars.expr import PolarsExpr

        return PolarsExpr(pl.selectors.boolean(), dtypes=self._dtypes)

    def string(self) -> PolarsExpr:
        import polars as pl  # ignore-banned-import()

        from narwhals._polars.expr import PolarsExpr

        return PolarsExpr(pl.selectors.string(), dtypes=self._dtypes)

    def categorical(self) -> PolarsExpr:
        import polars as pl  # ignore-banned-import()

        from narwhals._polars.expr import PolarsExpr

        return PolarsExpr(pl.selectors.categorical(), dtypes=self._dtypes)

    def all(self) -> PolarsExpr:
        import polars as pl  # ignore-banned-import()

        from narwhals._polars.expr import PolarsExpr

        return PolarsExpr(pl.selectors.all(), dtypes=self._dtypes)
