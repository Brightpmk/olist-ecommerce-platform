from pglast import ast, parse_sql
from pglast.enums import A_Expr_Kind
from pglast.parser import ParseError
from pglast.stream import RawStream

from app.schema import SCHEMA_TABLES


MAX_SQL_LENGTH = 12_000

FUNCTIONS = frozenset("""
    abs avg btrim ceil count date_part date_trunc dense_rank extract floor lag lead
    length lower ltrim max min rank round row_number rtrim sum to_char upper
""".split())

TYPES = frozenset("""
    bool date float4 float8 int2 int4 int8 interval numeric text timestamp timestamptz varchar
""".split())

OPERATORS = frozenset({
    "+", "-", "*", "/", "%", "=", "<>", "<", "<=", ">", ">=",
    "~~", "!~~", "~~*", "!~~*",
})

EXPRESSIONS = frozenset("""
    A_Const A_Star Alias Boolean BoolExpr BooleanTest CaseExpr CaseWhen CoalesceExpr
    ColumnRef Float GroupingSet Integer JoinExpr MinMaxExpr NullTest RangeSubselect
    ResTarget SortBy String SubLink TypeCast WindowDef
""".split())


class InvalidQuery(ValueError):
    """SQL outside the supported analytics grammar."""


def _catalog_name(parts: tuple, allowed: frozenset[str]) -> bool:
    names = tuple(part.sval for part in parts)
    return names[-1] in allowed and names[:-1] in ((), ("pg_catalog",))


def validate_sql(sql: str) -> str:
    """Validate a single PostgreSQL SELECT and return canonical SQL for execution."""
    if not sql.strip() or len(sql) > MAX_SQL_LENGTH:
        raise InvalidQuery("SQL is empty or exceeds the supported length.")
    try:
        statements = parse_sql(sql)
        if len(statements) != 1 or not isinstance(statements[0].stmt, ast.SelectStmt):
            raise InvalidQuery("Generate one read-only SELECT.")
        statement = statements[0].stmt
        marts = set()
        _validate_node(statement, frozenset(), marts)
        if not marts:
            raise InvalidQuery("Query must read at least one analytics mart.")
        return RawStream()(statement)
    except (ParseError, RecursionError) as exc:
        raise InvalidQuery("SQL could not be parsed.") from exc


def _validate_node(node, ctes: frozenset[str], marts: set[str]) -> None:
    if isinstance(node, tuple):
        for item in node:
            _validate_node(item, ctes, marts)
        return
    if not isinstance(node, ast.Node):
        return

    if isinstance(node, ast.SelectStmt):
        if node.intoClause or node.lockingClause or node.valuesLists:
            raise InvalidQuery("Query uses an unsupported SELECT clause.")
        if node.withClause:
            if node.withClause.recursive:
                raise InvalidQuery("Recursive queries are unsupported.")
            for cte in node.withClause.ctes:
                if not isinstance(cte.ctequery, ast.SelectStmt):
                    raise InvalidQuery("Each CTE must be a read-only SELECT.")
                _validate_node(cte.ctequery, ctes, marts)
                ctes = ctes | {cte.ctename}

    elif isinstance(node, ast.RangeVar):
        if node.schemaname is None and node.relname in ctes:
            return
        if node.catalogname or node.schemaname not in (None, "public") or node.relname not in SCHEMA_TABLES:
            raise InvalidQuery("Query can read only approved analytics marts.")
        marts.add(node.relname)
        # An explicit schema keeps session search-path changes from redirecting a mart.
        node.schemaname = "public"

    elif isinstance(node, ast.FuncCall):
        if not _catalog_name(node.funcname, FUNCTIONS):
            raise InvalidQuery("Query uses an unsupported function.")
        node.funcname = (ast.String(sval="pg_catalog"), node.funcname[-1])

    elif isinstance(node, ast.TypeName):
        if not _catalog_name(node.names, TYPES) or node.arrayBounds:
            raise InvalidQuery("Query uses an unsupported data type.")

    elif isinstance(node, ast.A_Expr):
        between = node.kind in (A_Expr_Kind.AEXPR_BETWEEN, A_Expr_Kind.AEXPR_NOT_BETWEEN)
        if not between and node.name and (len(node.name) != 1 or node.name[0].sval not in OPERATORS):
            raise InvalidQuery("Query uses an unsupported operator.")

    elif type(node).__name__ not in EXPRESSIONS:
        raise InvalidQuery("Query uses an unsupported SQL construct.")

    if isinstance(node, ast.SortBy) and node.useOp:
        raise InvalidQuery("Custom ordering operators are unsupported.")

    for field in node:
        if field != "withClause":
            _validate_node(getattr(node, field), ctes, marts)
