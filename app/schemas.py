"""The shape of the data. FastAPI rejects anything that does not match (422)."""
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, StringConstraints

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Description = Annotated[str, StringConstraints(max_length=2000)]


class TaskCreate(BaseModel):
    title: Title
    description: Description = ""


class TaskUpdate(BaseModel):
    title: Title
    description: Description
    completed: bool


class Task(BaseModel):
    id: int
    title: str
    description: str
    completed: bool
    created_at: datetime
