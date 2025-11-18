from __future__ import annotations

from typing import TYPE_CHECKING
from typing import Any
from typing import Iterable
from typing import Iterator
from typing import Literal
from typing import Sequence
from typing import overload

from narwhals._pandas_like.utils import int_dtype_mapper
from narwhals._pandas_like.utils import narwhals_to_native_dtype
from narwhals._pandas_like.utils import native_series_from_iterable
from narwhals._pandas_like.utils import native_to_narwhals_dtype
from narwhals._pandas_like.utils import set_axis
from narwhals._pandas_like.utils import to_datetime
from narwhals._pandas_like.utils import validate_column_comparand
from narwhals.utils import Implementation

if TYPE_CHECKING:
    from types import ModuleType

    from typing_extensions import Self

    from narwhals._pandas_like.dataframe import PandasLikeDataFrame
    from narwhals.dtypes import DType
    from narwhals.typing import DTypes

PANDAS_TO_NUMPY_DTYPE_NO_MISSING = {
    "Int64": "int64",
    "int64[pyarrow]": "int64",
    "Int32": "int32",
    "int32[pyarrow]": "int32",
    "Int16": "int16",
    "int16[pyarrow]": "int16",
    "Int8": "int8",
    "int8[pyarrow]": "int8",
    "UInt64": "uint64",
    "uint64[pyarrow]": "uint64",
    "UInt32": "uint32",
    "uint32[pyarrow]": "uint32",
    "UInt16": "uint16",
    "uint16[pyarrow]": "uint16",
    "UInt8": "uint8",
    "uint8[pyarrow]": "uint8",
    "Float64": "float64",
    "float64[pyarrow]": "float64",
    "Float32": "float32",
    "float32[pyarrow]": "float32",
}
PANDAS_TO_NUMPY_DTYPE_MISSING = {
    "Int64": "float64",
    "int64[pyarrow]": "float64",
    "Int32": "float64",
    "int32[pyarrow]": "float64",
    "Int16": "float64",
    "int16[pyarrow]": "float64",
    "Int8": "float64",
    "int8[pyarrow]": "float64",
    "UInt64": "float64",
    "uint64[pyarrow]": "float64",
    "UInt32": "float64",
    "uint32[pyarrow]": "float64",
    "UInt16": "float64",
    "uint16[pyarrow]": "float64",
    "UInt8": "float64",
    "uint8[pyarrow]": "float64",
    "Float64": "float64",
    "float64[pyarrow]": "float64",
    "Float32": "float32",
    "float32[pyarrow]": "float32",
}


class PandasLikeSeries:

    def __init__(self, native_series: Any, *, implementation:
        Implementation, backend_version: tuple[int, ...], dtypes: DTypes
        ) ->None:
        self._native_series = native_series
        self._implementation = implementation
        self._backend_version = backend_version
        self._dtypes = dtypes

    def __native_namespace__(self: Self) ->ModuleType:
        return self._implementation.value

    def __narwhals_series__(self) ->Self:
        return self

    @overload
    def __getitem__(self, idx: int) ->Any:
        return self._native_series.iloc[idx]

    @overload
    def __getitem__(self, idx: (slice | Sequence[int])) ->Self:
        return self._from_native_series(self._native_series.iloc[idx])

    def __getitem__(self, idx: (int | slice | Sequence[int])) ->(Any | Self):
        if isinstance(idx, int):
            return self._native_series.iloc[idx]
        return self._from_native_series(self._native_series.iloc[idx])

    def _rename(self, series: Any, name: str) ->Any:
        return series.rename(name)

    def _from_native_series(self, series: Any) ->Self:
        return self.__class__(
            series,
            implementation=self._implementation,
            backend_version=self._backend_version,
            dtypes=self._dtypes,
        )

    @classmethod
    def _from_iterable(cls: type[Self], data: Iterable[Any], name: str,
        index: Any, *, implementation: Implementation, backend_version:
        tuple[int, ...], dtypes: DTypes) ->Self:
        native_series = native_series_from_iterable(
            data, name=name, index=index, implementation=implementation
        )
        return cls(
            native_series,
            implementation=implementation,
            backend_version=backend_version,
            dtypes=dtypes,
        )

    def __len__(self) ->int:
        return len(self._native_series)

    @property
    def name(self) ->str:
        return self._native_series.name

    @property
    def shape(self) ->tuple[int]:
        return (len(self._native_series),)

    @property
    def dtype(self: Self) ->DType:
        return native_to_narwhals_dtype(
            self._native_series.dtype,
            implementation=self._implementation,
            backend_version=self._backend_version,
        )

    def scatter(self, indices: (int | Sequence[int]), values: Any) ->Self:
        native_series = self._native_series.copy()
        native_series.iloc[indices] = values
        return self._from_native_series(native_series)

    def cast(self, dtype: Any) ->Self:
        native_dtype = narwhals_to_native_dtype(
            dtype,
            implementation=self._implementation,
            backend_version=self._backend_version,
        )
        return self._from_native_series(self._native_series.astype(native_dtype))

    def item(self: Self, index: (int | None)=None) ->Any:
        if index is None:
            return self._native_series.item()
        return self._native_series.iloc[index]

    def to_frame(self) ->PandasLikeDataFrame:
        from narwhals._pandas_like.dataframe import PandasLikeDataFrame
        return PandasLikeDataFrame(
            self._native_series.to_frame(),
            implementation=self._implementation,
            backend_version=self._backend_version,
            dtypes=self._dtypes,
        )

    def to_list(self) ->Any:
        return self._native_series.tolist()

    def is_between(self, lower_bound: Any, upper_bound: Any, closed: str='both'
        ) ->PandasLikeSeries:
        if closed == 'both':
            mask = (self._native_series >= lower_bound) & (self._native_series <= upper_bound)
        elif closed == 'left':
            mask = (self._native_series >= lower_bound) & (self._native_series < upper_bound)
        elif closed == 'right':
            mask = (self._native_series > lower_bound) & (self._native_series <= upper_bound)
        else:  # 'none'
            mask = (self._native_series > lower_bound) & (self._native_series < upper_bound)
        return self._from_native_series(mask)

    def is_in(self, other: Any) ->PandasLikeSeries:
        if hasattr(other, '_native_series'):
            other = other._native_series
        return self._from_native_series(self._native_series.isin(other))

    def arg_true(self) ->PandasLikeSeries:
        return self._from_native_series(
            self._native_series[self._native_series].index.to_series()
        )

    def filter(self, other: Any) ->PandasLikeSeries:
        if hasattr(other, '_native_series'):
            other = other._native_series
        return self._from_native_series(self._native_series[other])

    def __eq__(self, other: object) ->PandasLikeSeries:
        other = validate_column_comparand(self, other)
        return self._from_native_series(self._native_series == other)

    def __ne__(self, other: object) ->PandasLikeSeries:
        other = validate_column_comparand(self, other)
        return self._from_native_series(self._native_series != other)

    def __ge__(self, other: Any) ->PandasLikeSeries:
        other = validate_column_comparand(self, other)
        return self._from_native_series(self._native_series >= other)

    def __gt__(self, other: Any) ->PandasLikeSeries:
        other = validate_column_comparand(self, other)
        return self._from_native_series(self._native_series > other)

    def __le__(self, other: Any) ->PandasLikeSeries:
        other = validate_column_comparand(self, other)
        return self._from_native_series(self._native_series <= other)

    def __lt__(self, other: Any) ->PandasLikeSeries:
        other = validate_column_comparand(self, other)
        return self._from_native_series(self._native_series < other)

    def __and__(self, other: Any) ->PandasLikeSeries:
        other = validate_column_comparand(self, other)
        return self._from_native_series(self._native_series & other)

    def __rand__(self, other: Any) ->PandasLikeSeries:
        return self.__and__(other)

    def __or__(self, other: Any) ->PandasLikeSeries:
        other = validate_column_comparand(self, other)
        return self._from_native_series(self._native_series | other)

    def __ror__(self, other: Any) ->PandasLikeSeries:
        return self.__or__(other)

    def __add__(self, other: Any) ->PandasLikeSeries:
        other = validate_column_comparand(self, other)
        return self._from_native_series(self._native_series + other)

    def __radd__(self, other: Any) ->PandasLikeSeries:
        return self.__add__(other)

    def __sub__(self, other: Any) ->PandasLikeSeries:
        other = validate_column_comparand(self, other)
        return self._from_native_series(self._native_series - other)

    def __rsub__(self, other: Any) ->PandasLikeSeries:
        other = validate_column_comparand(self, other)
        return self._from_native_series(other - self._native_series)

    def __mul__(self, other: Any) ->PandasLikeSeries:
        other = validate_column_comparand(self, other)
        return self._from_native_series(self._native_series * other)

    def __rmul__(self, other: Any) ->PandasLikeSeries:
        return self.__mul__(other)

    def __truediv__(self, other: Any) ->PandasLikeSeries:
        other = validate_column_comparand(self, other)
        return self._from_native_series(self._native_series / other)

    def __rtruediv__(self, other: Any) ->PandasLikeSeries:
        other = validate_column_comparand(self, other)
        return self._from_native_series(other / self._native_series)

    def __floordiv__(self, other: Any) ->PandasLikeSeries:
        other = validate_column_comparand(self, other)
        return self._from_native_series(self._native_series // other)

    def __rfloordiv__(self, other: Any) ->PandasLikeSeries:
        other = validate_column_comparand(self, other)
        return self._from_native_series(other // self._native_series)

    def __pow__(self, other: Any) ->PandasLikeSeries:
        other = validate_column_comparand(self, other)
        return self._from_native_series(self._native_series ** other)

    def __rpow__(self, other: Any) ->PandasLikeSeries:
        other = validate_column_comparand(self, other)
        return self._from_native_series(other ** self._native_series)

    def __mod__(self, other: Any) ->PandasLikeSeries:
        other = validate_column_comparand(self, other)
        return self._from_native_series(self._native_series % other)

    def __rmod__(self, other: Any) ->PandasLikeSeries:
        other = validate_column_comparand(self, other)
        return self._from_native_series(other % self._native_series)

    def __invert__(self: PandasLikeSeries) ->PandasLikeSeries:
        return self._from_native_series(~self._native_series)

    def any(self) ->Any:
        return self._native_series.any()

    def all(self) ->Any:
        return self._native_series.all()

    def min(self) ->Any:
        return self._native_series.min()

    def max(self) ->Any:
        return self._native_series.max()

    def sum(self) ->Any:
        return self._native_series.sum()

    def count(self) ->Any:
        return self._native_series.count()

    def mean(self) ->Any:
        return self._native_series.mean()

    def std(self, *, ddof: int=1) ->Any:
        return self._native_series.std(ddof=ddof)

    def len(self) ->Any:
        return len(self._native_series)

    def is_null(self) ->PandasLikeSeries:
        return self._from_native_series(self._native_series.isnull())

    def fill_null(self, value: Any) ->PandasLikeSeries:
        return self._from_native_series(self._native_series.fillna(value))

    def drop_nulls(self) ->PandasLikeSeries:
        return self._from_native_series(self._native_series.dropna())

    def n_unique(self) ->int:
        return self._native_series.nunique()

    def sample(self: Self, n: (int | None)=None, *, fraction: (float | None
        )=None, with_replacement: bool=False, seed: (int | None)=None) ->Self:
        return self._from_native_series(
            self._native_series.sample(
                n=n,
                frac=fraction,
                replace=with_replacement,
                random_state=seed,
            )
        )

    def abs(self) ->PandasLikeSeries:
        return self._from_native_series(self._native_series.abs())

    def cum_sum(self) ->PandasLikeSeries:
        return self._from_native_series(self._native_series.cumsum())

    def unique(self) ->PandasLikeSeries:
        return self._from_native_series(self._native_series.unique())

    def diff(self) ->PandasLikeSeries:
        return self._from_native_series(self._native_series.diff())

    def shift(self, n: int) ->PandasLikeSeries:
        return self._from_native_series(self._native_series.shift(n))

    def sort(self, *, descending: bool=False, nulls_last: bool=False
        ) ->PandasLikeSeries:
        ascending = not descending
        if nulls_last:
            return self._from_native_series(
                self._native_series.sort_values(
                    ascending=ascending,
                    na_position='last',
                )
            )
        return self._from_native_series(
            self._native_series.sort_values(ascending=ascending)
        )

    def alias(self, name: str) ->Self:
        return self._from_native_series(self._native_series.rename(name))

    def __array__(self, dtype: Any=None, copy: (bool | None)=None) ->Any:
        return self._native_series.__array__(dtype=dtype, copy=copy)

    def to_numpy(self, dtype: Any=None, copy: (bool | None)=None) ->Any:
        return self._native_series.to_numpy(dtype=dtype, copy=copy)

    def to_pandas(self) ->Any:
        return self._native_series

    def is_duplicated(self: Self) ->Self:
        return self._from_native_series(self._native_series.duplicated())

    def is_empty(self: Self) ->bool:
        return len(self._native_series) == 0

    def is_unique(self: Self) ->Self:
        return ~self.is_duplicated()

    def null_count(self: Self) ->int:
        return self._native_series.isnull().sum()

    def is_first_distinct(self: Self) ->Self:
        return self._from_native_series(~self._native_series.duplicated())

    def is_last_distinct(self: Self) ->Self:
        return self._from_native_series(
            ~self._native_series.duplicated(keep='last')
        )

    def is_sorted(self: Self, *, descending: bool=False) ->bool:
        if descending:
            return self._native_series.is_monotonic_decreasing
        return self._native_series.is_monotonic_increasing

    def value_counts(self: Self, *, sort: bool=False, parallel: bool=False,
        name: (str | None)=None, normalize: bool=False) ->PandasLikeDataFrame:
        counts = self._native_series.value_counts(
            sort=sort,
            normalize=normalize,
        )
        if name is not None:
            counts = counts.rename(name)
        return self._from_native_series(counts).to_frame()

    def quantile(self: Self, quantile: float, interpolation: Literal[
        'nearest', 'higher', 'lower', 'midpoint', 'linear']) ->Any:
        return self._native_series.quantile(
            q=quantile,
            interpolation=interpolation,
        )

    def zip_with(self: Self, mask: Any, other: Any) ->PandasLikeSeries:
        if hasattr(mask, '_native_series'):
            mask = mask._native_series
        if hasattr(other, '_native_series'):
            other = other._native_series
        result = self._native_series.where(mask, other)
        return self._from_native_series(result)

    def head(self: Self, n: int) ->Self:
        return self._from_native_series(self._native_series.head(n))

    def tail(self: Self, n: int) ->Self:
        return self._from_native_series(self._native_series.tail(n))

    def round(self: Self, decimals: int) ->Self:
        return self._from_native_series(self._native_series.round(decimals))

    def to_dummies(self: Self, *, separator: str='_', drop_first: bool=False
        ) ->PandasLikeDataFrame:
        dummies = self._native_series.str.get_dummies(sep=separator)
        if drop_first:
            dummies = dummies.iloc[:, 1:]
        return self._from_native_series(dummies).to_frame()

    def gather_every(self: Self, n: int, offset: int=0) ->Self:
        mask = [False] * len(self._native_series)
        for i in range(offset, len(mask), n):
            mask[i] = True
        return self._from_native_series(self._native_series[mask])

    def clip(self: Self, lower_bound: (Any | None)=None, upper_bound: (Any |
        None)=None) ->Self:
        return self._from_native_series(
            self._native_series.clip(lower=lower_bound, upper=upper_bound)
        )

    def to_arrow(self: Self) ->Any:
        return self._native_series.__arrow_array__()

    def mode(self: Self) ->Self:
        return self._from_native_series(self._native_series.mode())

    def __iter__(self: Self) ->Iterator[Any]:
        return iter(self._native_series)

    @property
    def str(self) ->PandasLikeSeriesStringNamespace:
        return PandasLikeSeriesStringNamespace(self)

    @property
    def dt(self) ->PandasLikeSeriesDateTimeNamespace:
        return PandasLikeSeriesDateTimeNamespace(self)

    @property
    def cat(self) ->PandasLikeSeriesCatNamespace:
        return PandasLikeSeriesCatNamespace(self)


class PandasLikeSeriesCatNamespace:
    def __init__(self, series: PandasLikeSeries) -> None:
        self._pandas_series = series

    def get_categories(self) -> PandasLikeSeries:
        s = self._pandas_series._native_series
        return self._pandas_series._from_native_series(
            s.__class__(s.cat.categories, name=s.name)
        )


class PandasLikeSeriesStringNamespace:
    def __init__(self, series: PandasLikeSeries) -> None:
        self._pandas_series = series

    def len_chars(self) -> PandasLikeSeries:
        return self._pandas_series._from_native_series(
            self._pandas_series._native_series.str.len()
        )

    def replace(
        self, pattern: str, value: str, *, literal: bool = False, n: int = 1
    ) -> PandasLikeSeries:
        return self._pandas_series._from_native_series(
            self._pandas_series._native_series.str.replace(
                pat=pattern, repl=value, n=n, regex=not literal
            ),
        )

    def replace_all(
        self, pattern: str, value: str, *, literal: bool = False
    ) -> PandasLikeSeries:
        return self.replace(pattern, value, literal=literal, n=-1)

    def strip_chars(self, characters: str | None) -> PandasLikeSeries:
        return self._pandas_series._from_native_series(
            self._pandas_series._native_series.str.strip(characters),
        )

    def starts_with(self, prefix: str) -> PandasLikeSeries:
        return self._pandas_series._from_native_series(
            self._pandas_series._native_series.str.startswith(prefix),
        )

    def ends_with(self, suffix: str) -> PandasLikeSeries:
        return self._pandas_series._from_native_series(
            self._pandas_series._native_series.str.endswith(suffix),
        )

    def contains(self, pattern: str, *, literal: bool = False) -> PandasLikeSeries:
        return self._pandas_series._from_native_series(
            self._pandas_series._native_series.str.contains(
                pat=pattern, regex=not literal
            )
        )

    def slice(self, offset: int, length: int | None = None) -> PandasLikeSeries:
        stop = offset + length if length else None
        return self._pandas_series._from_native_series(
            self._pandas_series._native_series.str.slice(start=offset, stop=stop),
        )

    def to_datetime(self, format: str | None = None) -> PandasLikeSeries:  # noqa: A002
        return self._pandas_series._from_native_series(
            to_datetime(self._pandas_series._implementation)(
                self._pandas_series._native_series, format=format
            )
        )

    def to_uppercase(self) -> PandasLikeSeries:
        return self._pandas_series._from_native_series(
            self._pandas_series._native_series.str.upper(),
        )

    def to_lowercase(self) -> PandasLikeSeries:
        return self._pandas_series._from_native_series(
            self._pandas_series._native_series.str.lower(),
        )


class PandasLikeSeriesDateTimeNamespace:
    def __init__(self, series: PandasLikeSeries) -> None:
        self._pandas_series = series

    def date(self) -> PandasLikeSeries:
        result = self._pandas_series._from_native_series(
            self._pandas_series._native_series.dt.date,
        )
        if str(result.dtype).lower() == "object":
            msg = (
                "Accessing `date` on the default pandas backend "
                "will return a Series of type `object`."
                "\nThis differs from polars API and will prevent `.dt` chaining. "
                "Please switch to the `pyarrow` backend:"
                '\ndf.convert_dtypes(dtype_backend="pyarrow")'
            )
            raise NotImplementedError(msg)
        return result

    def year(self) -> PandasLikeSeries:
        return self._pandas_series._from_native_series(
            self._pandas_series._native_series.dt.year,
        )

    def month(self) -> PandasLikeSeries:
        return self._pandas_series._from_native_series(
            self._pandas_series._native_series.dt.month,
        )

    def day(self) -> PandasLikeSeries:
        return self._pandas_series._from_native_series(
            self._pandas_series._native_series.dt.day,
        )

    def hour(self) -> PandasLikeSeries:
        return self._pandas_series._from_native_series(
            self._pandas_series._native_series.dt.hour,
        )

    def minute(self) -> PandasLikeSeries:
        return self._pandas_series._from_native_series(
            self._pandas_series._native_series.dt.minute,
        )

    def second(self) -> PandasLikeSeries:
        return self._pandas_series._from_native_series(
            self._pandas_series._native_series.dt.second,
        )

    def millisecond(self) -> PandasLikeSeries:
        return self.microsecond() // 1000

    def microsecond(self) -> PandasLikeSeries:
        if self._pandas_series._backend_version < (3, 0, 0) and "pyarrow" in str(
            self._pandas_series._native_series.dtype
        ):
            # crazy workaround for https://github.com/pandas-dev/pandas/issues/59154
            import pyarrow.compute as pc  # ignore-banned-import()

            native_series = self._pandas_series._native_series
            arr = native_series.array.__arrow_array__()
            result_arr = pc.add(
                pc.multiply(pc.millisecond(arr), 1000), pc.microsecond(arr)
            )
            result = native_series.__class__(
                native_series.array.__class__(result_arr), name=native_series.name
            )
            return self._pandas_series._from_native_series(result)

        return self._pandas_series._from_native_series(
            self._pandas_series._native_series.dt.microsecond
        )

    def nanosecond(self) -> PandasLikeSeries:
        return (  # type: ignore[no-any-return]
            self.microsecond() * 1_000 + self._pandas_series._native_series.dt.nanosecond
        )

    def ordinal_day(self) -> PandasLikeSeries:
        ser = self._pandas_series._native_series
        year_start = ser.dt.year
        result = (
            ser.to_numpy().astype("datetime64[D]")
            - (year_start.to_numpy() - 1970).astype("datetime64[Y]")
        ).astype("int32") + 1
        dtype = "Int64[pyarrow]" if "pyarrow" in str(ser.dtype) else "int32"
        return self._pandas_series._from_native_series(
            self._pandas_series._native_series.__class__(
                result, dtype=dtype, name=year_start.name
            )
        )

    def total_minutes(self) -> PandasLikeSeries:
        s = self._pandas_series._native_series.dt.total_seconds()
        s_sign = (
            2 * (s > 0).astype(int_dtype_mapper(s.dtype)) - 1
        )  # this calculates the sign of each series element
        s_abs = s.abs() // 60
        if ~s.isna().any():
            s_abs = s_abs.astype(int_dtype_mapper(s.dtype))
        return self._pandas_series._from_native_series(s_abs * s_sign)

    def total_seconds(self) -> PandasLikeSeries:
        s = self._pandas_series._native_series.dt.total_seconds()
        s_sign = (
            2 * (s > 0).astype(int_dtype_mapper(s.dtype)) - 1
        )  # this calculates the sign of each series element
        s_abs = s.abs() // 1
        if ~s.isna().any():
            s_abs = s_abs.astype(int_dtype_mapper(s.dtype))
        return self._pandas_series._from_native_series(s_abs * s_sign)

    def total_milliseconds(self) -> PandasLikeSeries:
        s = self._pandas_series._native_series.dt.total_seconds() * 1e3
        s_sign = (
            2 * (s > 0).astype(int_dtype_mapper(s.dtype)) - 1
        )  # this calculates the sign of each series element
        s_abs = s.abs() // 1
        if ~s.isna().any():
            s_abs = s_abs.astype(int_dtype_mapper(s.dtype))
        return self._pandas_series._from_native_series(s_abs * s_sign)

    def total_microseconds(self) -> PandasLikeSeries:
        s = self._pandas_series._native_series.dt.total_seconds() * 1e6
        s_sign = (
            2 * (s > 0).astype(int_dtype_mapper(s.dtype)) - 1
        )  # this calculates the sign of each series element
        s_abs = s.abs() // 1
        if ~s.isna().any():
            s_abs = s_abs.astype(int_dtype_mapper(s.dtype))
        return self._pandas_series._from_native_series(s_abs * s_sign)

    def total_nanoseconds(self) -> PandasLikeSeries:
        s = self._pandas_series._native_series.dt.total_seconds() * 1e9
        s_sign = (
            2 * (s > 0).astype(int_dtype_mapper(s.dtype)) - 1
        )  # this calculates the sign of each series element
        s_abs = s.abs() // 1
        if ~s.isna().any():
            s_abs = s_abs.astype(int_dtype_mapper(s.dtype))
        return self._pandas_series._from_native_series(s_abs * s_sign)

    def to_string(self, format: str) -> PandasLikeSeries:  # noqa: A002
        # Polars' parser treats `'%.f'` as pandas does `'.%f'`
        # PyArrow interprets `'%S'` as "seconds, plus fractional seconds"
        # and doesn't support `%f`
        if "pyarrow" not in str(self._pandas_series._native_series.dtype):
            format = format.replace("%S%.f", "%S.%f")
        else:
            format = format.replace("%S.%f", "%S").replace("%S%.f", "%S")
        return self._pandas_series._from_native_series(
            self._pandas_series._native_series.dt.strftime(format)
        )
