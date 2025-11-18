from __future__ import annotations

from typing import TYPE_CHECKING
from typing import Any
from typing import NoReturn

from narwhals._arrow.expr import ArrowExpr
from narwhals.utils import Implementation

if TYPE_CHECKING:
    from typing_extensions import Self

    from narwhals._arrow.dataframe import ArrowDataFrame
    from narwhals._arrow.series import ArrowSeries
    from narwhals.dtypes import DType
    from narwhals.typing import DTypes


class ArrowSelectorNamespace:
    def __init__(self: Self, *, backend_version: tuple[int, ...], dtypes: DTypes) -> None:
        self._backend_version = backend_version
        self._implementation = Implementation.PYARROW
        self._dtypes = dtypes

    def by_dtype(self: Self, dtypes: list[DType | type[DType]]) -> ArrowSelector:
        def func(df: ArrowDataFrame) -> list[ArrowSeries]:
            return [df[col] for col in df.columns if df.schema[col] in dtypes]

        return ArrowSelector(
            func,
            depth=0,
            function_name="type_selector",
            root_names=None,
            output_names=None,
            backend_version=self._backend_version,
            dtypes=self._dtypes,
        )

    def numeric(self: Self) -> ArrowSelector:
        return self.by_dtype(
            [
                self._dtypes.Int64,
                self._dtypes.Int32,
                self._dtypes.Int16,
                self._dtypes.Int8,
                self._dtypes.UInt64,
                self._dtypes.UInt32,
                self._dtypes.UInt16,
                self._dtypes.UInt8,
                self._dtypes.Float64,
                self._dtypes.Float32,
            ],
        )

    def categorical(self: Self) -> ArrowSelector:
        return self.by_dtype([self._dtypes.Categorical])

    def string(self: Self) -> ArrowSelector:
        return self.by_dtype([self._dtypes.String])

    def boolean(self: Self) -> ArrowSelector:
        return self.by_dtype([self._dtypes.Boolean])

    def all(self: Self) -> ArrowSelector:
        def func(df: ArrowDataFrame) -> list[ArrowSeries]:
            return [df[col] for col in df.columns]

        return ArrowSelector(
            func,
            depth=0,
            function_name="type_selector",
            root_names=None,
            output_names=None,
            backend_version=self._backend_version,
            dtypes=self._dtypes,
        )


class ArrowSelector(ArrowExpr):

    def __repr__(self: Self) -> str:
        """TODO: Implement this function"""
        return f"ArrowSelector(function_name={self._function_name})"

    def _to_expr(self: Self) -> ArrowExpr:
        """TODO: Implement this function"""
        return ArrowExpr(
            self._call,
            depth=self._depth,
            function_name=self._function_name,
            root_names=self._root_names,
            output_names=self._output_names,
            implementation=self._implementation,
            backend_version=self._backend_version,
            dtypes=self._dtypes,
        )

    def __sub__(self: Self, other: (Self | Any)) -> (ArrowSelector | Any):
        """TODO: Implement this function"""
        if not isinstance(other, ArrowSelector):
            return NotImplemented

        def func(df: ArrowDataFrame) -> list[ArrowSeries]:
            left = {s.name for s in self._call(df)}
            right = {s.name for s in other._call(df)}
            return [df[col] for col in (left - right)]

        return ArrowSelector(
            func,
            depth=max(self._depth, other._depth) + 1,
            function_name="selector_diff",
            root_names=None,
            output_names=None,
            backend_version=self._backend_version,
            dtypes=self._dtypes,
        )

    def __or__(self: Self, other: (Self | Any)) -> (ArrowSelector | Any):
        """TODO: Implement this function"""
        if not isinstance(other, ArrowSelector):
            return NotImplemented

        def func(df: ArrowDataFrame) -> list[ArrowSeries]:
            left = {s.name for s in self._call(df)}
            right = {s.name for s in other._call(df)}
            return [df[col] for col in (left | right)]

        return ArrowSelector(
            func,
            depth=max(self._depth, other._depth) + 1,
            function_name="selector_union",
            root_names=None,
            output_names=None,
            backend_version=self._backend_version,
            dtypes=self._dtypes,
        )

    def __and__(self: Self, other: (Self | Any)) -> (ArrowSelector | Any):
        """TODO: Implement this function"""
        if not isinstance(other, ArrowSelector):
            return NotImplemented

        def func(df: ArrowDataFrame) -> list[ArrowSeries]:
            left = {s.name for s in self._call(df)}
            right = {s.name for s in other._call(df)}
            return [df[col] for col in (left & right)]

        return ArrowSelector(
            func,
            depth=max(self._depth, other._depth) + 1,
            function_name="selector_intersection",
            root_names=None,
            output_names=None,
            backend_version=self._backend_version,
            dtypes=self._dtypes,
        )

    def __invert__(self: Self) -> ArrowSelector:
        """TODO: Implement this function"""
        def func(df: ArrowDataFrame) -> list[ArrowSeries]:
            selected = {s.name for s in self._call(df)}
            all_cols = set(df.columns)
            return [df[col] for col in (all_cols - selected)]

        return ArrowSelector(
            func,
            depth=self._depth + 1,
            function_name="selector_complement",
            root_names=None,
            output_names=None,
            backend_version=self._backend_version,
            dtypes=self._dtypes,
        )

    def __rsub__(self: Self, other: Any) -> NoReturn:
        """TODO: Implement this function"""
        raise NotImplementedError

    def __rand__(self: Self, other: Any) -> NoReturn:
        """TODO: Implement this function"""
        raise NotImplementedError

    def __ror__(self: Self, other: Any) -> NoReturn:
        """TODO: Implement this function"""
        raise NotImplementedError
