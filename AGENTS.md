## Design-First Development
Your engineering loop is design -> test -> implement.
Your first task when implementing a feature is challenge the user's assumptions about the feature's purpose, scope, and goals.
Record these assumptions as feature-level markdown documents in the `docs/` directory.
These documents should also include architecture diagrams, API and submodule interactions, and other relevant details.
These documents should not include refactor notes, deprecations, etc; they should only document feature design within the codebase.
Modules and semantically grouped content should be in subdirectories with the feature as the filename.
After explicitly confirming with the user that the feature is sufficiently designed, ideate interactively how the feature should be tested.
You should then write those tests using the API you designed (these will obviously not function until the feature is implemented, but this process forces you to test as you build).
After the design and tests have been written, task a subagent to review your work, looking for design gaps or potential failure modes you may have missed.
Finally, you should implement the feature according to the documented design, ensuring all unit tests pass.

## Simplicity and Readability
All code must be as simple and readable as possible. 
If a method or process could be simplified, present a plan to the user to make it more simple and easier to read.
You must not include comments (excluding the exisitng ones in `pyproject.toml`); the code you write should be so simple and readable no comments are necessary.

## Taste
- Minimize indentations: avoid nested comprehensions, assign intermediate products to local variables or helpers to reduce nested parentheses, and prefer early returns and negative conditional checks.
- Prefer locally-scoped constants over module-level ones.
- Private helper functions should be prefixed by an underscore.
- Prefer `from x.y import z` patterns over `import x.y.z`.
- Separate semantic sections of code with whitespace.

## Codebase Quality
All code you write should pass linting and type safety checks.
```sh
uv run ruff check; uv run ty check; uv run sdsort --jobs 4 .
```

## Common Gotchas
- **Virtual environment:** Prefix your shell commands with `uv run` to ensure they use the correct environment.
- **Argument count:** You may only use 5 or fewer positional arguments per function. You may use up to 10 total arguments (positional + kwargs).
- **Type annotations:** Always add type annotations in function definitions (including implicit NoneType returns).
- **Function length:** You may only use 50 statements per function. Break into helpers if necessary.
- **Magic numbers:** You may not use magic numbers in test assertions. Assign them to aptly-named constants (locally scoped where possible) and compare against the constants instead.
- **ASCII characters:** You may only use ascii characters. Do not include special symbols or emoji in your code.