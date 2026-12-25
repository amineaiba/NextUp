from typing import Annotated

from pydantic import Field, StringConstraints

# The pattern refuses the NUL character, which PostgreSQL cannot store.
Name = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=80, pattern=r"^[^\x00]*$"
    ),
]

Password = Annotated[str, Field(min_length=8, max_length=128)]
