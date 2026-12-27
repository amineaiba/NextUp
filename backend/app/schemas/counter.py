from pydantic import BaseModel


class HoldRequest(BaseModel):
    take_over: bool = False
