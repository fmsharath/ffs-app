"""V3 model primitives. Mirrors the existing pattern in /app/backend/server.py
but lives in its own namespace so V3 evolves without touching v1.
"""
from datetime import datetime, timezone
from typing import Annotated, Any, Dict, Optional
from bson import ObjectId
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field


def _coerce_objectid(v: Any) -> str:
    if v is None:
        return v
    if isinstance(v, ObjectId):
        return str(v)
    return str(v)


PyObjectId = Annotated[str, BeforeValidator(_coerce_objectid)]


def utcnow_iso() -> str:
    """Canonical V3 timestamp. ISO-8601 UTC, second precision, deterministic."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class BaseDocument(BaseModel):
    """All V3 documents inherit this. Provides id mapping + canonical helpers."""
    model_config = ConfigDict(populate_by_name=True, arbitrary_types_allowed=True)

    id: Optional[PyObjectId] = Field(default=None, alias="_id")

    @classmethod
    def from_mongo(cls, doc: Optional[Dict[str, Any]]):
        if not doc:
            return None
        if "_id" in doc and not isinstance(doc["_id"], str):
            doc["_id"] = str(doc["_id"])
        return cls.model_validate(doc)

    def to_mongo(self, exclude_id: bool = True) -> Dict[str, Any]:
        d = self.model_dump(by_alias=True, exclude_none=False)
        if exclude_id:
            d.pop("_id", None)
        return d
