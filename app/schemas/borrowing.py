import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class BorrowingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    copy_id: uuid.UUID
    borrowed_at: datetime
    due_at: datetime
    returned_at: datetime | None
    fine_amount: int