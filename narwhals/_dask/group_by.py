from __future__ import annotations

from copy import copy
from typing import TYPE_CHECKING
from typing import Any
from typing import Callable

from narwhals._expression_parsing import is_simple_aggregation
from narwhals._expression_parsing import parse_into_exprs
from narwhals.utils import remove_prefix

if TYPE_CHECKING:
    import dask.dataframe as dd
    import pandas as pd

    from narwhals._dask.dataframe import DaskLazyFrame
    from narwhals._dask.expr import DaskExpr
    from narwhals._dask.typing import IntoDaskExpr


def n_unique() -> dd.Aggregation:
    import dask.dataframe as dd  # ignore-banned-import

    def chunk(s: pd.core.groupby.generic.SeriesGroupBy) -> int:
        return s.nunique(dropna=False)  # type: ignore[no-any-return]

    def agg(s0: pd.core.groupby.generic.SeriesGroupBy) -> int:
        return s0.sum()  # type: ignore[no-any-return]

    return dd.Aggregation(
        name="nunique",
        chunk=chunk,
        agg=agg,
    )


POLARS_TO_DASK_AGGREGATIONS = {
    "len": "size",
    "n_unique": n_unique,
}


class DaskLazyGroupBy:
    def __init__(self, df: DaskLazyFrame, keys: list[str]) -> None:
        self._df = df
        self._keys = keys
        self._grouped = self._df._native_frame.groupby(
            list(self._keys),
            dropna=False,
            observed=True,
        )

    def agg(
        self,
        *aggs: IntoDaskExpr,
        **named_aggs: IntoDaskExpr,
    ) -> DaskLazyFrame:
        exprs = parse_into_exprs(
            *aggs,
            namespace=self._df.__narwhals_namespace__(),
            **named_aggs,
        )
        output_names: list[str] = copy(self._keys)
        for expr in exprs:
            if expr._output_names is None:
                msg = (
                    "Anonymous expressions are not supported in group_by.agg.\n"
                    "Instead of `nw.all()`, try using a named expression, such as "
                    "`nw.col('a', 'b')`\n"
                )
                raise ValueError(msg)

            output_names.extend(expr._output_names)

        return agg_dask(
            self._df,
            self._grouped,
            exprs,
            self._keys,
            self._from_native_frame,
        )

    def _from_native_frame(self, df: DaskLazyFrame) -> DaskLazyFrame:
        from narwhals._dask.dataframe import DaskLazyFrame

        return DaskLazyFrame(
            df, backend_version=self._df._backend_version, dtypes=self._df._dtypes
        )


def agg_dask(df: DaskLazyFrame, grouped: Any, exprs: list[DaskExpr], keys:
    list[str], from_dataframe: Callable[[Any], DaskLazyFrame]) ->DaskLazyFrame:
    """
    This should be the fastpath, but cuDF is too far behind to use it.

    - https://github.com/rapidsai/cudf/issues/15118
    - https://github.com/rapidsai/cudf/issues/15084
    """
    import dask.dataframe as dd

    agg_results = []
    for expr in exprs:
        if not is_simple_aggregation(expr._call):
            raise ValueError("Complex aggregations not yet supported")
        
        # Get the column name and aggregation operation
        col_name = expr._root_names[0]
        agg_name = remove_prefix(expr._call, "agg_")
        
        # Get the appropriate aggregation function
        if agg_name in POLARS_TO_DASK_AGGREGATIONS:
            agg_func = POLARS_TO_DASK_AGGREGATIONS[agg_name]
        else:
            agg_func = agg_name
        
        # Apply the aggregation
        if isinstance(agg_func, str):
            result = grouped[col_name].agg(agg_func)
        else:
            result = grouped[col_name].agg(agg_func())
        
        agg_results.append(result)
    
    # Combine all aggregation results
    if len(agg_results) == 1:
        result_df = agg_results[0].to_frame()
    else:
        result_df = dd.concat(agg_results, axis=1)
    
    # Reset index to include grouping keys as columns
    result_df = result_df.reset_index()
    
    return from_dataframe(result_df)
