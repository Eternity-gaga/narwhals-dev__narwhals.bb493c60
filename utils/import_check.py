from __future__ import annotations

import ast
import sys

BANNED_IMPORTS = {
    "cudf",
    "dask",
    "dask.dataframe",
    "dask_expr",
    "duckdb",
    "ibis",
    "modin",
    "numpy",
    "pandas",
    "polars",
    "pyarrow",
}


class ImportPandasChecker(ast.NodeVisitor):

    def __init__(self, file_name: str, lines: list[str]) ->None:
        """Initialize the checker with file info and set up tracking variables"""
        self.file_name = file_name
        self.lines = lines
        self.found_import = False
        self.in_type_checking = False

    def visit_If(self, node: ast.If) ->None:
        """Check if this is a TYPE_CHECKING if statement"""
        # Check if this is an 'if TYPE_CHECKING:' statement
        if (isinstance(node.test, ast.Name) and 
            node.test.id == 'TYPE_CHECKING'):
            self.in_type_checking = True
        # Visit child nodes
        self.generic_visit(node)
        self.in_type_checking = False

    def visit_Import(self, node: ast.Import) ->None:
        """Check regular import statements for banned imports"""
        if self.in_type_checking:
            return
            
        for alias in node.names:
            if alias.name in BANNED_IMPORTS:
                self.found_import = True
                print(f"Found banned import '{alias.name}' in {self.file_name}")

    def visit_ImportFrom(self, node: ast.ImportFrom) ->None:
        """Check from-import statements for banned imports"""
        if self.in_type_checking:
            return
            
        if node.module and any(part in BANNED_IMPORTS for part in node.module.split('.')):
            self.found_import = True
            module = node.module
            print(f"Found banned import 'from {module}' in {self.file_name}")


def check_import_pandas(filename: str) -> bool:
    with open(filename) as file:
        content = file.read()
    tree = ast.parse(content, filename=filename)

    checker = ImportPandasChecker(filename, content.splitlines())
    checker.visit(tree)

    return checker.found_import


if __name__ == "__main__":
    ret = 0
    for filename in sys.argv[1:]:
        if not filename.endswith(".py"):
            continue
        ret |= check_import_pandas(filename)
    sys.exit(ret)
