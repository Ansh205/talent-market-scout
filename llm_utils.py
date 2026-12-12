import time

from pydantic import ValidationError
from langchain_core.exceptions import OutputParserException


def invoke_structured(
    llm,
    schema,
    prompt,
    max_attempts=3,
    validator=None
):
    """
    Invoke an LLM with structured output and retry
    malformed or invalid responses.
    """

    structured_llm = llm.with_structured_output(
        schema
    )

    last_error = None

    for attempt in range(1, max_attempts + 1):

        try:

            print(
                f"[LLM] {schema.__name__} "
                f"- Attempt {attempt}/{max_attempts}"
            )

            result = structured_llm.invoke(prompt)

            if result is None:
                raise ValueError(
                    "LLM returned empty structured output."
                )

            if not isinstance(result, schema):
                result = schema.model_validate(result)

            if validator is not None:
                validator(result)

            print("[LLM] Structured output validated.")

            return result

        except (
            ValidationError,
            OutputParserException,
            ValueError
        ) as exc:

            last_error = exc

            print(
                f"[LLM] Invalid structured output: "
                f"{type(exc).__name__}"
            )

            if attempt < max_attempts:

                delay = 2 ** (attempt - 1)

                print(
                    f"[LLM] Retrying in {delay} seconds."
                )

                time.sleep(delay)

    raise RuntimeError(
        f"{schema.__name__} generation failed "
        f"after {max_attempts} attempts."
    ) from last_error