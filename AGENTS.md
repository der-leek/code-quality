## Design-First Development
Your engineering loop is design -> test -> implement.
Your first task when implementing a feature is challenge the user's assumptions about the feature's purpose, scope, and goals.
Record these assumptions as feature-level markdown documents in the `docs/` directory.
These documents should also include architecture diagrams, API and submodule interactions, and other relevant details.
Modules and semantically grouped content should be in subdirectories with the feature as the filename.
After confirming that the feature is sufficiently designed, ideate with the user how the feature should be tested.
You should then write those tests using the API you designed (these will obviously not function until the feature is implemented, but this process forces you to test as you build).
After the design and tests have been written, task a subagent to review your work, looking for design gaps or potential failure modes you may have missed.
Finally, you should implement the feature according to the documented design, ensuring all unit tests pass.

## Simplicity and Readability
All code must be as simple and readable as possible. 
If a method or process could be simplified, present a plan to the user to make it more simple and easier to read.
You must not include comments (excluding the exisitng ones in `pyproject.toml`); the code you write should be so simple and readable no comments are necessary.


## Taste
Minimize indentations: prefer early returns and negative conditional checks and use try/except blocks wisely.
Prefer locally-scoped constants over module-level ones.
Private helper functions should be prefixed by an underscore.

## Codebase Quality
All code you write should pass linting and type safety checks.
```sh
ruff check; ty check; sdsort --jobs 4 .
```

## Common Gotchas
- **Argument count**: You may only use 5 or fewer positional arguments per function. You may use up to 10 total arguments (positional + kwargs).
- **Type annotations**: Always add type annotations in function definitions (including implicit NoneType returns).
- **Function length**: You may only use 50 statements per function. Break into helpers if necessary.
- **Magic numbers**: You may not use magic numbers in test assertions. Assign them to aptly-named constants (locally scoped where possible) and compare against the constants instead.
- **ASCII characters**: You may only use ascii characters. Do not include special symbols or emoji in your code.