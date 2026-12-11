# Python, objects and type hints in this repository

Start with `backend/app/work_schemas.py`, `db.py`, `ai_provider.py`, then `work.py`. Python values have runtime types; annotations describe intended contracts to readers and type checkers. Pydantic enforces API validation at runtime. Mypy does not replace it.

A title is a string; `estimate` is a bounded integer; `labels` is a list of strings. A dictionary maps JSON field names to values. A set such as `{"backlog", "todo"}` makes an allowed-state membership test clear and fast. `None` means absence, not an empty string or zero. Patch requests distinguish omitted fields from explicit null using `model_dump(exclude_unset=True)`; otherwise editing a title could accidentally clear an assignee.

```python
# Small teaching example, not an extra application endpoint.
def remaining(estimate: int, completed: int) -> int:
    if completed > estimate:
        raise ValueError("Completed work exceeds estimate")
    return estimate - completed
```

Functions group behavior; arguments are inputs and return values are outputs. `work.check_dates` raises an HTTP exception when a date relationship is invalid. Exceptions unwind control flow; broad `except:` also catches process interrupts and hides programming defects. The deterministic review provider flags exactly this narrow pattern. Catch failures you can handle and preserve transaction rollback for everything else.

`Settings(BaseSettings)` and ORM classes inherit framework behavior. `Base` is the SQLAlchemy declarative superclass. A mapped `Issue` instance represents a row; mutating an attribute marks that instance dirty in the session. `Provider` is a structural protocol: `Demo` and `OpenAI` implement review/answer without needing a shared implementation superclass. Composition keeps caller-side consent separate from provider mechanics. Avoid inheritance merely to share a few lines.

`with SessionLocal() as db` is a context manager: its exit closes resources even after an exception. `db.get_db` is a generator dependency: `yield` lends the session to a request and resumes cleanup afterward. A list comprehension eagerly creates values; a generator expression produces them as consumed. Read `embed_repository`'s `db.add_all` expression to distinguish the generator from SQL execution.

Decorators such as `@router.post` register an endpoint; `@model_validator` registers validation; `@lru_cache` reuses Settings. They do not automatically make an operation safe or atomic. Cached configuration also means changing environment variables in a running process does not necessarily update settings.

Type aliases (`Status`, `Title`, `DB`) name reusable constraints. A `Literal` narrows possible strings. A `Protocol` defines a behavior interface. A `cast(CursorResult, result)` tells mypy the SQL DML result kind; it does not convert or validate the runtime object. Incorrect casts can hide bugs. The current check ignores missing third-party stubs and is not strict typing coverage of every function.

Debug by reducing a failing request to its validated schema and checking omitted/null fields. Never print passwords or whole request bodies. Validation has CPU cost; bounded string/list lengths protect memory as well as improve errors. Alternatives include dataclasses for internal values and Django models/forms for a different framework; neither eliminates boundary validation.

Interview: Why can a typed function still receive invalid JSON? Why is `None` different from an omitted patch key? Follow-up: show the exact framework boundary that converts JSON to a model. Practice: add an optional bounded internal helper argument and test both absent and invalid inputs without changing production behavior.
